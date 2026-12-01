import json
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import ChatMessage, ChatSession, Resume, User, UserProfile
from app.schemas import (
    ChatHistoryMessage,
    ChatHistoryResponse,
    ChatMessageRequest,
    ChatMessageResponse,
    ChatSessionCreateRequest,
    ChatSessionResponse,
    KnowledgeInfoResponse,
    KnowledgeReindexResponse,
    MessageResponse,
)
from app.services.ai_service import parse_resume_with_ai
from app.services.chatbot_service import generate_chat_response
from app.services.product_knowledge_rag import (
    DOC_PATH,
    _persistent_store,
    extract_and_chunk_knowledge_document,
    index_product_knowledge,
)
from app.services.resume_parser import extract_text_from_docx, extract_text_from_pdf
from app.services.user_doc_rag import (
    has_user_documents,
    index_user_document,
    retrieve_user_document_context,
)

router = APIRouter(prefix="/api/chat", tags=["AI Career Companion Chatbot"])


def _build_user_cv_context(db: Session, user: User, query: str):
    """Build candidate snapshot & retrieve relevant CV/document RAG chunks for the user."""
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()

    # Auto-index user's latest resume into per-user RAG vector store if not already indexed
    if latest_resume and latest_resume.extracted_text and not has_user_documents(user.id):
        try:
            index_user_document(
                user_id=user.id,
                filename=latest_resume.filename,
                raw_text=latest_resume.extracted_text,
                parsed_json=latest_resume.extracted_data,
                replace_existing=True,
            )
        except Exception:
            pass

    doc_chunks = retrieve_user_document_context(user.id, query, top_k=4)

    summary_lines = [f"Registered Account Name: {user.full_name} ({user.email})"]
    if profile:
        if profile.target_job_role or profile.preferred_role:
            summary_lines.append(f"Target Role: {profile.target_job_role or profile.preferred_role}")
        if profile.degree or profile.university:
            summary_lines.append(f"Education: {profile.degree or ''} at {profile.university or ''}".strip())
        if profile.technical_skills:
            summary_lines.append(f"Profile Skills: {', '.join(profile.technical_skills)}")
        if profile.bio:
            summary_lines.append(f"Bio: {profile.bio}")

    if latest_resume and latest_resume.extracted_data:
        ext = latest_resume.extracted_data
        skills = ext.get("technical_skills") or ext.get("skills") or []
        summary_lines.append(f"Latest Uploaded Resume File: {latest_resume.filename}")
        if skills:
            summary_lines.append(f"Extracted Resume Skills: {', '.join(str(s) for s in skills)}")
        if ext.get("projects"):
            summary_lines.append(f"Resume Projects: {json.dumps(ext['projects'][:3])}")
        if ext.get("work_experience") or ext.get("experience"):
            summary_lines.append(f"Resume Experience: {json.dumps((ext.get('work_experience') or ext.get('experience'))[:3])}")

    cv_summary = "\n".join(summary_lines) if len(summary_lines) > 1 or doc_chunks else None
    return cv_summary, doc_chunks


