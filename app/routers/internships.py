from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Internship, User
from app.schemas import (
    InternshipCreate,
    InternshipRecommendationResponse,
    InternshipResponse,
    MessageResponse,
)
from app.services.internship_matching import (
    generate_resume_tailored_internships,
    get_internship_recommendations_for_user,
)

router = APIRouter(prefix="/api/internships", tags=["Internships & Matching"])


@router.post(
    "/",
    response_model=InternshipResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new internship opportunity"
)
def create_internship(
    payload: InternshipCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Add a new internship opening with required skills and criteria to the platform.
    """
    internship = Internship(
        company_name=payload.company_name.strip(),
        role=payload.role.strip(),
        description=payload.description,
        required_skills=payload.required_skills,
        location=payload.location,
        work_mode=payload.work_mode,
        duration=payload.duration,
        stipend=payload.stipend,
        eligibility=payload.eligibility,
        application_url=payload.application_url,
        deadline=payload.deadline,
        preferred_skills=payload.preferred_skills,
        education_requirements=payload.education_requirements,
        experience_requirements=payload.experience_requirements,
        responsibilities=payload.responsibilities,
        application_deadline=payload.application_deadline,
        is_sample_data=payload.is_sample_data
    )
    db.add(internship)
    db.commit()
    db.refresh(internship)
    return internship


@router.get(
    "/",
    response_model=List[InternshipResponse],
    summary="List all available internships"
)
def list_internships(
    db: Session = Depends(get_db)
):
    """
    Fetch all active internship postings from the database.
    """
    internships = db.query(Internship).order_by(Internship.created_at.desc()).all()
    return internships


@router.get(
    "/recommendations",
    response_model=List[InternshipRecommendationResponse],
    summary="Get AI-powered internship recommendations for authenticated user"
)
def get_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Match user's resume and profile skills against internships relevant to their resume.
    Returns ranked resume-grounded recommendations with matching/missing skills and RAG scores.
    """
    return get_internship_recommendations_for_user(db, current_user)


@router.get(
    "/for-resume",
    response_model=List[InternshipRecommendationResponse],
    summary="Get or generate internships strictly based on the user's uploaded resume"
)
def get_internships_for_resume(
    refresh: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns dynamic internship opportunities tailored specifically to the authenticated user's
    uploaded resume skills, projects, education, and target role (no static unrelated samples).
    """
    if refresh:
        generate_resume_tailored_internships(db, current_user, force_refresh=True)
    return get_internship_recommendations_for_user(db, current_user, only_resume_matched=True)


@router.get(
    "/{internship_id}",
    response_model=InternshipResponse,
    summary="Get details of a specific internship"
)
def get_internship(
    internship_id: int,
    db: Session = Depends(get_db)
):
    """
    Retrieve specific internship details by ID.
    """
    internship = db.query(Internship).filter(Internship.id == internship_id).first()
    if not internship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Internship with ID {internship_id} was not found."
        )
    return internship


@router.put(
    "/{internship_id}",
    response_model=InternshipResponse,
    summary="Update an internship listing"
)
def update_internship(
    internship_id: int,
    payload: InternshipCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update an existing internship listing.
    """
    internship = db.query(Internship).filter(Internship.id == internship_id).first()
    if not internship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Internship with ID {internship_id} not found."
        )

    update_data = payload.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(internship, field, val)

    db.commit()
    db.refresh(internship)
    return internship


@router.delete(
    "/{internship_id}",
    response_model=MessageResponse,
    summary="Delete an internship listing"
)
def delete_internship(
    internship_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete an internship listing.
    """
    internship = db.query(Internship).filter(Internship.id == internship_id).first()
    if not internship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Internship with ID {internship_id} not found."
        )

    db.delete(internship)
    db.commit()
    return MessageResponse(message=f"Internship {internship_id} deleted successfully.")
