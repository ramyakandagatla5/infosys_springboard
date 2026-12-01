from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_token_str
from app.models import User
from app.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    MessageResponse,
    ResetPasswordRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.services.auth_service import (
    authenticate_user,
    change_user_password,
    create_password_reset_token,
    create_token_for_user,
    register_user,
    reset_password_with_token,
    revoke_token,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account"
)
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """
    Register a new user with full name, username, email, and password.
    Hashes password using bcrypt and guarantees unique email and username.
    """
    if payload.confirm_password and payload.password != payload.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Passwords do not match."
        )

    user = register_user(
        db=db,
        full_name=payload.full_name,
        email=payload.email,
        password=payload.password,
        username=payload.username
    )
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate user and obtain JWT access token"
)
def login(
    payload: UserLoginRequest,
    db: Session = Depends(get_db)
):
    """
    Authenticate user credentials (email or username) and return a signed JWT bearer access token.
    """
    identifier = payload.identifier or payload.email
    if not identifier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email or username is required."
        )

    user = authenticate_user(
        db=db,
        identifier=identifier,
        password=payload.password
    )
    token = create_token_for_user(user)
    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user)
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Logout authenticated user and invalidate JWT token"
)
def logout(
    current_user: User = Depends(get_current_user),
    token: str = Depends(get_token_str),
    db: Session = Depends(get_db)
):
    """
    Revoke current JWT token by adding it to the database denylist.
    Subsequent calls with this token will be rejected.
    """
    revoke_token(db, token)
    return MessageResponse(message="Successfully logged out and token invalidated.")


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    summary="Generate a secure password reset token"
)
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Generate an expiring single-use token for resetting password.
    Returns token in response for development and testing.
    """
    success, token = create_password_reset_token(db, payload.email)
    if not success:
        # Prevent account enumeration while keeping response helpful
        return ForgotPasswordResponse(
            message="If an account exists with this email, a reset token was created.",
            reset_token=None
        )

    return ForgotPasswordResponse(
        message="Password reset token generated successfully. Valid for 15 minutes.",
        reset_token=token
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    summary="Reset password using a valid reset token"
)
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Reset user password using a valid, non-expired, single-use token.
    """
    reset_password_with_token(db, payload.token, payload.new_password)
    return MessageResponse(message="Password has been reset successfully. You can now log in.")


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change password for authenticated user"
)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update password for the logged-in user after verifying current password.
    """
    change_user_password(
        db=db,
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password
    )
    return MessageResponse(message="Password changed successfully.")

