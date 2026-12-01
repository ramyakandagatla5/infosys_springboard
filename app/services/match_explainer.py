import json
from typing import Any, Dict, List
from app.services.ai_service import _call_groq_api, _clean_json_response


def _rule_based_explanation(candidate_data: Dict[str, Any], internship_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deterministic rule-based match explainer when Groq LLM is offline or in test mode.
    Compares candidate skills directly against required internship competencies.
    """
    candidate_skills = {s.lower().strip() for s in (candidate_data.get("skills") or [])}
    req_skills = internship_data.get("required_skills") or []

    matching = []
    missing = []

    for req in req_skills:
        req_clean = req.strip()
        req_lower = req_clean.lower()
        if any(req_lower == cs or (len(cs) > 2 and (cs in req_lower or req_lower in cs)) for cs in candidate_skills):
            matching.append(req_clean)
        else:
            missing.append(req_clean)

    role = internship_data.get("internship_title", "Internship")
    company = internship_data.get("company_name", "the company")

    if len(matching) > len(missing):
        summary = (
            f"Strong alignment for the {role} role at {company}. "
            f"The candidate demonstrates verified proficiencies in {', '.join(matching[:3])}."
        )
    elif matching:
        summary = (
            f"Moderate alignment for the {role} role at {company}. "
            f"The candidate has foundational skills in {', '.join(matching)}, but should focus on mastering {', '.join(missing[:3])}."
        )
    else:
        summary = (
            f"The candidate is in an early learning phase for the {role} position. "
            f"Acquiring hands-on practice in {', '.join(missing[:3])} will bridge the gap."
        )

    # Relevant projects
    cand_projects = candidate_data.get("projects") or []
    rel_projects = []
    for p in cand_projects:
        title = p.get("title", "")
        desc = p.get("description", "")
        rel_projects.append(f"{title}: {desc}".strip())

    # Education relevance
    cand_edu = candidate_data.get("education") or []
    edu_summary = "Candidate academic degree is relevant to technology and engineering internships."
    if cand_edu:
        deg = cand_edu[0].get("degree", "Degree")
        inst = cand_edu[0].get("institution", "University")
        edu_summary = f"{deg} at {inst} provides theoretical and computational foundations required for this role."

    suggestions = []
    if missing:
        suggestions.append(f"Build a portfolio project demonstrating practical implementation of {missing[0]}.")
    if len(missing) > 1:
        suggestions.append(f"Review core documentation and best practices for {missing[1]}.")
    suggestions.append("Highlight quantitative outcomes and system design trade-offs in project bullet points.")

    return {
        "match_summary": summary,
        "matching_skills": matching,
        "missing_skills": missing,
        "relevant_projects": rel_projects[:3],
        "education_relevance": edu_summary,
        "improvement_suggestions": suggestions
    }


def explain_match(candidate_data: Dict[str, Any], internship_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    RAG Match Explanation Engine:
    Uses Groq LLM to analyze the retrieved internship against extracted candidate data.
    Provides clear reasoning, skill overlap, missing prerequisites, and targeted improvement advice.
    Gracefully falls back to rule-based explanation if LLM is unavailable.
    """
    role = internship_data.get("internship_title", "Software Engineering Intern")
    company = internship_data.get("company_name", "Host Organization")
    req_skills = internship_data.get("required_skills") or []
    description = internship_data.get("description") or ""

    cand_name = candidate_data.get("candidate_name") or "Candidate"
    cand_skills = candidate_data.get("skills") or []
    cand_projects = candidate_data.get("projects") or []
    cand_edu = candidate_data.get("education") or []

    system_prompt = (
        "You are an expert Technical Career Advisor. "
        "Explain why a candidate matches an internship role based on retrieved requirements and candidate resume data. "
        "STRICT CONSTRAINTS:\n"
        "1. Only use the provided candidate resume and internship details. Do NOT invent new companies, requirements, or links.\n"
        "2. Output strictly valid JSON conforming to this schema:\n"
        "{\n"
        '  "match_summary": string,\n'
        '  "matching_skills": [string],\n'
        '  "missing_skills": [string],\n'
        '  "relevant_projects": [string],\n'
        '  "education_relevance": string,\n'
        '  "improvement_suggestions": [string]\n'
        "}"
    )

    user_prompt = (
        f"INTERNSHIP DETAILS:\n"
        f"Title: {role} at {company}\n"
        f"Description: {description}\n"
        f"Required Skills: {', '.join(req_skills)}\n\n"
        f"CANDIDATE DETAILS:\n"
        f"Name: {cand_name}\n"
        f"Skills: {', '.join(cand_skills)}\n"
        f"Projects: {json.dumps(cand_projects)}\n"
        f"Education: {json.dumps(cand_edu)}\n"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    llm_output = _call_groq_api(messages, temperature=0.2)
    if llm_output:
        try:
            cleaned = _clean_json_response(llm_output)
            data = json.loads(cleaned)
            return {
                "match_summary": data.get("match_summary", ""),
                "matching_skills": data.get("matching_skills", []),
                "missing_skills": data.get("missing_skills", []),
                "relevant_projects": data.get("relevant_projects", []),
                "education_relevance": data.get("education_relevance", ""),
                "improvement_suggestions": data.get("improvement_suggestions", [])
            }
        except Exception:
            pass

    return _rule_based_explanation(candidate_data, internship_data)

