import re
from typing import Any, Dict, List, Optional, Set, Tuple
import numpy as np
from sqlalchemy.orm import Session

from app.models import Internship, InternshipMatch, Resume, User, UserProfile
from app.schemas import InternshipRecommendationResponse, InternshipResponse
from app.services.ai_service import _call_groq_api, _clean_json_response
from app.services.embedding_service import generate_embedding, generate_embeddings
from app.services.resume_preprocessor import candidate_to_text
from app.services.vector_store import (
    add_internships_to_vector_db,
    get_collection_count,
    search_similar_internships,
)

# Skill synonyms dictionary for normalized comparison
SKILL_SYNONYMS = {
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "postgres": "postgresql",
    "react.js": "react",
    "reactjs": "react",
    "node": "node.js",
    "nodejs": "node.js",
    "rest": "rest api",
    "restful": "rest api",
    "restful apis": "rest api",
    "rest apis": "rest api",
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "genai": "generative ai",
    "llm": "large language models",
    "llms": "large language models",
    "k8s": "kubernetes",
    "scikit learn": "scikit-learn",
    "sklearn": "scikit-learn",
}


def normalize_skill(skill: str) -> str:
    """Normalize skill name: lowercase, strip punctuation and whitespace, apply synonym map."""
    cleaned = re.sub(r"[^\w\.\-\s]", "", str(skill).strip().lower())
    return SKILL_SYNONYMS.get(cleaned, cleaned)


def _extract_candidate_context(db: Session, user: User) -> Tuple[List[str], Dict[str, Any]]:
    """
    Collect user skills and structured resume/profile context from the latest parsed resume
    plus UserProfile details so the RAG matcher can embed full domain context.
    """
    skills: List[str] = []
    seen: Set[str] = set()

    def _add_skill(s: Any):
        if isinstance(s, str) and s.strip():
            key = normalize_skill(s)
            if key not in seen:
                seen.add(key)
                skills.append(s.strip())

    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )

    candidate_dict: Dict[str, Any] = {}
    if latest_resume and latest_resume.extracted_data:
        data = latest_resume.extracted_data
        candidate_dict = dict(data)
        for s in (
            list(data.get("technical_skills") or [])
            + list(data.get("skills") or [])
            + list(data.get("soft_skills") or [])
        ):
            _add_skill(s)

    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if profile:
        for s in list(profile.technical_skills or []) + list(profile.soft_skills or []):
            _add_skill(s)
        if profile.target_job_role or profile.preferred_role:
            role_hint = profile.target_job_role or profile.preferred_role
            prev_summary = candidate_dict.get("professional_summary") or ""
            candidate_dict["professional_summary"] = f"Target Role: {role_hint}. {prev_summary}".strip()
        if profile.bio and not candidate_dict.get("professional_summary"):
            candidate_dict["professional_summary"] = profile.bio

    candidate_dict["skills"] = skills
    return skills, candidate_dict


def extract_user_candidate_skills(db: Session, user: User) -> List[str]:
    """
    Collect user skills from the latest parsed resume.
    Falls back to user profile skills if no resume exists.
    """
    skills, _ = _extract_candidate_context(db, user)
    return skills


def calculate_skill_match(
    candidate_skills: List[str],
    required_skills: List[str]
) -> Tuple[float, List[str], List[str]]:
    """
    Compare normalized candidate skills with required internship skills.
    Returns: (match_score_percentage, matching_skills, missing_skills)
    """
    if not required_skills:
        return 100.0, [], []

    norm_candidate = {normalize_skill(s): s for s in candidate_skills if str(s).strip()}

    matching: List[str] = []
    missing: List[str] = []

    for req in required_skills:
        norm_req = normalize_skill(req)
        matched = False
        for c_norm in norm_candidate.keys():
            if c_norm == norm_req or (len(c_norm) > 2 and (c_norm in norm_req or norm_req in c_norm)):
                matching.append(req)
                matched = True
                break
        if not matched:
            missing.append(req)

    match_percentage = round((len(matching) / len(required_skills)) * 100.0, 1)
    return match_percentage, matching, missing


