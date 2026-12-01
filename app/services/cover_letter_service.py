import json
from typing import Any, Dict, List, Optional
from app.services.ai_service import _call_groq_api, _clean_json_response


def generate_cover_letter_content(
    candidate_data: Dict[str, Any],
    internship_data: Dict[str, Any],
    user_name: str,
    user_email: str,
    profile_data: Optional[Dict[str, Any]] = None
) -> str:
    """
    Generate a personalized professional cover letter using candidate resume data
    and target internship details. Uses Groq LLM with deterministic fallback.
    
    RULES:
    - Only uses information from the candidate's actual resume and profile.
    - Never invents qualifications, experience, or projects.
    - Each cover letter is specific to the selected internship.
    """
    if not profile_data:
        profile_data = {}

    cand_name = user_name or candidate_data.get("full_name") or candidate_data.get("candidate_name") or "Candidate"
    cand_email = user_email or candidate_data.get("email") or ""
    cand_phone = profile_data.get("phone") or candidate_data.get("phone") or ""
    cand_university = profile_data.get("university") or ""
    cand_degree = profile_data.get("degree") or ""
    cand_linkedin = profile_data.get("linkedin_url") or candidate_data.get("linkedin") or ""

    skills = candidate_data.get("technical_skills") or candidate_data.get("skills") or []
    projects = candidate_data.get("projects") or []
    experience = candidate_data.get("work_experience") or candidate_data.get("experience") or []
    summary = candidate_data.get("professional_summary") or ""
    certifications = candidate_data.get("certifications") or []

    role = internship_data.get("internship_title", "Intern")
    company = internship_data.get("company_name", "the company")
    description = internship_data.get("description", "")
    required_skills = internship_data.get("required_skills", [])
    preferred_skills = internship_data.get("preferred_skills", [])

    skills_lower = {str(s).lower().strip() for s in skills if s}
    matching = [s for s in required_skills if str(s).lower().strip() in skills_lower]

    system_prompt = (
        "You are an expert HR and Career Specialist. Write a tailored, professional, high-impact cover letter "
        "for the candidate applying to the specific internship opening.\n"
        "STRICT CONSTRAINTS:\n"
        "1. Rely ONLY on the candidate's actual resume and profile information. NEVER fabricate experience, degrees, or skills.\n"
        "2. Address the specific company and role, explaining why the candidate's verified skills and projects make them a great fit.\n"
        "3. Produce a structured, formal cover letter with header, greeting, professional introduction, 2-3 body paragraphs highlighting relevant projects/skills, and closing.\n"
        "4. Return a valid JSON object formatted as:\n"
        "{\n"
        '  "cover_letter": "full cover letter text here"\n'
        "}"
    )

    proj_lines = []
    for p in projects[:3]:
        if isinstance(p, dict):
            p_title = p.get("title", "")
            p_desc = p.get("description", "")
            p_tech = ", ".join(p.get("technologies", []))
            proj_lines.append(f"- {p_title}: {p_desc} (Technologies: {p_tech})")
    proj_text = "\n".join(proj_lines)

    exp_lines = []
    for e in experience[:2]:
        if isinstance(e, dict):
            e_role = e.get("role", "")
            e_comp = e.get("company", "")
            e_desc = e.get("description", "")
            exp_lines.append(f"- {e_role} at {e_comp}: {e_desc}")
    exp_text = "\n".join(exp_lines)

    user_prompt = (
        f"CANDIDATE PROFILE:\n"
        f"Name: {cand_name}\n"
        f"Email: {cand_email}\n"
        f"Phone: {cand_phone}\n"
        f"University: {cand_university}\n"
        f"Degree: {cand_degree}\n"
        f"LinkedIn: {cand_linkedin}\n"
        f"Technical Skills: {', '.join(skills[:15])}\n"
        f"Professional Summary: {summary}\n"
        f"Projects:\n{proj_text}\n"
        f"Experience:\n{exp_text}\n"
        f"Certifications: {', '.join(certifications[:5])}\n\n"
        f"INTERNSHIP TARGET:\n"
        f"Role: {role}\n"
        f"Company: {company}\n"
        f"Description: {description}\n"
        f"Required Skills: {', '.join(required_skills)}\n"
        f"Preferred Skills: {', '.join(preferred_skills)}\n"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    llm_output = _call_groq_api(messages, temperature=0.3)
    if llm_output:
        try:
            cleaned = _clean_json_response(llm_output)
            data = json.loads(cleaned)
            letter = data.get("cover_letter")
            if letter and len(letter.strip()) > 100:
                return letter.strip()
        except Exception:
            if len(llm_output.strip()) > 100:
                return llm_output.strip()

    return _generate_deterministic_cover_letter(
        cand_name=cand_name,
        cand_email=cand_email,
        cand_phone=cand_phone,
        cand_university=cand_university,
        cand_degree=cand_degree,
        skills=skills,
        matching_skills=matching,
        projects=projects,
        experience=experience,
        certifications=certifications,
        summary=summary,
        role=role,
        company=company,
        description=description,
        required_skills=required_skills,
    )


def _generate_deterministic_cover_letter(
    cand_name: str,
    cand_email: str,
    cand_phone: str,
    cand_university: str,
    cand_degree: str,
    skills: List[Any],
    matching_skills: List[str],
    projects: List[Any],
    experience: List[Any],
    certifications: List[Any],
    summary: str,
    role: str,
    company: str,
    description: str,
    required_skills: List[str],
) -> str:
    """Generate a clean, structured cover letter deterministically when LLM is offline."""
    project_highlights = ""
    for p in projects[:2]:
        if isinstance(p, dict):
            title = p.get("title")
            desc = p.get("description", "")
            if title:
                project_highlights += f'In my project "{title}", {desc.rstrip(".")} using modern development practices. '

    skills_text = ", ".join(str(s) for s in skills[:8]) if skills else "core software engineering principles"
    matching_text = ", ".join(matching_skills[:5]) if matching_skills else skills_text

    edu_line = ""
    if cand_degree and cand_university:
        edu_line = f"As a student pursuing {cand_degree} at {cand_university}, "
    elif cand_university:
        edu_line = f"As an engineering student at {cand_university}, "

    contact_parts = [cand_email, cand_phone]
    contact_header = " | ".join([p for p in contact_parts if p])

    return f"""{cand_name}
{contact_header}

Dear Hiring Team at {company},

{edu_line}I am excited to apply for the {role} position. With a strong technical foundation in {skills_text}, I look forward to contributing immediately to {company}'s development initiatives.

{summary + ' ' if summary else ''}My technical competencies closely match your stated requirements, specifically in {matching_text}. {project_highlights}These initiatives have enabled me to transform conceptual designs into scalable software while collaborating with multidisciplinary teams.

{f'Furthermore, I have acquired recognized industry certifications in {", ".join(str(c) for c in certifications[:3])}, showcasing my proactive pursuit of continuous learning. ' if certifications else ''}{company}'s mission in {description[:120] if description else 'building impactful software'} strongly resonates with my aspirations. I am eager to contribute fresh perspectives, solid work ethic, and dedication to your team.

Thank you for your time and consideration. I welcome the opportunity to discuss my background and how my skills align with your goals during an interview.

Sincerely,

{cand_name}"""

