from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, UserProfile
from app.schemas import MessageResponse, ProfileCreate, ProfileResponse, ProfileUpdate

router = APIRouter(prefix="/api/profiles", tags=["User Profiles"])


@router.post(
    "/",
    response_model=ProfileResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create profile for logged-in user"
)
def create_profile(
    payload: ProfileCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new career profile for the authenticated user.
    """
    existing_profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == current_user.id)
        .first()
    )
    if existing_profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile already exists for this account. Use PUT /api/profiles/me to update it."
        )

    if payload.full_name and payload.full_name.strip():
        current_user.full_name = payload.full_name.strip()

    profile = UserProfile(
        user_id=current_user.id,
        phone=payload.phone,
        address=payload.address,
        date_of_birth=payload.date_of_birth,
        education=payload.education,
        university=payload.university,
        graduation_year=payload.graduation_year,
        technical_skills=payload.technical_skills,
        soft_skills=payload.soft_skills,
        linkedin_url=payload.linkedin_url,
        github_url=payload.github_url,
        portfolio_url=payload.portfolio_url,
        career_interests=payload.career_interests,
        preferred_role=payload.preferred_role,
        preferred_location=payload.preferred_location,
        bio=payload.bio,
        college_name=payload.college_name,
        degree=payload.degree,
        branch=payload.branch,
        cgpa=str(payload.cgpa) if payload.cgpa is not None else None,
        preferred_work_mode=payload.preferred_work_mode,
        target_job_role=payload.target_job_role
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    setattr(profile, "full_name", current_user.full_name)
    setattr(profile, "email", current_user.email)
    return profile


@router.get(
    "/me",
    response_model=ProfileResponse,
    summary="Get logged-in user's profile"
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve the profile details of the authenticated user.
    """
    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile has not been created yet. Use POST /api/profiles/ to create one."
        )
    setattr(profile, "full_name", current_user.full_name)
    setattr(profile, "email", current_user.email)
    return profile


@router.put(
    "/me",
    response_model=ProfileResponse,
    summary="Update logged-in user's profile"
)
def update_my_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update selected fields of the authenticated user's profile.
    """
    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found. Please create a profile first via POST /api/profiles/."
        )

    update_data = payload.model_dump(exclude_unset=True)
    new_full_name = update_data.pop("full_name", None)
    update_data.pop("email", None)
    if new_full_name and str(new_full_name).strip():
        current_user.full_name = str(new_full_name).strip()

    for field, val in update_data.items():
        if field == "cgpa" and val is not None:
            val = str(val)
        setattr(profile, field, val)

    db.commit()
    db.refresh(profile)
    setattr(profile, "full_name", current_user.full_name)
    setattr(profile, "email", current_user.email)
    return profile


@router.delete(
    "/me",
    response_model=MessageResponse,
    summary="Delete logged-in user's profile"
)
def delete_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Permanently delete the authenticated user's profile.
    """
    profile = (
        db.query(UserProfile)
        .filter(UserProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found."
        )

    db.delete(profile)
    db.commit()
    return MessageResponse(message="Profile deleted successfully.")