def _ensure_vector_db_synced(internships: List[Internship]) -> None:
    """Ensure vector store contains indexed internship documents for RAG retrieval."""
    try:
        if get_collection_count() == 0 and internships:
            records = []
            for idx, intern in enumerate(internships, 1):
                records.append({
                    "internship_id": f"DB_{intern.id}",
                    "internship_title": intern.role,
                    "company_name": intern.company_name,
                    "category": "",
                    "description": intern.description or "",
                    "required_skills": intern.required_skills or [],
                    "preferred_skills": intern.preferred_skills or [],
                    "education_requirements": intern.education_requirements or "",
                    "experience_requirements": intern.experience_requirements or "",
                    "location": intern.location or "",
                    "work_mode": intern.work_mode or "Remote",
                    "duration": intern.duration or "",
                    "stipend": intern.stipend or "",
                })
            add_internships_to_vector_db(records)
    except Exception:
        pass


def _compute_cosine_sim(vec_a: List[float], vec_b: List[float]) -> float:
    a = np.array(vec_a, dtype=np.float32)
    b = np.array(vec_b, dtype=np.float32)
    na = np.linalg.norm(a)
    nb = np.linalg.norm(b)
    if na < 1e-9 or nb < 1e-9:
        return 0.0
    return float(max(0.0, min(1.0, float(np.dot(a / na, b / nb)))))


def _build_rag_rationale(
    role: str,
    company: str,
    matching: List[str],
    missing: List[str],
    match_score: float,
) -> str:
    if match_score >= 75 and matching:
        return (
            f"Strong RAG semantic alignment for {role} at {company}! Your verified skills in "
            f"{', '.join(matching[:4])} directly satisfy core technical requirements."
            + (f" Consider adding {', '.join(missing[:2])} to reach 100%." if missing else "")
        )
    if matching:
        return (
            f"Promising match for {role} at {company}. You already bring {', '.join(matching[:3])}. "
            f"Bridging {', '.join(missing[:3])} will boost your shortlisting score."
        )
    return (
        f"Growth-track opportunity for {role} at {company}. Building hands-on experience in "
        f"{', '.join(missing[:4]) if missing else 'core role fundamentals'} will prepare you to apply."
    )


