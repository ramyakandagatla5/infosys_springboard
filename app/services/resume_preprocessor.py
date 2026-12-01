from typing import Any, Dict, List


def prepare_candidate_data(resume_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Cleans, standardizes, and structures parsed candidate resume JSON.
    Supports both ResumeDataSchema (technical_skills, work_experience, full_name)
    and legacy keys (skills, experience, candidate_name).
    """
    if not resume_data:
        resume_data = {}

    raw_skills = (
        list(resume_data.get("skills") or [])
        + list(resume_data.get("technical_skills") or [])
        + list(resume_data.get("soft_skills") or [])
    )
    seen_skills = set()
    cleaned_skills = []
    for s in raw_skills:
        if isinstance(s, str) and s.strip():
            key = s.strip().lower()
            if key not in seen_skills:
                seen_skills.add(key)
                cleaned_skills.append(s.strip())

    education = resume_data.get("education") or []
    cleaned_edu = []
    for item in education:
        if isinstance(item, dict):
            cleaned_edu.append({
                "degree": item.get("degree") or "",
                "branch": item.get("branch") or "",
                "institution": item.get("institution") or item.get("university") or ""
            })
        elif isinstance(item, str):
            cleaned_edu.append({"degree": item, "branch": "", "institution": ""})

    raw_experience = (
        list(resume_data.get("experience") or [])
        + list(resume_data.get("work_experience") or [])
        + list(resume_data.get("internships") or [])
    )
    cleaned_exp = []
    for item in raw_experience:
        if isinstance(item, dict):
            cleaned_exp.append({
                "role": item.get("role") or item.get("position") or item.get("title") or "",
                "company": item.get("company") or "",
                "duration": item.get("duration") or "",
                "description": item.get("description") or ""
            })

    projects = resume_data.get("projects") or []
    cleaned_proj = []
    for item in projects:
        if isinstance(item, dict):
            cleaned_proj.append({
                "title": item.get("title") or "",
                "description": item.get("description") or "",
                "technologies": item.get("technologies") or []
            })

    certifications = [
        c.strip() for c in (resume_data.get("certifications") or [])
        if isinstance(c, str) and c.strip()
    ]
    achievements = [
        a.strip() for a in (resume_data.get("achievements") or [])
        if isinstance(a, str) and a.strip()
    ]

    return {
        "candidate_name": resume_data.get("candidate_name") or resume_data.get("full_name") or "Candidate",
        "email": resume_data.get("email"),
        "phone": resume_data.get("phone"),
        "skills": cleaned_skills,
        "technical_skills": list(resume_data.get("technical_skills") or cleaned_skills),
        "education": cleaned_edu,
        "experience": cleaned_exp,
        "projects": cleaned_proj,
        "certifications": certifications,
        "achievements": achievements,
        "professional_summary": resume_data.get("professional_summary") or resume_data.get("summary")
    }


def candidate_to_text(candidate_data: Dict[str, Any]) -> str:
    """
    Converts candidate profile into a rich, coherent natural language representation
    optimized for dense vector embedding generation.
    
    CRITICAL PRIVACY RULE:
    Strictly EXCLUDES email addresses, phone numbers, and PII from the embedding text.
    Only includes skills, academic qualifications, project details, and professional experience.
    """
    clean_cand = prepare_candidate_data(candidate_data)
    sections = []

    # 1. Professional Summary or Objective
    if clean_cand.get("professional_summary"):
        sections.append(f"Professional Summary: {clean_cand['professional_summary']}")

    # 2. Technical and Core Competencies
    skills = clean_cand.get("skills") or []
    if skills:
        sections.append(f"Technical Skills and Proficiencies: {', '.join(skills)}")

    # 3. Education Background
    education = clean_cand.get("education") or []
    edu_descriptions = []
    for edu in education:
        parts = [p for p in [edu.get("degree"), edu.get("branch"), edu.get("institution")] if p]
        if parts:
            edu_descriptions.append(" - ".join(parts))
    if edu_descriptions:
        sections.append(f"Education Background: {'; '.join(edu_descriptions)}")

    # 4. Work Experience
    experience = clean_cand.get("experience") or []
    exp_descriptions = []
    for exp in experience:
        role = exp.get("role") or ""
        company = exp.get("company") or ""
        desc = exp.get("description") or ""
        exp_descriptions.append(f"{role} at {company}. {desc}".strip())
    if exp_descriptions:
        sections.append(f"Professional Experience: {'; '.join(exp_descriptions)}")

    # 5. Project Portfolio
    projects = clean_cand.get("projects") or []
    proj_descriptions = []
    for proj in projects:
        title = proj.get("title") or ""
        desc = proj.get("description") or ""
        tech = ", ".join(proj.get("technologies") or [])
        tech_str = f" using {tech}" if tech else ""
        proj_descriptions.append(f"{title}: {desc}{tech_str}".strip())
    if proj_descriptions:
        sections.append(f"Projects: {'; '.join(proj_descriptions)}")

    # 6. Certifications
    certs = clean_cand.get("certifications") or []
    if certs:
        sections.append(f"Certifications: {', '.join(certs)}")

    # 7. Achievements
    achievements = clean_cand.get("achievements") or []
    if achievements:
        sections.append(f"Achievements: {', '.join(achievements)}")

    full_text = "\n\n".join(sections).strip()
    return full_text or "General Engineering and Software Development Candidate"

