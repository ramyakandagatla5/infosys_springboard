import os
import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ExtractedResumeData, Resume
from app.services.hybrid_parser import parse_resume
from app.services.resume_reader import extract_text_from_pdf, extract_text_from_resume
from app.utils.text_cleaner import clean_resume_text
from app.utils.validators import validate_file_size

router = APIRouter(prefix="/resume", tags=["Resume Parser (Assignment 1)"])

UPLOAD_DIR = os.path.join(os.getcwd(), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


class ParseTextRequest(BaseModel):
    text: str = Field(..., min_length=5, description="Raw resume text to parse without uploading a PDF")


class EducationItem(BaseModel):
    degree: Optional[str] = None
    branch: Optional[str] = None
    institution: Optional[str] = None


class ExperienceItem(BaseModel):
    role: Optional[str] = None
    company: Optional[str] = None
    duration: Optional[str] = None
    description: Optional[str] = None


class ProjectItem(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    technologies: List[str] = Field(default_factory=list)


class CandidateResumeData(BaseModel):
    candidate_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    skills: List[str] = Field(default_factory=list)
    education: List[Dict[str, Any]] = Field(default_factory=list)
    experience: List[Dict[str, Any]] = Field(default_factory=list)
    projects: List[Dict[str, Any]] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    linkedin: Optional[str] = None
    github: Optional[str] = None
    professional_summary: Optional[str] = None


class ResumeUploadResponse(BaseModel):
    resume_id: int
    filename: str
    uploaded_at: str
    processing_status: str
    extracted_data: CandidateResumeData


@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload PDF or DOCX Resume, extract text, and parse into structured JSON"
)
def upload_resume_file(
    file: UploadFile = File(..., description="PDF or DOCX resume file (maximum 10MB)"),
    db: Session = Depends(get_db)
):
    """
    Accepts a candidate's resume (PDF or DOCX), extracts text, cleans formatting,
    performs Hybrid Parsing (Regex + Groq LLM), stores in PostgreSQL (both resumes
    and extracted_resume_data tables), and returns structured candidate information.
    """
    # 1. Validate file extension
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file has no filename.")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".pdf", ".docx", ".doc"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Only PDF (.pdf) and Word (.docx) files are supported."
        )

    # 2. Read contents and validate size
    try:
        contents = file.file.read()
    except Exception:
        contents = b""
    validate_file_size(contents)

    # 3. Generate safe unique filename
    unique_prefix = uuid.uuid4().hex[:10]
    safe_basename = "".join(c for c in os.path.splitext(file.filename)[0] if c.isalnum() or c in ("-", "_"))[:50]
    saved_filename = f"{unique_prefix}_{safe_basename}{ext}"
    file_path = os.path.join(UPLOAD_DIR, saved_filename)

    with open(file_path, "wb") as f:
        f.write(contents)

    # 4. Extract text from PDF or DOCX
    raw_text = extract_text_from_resume(file_path, ext)

    # 5. Clean text
    cleaned_text = clean_resume_text(raw_text)

    # 6. Hybrid Parse (Regex + LLM)
    extracted_data = parse_resume(cleaned_text)

    # 7. Persist to PostgreSQL database (resumes table)
    resume_record = Resume(
        user_id=None,  # Assignment 1 unauthenticated upload
        filename=saved_filename,
        file_path=file_path,
        file_type=ext.replace(".", ""),
        extracted_text=cleaned_text,
        extracted_data=extracted_data
    )
    db.add(resume_record)
    db.flush()

    # 8. Persist to extracted_resume_data table
    extracted_record = ExtractedResumeData(
        resume_id=resume_record.id,
        candidate_name=extracted_data.get("candidate_name"),
        email=extracted_data.get("email"),
        phone=extracted_data.get("phone"),
        address=extracted_data.get("address"),
        linkedin=extracted_data.get("linkedin"),
        github=extracted_data.get("github"),
        professional_summary=extracted_data.get("professional_summary"),
        skills=extracted_data.get("skills") or [],
        technical_skills=extracted_data.get("technical_skills") or extracted_data.get("skills") or [],
        soft_skills=extracted_data.get("soft_skills") or [],
        education=extracted_data.get("education") or [],
        experience=extracted_data.get("experience") or [],
        projects=extracted_data.get("projects") or [],
        certifications=extracted_data.get("certifications") or [],
        internships=extracted_data.get("internships") or [],
        languages=extracted_data.get("languages") or [],
        achievements=extracted_data.get("achievements") or []
    )
    db.add(extracted_record)
    db.commit()
    db.refresh(resume_record)

    return ResumeUploadResponse(
        resume_id=resume_record.id,
        filename=resume_record.filename,
        uploaded_at=resume_record.uploaded_at.isoformat(),
        processing_status="completed",
        extracted_data=CandidateResumeData(**extracted_data)
    )


# Alias for backward compatibility
upload_resume_pdf = upload_resume_file


@router.post(
    "/parse-text",
    response_model=CandidateResumeData,
    summary="Parse raw resume text directly (testing without file upload)"
)
def parse_raw_text(payload: ParseTextRequest):
    """
    Accepts raw resume text and runs text cleaning + hybrid extraction.
    Useful for rapid integration tests and text-based submissions.
    """
    cleaned = clean_resume_text(payload.text)
    parsed = parse_resume(cleaned)
    return CandidateResumeData(**parsed)


@router.get(
    "/",
    summary="List all uploaded resumes"
)
def list_resumes(db: Session = Depends(get_db)):
    """Retrieve all parsed resumes saved in database."""
    resumes = db.query(Resume).order_by(Resume.uploaded_at.desc()).all()
    results = []
    for r in resumes:
        results.append({
            "resume_id": r.id,
            "filename": r.filename,
            "file_type": r.file_type,
            "uploaded_at": r.uploaded_at.isoformat(),
            "candidate_name": (r.extracted_data or {}).get("candidate_name"),
            "email": (r.extracted_data or {}).get("email"),
            "skills_count": len((r.extracted_data or {}).get("skills", []))
        })
    return results


@router.get(
    "/{resume_id}",
    summary="Retrieve extracted resume data by ID"
)
def get_resume_by_id(resume_id: int, db: Session = Depends(get_db)):
    """Fetch complete structured resume data for a specific saved resume."""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume with ID {resume_id} not found."
        )
    return {
        "resume_id": resume.id,
        "filename": resume.filename,
        "uploaded_at": resume.uploaded_at.isoformat(),
        "extracted_data": resume.extracted_data
    }


@router.delete(
    "/{resume_id}",
    summary="Delete stored resume and associated uploaded file"
)
def delete_resume_by_id(resume_id: int, db: Session = Depends(get_db)):
    """Safely delete resume record from database and remove file from uploads directory."""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume with ID {resume_id} not found."
        )

    # Remove file from disk safely
    if resume.file_path and os.path.exists(resume.file_path):
        try:
            os.remove(resume.file_path)
        except OSError:
            pass

    db.delete(resume)
    db.commit()
    return {"message": f"Resume {resume_id} and associated file deleted successfully."}
