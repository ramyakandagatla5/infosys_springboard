"""Root models.py module for backward compatibility.

Imports and exposes all SQLAlchemy models and database connection utilities
from app.models and app.database.
"""

from app.database import Base, create_tables, get_db, get_engine, SessionLocal
from app.models import (
    Application,
    ExtractedResumeData,
    Internship,
    InternshipMatch,
    InterviewAnswer,
    InterviewSession,
    LearningResource,
    LearningRoadmap,
    PasswordResetToken,
    Resume,
    ResumeReview,
    RevokedToken,
    User,
    UserProfile,
)

__all__ = [
    "Base",
    "User",
    "UserProfile",
    "Resume",
    "ExtractedResumeData",
    "ResumeReview",
    "Internship",
    "InternshipMatch",
    "Application",
    "LearningRoadmap",
    "LearningResource",
    "InterviewSession",
    "InterviewAnswer",
    "RevokedToken",
    "PasswordResetToken",
    "get_db",
    "SessionLocal",
    "create_tables",
    "get_engine",
]

if __name__ == "__main__":
    create_tables()
    print("Database tables created successfully from app.models!")
