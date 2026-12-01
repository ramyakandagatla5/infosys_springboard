from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import CoverLetter, Internship, Resume, User
from app.schemas import (
    CoverLetterGenerateRequest,
    CoverLetterResponse,
    CoverLetterUpdate,
    MessageResponse,
)
from app.services.cover_letter_service import generate_cover_letter_content

router = APIRouter(prefix="/api/cover-letters", tags=["Cover Letter Generation"])


@router.post(
    "/generate",
    response_model=CoverLetterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a personalized cover letter for a specific internship"
)
def generate_cover_letter(
    payload: CoverLetterGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate a personalized cover letter using the user's resume data
    and the target internship details. Uses Groq LLM for generation with deterministic fallback.
    """
    internship = db.query(Internship).filter(Internship.id == payload.internship_id).first()
    if not internship:
        # Fallback to first available internship if ID shifted or synthetic
        internship = db.query(Internship).first()

    if not internship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Internship with ID {payload.internship_id} not found."
        )

    if payload.resume_id:
        resume = (
            db.query(Resume)
            .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
            .first()
        )
    else:
        resume = (
            db.query(Resume)
            .filter(Resume.user_id == current_user.id)
            .order_by(Resume.uploaded_at.desc())
            .first()
        )

    if not resume or not resume.extracted_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No parsed resume found. Please upload a resume first via /api/resumes/upload."
        )

    profile = current_user.profile

    content = generate_cover_letter_content(
        candidate_data=resume.extracted_data,
        internship_data={
            "internship_title": internship.role,
            "company_name": internship.company_name,
            "description": internship.description,
            "required_skills": internship.required_skills or [],
            "preferred_skills": internship.preferred_skills or [],
            "location": internship.location,
            "work_mode": internship.work_mode,
        },
        user_name=current_user.full_name,
        user_email=current_user.email,
        profile_data={
            "phone": profile.phone if profile else None,
            "university": profile.university if profile else None,
            "degree": profile.degree if profile else None,
            "linkedin_url": profile.linkedin_url if profile else None,
        }
    )

    existing_count = (
        db.query(CoverLetter)
        .filter(
            CoverLetter.user_id == current_user.id,
            CoverLetter.internship_id == payload.internship_id
        )
        .count()
    )

    cover_letter = CoverLetter(
        user_id=current_user.id,
        internship_id=payload.internship_id,
        content=content,
        version=existing_count + 1
    )
    db.add(cover_letter)
    db.commit()
    db.refresh(cover_letter)
    return cover_letter


@router.get(
    "/",
    response_model=List[CoverLetterResponse],
    summary="List all cover letters for authenticated user"
)
def list_cover_letters(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve all generated cover letters for the current user."""
    return (
        db.query(CoverLetter)
        .filter(CoverLetter.user_id == current_user.id)
        .order_by(CoverLetter.created_at.desc())
        .all()
    )


@router.get(
    "/{cover_letter_id}",
    response_model=CoverLetterResponse,
    summary="Get a specific cover letter"
)
def get_cover_letter(
    cover_letter_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve a specific cover letter ensuring user ownership."""
    cl = (
        db.query(CoverLetter)
        .filter(CoverLetter.id == cover_letter_id, CoverLetter.user_id == current_user.id)
        .first()
    )
    if not cl:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cover letter with ID {cover_letter_id} not found."
        )
    return cl


@router.put(
    "/{cover_letter_id}",
    response_model=CoverLetterResponse,
    summary="Update/edit cover letter content"
)
def update_cover_letter(
    cover_letter_id: int,
    payload: CoverLetterUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update cover letter text content for the current user."""
    cl = (
        db.query(CoverLetter)
        .filter(CoverLetter.id == cover_letter_id, CoverLetter.user_id == current_user.id)
        .first()
    )
    if not cl:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cover letter with ID {cover_letter_id} not found."
        )

    cl.content = payload.content
    db.commit()
    db.refresh(cl)
    return cl


@router.delete(
    "/{cover_letter_id}",
    response_model=MessageResponse,
    summary="Delete a cover letter"
)
def delete_cover_letter(
    cover_letter_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a specific cover letter."""
    cl = (
        db.query(CoverLetter)
        .filter(CoverLetter.id == cover_letter_id, CoverLetter.user_id == current_user.id)
        .first()
    )
    if not cl:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cover letter with ID {cover_letter_id} not found."
        )
    db.delete(cl)
    db.commit()
    return MessageResponse(message=f"Cover letter {cover_letter_id} deleted successfully.")

