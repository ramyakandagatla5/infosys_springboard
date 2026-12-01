import json
import re
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Internship, Resume, User, UserProfile
from app.schemas import SkillGapAnalyzeRequest, SkillGapAnalysisResponse
from app.services.ai_service import _call_groq_api, _clean_json_response
from app.services.skill_gap_service import analyze_skill_gaps

router = APIRouter(prefix="/api/skills", tags=["Skill Gap Analysis"])


def _fetch_role_skills_with_ai(target_role: str) -> tuple[List[str], List[str]]:
    """Ask Groq LLM for accurate industry required & preferred skills for any custom role."""
    messages = [
        {
            "role": "system",
            "content": (
                "You are a technical recruiter. Given a job/internship role title, return a valid JSON object "
                "with realistic industry skills:\n"
                '{"required_skills": ["skill1", "skill2", ...], "preferred_skills": ["skill1", "skill2", ...]}\n'
                "Keep required_skills to 6-8 core technical skills and preferred_skills to 4-5 secondary/nice-to-have skills."
            ),
        },
        {"role": "user", "content": f"Target Role: {target_role}"},
    ]
    raw = _call_groq_api(messages, temperature=0.2, json_mode=True)
    if raw:
        try:
            data = json.loads(_clean_json_response(raw))
            req = [str(s).strip() for s in (data.get("required_skills") or []) if str(s).strip()]
            pref = [str(s).strip() for s in (data.get("preferred_skills") or []) if str(s).strip()]
            if req:
                return req[:8], pref[:6]
        except Exception:
            pass
    return [], []


@router.post(
    "/analyze",
    response_model=SkillGapAnalysisResponse,
    summary="Analyze skill gaps between candidate profile and target role/internship"
)
@router.post(
    "/gap-analysis",
    response_model=SkillGapAnalysisResponse,
    summary="Analyze skill gaps between candidate profile and target role/internship (alias)"
)
def analyze_skills(
    payload: SkillGapAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Compare candidate skills from their latest parsed resume and user profile
    against the requirements of a specific internship or target role.
    """
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )

    candidate_skills = []
    if latest_resume and latest_resume.extracted_data:
        data = latest_resume.extracted_data
        candidate_skills.extend(data.get("technical_skills") or data.get("skills") or [])
        candidate_skills.extend(data.get("soft_skills") or [])

    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if profile:
        candidate_skills.extend(profile.technical_skills or [])
        candidate_skills.extend(profile.soft_skills or [])

    seen = set()
    unique_skills = []
    for s in candidate_skills:
        if isinstance(s, str) and s.strip().lower() not in seen:
            seen.add(s.strip().lower())
            unique_skills.append(s.strip())
    candidate_skills = unique_skills

    if not candidate_skills:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No skills detected for your account. Please upload a resume or add skills to your profile first."
        )

    target_role = " ".join((payload.target_role or "").split())
    required_skills: List[str] = []
    preferred_skills: List[str] = []

    if payload.internship_id:
        internship = db.query(Internship).filter(Internship.id == payload.internship_id).first()
        if not internship:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Internship with ID {payload.internship_id} was not found."
            )
        target_role = internship.role
        required_skills = internship.required_skills or []
        preferred_skills = internship.preferred_skills or []
    elif not target_role:
        if profile and profile.target_job_role:
            target_role = " ".join(profile.target_job_role.split())
        elif profile and profile.preferred_role:
            target_role = " ".join(profile.preferred_role.split())
        else:
            target_role = "Software Engineer"

    if not required_skills:
        # 1. Exact phrase match in internship roles
        matching_internships = (
            db.query(Internship)
            .filter(Internship.role.ilike(f"%{target_role}%"))
            .limit(5)
            .all()
        )
        # 2. Keyword match (handles 'ai engineer', 'backend dev', etc.)
        if not matching_internships:
            tokens = [
                t.lower()
                for t in re.findall(r"\w+", target_role)
                if len(t) >= 2 and t.lower() not in {"intern", "internship", "junior", "senior", "developer", "engineer"}
            ]
            if "ai" in tokens or "ml" in tokens:
                tokens.extend(["machine learning", "artificial intelligence", "llm", "data"])
            if tokens:
                filters = [Internship.role.ilike(f"%{tok}%") for tok in tokens]
                matching_internships = db.query(Internship).filter(or_(*filters)).limit(5).all()

        for intern in matching_internships:
            required_skills.extend(intern.required_skills or [])
            preferred_skills.extend(intern.preferred_skills or [])
        required_skills = list(dict.fromkeys(required_skills))[:8]
        preferred_skills = [s for s in dict.fromkeys(preferred_skills) if s not in required_skills][:6]

    if not required_skills:
        ai_req, ai_pref = _fetch_role_skills_with_ai(target_role)
        required_skills = ai_req or ["Python", "SQL", "Git", "REST API", "Docker", "System Design"]
        preferred_skills = ai_pref or ["PostgreSQL", "Pytest", "CI/CD", "Cloud Architecture"]

    result = analyze_skill_gaps(
        candidate_skills=candidate_skills,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        target_role=target_role,
    )
    result["resume_filename"] = latest_resume.filename if latest_resume else None
    result["total_candidate_skills"] = len(candidate_skills)
    return result
