from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import (
    InterviewAnswerRequest,
    InterviewAnswerResponse,
    InterviewFeedbackSummary,
    InterviewGenerateRequest,
    InterviewSessionResponse,
)
from app.services.interview_service import (
    create_interview_session,
    get_session_by_id,
    get_session_feedback_summary,
    get_user_sessions,
    submit_answer_and_evaluate,
)

router = APIRouter(prefix="/api/interviews", tags=["AI Interview Preparation"])


@router.post(
    "/generate",
    response_model=InterviewSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate tailored interview questions with Groq AI"
)
def generate_questions(
    payload: InterviewGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Creates an interactive mock interview session tailored to the requested
    job role and difficulty (Easy, Medium, Hard). Questions are generated via Groq LLM.
    """
    session = create_interview_session(
        db=db,
        user=current_user,
        request=payload
    )
    return session


@router.get(
    "/",
    response_model=List[InterviewSessionResponse],
    summary="List all interview sessions for authenticated user"
)
def list_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve history of previous interview sessions for current user.
    """
    return get_user_sessions(db, current_user)


@router.get(
    "/{session_id}",
    response_model=InterviewSessionResponse,
    summary="Get interview session details and questions"
)
def get_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get questions and status of an interview session.
    """
    return get_session_by_id(db, current_user, session_id)


@router.post(
    "/{session_id}/answers",
    response_model=InterviewAnswerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit an answer and receive instant AI feedback and score"
)
def submit_answer(
    session_id: int,
    payload: InterviewAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Submit answer for a question in this session. The Groq LLM evaluates the answer,
    assigns a score out of 10, and returns strengths and actionable suggestions.
    """
    answer_record = submit_answer_and_evaluate(
        db=db,
        user=current_user,
        session_id=session_id,
        question=payload.question,
        answer=payload.answer
    )
    return answer_record


@router.get(
    "/{session_id}/feedback",
    response_model=InterviewFeedbackSummary,
    summary="Get cumulative AI performance feedback for interview session"
)
def get_session_feedback(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns average score, total answered questions, and complete question-by-question
    critique for the interview session.
    """
    return get_session_feedback_summary(db, current_user, session_id)