@router.post(
    "/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new conversation session explicitly"
)
def create_chat_session(
    payload: Optional[ChatSessionCreateRequest] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Explicitly creates a new chat session for the authenticated user.
    """
    title = (payload.title if payload and payload.title else "New Conversation").strip()
    session = ChatSession(
        user_id=current_user.id,
        title=title,
        is_active=True
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.post(
    "/",
    response_model=ChatMessageResponse,
    summary="Chat with the RAG-based AI Career Companion"
)
def chat_with_assistant(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Send a message to the AI Career Companion product assistant.
    Workflow:
    1. Verify or create session for the current user.
    2. Retrieve conversation memory for the session from PostgreSQL.
    3. Perform semantic RAG retrieval from the Product Knowledge Base.
    4. Pass query, conversation history, and retrieved context to Groq LLM.
    5. Save user query and assistant response (including context citations) in PostgreSQL.
    """
    if payload.session_id:
        session = (
            db.query(ChatSession)
            .filter(
                ChatSession.id == payload.session_id,
                ChatSession.user_id == current_user.id
            )
            .first()
        )
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Chat session {payload.session_id} not found."
            )
    else:
        # Generate initial title from user query
        title = payload.message[:50].strip()
        if len(payload.message) > 50:
            title += "..."
        session = ChatSession(
            user_id=current_user.id,
            title=title or "New Conversation"
        )
        db.add(session)
        db.flush()

    # Retrieve recent dialogue history for conversational memory
    recent_messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at.asc())
        .limit(12)
        .all()
    )

    conv_history = [{"role": m.role, "content": m.content} for m in recent_messages]

    # Build user's CV / uploaded document RAG context
    user_cv_summary, user_doc_chunks = _build_user_cv_context(db, current_user, payload.message)

    # Generate response via RAG + CV Context + Memory
    assistant_reply, context_used, context_chunks = generate_chat_response(
        user_message=payload.message,
        conversation_history=conv_history,
        user_full_name=current_user.full_name,
        return_chunks=True,
        user_doc_chunks=user_doc_chunks,
        user_cv_summary=user_cv_summary,
    )

    # Clean context chunks for database serialization
    formatted_context_docs = []
    for c in context_chunks:
        meta = c.get("metadata", {})
        doc_preview = c.get("document", "")[:250] + ("..." if len(c.get("document", "")) > 250 else "")
        formatted_context_docs.append({
            "id": c.get("id"),
            "similarity": c.get("similarity"),
            "title": meta.get("title", "Product Knowledge"),
            "section": meta.get("section", ""),
            "snippet": doc_preview
        })

    # Save user message
    user_msg_record = ChatMessage(
        session_id=session.id,
        role="user",
        content=payload.message
    )
    db.add(user_msg_record)

    # Save assistant message with context attribution
    bot_msg_record = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=assistant_reply,
        context_docs=formatted_context_docs if formatted_context_docs else None
    )
    db.add(bot_msg_record)

    # Update session activity timestamp and title if it was a generic placeholder
    session.updated_at = datetime.utcnow()
    if session.title in ["New Conversation", "New Chat"] and len(payload.message.strip()) > 3:
        clean_title = payload.message.strip()[:45]
        if len(payload.message.strip()) > 45:
            clean_title += "..."
        session.title = clean_title

    db.commit()

    return ChatMessageResponse(
        session_id=session.id,
        user_message=payload.message,
        assistant_response=assistant_reply,
        context_used=context_used,
        context_docs=formatted_context_docs if formatted_context_docs else None
    )