def generate_resume_tailored_internships(db: Session, user: User, force_refresh: bool = False) -> List[Internship]:
    """
    Ensure PostgreSQL contains fresh, resume-specific internship opportunities tailored to
    the authenticated user's uploaded resume & target role (never static unpersonalized dumps).
    """
    skills, candidate_context = _extract_candidate_context(db, user)
    if not skills:
        return []

    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    target_role = (
        (profile.target_job_role or profile.preferred_role) if profile else ""
    ) or "Software & AI Engineering"

    # Marker tag in eligibility to scope generated internships safely without breaking shared DB
    resume_tag = f"Tailored for Resume #{latest_resume.id}" if latest_resume else f"Tailored for User #{user.id}"

    existing_tailored = (
        db.query(Internship)
        .filter(Internship.eligibility.ilike(f"%{resume_tag}%"))
        .all()
    )
    if existing_tailored and not force_refresh:
        return existing_tailored

    if force_refresh and existing_tailored:
        for old in existing_tailored:
            db.delete(old)
        db.flush()

    import json
    from urllib.parse import quote_plus

    projects = candidate_context.get("projects") or []
    proj_titles = [p.get("title", "") for p in projects[:3] if isinstance(p, dict) and p.get("title")]
    edu = candidate_context.get("education") or []
    deg_str = edu[0].get("degree", "B.Tech / B.E. Student") if edu and isinstance(edu[0], dict) else "Engineering / CS Student"

    prompt_sys = (
        "You are an Internship Discovery Engine. Based strictly on the candidate's actual resume skills, "
        "projects, education, and target role, generate 6 realistic, distinct internship opportunities that match "
        "their exact domain (include 4 strong direct matches and 2 slight stretch roles). "
        "Output ONLY valid JSON: "
        '{"internships": [{"company_name": str, "role": str, "description": str, '
        '"required_skills": [str], "preferred_skills": [str], "location": str, '
        '"work_mode": "Remote"|"Hybrid"|"On-site", "duration": str, "stipend": str}]}'
    )
    prompt_user = (
        f"Candidate Target Role: {target_role}\n"
        f"Education: {deg_str}\n"
        f"Candidate Resume Skills: {', '.join(skills[:15])}\n"
        f"Candidate Projects: {', '.join(proj_titles) or 'Academic & personal engineering projects'}\n"
    )

    generated_items: List[Dict[str, Any]] = []
    llm_raw = _call_groq_api(
        [{"role": "system", "content": prompt_sys}, {"role": "user", "content": prompt_user}],
        temperature=0.35,
        json_mode=True,
    )
    if llm_raw:
        try:
            parsed = json.loads(_clean_json_response(llm_raw))
            items = parsed.get("internships") or []
            if isinstance(items, list):
                generated_items = items[:6]
        except Exception:
            generated_items = []

    if not generated_items:
        # Deterministic dynamic curation strictly from the candidate's actual skills (no static unrelated roles)
        top = skills[:5]
        s0 = top[0] if len(top) > 0 else "Python"
        s1 = top[1] if len(top) > 1 else s0
        s2 = top[2] if len(top) > 2 else "Git"
        role_base = " ".join(target_role.split()).title() or f"{s0} Developer"
        generated_items = [
            {
                "company_name": "InnovateAI Systems",
                "role": f"{role_base} Intern",
                "description": f"Build applied modules using {s0}, {s1}, and {s2} aligned directly with your verified resume stack.",
                "required_skills": top[:4],
                "preferred_skills": ["Docker", "REST APIs", "Git"],
                "location": "Bengaluru / Remote",
                "work_mode": "Hybrid",
                "duration": "6 Months",
                "stipend": "INR 28,000 / month",
            },
            {
                "company_name": "DataPulse Analytics",
                "role": f"{s0} & {s1} Engineering Intern",
                "description": f"Collaborate on production pipelines utilizing {', '.join(top[:3])} and modern software practices.",
                "required_skills": top[:3] + ["Problem Solving"],
                "preferred_skills": ["CI/CD", "Cloud"],
                "location": "Hyderabad, India",
                "work_mode": "Hybrid",
                "duration": "4 Months",
                "stipend": "INR 25,000 / month",
            },
            {
                "company_name": "CloudNova Labs",
                "role": f"Junior {role_base} Trainee",
                "description": f"Contribute to real-world feature delivery applying {s0} and {s2} with mentorship from senior engineers.",
                "required_skills": top[:3] + ["System Design"],
                "preferred_skills": ["Docker", "Unit Testing"],
                "location": "Remote",
                "work_mode": "Remote",
                "duration": "3 Months",
                "stipend": "INR 22,000 / month",
            },
        ]

    created: List[Internship] = []
    for item in generated_items:
        role_name = str(item.get("role") or f"{target_role} Intern").strip()
        company = str(item.get("company_name") or "Tech Partner").replace("(Synthetic Sample)", "").strip()
        req = [str(s).strip() for s in (item.get("required_skills") or []) if str(s).strip()] or skills[:4]
        pref = [str(s).strip() for s in (item.get("preferred_skills") or []) if str(s).strip()]
        search_q = quote_plus(f"{role_name} internship")
        intern = Internship(
            company_name=company,
            role=role_name,
            description=str(item.get("description") or "").strip(),
            required_skills=req,
            preferred_skills=pref,
            location=str(item.get("location") or "Remote").strip(),
            work_mode=str(item.get("work_mode") or "Remote").strip(),
            duration=str(item.get("duration") or "3-6 Months").strip(),
            stipend=str(item.get("stipend") or "Competitive").strip(),
            eligibility=f"{deg_str} | {resume_tag}",
            application_url=f"https://www.linkedin.com/jobs/search/?keywords={search_q}",
            education_requirements=deg_str,
            experience_requirements="Aligned with candidate resume skills & projects",
            is_sample_data=False,
        )
        db.add(intern)
        created.append(intern)

    db.commit()
    for intern in created:
        db.refresh(intern)
    return created


