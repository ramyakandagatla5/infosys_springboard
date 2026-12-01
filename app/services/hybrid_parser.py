from typing import Any, Dict, List
from app.services.llm_parser import parse_resume_with_llm
from app.services.regex_parser import parse_resume_with_regex


def _deduplicate_skills(skills: List[str]) -> List[str]:
    """Deduplicates a list of skills while preserving casing nicely."""
    seen = set()
    deduped = []
    for s in skills:
        if not s or not isinstance(s, str):
            continue
        cleaned = s.strip()
        lower = cleaned.lower()
        if lower not in seen:
            seen.add(lower)
            deduped.append(cleaned)
    return deduped


def parse_resume(text: str) -> Dict[str, Any]:
    """
    Hybrid Resume Parser:
    Combines high-precision Regular Expressions with contextual Groq LLM parsing.
    - Regex handles reliable patterns (email, phone, LinkedIn, GitHub URLs).
    - LLM extracts contextual information (projects, work experience, descriptions, skills).
    - Merges results without duplicating skills.
    - Gracefully falls back to 100% regex parsing if Groq LLM is offline or in testing mode.
    """
    # 1. Regex Extraction (Always runs, zero external dependencies)
    regex_data = parse_resume_with_regex(text)

    # 2. LLM Extraction (Attempts Groq LLM inference)
    llm_data = parse_resume_with_llm(text)

    # If LLM failed or is disabled (testing/offline), return regex output
    if not llm_data:
        return regex_data

    # 3. Intelligent Merge
    # Email & Phone: Regex is strictly more reliable against hallucination
    final_email = regex_data.get("email") or llm_data.get("email")
    final_phone = regex_data.get("phone") or llm_data.get("phone")
    final_linkedin = regex_data.get("linkedin") or llm_data.get("linkedin")
    final_github = regex_data.get("github") or llm_data.get("github")

    # Name: Use LLM if available and valid, else regex
    final_name = llm_data.get("candidate_name") or regex_data.get("candidate_name")

    # Skills: Combine both sources, remove duplicates
    all_skills = (llm_data.get("skills") or []) + (regex_data.get("skills") or [])
    final_skills = _deduplicate_skills(all_skills)

    # Education, Experience, Projects: Prefer LLM (richer structure), fallback to regex
    final_education = llm_data.get("education") or regex_data.get("education") or []
    final_experience = llm_data.get("experience") or regex_data.get("experience") or []
    final_projects = llm_data.get("projects") or regex_data.get("projects") or []
    final_certifications = _deduplicate_skills(
        (llm_data.get("certifications") or []) + (regex_data.get("certifications") or [])
    )
    final_achievements = llm_data.get("achievements") or []
    final_summary = llm_data.get("professional_summary") or regex_data.get("professional_summary")

    return {
        "candidate_name": final_name,
        "email": final_email,
        "phone": final_phone,
        "skills": final_skills,
        "education": final_education,
        "experience": final_experience,
        "projects": final_projects,
        "certifications": final_certifications,
        "achievements": final_achievements,
        "linkedin": final_linkedin,
        "github": final_github,
        "professional_summary": final_summary
    }