@router.post(
    "/upload-document",
    summary="Upload a CV/Resume or text document into the AI Career Companion RAG session"
)
async def upload_chat_document(
    file: UploadFile = File(..., description="PDF, DOCX, or TXT document (max 10MB)"),
    session_id: Optional[int] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Accepts PDF, DOCX, or TXT, extracts text, parses CV structure, indexes chunks into
    the user's isolated RAG vector store, and generates an immediate grounded summary.
    """
    orig_name = file.filename or "document.pdf"
    ext = orig_name.rsplit(".", 1)[-1].lower() if "." in orig_name else ""
    if ext not in {"pdf", "docx", "txt"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload PDF, DOCX, or TXT."
        )

    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds 10MB limit."
        )
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty."
        )

    os.makedirs("uploads", exist_ok=True)
    unique_id = uuid.uuid4().hex[:10]
    safe_base = "".join(c for c in os.path.splitext(orig_name)[0] if c.isalnum() or c in ("-", "_"))[:50] or "doc"
    saved_path = os.path.join("uploads", f"chat_{unique_id}_{safe_base}.{ext}")
    with open(saved_path, "wb") as f:
        f.write(contents)

    if ext == "pdf":
        raw_text = extract_text_from_pdf(saved_path)
    elif ext == "docx":
        raw_text = extract_text_from_docx(saved_path)
    else:
        raw_text = contents.decode("utf-8", errors="ignore").strip()

    if not raw_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not extract readable text from the uploaded document."
        )

    parsed_json = parse_resume_with_ai(raw_text)
    chunk_count = index_user_document(
        user_id=current_user.id,
        filename=orig_name,
        raw_text=raw_text,
        parsed_json=parsed_json,
        replace_existing=True,
    )

    if session_id:
        session = (
            db.query(ChatSession)
            .filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id)
            .first()
        )
    else:
        session = None

    if not session:
        session = ChatSession(user_id=current_user.id, title=f"CV Q&A: {orig_name[:40]}")
        db.add(session)
        db.flush()

    skills = parsed_json.get("technical_skills") or parsed_json.get("skills") or []
    user_cv_summary, user_doc_chunks = _build_user_cv_context(db, current_user, "summarize cv strengths roles and improvements")
    prompt_text = (
        f"I just uploaded my CV/document '{orig_name}'. Briefly summarize my verified strengths, "
        f"best-fit roles, and 2-3 high-impact ways to improve it based strictly on the document."
    )
    assistant_reply, _, _ = generate_chat_response(
        user_message=prompt_text,
        conversation_history=[],
        user_full_name=current_user.full_name,
        return_chunks=True,
        user_doc_chunks=user_doc_chunks,
        user_cv_summary=user_cv_summary,
    )

    db.add(ChatMessage(session_id=session.id, role="user", content=f"[Uploaded Document: {orig_name}]"))
    db.add(ChatMessage(session_id=session.id, role="assistant", content=assistant_reply))
    session.updated_at = datetime.utcnow()
    db.commit()

    return {
        "status": "success",
        "session_id": session.id,
        "filename": orig_name,
        "chunk_count": chunk_count,
        "extracted_skills": skills[:15],
        "assistant_response": assistant_reply,
    }


@router.get(
    "/sessions",
    response_model=List[ChatSessionResponse],
    summary="List all chat sessions for authenticated user"
)
def list_chat_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve all chat sessions for the current user, ordered by most recently updated."""
    return (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )


@router.get(
    "/history",
    response_model=List[ChatSessionResponse],
    summary="Get chat history sessions (alias for /sessions)"
)
def get_chat_history_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List conversation sessions for user."""
    return list_chat_sessions(current_user=current_user, db=db)


@router.get(
    "/history/{session_id}",
    response_model=ChatHistoryResponse,
    summary="Get complete message history for a specific chat session"
)
def get_session_history(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve all messages in a specific chat session, verifying strict user ownership."""
    session = (
        db.query(ChatSession)
        .filter(
            ChatSession.id == session_id,
            ChatSession.user_id == current_user.id
        )
        .first()
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session {session_id} not found."
        )

    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    return ChatHistoryResponse(
        session_id=session.id,
        title=session.title,
        messages=[
            ChatHistoryMessage(
                id=m.id,
                role=m.role,
                content=m.content,
                context_docs=m.context_docs,
                created_at=m.created_at
            )
            for m in messages
        ]
    )


@router.delete(
    "/history",
    response_model=MessageResponse,
    summary="Delete all chat history and sessions for authenticated user"
)
def clear_all_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Clear all chat sessions and messages for current user."""
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .all()
    )
    for s in sessions:
        db.delete(s)
    db.commit()
    return MessageResponse(message="All chat history cleared successfully.")


@router.delete(
    "/history/{session_id}",
    response_model=MessageResponse,
    summary="Delete a specific chat session"
)
def delete_single_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a single chat session and its messages."""
    session = (
        db.query(ChatSession)
        .filter(
            ChatSession.id == session_id,
            ChatSession.user_id == current_user.id
        )
        .first()
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session {session_id} not found."
        )

    db.delete(session)
    db.commit()
    return MessageResponse(message=f"Chat session {session_id} deleted successfully.")


@router.post(
    "/knowledge/reindex",
    response_model=KnowledgeReindexResponse,
    summary="Re-index the Product Knowledge Base into vector store"
)
def reindex_product_knowledge_endpoint(
    current_user: User = Depends(get_current_user)
):
    """Re-chunks and indexes the Product Knowledge Document into vector database."""
    res = index_product_knowledge(DOC_PATH, force_reload=True)
    return KnowledgeReindexResponse(
        status=res.get("status", "success"),
        backend=res.get("backend", "VectorStore"),
        chunk_count=res.get("chunk_count", 0),
        document_path=res.get("document_path", DOC_PATH)
    )


@router.get(
    "/knowledge/info",
    response_model=KnowledgeInfoResponse,
    summary="Inspect indexed Product Knowledge Base status and chunks"
)
def get_knowledge_info(
    current_user: User = Depends(get_current_user)
):
    """Get metadata about the indexed Product Knowledge Base."""
    chunks = extract_and_chunk_knowledge_document(DOC_PATH)
    sample_titles = list({c["title"] for c in chunks[:10]})
    return KnowledgeInfoResponse(
        status="ready",
        backend="ChromaDB / PersistentStore",
        chunk_count=len(chunks),
        document_path=DOC_PATH,
        sample_sections=sample_titles
    )