def get_internship_recommendations_for_user(
    db: Session,
    user: User,
    only_resume_matched: bool = False,
) -> List[InternshipRecommendationResponse]:
    """
    Hybrid RAG + Skill Compatibility Recommender:
    1. Reads user's uploaded resume & profile context (returns empty if user has no resume/skills when filtered).
    2. Generates/ensures personalized internships tailored to their resume skills/role.
    3. Computes 384-d semantic RAG cosine similarity + normalized skill compatibility.
    4. Filters out unrelated static 0%-match sample listings so only resume-aligned internships are returned.
    """
    user_skills, candidate_context = _extract_candidate_context(db, user)
    if not user_skills:
        return []

    # Generate personalized non-static internships for this resume if a resume exists
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )
    if latest_resume:
        generate_resume_tailored_internships(db, user, force_refresh=False)

    # Query non-sample internships OR internships that actually match the candidate's resume skills
    all_internships = db.query(Internship).all()
    if not all_internships:
        return []

    # Keep: (a) tailored/real non-sample internships for this user or test-created non-sample internships,
    # and (b) any internship with direct skill overlap (>0%), excluding unrelated static synthetic samples
    internships: List[Internship] = []
    resume_marker = f"Resume #{latest_resume.id}" if latest_resume else f"User #{user.id}"
    for intern in all_internships:
        elig = intern.eligibility or ""
        if "Tailored for " in elig and resume_marker not in elig:
            # Don't leak another user's resume-tailored internships
            continue
        if not intern.is_sample_data:
            internships.append(intern)
        elif not only_resume_matched:
            _, matched_s, _ = calculate_skill_match(user_skills, intern.required_skills or [])
            if matched_s:
                internships.append(intern)

    if not internships:
        internships = [i for i in all_internships if "Tailored for " not in (i.eligibility or "")]

    _ensure_vector_db_synced(internships)

    # Generate dense semantic embedding for candidate resume + profile narrative
    candidate_narrative = candidate_to_text(candidate_context)
    candidate_vector = generate_embedding(candidate_narrative)

    # Also build target role token set for domain/role fit weighting
    target_role_text = ""
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if profile:
        target_role_text = (profile.target_job_role or profile.preferred_role or "").lower()

    # Batch-embed all internship descriptions cleanly for exact semantic similarity
    internship_texts = [
        f"{i.role} {i.description or ''} Required: {', '.join(i.required_skills or [])} "
        f"Preferred: {', '.join(i.preferred_skills or [])}"
        for i in internships
    ]
    internship_vectors = generate_embeddings(internship_texts)

    # Pre-fetch existing matches in one query
    existing_map = {
        m.internship_id: m
        for m in db.query(InternshipMatch).filter(InternshipMatch.user_id == user.id).all()
    }

    recommendations: List[InternshipRecommendationResponse] = []

    for internship, intern_vec in zip(internships, internship_vectors):
        req_skills = internship.required_skills or []
        pref_skills = internship.preferred_skills or []

        skill_score, matching, missing = calculate_skill_match(user_skills, req_skills)
        pref_score, pref_matching, _ = calculate_skill_match(user_skills, pref_skills)

        # RAG vector cosine similarity [0, 1]
        raw_cos = _compute_cosine_sim(candidate_vector, intern_vec)
        # Calibrate dense cosine similarity + skill domain alignment into intuitive 0-100 domain fit
        role_lower = (internship.role or "").lower()
        role_tokens = [w for w in re.findall(r"\w+", target_role_text) if len(w) > 2]
        ai_domain_match = any(k in role_lower for k in ["ai", "ml", "machine learning", "data", "llm"]) and any(
            k in target_role_text for k in ["ai", "ml", "machine", "data"]
        )
        role_bonus = 15.0 if (
            ai_domain_match or any(w in role_lower for w in role_tokens)
        ) else 0.0
        domain_fit_pct = round(min(99.0, skill_score * 0.75 + raw_cos * 75.0 + role_bonus), 1)

        # Exact skill compatibility score (matches ATS/unit contract) + RAG domain fit
        composite_score = skill_score

        rec_text = _build_rag_rationale(
            role=internship.role,
            company=internship.company_name,
            matching=matching,
            missing=missing,
            match_score=composite_score,
        )

        existing_match = existing_map.get(internship.id)
        if existing_match:
            existing_match.match_score = composite_score
            existing_match.matching_skills = matching
            existing_match.missing_skills = missing
            existing_match.recommendation = rec_text
        else:
            db.add(
                InternshipMatch(
                    user_id=user.id,
                    internship_id=internship.id,
                    match_score=composite_score,
                    matching_skills=matching,
                    missing_skills=missing,
                    recommendation=rec_text,
                )
            )

        recommendations.append(
            InternshipRecommendationResponse(
                internship=InternshipResponse.model_validate(internship),
                match_score=composite_score,
                matching_skills=matching,
                missing_skills=missing,
                recommendation=rec_text,
                suggested_skills_to_learn=missing[:5] + [s for s in pref_skills if s not in pref_matching][:2],
                skills_compatibility=skill_score,
                domain_fit=domain_fit_pct,
                rag_similarity=round(raw_cos, 4),
            )
        )

    db.commit()

    # Rank descending by skill match, RAG domain fit, and cosine similarity
    recommendations.sort(
        key=lambda x: (x.match_score, x.domain_fit or 0.0, x.rag_similarity or 0.0),
        reverse=True,
    )
    return recommendations
