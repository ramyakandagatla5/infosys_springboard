import os
from typing import Any, Dict, List, Optional, Tuple

from app.services.product_knowledge_rag import (
    DOC_PATH,
    extract_and_chunk_knowledge_document,
    generate_product_assistant_reply,
    index_product_knowledge,
    retrieve_product_context,
)

# Initialize knowledge base indexing on module load if not already indexed
try:
    index_product_knowledge(DOC_PATH, force_reload=False)
except Exception as e:
    print(f"[RAG NOTICE] Initialization indexing notice: {e}")


def retrieve_kb_context(query: str, top_k: int = 3) -> List[str]:
    """
    Retrieve top relevant product knowledge passages using dense vector similarity.
    Returns list of document strings for backward compatibility.
    """
    chunks = retrieve_product_context(query=query, top_k=top_k)
    return [c["document"] for c in chunks]


def generate_chat_response(
    user_message: str,
    conversation_history: List[Dict[str, str]],
    user_full_name: Optional[str] = None,
    return_chunks: bool = False,
    user_doc_chunks: Optional[List[Dict[str, Any]]] = None,
    user_cv_summary: Optional[str] = None,
) -> Any:
    """
    RAG Chatbot response generator with conversational memory, candidate CV context,
    and strict grounding.
    """
    reply, context_used, chunks = generate_product_assistant_reply(
        user_message=user_message,
        conversation_history=conversation_history,
        user_full_name=user_full_name,
        user_doc_chunks=user_doc_chunks,
        user_cv_summary=user_cv_summary,
    )
    if return_chunks:
        return reply, context_used, chunks
    return reply, context_used
