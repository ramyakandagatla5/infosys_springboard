import json
import re
from typing import Any, Dict, List
from app.services.ai_service import _call_groq_api, _clean_json_response


def _normalize_skill(skill: str) -> str:
    """Normalize skill name: lowercase, strip punctuation and whitespace."""
    return re.sub(r"[^\w\.\-\s]", "", str(skill).strip().lower())


def analyze_skill_gaps(
    candidate_skills: List[str],
    required_skills: List[str],
    preferred_skills: List[str],
    target_role: str
) -> Dict[str, Any]:
    """
    Compare candidate skills against required and preferred skills for a target role/internship.
    Provides verified existing, missing, and partially matching skills, with project suggestions
    and learning priorities.
    """
    norm_candidate = {_normalize_skill(s): s for s in candidate_skills if str(s).strip()}
    all_target = list(dict.fromkeys(required_skills + preferred_skills))

    existing: List[str] = []
    missing: List[str] = []
    partial: List[str] = []

    for target_skill in all_target:
        norm_target = _normalize_skill(target_skill)

        # 1. Exact match
        if norm_target in norm_candidate:
            existing.append(target_skill)
            continue

        # 2. Substring / partial match
        found_partial = False
        for c_norm in norm_candidate.keys():
            if len(c_norm) > 2 and len(norm_target) > 2:
                if c_norm in norm_target or norm_target in c_norm:
                    partial.append(target_skill)
                    found_partial = True
                    break

        if not found_partial:
            missing.append(target_skill)

    total_target = len(all_target) if all_target else 1
    readiness = round(((len(existing) + len(partial) * 0.5) / total_target) * 100.0, 1)
    readiness = max(0.0, min(100.0, readiness))

    # Split missing between core required (critical gaps) and preferred (secondary skills)
    req_norm = {_normalize_skill(s) for s in required_skills}
    critical_missing = [s for s in missing if _normalize_skill(s) in req_norm] or missing
    secondary_missing = [s for s in missing if _normalize_skill(s) not in req_norm]

    skill_gap_details = _get_skill_gap_details(critical_missing, target_role)
    roadmap_summary = _get_learning_roadmap_summary(critical_missing, existing, target_role)

    return {
        "target_role": target_role,
        "existing_skills": existing,
        "missing_skills": critical_missing,
        "partially_matching_skills": partial,
        "secondary_skills": secondary_missing,
        "skill_gap_details": skill_gap_details,
        "learning_roadmap_summary": roadmap_summary,
        "overall_readiness_percentage": readiness
    }


def _get_skill_gap_details(missing_skills: List[str], target_role: str) -> List[Dict[str, Any]]:
    """Generate detailed guidance for each missing skill using Groq LLM with fallback."""
    if not missing_skills:
        return []

    system_prompt = (
        "You are an expert Technical Career Coach. For each missing skill, analyze why it is essential "
        "for the target role and outline actionable learning steps and project ideas.\n"
        "Return a valid JSON object formatted as:\n"
        "{\n"
        '  "skills": [\n'
        '    {\n'
        '      "skill_name": "string",\n'
        '      "importance": "why this skill matters for this role",\n'
        '      "learning_recommendation": "how to learn it efficiently",\n'
        '      "suggested_projects": ["project 1", "project 2"],\n'
        '      "practice_topics": ["topic 1", "topic 2"],\n'
        '      "priority": "High" | "Medium" | "Low"\n'
        '    }\n'
        '  ]\n'
        "}"
    )

    user_prompt = (
        f"Target Role: {target_role}\n"
        f"Missing Skills: {', '.join(missing_skills[:8])}\n"
        "Provide specific, realistic, hands-on learning guidance for each missing skill."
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
            skills_data = data.get("skills")
            if isinstance(skills_data, list) and len(skills_data) > 0:
                return skills_data[:len(missing_skills)]
        except Exception:
            pass

    details = []
    for i, skill in enumerate(missing_skills[:10]):
        priority = "High" if i < 3 else ("Medium" if i < 6 else "Low")
        details.append({
            "skill_name": skill,
            "importance": f"{skill} is a critical prerequisite for {target_role} roles, enabling robust implementation of core features.",
            "learning_recommendation": f"Start with the official documentation and guided labs for {skill}. Build mini-projects to reinforce concepts.",
            "suggested_projects": [
                f"Build a standalone feature demonstrating {skill} best practices",
                f"Integrate {skill} into an existing full-stack portfolio application"
            ],
            "practice_topics": [
                f"{skill} fundamentals and architecture",
                f"{skill} performance optimization and testing",
                f"Real-world production patterns for {skill}"
            ],
            "priority": priority
        })
    return details


def _get_learning_roadmap_summary(
    missing_skills: List[str],
    existing_skills: List[str],
    target_role: str
) -> str:
    """Generate a coherent roadmap summary paragraph."""
    if not missing_skills:
        return f"Outstanding readiness! You possess all primary technical skills expected for a {target_role} position. Focus on deepening architectural expertise and portfolio polish."

    top_missing = ", ".join(missing_skills[:3])
    existing_text = ", ".join(existing_skills[:3]) if existing_skills else "general foundational technical knowledge"
    return (
        f"To achieve full readiness for a {target_role} role, your top priority is mastering {top_missing}. "
        f"Leverage your proven background in {existing_text} to accelerate learning through practical project implementations."
    )

