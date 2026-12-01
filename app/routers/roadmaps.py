from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import LearningResource, LearningRoadmap, User
from app.schemas import (
    LearningResourceResponse,
    LearningRoadmapResponse,
    MessageResponse,
    RoadmapGenerateRequest,
)
from app.services.ai_service import generate_learning_roadmap_ai
from app.services.internship_matching import extract_user_candidate_skills

router = APIRouter(prefix="/api/roadmaps", tags=["AI Learning Roadmaps"])


@router.post(
    "/generate",
    response_model=LearningRoadmapResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate AI-powered personalized learning roadmap"
)
def generate_roadmap(
    payload: RoadmapGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Synthesize missing skill gaps and career objectives into an actionable,
    step-by-step learning roadmap powered by Groq LLM.
    """
    skills_to_learn = payload.skills_to_learn
    if not skills_to_learn:
        # Fallback to general skills or resume gap
        user_skills = extract_user_candidate_skills(db, current_user)
        skills_to_learn = [f"{payload.target_role} Advanced Architecture", "System Design", "Cloud Deployment"]

    ai_data = generate_learning_roadmap_ai(payload.target_role, skills_to_learn)

    roadmap = LearningRoadmap(
        user_id=current_user.id,
        title=ai_data.get("title", f"Roadmap for {payload.target_role}"),
        target_role=payload.target_role,
        description=ai_data.get("description", ""),
        missing_skills_covered=skills_to_learn
    )
    db.add(roadmap)
    db.flush()

    for item in ai_data.get("resources", []):
        resource = LearningResource(
            roadmap_id=roadmap.id,
            title=item.get("title", "Topic Module"),
            skill=item.get("skill", payload.target_role),
            provider=item.get("provider", "Documentation & Labs"),
            url=item.get("url", "https://github.com"),
            resource_type=item.get("resource_type", "Tutorial"),
            estimated_hours=float(item.get("estimated_hours", 10.0)),
            is_completed=False
        )
        db.add(resource)

    db.commit()
    db.refresh(roadmap)
    return roadmap


@router.get(
    "/",
    response_model=List[LearningRoadmapResponse],
    summary="List all learning roadmaps for current user"
)
def list_roadmaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve all saved roadmaps and study paths for authenticated candidate."""
    return (
        db.query(LearningRoadmap)
        .filter(LearningRoadmap.user_id == current_user.id)
        .order_by(LearningRoadmap.created_at.desc())
        .all()
    )


@router.get(
    "/{roadmap_id}",
    response_model=LearningRoadmapResponse,
    summary="Get roadmap details and milestone resources"
)
def get_roadmap(
    roadmap_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve specific roadmap ensuring user ownership."""
    roadmap = (
        db.query(LearningRoadmap)
        .filter(LearningRoadmap.id == roadmap_id, LearningRoadmap.user_id == current_user.id)
        .first()
    )
    if not roadmap:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Roadmap with ID {roadmap_id} was not found."
        )
    return roadmap


@router.patch(
    "/{roadmap_id}/resources/{resource_id}",
    response_model=LearningResourceResponse,
    summary="Toggle resource completion status"
)
def toggle_resource_completion(
    roadmap_id: int,
    resource_id: int,
    is_completed: bool,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark a milestone resource in a learning roadmap as completed or pending."""
    # Ensure user owns roadmap
    roadmap = (
        db.query(LearningRoadmap)
        .filter(LearningRoadmap.id == roadmap_id, LearningRoadmap.user_id == current_user.id)
        .first()
    )
    if not roadmap:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Roadmap with ID {roadmap_id} was not found."
        )

    resource = (
        db.query(LearningResource)
        .filter(LearningResource.id == resource_id, LearningResource.roadmap_id == roadmap_id)
        .first()
    )
    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resource with ID {resource_id} not found in this roadmap."
        )

    resource.is_completed = is_completed
    db.commit()
    db.refresh(resource)
    return resource


@router.delete(
    "/{roadmap_id}",
    response_model=MessageResponse,
    summary="Delete a learning roadmap"
)
def delete_roadmap(
    roadmap_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a roadmap and its associated resources."""
    roadmap = (
        db.query(LearningRoadmap)
        .filter(LearningRoadmap.id == roadmap_id, LearningRoadmap.user_id == current_user.id)
        .first()
    )
    if not roadmap:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Roadmap with ID {roadmap_id} was not found."
        )

    db.delete(roadmap)
    db.commit()
    return MessageResponse(message=f"Learning roadmap {roadmap_id} deleted successfully.")

