from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Application, Internship, User
from app.schemas import ApplicationCreate, ApplicationResponse, ApplicationUpdate, MessageResponse

router = APIRouter(prefix="/api/applications", tags=["Internship Applications Tracker"])


@router.post(
    "/",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Track or apply for an internship"
)
def apply_internship(
    payload: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Record an application or save an internship to candidate application tracker."""
    internship = db.query(Internship).filter(Internship.id == payload.internship_id).first()
    if not internship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Internship with ID {payload.internship_id} was not found."
        )

    existing = (
        db.query(Application)
        .filter(
            Application.user_id == current_user.id,
            Application.internship_id == payload.internship_id
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You are already tracking or have applied for this internship."
        )

    application = Application(
        user_id=current_user.id,
        internship_id=payload.internship_id,
        status=payload.status,
        notes=payload.notes
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


@router.get(
    "/",
    response_model=List[ApplicationResponse],
    summary="List all tracked applications for authenticated user"
)
def list_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve all internship applications and statuses for current user."""
    return (
        db.query(Application)
        .filter(Application.user_id == current_user.id)
        .order_by(Application.applied_at.desc())
        .all()
    )


@router.get(
    "/{application_id}",
    response_model=ApplicationResponse,
    summary="Get application details"
)
def get_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve single application record ensuring user ownership."""
    app_record = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == current_user.id)
        .first()
    )
    if not app_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with ID {application_id} was not found."
        )
    return app_record


@router.put(
    "/{application_id}",
    response_model=ApplicationResponse,
    summary="Update application status or notes"
)
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update internship application progress (e.g., interviewing, offered, rejected)."""
    app_record = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == current_user.id)
        .first()
    )
    if not app_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with ID {application_id} was not found."
        )

    if payload.status is not None:
        app_record.status = payload.status
    if payload.notes is not None:
        app_record.notes = payload.notes

    db.commit()
    db.refresh(app_record)
    return app_record


@router.delete(
    "/{application_id}",
    response_model=MessageResponse,
    summary="Delete / withdraw an application"
)
def delete_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove application record from candidate tracker."""
    app_record = (
        db.query(Application)
        .filter(Application.id == application_id, Application.user_id == current_user.id)
        .first()
    )
    if not app_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with ID {application_id} was not found."
        )

    db.delete(app_record)
    db.commit()
    return MessageResponse(message=f"Application {application_id} removed successfully.")

