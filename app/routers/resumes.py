import os
from typing import List
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Resume, ResumeReview, User, ExtractedResumeData, UserProfile
from app.schemas import MessageResponse, ResumeResponse, ResumeReviewResponse, ResumeUpdateSchema
from app.services.resume_parser import process_and_save_resume
from app.services.ai_service import review_resume_ai

router = APIRouter(prefix="/api/resumes", tags=["Resumes & AI Parsing"])


@router.post(
    "/upload",
    response_model=ResumeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and parse a PDF or DOCX resume with Groq AI"
)
async def upload_resume(
    file: UploadFile = File(..., description="PDF or DOCX resume file (max 10MB)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Accepts PDF or DOCX file, validates format, extracts text,
    analyzes skills and structure using Groq LLM, and persists in database.
    """
    resume = await process_and_save_resume(
        db=db,
        user=current_user,
        file=file
    )
    return resume


@router.get(
    "/",
    response_model=List[ResumeResponse],
    summary="List all resumes uploaded by current user"
)
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve all uploaded and parsed resumes for the authenticated user.
    """
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.uploaded_at.desc())
        .all()
    )
    return resumes


@router.get(
    "/{resume_id}",
    response_model=ResumeResponse,
    summary="Get resume details by ID"
)
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed information and parsed data of a specific resume.
    """
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume with ID {resume_id} not found."
        )
    return resume


@router.delete(
    "/{resume_id}",
    response_model=MessageResponse,
    summary="Delete a resume"
)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a resume from database and remove its stored file from disk.
    """
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume with ID {resume_id} not found."
        )

    # Safely remove file on disk
    if resume.file_path and os.path.exists(resume.file_path):
        try:
            os.remove(resume.file_path)
        except OSError:
            pass

    db.delete(resume)
    db.commit()
    return MessageResponse(message=f"Resume {resume_id} deleted successfully.")


@router.get(
    "/{resume_id}/download",
    summary="Download original resume file"
)
def download_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Download the original PDF or DOCX file for the authenticated user's resume.
    """
    from fastapi.responses import FileResponse
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume with ID {resume_id} not found."
        )
    if not resume.file_path or not os.path.exists(resume.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume file does not exist on disk."
        )
    return FileResponse(
        resume.file_path,
        filename=resume.filename,
        media_type="application/octet-stream"
    )



@router.post(
    "/{resume_id}/review",
    response_model=ResumeReviewResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Get AI-powered ATS score and resume improvement tips"
)
def review_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyze a previously uploaded resume for ATS compatibility,
    strengths, weaknesses, and keyword suggestions using Groq LLM.
    """
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume with ID {resume_id} not found."
        )
    if not resume.extracted_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No extracted text available for this resume."
        )

    ai_review = review_resume_ai(resume.extracted_text)

    review_record = ResumeReview(
        resume_id=resume.id,
        ats_score=ai_review["ats_score"],
        summary=ai_review["summary"],
        strengths=ai_review["strengths"],
        weaknesses=ai_review["weaknesses"],
        formatting_tips=ai_review["formatting_tips"],
        keyword_suggestions=ai_review["keyword_suggestions"]
    )
    db.add(review_record)
    db.commit()
    db.refresh(review_record)
    return review_record
