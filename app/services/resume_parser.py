import os
import uuid
from typing import Tuple
import docx
from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.models import ExtractedResumeData, Resume, User
from app.schemas import ResumeDataSchema
from app.services.ai_service import parse_resume_with_ai
from app.utils.validators import validate_file_size, validate_resume_file

UPLOAD_DIR = os.path.join(os.getcwd(), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def extract_text_from_pdf(file_path: str) -> str:
    """Extract textual content from a PDF file using pypdf."""
    try:
        reader = PdfReader(file_path)
        extracted_chunks = []
        for page_idx, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                extracted_chunks.append(page_text.strip())

        full_text = "\n\n".join(extracted_chunks).strip()
        if not full_text:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Scanned PDF detected. The document contains images without selectable text; OCR is required."
            )
        return full_text
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to read or parse PDF file. The file may be corrupted: {str(exc)}"
        )


def extract_text_from_docx(file_path: str) -> str:
    """Extract textual content from a DOCX file using python-docx."""
    try:
        doc = docx.Document(file_path)
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        # Also check tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    paragraphs.append(row_text)

        full_text = "\n\n".join(paragraphs).strip()
        if not full_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The DOCX file appears to be empty."
            )
        return full_text
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to read or parse DOCX file. The file may be corrupted: {str(exc)}"
        )


async def process_and_save_resume(
    db: Session,
    user: User,
    file: UploadFile
) -> Resume:
    """
    Validates, saves, extracts text, analyzes with Groq AI,
    and stores resume in the database.
    """
    file_ext = validate_resume_file(file)
    contents = await file.read()
    validate_file_size(contents)

    # Generate unique filename
    unique_id = uuid.uuid4().hex[:12]
    original_basename = os.path.splitext(file.filename or "resume")[0]
    safe_basename = "".join(c for c in original_basename if c.isalnum() or c in ("-", "_"))[:50]
    filename = f"{unique_id}_{safe_basename}.{file_ext}"
    saved_path = os.path.join(UPLOAD_DIR, filename)

    # Save to disk
    with open(saved_path, "wb") as f:
        f.write(contents)

    # Extract text based on file format
    if file_ext == "pdf":
        raw_text = extract_text_from_pdf(saved_path)
    else:
        raw_text = extract_text_from_docx(saved_path)

    # Parse with Groq AI
    parsed_json = parse_resume_with_ai(raw_text)

    # Validate output against Pydantic schema
    try:
        validated_data = ResumeDataSchema(**parsed_json).model_dump()
    except Exception:
        validated_data = parsed_json

    # Save to PostgreSQL
    resume = Resume(
        user_id=user.id,
        filename=filename,
        file_path=saved_path,
        file_type=file_ext,
        extracted_text=raw_text,
        extracted_data=validated_data
    )
    db.add(resume)
    db.flush()

    extracted_record = ExtractedResumeData(
        resume_id=resume.id,
        candidate_name=validated_data.get("full_name") or validated_data.get("candidate_name"),
        email=validated_data.get("email"),
        phone=validated_data.get("phone"),
        address=validated_data.get("address"),
        linkedin=validated_data.get("linkedin"),
        github=validated_data.get("github"),
        professional_summary=validated_data.get("professional_summary") or validated_data.get("summary"),
        skills=validated_data.get("skills") or [],
        technical_skills=validated_data.get("technical_skills") or validated_data.get("skills") or [],
        soft_skills=validated_data.get("soft_skills") or [],
        education=validated_data.get("education") or [],
        experience=validated_data.get("experience") or [],
        projects=validated_data.get("projects") or [],
        certifications=validated_data.get("certifications") or [],
        internships=validated_data.get("internships") or [],
        languages=validated_data.get("languages") or [],
        achievements=validated_data.get("achievements") or []
    )
    db.add(extracted_record)

    # Automatically synchronize UserProfile with the latest parsed resume information
    from app.models import UserProfile
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    candidate_name = validated_data.get("full_name") or validated_data.get("candidate_name")
    if candidate_name and not user.full_name and candidate_name not in ["Not found in uploaded resume", "ARJUN KUMAR"]:
        user.full_name = candidate_name

    if not profile:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        db.flush()

    if validated_data.get("phone"):
        profile.phone = validated_data["phone"]
    if validated_data.get("address"):
        profile.address = validated_data["address"]
    if validated_data.get("linkedin"):
        profile.linkedin_url = validated_data["linkedin"]
    if validated_data.get("github"):
        profile.github_url = validated_data["github"]
    all_tech = validated_data.get("technical_skills") or validated_data.get("skills")
    if all_tech:
        profile.technical_skills = all_tech
    if validated_data.get("soft_skills"):
        profile.soft_skills = validated_data["soft_skills"]
    if validated_data.get("education") and isinstance(validated_data["education"], list) and len(validated_data["education"]) > 0:
        first_ed = validated_data["education"][0]
        if isinstance(first_ed, dict):
            if first_ed.get("degree"):
                profile.degree = first_ed.get("degree")
            if first_ed.get("institution") or first_ed.get("university"):
                profile.university = first_ed.get("institution") or first_ed.get("university")
    if validated_data.get("professional_summary") or validated_data.get("summary"):
        profile.bio = validated_data.get("professional_summary") or validated_data.get("summary")

    db.commit()
    db.refresh(resume)

    # Index uploaded resume into per-user RAG vector store for Module 8 accurate Q&A
    try:
        from app.services.user_doc_rag import index_user_document
        index_user_document(
            user_id=user.id,
            filename=resume.filename,
            raw_text=raw_text,
            parsed_json=validated_data,
            replace_existing=True,
        )
    except Exception:
        pass

    return resume

