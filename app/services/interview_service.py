from typing import Any, Dict, List
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import InterviewAnswer, InterviewSession, Resume, User, UserProfile
from app.schemas import (
    InterviewAnswerResponse,
    InterviewFeedbackSummary,
    InterviewGenerateRequest,
    InterviewSessionResponse,
)
from app.services.ai_service import evaluate_interview_answer_ai, generate_interview_questions_ai


def create_interview_session(
    db: Session,
    user: User,
    request: InterviewGenerateRequest
) -> InterviewSession:
    """Generate questions with Groq AI grounded in user's resume & profile and persist session."""
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()

    skills: List[str] = list(request.candidate_skills or [])
    resume_context: Dict[str, Any] = {}

    if latest_resume and latest_resume.extracted_data:
        ext = latest_resume.extracted_data
        resume_context["projects"] = ext.get("projects") or []
        resume_context["experience"] = ext.get("work_experience") or ext.get("experience") or []
        if ext.get("education") and isinstance(ext["education"], list) and ext["education"]:
            first_edu = ext["education"][0]
            if isinstance(first_edu, dict):
                resume_context["degree"] = first_edu.get("degree")
        for s in (ext.get("technical_skills") or ext.get("skills") or []):
            if isinstance(s, str) and s.strip() and s.strip() not in skills:
                skills.append(s.strip())

    if profile:
        for s in (profile.technical_skills or []):
            if isinstance(s, str) and s.strip() and s.strip() not in skills:
                skills.append(s.strip())
        if profile.degree and not resume_context.get("degree"):
            resume_context["degree"] = profile.degree

    questions = generate_interview_questions_ai(
        job_role=request.job_role,
        difficulty=request.difficulty,
        count=request.question_count,
        candidate_skills=skills,
        resume_context=resume_context if resume_context else None,
    )

    session = InterviewSession(
        user_id=user.id,
        job_role=request.job_role,
        difficulty=request.difficulty,
        questions=questions
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_user_sessions(db: Session, user: User) -> List[InterviewSession]:
    """Retrieve all interview sessions for the authenticated user."""
    return (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user.id)
        .order_by(InterviewSession.created_at.desc())
        .all()
    )


def get_session_by_id(db: Session, user: User, session_id: int) -> InterviewSession:
    """Retrieve single interview session ensuring user ownership."""
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == user.id)
        .first()
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Interview session with ID {session_id} not found."
        )
    return session


def submit_answer_and_evaluate(
    db: Session,
    user: User,
    session_id: int,
    question: str,
    answer: str
) -> InterviewAnswer:
    """Submit an answer to a question in the session and evaluate with AI."""
    session = get_session_by_id(db, user, session_id)

    # Evaluate answer using Groq LLM
    ai_eval = evaluate_interview_answer_ai(
        job_role=session.job_role,
        difficulty=session.difficulty,
        question=question,
        answer=answer
    )

    score = ai_eval.get("score", 7.0)

    answer_record = InterviewAnswer(
        session_id=session.id,
        question=question,
        answer=answer,
        score=score,
        ai_feedback=ai_eval
    )
    db.add(answer_record)
    db.commit()
    db.refresh(answer_record)
    return answer_record


def get_session_feedback_summary(
    db: Session,
    user: User,
    session_id: int
) -> InterviewFeedbackSummary:
    """Generate overall summary and individual feedback for the interview session."""
    session = get_session_by_id(db, user, session_id)
    answers = (
        db.query(InterviewAnswer)
        .filter(InterviewAnswer.session_id == session.id)
        .order_by(InterviewAnswer.created_at.asc())
        .all()
    )

    total_questions = len(session.questions) if session.questions else 0
    answered_count = len(answers)
    avg_score = (
        round(sum(a.score for a in answers) / answered_count, 1)
        if answered_count > 0
        else 0.0
    )

    detailed_feedback = [
        InterviewAnswerResponse.model_validate(ans) for ans in answers
    ]

    return InterviewFeedbackSummary(
        session_id=session.id,
        job_role=session.job_role,
        difficulty=session.difficulty,
        average_score=avg_score,
        total_questions=total_questions,
        answered_questions=answered_count,
        detailed_feedback=detailed_feedback
    )

