from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import MessageResponse, UserResponse

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current logged in user account info"
)
def get_my_account(
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve basic account coordinates (id, full_name, email) for the active JWT session.
    """
    return current_user


@router.delete(
    "/me",
    response_model=MessageResponse,
    summary="Delete user account and all associated data"
)
def delete_my_account(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Permanently delete the authenticated user's account, profile,
    uploaded resumes, matches, and interview sessions.
    """
    db.delete(current_user)
    db.commit()
    return MessageResponse(message="Account and all associated records deleted successfully.")

