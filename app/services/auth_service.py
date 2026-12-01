from datetime import datetime, timedelta
from typing import Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import PasswordResetToken, RevokedToken, User
from app.utils.security import (
    create_access_token,
    decode_access_token,
    generate_random_token,
    hash_password,
    verify_password,
)


def register_user(db: Session, full_name: str, email: str, password: str, username: Optional[str] = None) -> User:
    """Register a new user after verifying email and username uniqueness."""
    normalized_email = email.strip().lower()
    existing_user = db.query(User).filter(User.email == normalized_email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists."
        )

    clean_username = username.strip().lower() if username and username.strip() else None
    if clean_username:
        existing_username = db.query(User).filter(User.username == clean_username).first()
        if existing_username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This username is already taken. Please choose another."
            )

    hashed_pw = hash_password(password)
    user = User(
        full_name=full_name.strip(),
        username=clean_username,
        email=normalized_email,
        hashed_password=hashed_pw,
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, identifier: str, password: str) -> User:
    """Authenticate user with email or username and password."""
    clean_id = identifier.strip().lower()
    user = db.query(User).filter((User.email == clean_id) | (User.username == clean_id)).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account is inactive. Please contact support."
        )
    return user


def create_token_for_user(user: User) -> str:
    """Generate JWT access token for authenticated user."""
    return create_access_token(
        data={"sub": str(user.id), "email": user.email}
    )


def revoke_token(db: Session, token: str) -> None:
    """Add a JWT token to the database denylist on logout."""
    existing = db.query(RevokedToken).filter(RevokedToken.token == token).first()
    if not existing:
        payload = decode_access_token(token)
        expires_at = None
        if payload and "exp" in payload:
            expires_at = datetime.fromtimestamp(payload["exp"])

        revoked = RevokedToken(
            token=token,
            expires_at=expires_at,
            revoked_at=datetime.utcnow()
        )
        db.add(revoked)
        db.commit()


def create_password_reset_token(db: Session, email: str) -> Tuple[bool, Optional[str]]:
    """Create a single-use expiring password reset token for the specified email."""
    normalized_email = email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user:
        return False, None

    token_str = generate_random_token(32)
    expires_at = datetime.utcnow() + timedelta(minutes=15)

    reset_token = PasswordResetToken(
        user_id=user.id,
        token=token_str,
        is_used=False,
        expires_at=expires_at
    )
    db.add(reset_token)
    db.commit()
    return True, token_str


def reset_password_with_token(db: Session, token: str, new_password: str) -> None:
    """Reset user password using a valid single-use reset token."""
    reset_entry = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token == token)
        .first()
    )

    if not reset_entry:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid password reset token."
        )

    if reset_entry.is_used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset token has already been used."
        )

    if reset_entry.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset token has expired. Please request a new one."
        )

    user = db.query(User).filter(User.id == reset_entry.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated user account was not found."
        )

    user.hashed_password = hash_password(new_password)
    reset_entry.is_used = True
    db.commit()


def change_user_password(
    db: Session, user: User, current_password: str, new_password: str
) -> None:
    """Change the authenticated user's password."""
    if not verify_password(current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect."
        )

    user.hashed_password = hash_password(new_password)
    db.commit()

