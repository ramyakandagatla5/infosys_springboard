from typing import Any, Dict, List
from app.services.embedding_service import generate_embedding
from app.services.resume_preprocessor import candidate_to_text, prepare_candidate_data
from app.services.vector_store import search_similar_internships


def match_internships(candidate_data: Dict[str, Any], top_k: int = 5) -> Dict[str, Any]:
    """
    RAG Semantic Internship Matcher:
    1. Preprocesses candidate resume data.
    2. Converts candidate background to dense semantic narrative.
    3. Generates 384-dimensional vector embedding.
    4. Performs nearest-neighbor vector search in ChromaDB vector store.
    5. Converts cosine distance into a standardized similarity score:
       similarity_score = round(max(0.0, min(1.0, 1.0 - cosine_distance)), 4)
    6. Returns ranked internship recommendations with skills and metadata.
    """
    # 1. Standardize candidate data
    cleaned_candidate = prepare_candidate_data(candidate_data)
    candidate_name = cleaned_candidate.get("candidate_name") or "Candidate"

    # Extract candidate skills for direct ATS requirement matching
    cand_skills_raw = (
        cleaned_candidate.get("skills")
        or cleaned_candidate.get("technical_skills")
        or []
    )
    cand_skills_lower = {str(s).lower().strip() for s in cand_skills_raw if s}

    # 2. Convert to natural language embedding string (without PII)
    candidate_narrative = candidate_to_text(cleaned_candidate)

    # 3. Generate candidate dense embedding
    candidate_vector = generate_embedding(candidate_narrative)

    # 4. Search vector store
    search_results = search_similar_internships(candidate_vector, top_k=top_k)

    ids = search_results.get("ids", [[]])[0]
    distances = search_results.get("distances", [[]])[0]
    metadatas = search_results.get("metadatas", [[]])[0]

    matches: List[Dict[str, Any]] = []

    for doc_id, dist, meta in zip(ids, distances, metadatas):
        # Convert cosine distance to cosine similarity score [0.0, 1.0]
        # In cosine space, distance = 1 - cos_sim, hence similarity = 1 - distance
        raw_sim = 1.0 - float(dist)
        sim_score = round(max(0.0, min(1.0, raw_sim)), 4)

        req_skills_str = meta.get("required_skills_str") or ""
        req_skills = [s.strip() for s in req_skills_str.split(",") if s.strip()]

        # Compute skill overlap against candidate skills
        matching_skills = []
        missing_skills = []
        for req in req_skills:
            req_clean = req.strip()
            req_lower = req_clean.lower()
            if any(
                req_lower == cs or (len(cs) > 2 and (cs in req_lower or req_lower in cs))
                for cs in cand_skills_lower
            ):
                matching_skills.append(req_clean)
            else:
                missing_skills.append(req_clean)

        # Calculate transparent compatibility scores
        skill_ratio = len(matching_skills) / max(len(req_skills), 1)
        skills_comp_pct = int(round(skill_ratio * 100))
        domain_fit_pct = int(round(sim_score * 100))
        composite_pct = int(round(sim_score * 50 + skill_ratio * 50))
        if sim_score > 0:
            composite_pct = max(15, min(99, composite_pct))

        role_title = meta.get("internship_title") or "Engineering Intern"
        company_name = meta.get("company_name") or "Tech Company"

        if len(matching_skills) >= len(missing_skills) and matching_skills:
            ai_rationale = (
                f"Strong match for {role_title}! Your verified expertise in "
                f"{', '.join(matching_skills[:3])} directly meets their core requirements."
            )
        elif matching_skills:
            ai_rationale = (
                f"Moderate alignment for {role_title} at {company_name}. You have foundational skills in "
                f"{', '.join(matching_skills[:2])}. Bridging {', '.join(missing_skills[:2])} will strengthen your application."
            )
        else:
            ai_rationale = (
                f"High-growth opportunity for {role_title}. Focusing on acquiring {', '.join(missing_skills[:3])} "
                f"will help you qualify for this position."
            )

        matches.append({
            "internship_id": meta.get("internship_id") or doc_id,
            "internship_title": role_title,
            "company_name": company_name,
            "category": meta.get("category"),
            "similarity_score": sim_score,
            "required_skills": req_skills,
            "matching_skills": matching_skills,
            "missing_skills": missing_skills,
            "skills_compatibility": skills_comp_pct,
            "domain_fit": domain_fit_pct,
            "compatibility_score": composite_pct,
            "ai_rationale": ai_rationale,
            "location": meta.get("location") or "Remote",
            "work_mode": meta.get("work_mode") or "Remote",
            "duration": meta.get("duration") or "3-6 Months",
            "stipend": meta.get("stipend") or "Unspecified"
        })

    # Sort strictly descending by similarity score
    matches.sort(key=lambda x: x["similarity_score"], reverse=True)

    return {
        "candidate_name": candidate_name,
        "total_matches": len(matches),
        "matches": matches
    }

