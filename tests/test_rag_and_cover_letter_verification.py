import json
import os
import pytest

os.environ["DISABLE_SQLALCHEMY_CEXT"] = "1"
os.environ["TESTING"] = "true"

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import ChatMessage, ChatSession, CoverLetter, Internship, Resume, User
from app.services.chatbot_service import generate_chat_response, retrieve_kb_context
from app.services.cover_letter_service import generate_cover_letter_content
from app.services.embedding_service import generate_embedding
from app.services.internship_matcher import match_internships
from app.services.vector_store import add_internships_to_vector_db, get_collection_count
from app.utils.security import create_access_token, hash_password

client = TestClient(app)

# 3 DISTINCT REALISTIC CANDIDATE PROFILES
CANDIDATE_AI_ML = {
    "candidate_name": "Rohan Deshmukh",
    "email": "rohan.ai@tech.edu",
    "skills": ["Python", "PyTorch", "Transformers", "Computer Vision", "OpenCV", "Deep Learning"],
    "technical_skills": ["Python", "PyTorch", "Transformers", "Computer Vision", "OpenCV", "Deep Learning"],
    "education": [{"degree": "M.S.", "institution": "Indian Institute of Science", "year": "2024"}],
    "projects": [
        {
            "title": "Autonomous Drone Vision",
            "description": "Real-time obstacle detection using YOLOv8 and PyTorch on edge accelerators",
            "technologies": ["Python", "PyTorch", "OpenCV"]
        }
    ],
    "professional_summary": "Applied AI researcher with hands-on computer vision and deep learning model training experience."
}

CANDIDATE_FRONTEND = {
    "candidate_name": "Sanya Kapoor",
    "email": "sanya.fe@tech.edu",
    "skills": ["React", "TypeScript", "Next.js", "Tailwind CSS", "JavaScript", "HTML", "CSS"],
    "technical_skills": ["React", "TypeScript", "Next.js", "Tailwind CSS", "JavaScript", "HTML", "CSS"],
    "education": [{"degree": "B.Tech", "institution": "Vellore Institute of Technology", "year": "2025"}],
    "projects": [
        {
            "title": "Enterprise Design System",
            "description": "Accessible, high-performance UI component library with Next.js and Tailwind",
            "technologies": ["React", "TypeScript", "Tailwind CSS"]
        }
    ],
    "professional_summary": "Frontend software engineer focused on modern React interfaces and accessible component architectures."
}

CANDIDATE_DEVOPS = {
    "candidate_name": "Vikram Sethi",
    "email": "vikram.cloud@tech.edu",
    "skills": ["AWS", "Kubernetes", "Terraform", "Docker", "Linux", "CI/CD", "Bash"],
    "technical_skills": ["AWS", "Kubernetes", "Terraform", "Docker", "Linux", "CI/CD", "Bash"],
    "education": [{"degree": "B.E.", "institution": "Punjab Engineering College", "year": "2024"}],
    "projects": [
        {
            "title": "GitOps Kubernetes Cluster",
            "description": "Automated multi-region cloud deployment using Terraform and ArgoCD",
            "technologies": ["AWS", "Kubernetes", "Terraform", "Docker"]
        }
    ],
    "professional_summary": "DevOps engineer specializing in infrastructure as code, container orchestration, and cloud reliability."
}


@pytest.fixture(scope="module", autouse=True)
def prepare_environment():
    Base.metadata.create_all(bind=engine)
    # Ensure vector store is loaded with synthetic internships
    with open("data/internships.json", "r", encoding="utf-8") as f:
        records = json.load(f)
    add_internships_to_vector_db(records)

    # Ensure SQL internships table has records
    db = SessionLocal()
    try:
        if db.query(Internship).count() == 0:
            for item in records:
                intern = Internship(
                    company_name=item.get("company_name", "Tech Company"),
                    role=item.get("internship_title", "Software Intern"),
                    description=item.get("description", ""),
                    required_skills=item.get("required_skills", []),
                    preferred_skills=item.get("preferred_skills", []),
                    location=item.get("location", "Remote"),
                    work_mode=item.get("work_mode", "Remote"),
                    duration=item.get("duration", "3-6 Months"),
                    stipend=item.get("stipend", "Competitive"),
                    education_requirements=item.get("education_requirements", ""),
                    experience_requirements=item.get("experience_requirements", ""),
                    is_sample_data=True
                )
                db.add(intern)
            db.commit()
    finally:
        db.close()
    yield


@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


# ==============================================================================
# 1. RAG SEMANTIC INTERNSHIP MATCHING VERIFICATION
# ==============================================================================
def test_rag_embedding_generation_and_dimension():
    """Verify sentence-transformers creates valid 384-dimensional dense vectors."""
    text = "Applied machine learning researcher specializing in computer vision and PyTorch."
    emb = generate_embedding(text)
    assert isinstance(emb, list)
    assert len(emb) == 384
    assert any(x != 0.0 for x in emb)


def test_rag_internship_matching_for_three_distinct_candidates():
    """
    Verify that 3 completely distinct candidate profiles retrieve semantically
    relevant internships, and that match scores and rankings differ appropriately.
    """
    # 1. Candidate AI/ML
    res_ai = match_internships(CANDIDATE_AI_ML, top_k=5)
    assert res_ai["total_matches"] == 5
    top_ai = res_ai["matches"][0]
    # AI candidate top match must be AI, ML, Data Science, or Python
    assert any(keyword in (top_ai["internship_title"] + " " + top_ai["category"]).lower()
               for keyword in ["ai", "machine learning", "computer vision", "data science", "python", "generative"])

    # 2. Candidate Frontend
    res_fe = match_internships(CANDIDATE_FRONTEND, top_k=5)
    assert res_fe["total_matches"] == 5
    top_fe = res_fe["matches"][0]
    # Frontend candidate top match must be Frontend, Web, UI, or Full Stack
    assert any(keyword in (top_fe["internship_title"] + " " + top_fe["category"]).lower()
               for keyword in ["frontend", "react", "web", "full stack", "ui"])

    # 3. Candidate DevOps
    res_devops = match_internships(CANDIDATE_DEVOPS, top_k=5)
    assert res_devops["total_matches"] == 5
    top_devops = res_devops["matches"][0]
    # DevOps candidate top match must be Cloud, DevOps, Infrastructure, or Backend
    assert any(keyword in (top_devops["internship_title"] + " " + top_devops["category"]).lower()
               for keyword in ["cloud", "devops", "kubernetes", "aws", "infrastructure", "backend"])

    # Ensure match results dynamically change based on resume content
    assert top_ai["internship_title"] != top_fe["internship_title"]
    assert "matching_skills" in top_ai
    assert "missing_skills" in top_ai
    assert "skills_compatibility" in top_ai
    assert "ai_rationale" in top_ai


# ==============================================================================
# 2. RAG CHATBOT KNOWLEDGE BASE & CONVERSATIONAL MEMORY
# ==============================================================================
def test_chatbot_semantic_kb_retrieval():
    """Verify semantic search over the product knowledge base."""
    docs = retrieve_kb_context("How do I upload and parse my resume PDF?", top_k=2)
    assert len(docs) > 0
    # Must retrieve resume upload & parsing KB document
    assert any("resume" in d.lower() and "pdf" in d.lower() for d in docs)


def test_chatbot_grounding_and_followup_memory():
    """
    Verify multi-turn conversation memory:
    Turn 1: Asks about resume parsing.
    Turn 2: Follow-up question asking 'What formats does it accept?'
    """
    history = []

    # Turn 1
    q1 = "How does the resume parsing feature work?"
    ans1, context_used1 = generate_chat_response(q1, history)
    assert context_used1 is True
    assert "resume" in ans1.lower() or "parsing" in ans1.lower()

    # Append to history
    history.append({"role": "user", "content": q1})
    history.append({"role": "assistant", "content": ans1})

    # Turn 2: Follow-up using conversational pronoun 'it'
    q2 = "What document formats does it support?"
    ans2, context_used2 = generate_chat_response(q2, history)
    assert "pdf" in ans2.lower() or "docx" in ans2.lower()


def test_chatbot_fallback_when_unrelated_information_requested():
    """Verify that asking out-of-scope questions triggers a polite grounded fallback."""
    q_out_of_scope = "Can you book a flight ticket to London Heathrow?"
    ans, context_used = generate_chat_response(q_out_of_scope, [])
    # Should politely inform user about platform capabilities rather than hallucinating flight bookings
    assert any(phrase in ans.lower() for phrase in ["not currently available", "welcome to the ai career companion", "assist your career prep", "knowledge base"])


# ==============================================================================
# 3. AI COVER LETTER GENERATION WITH RESUME GROUNDING
# ==============================================================================
def test_ai_cover_letter_generation_strictly_uses_candidate_facts():
    """
    Verify cover letter generator customizes content based on candidate's actual projects,
    verified skills, and target company without inventing experience.
    """
    internship_target = {
        "internship_title": "Computer Vision Research Intern",
        "company_name": "VisionCraft AI",
        "description": "Develop state-of-the-art vision models for edge robotics.",
        "required_skills": ["Python", "PyTorch", "Computer Vision", "OpenCV"],
        "preferred_skills": ["ROS", "TensorRT"]
    }

    letter = generate_cover_letter_content(
        candidate_data=CANDIDATE_AI_ML,
        internship_data=internship_target,
        user_name=CANDIDATE_AI_ML["candidate_name"],
        user_email=CANDIDATE_AI_ML["email"],
        profile_data={"university": "Indian Institute of Science", "degree": "M.S."}
    )

    assert isinstance(letter, str)
    assert len(letter) > 200
    # Must include candidate's verified name, project, and target company
    assert CANDIDATE_AI_ML["candidate_name"] in letter
    assert "VisionCraft AI" in letter
    assert "Computer Vision" in letter or "PyTorch" in letter
    # Must cite candidate's real project
    assert "Autonomous Drone Vision" in letter


# ==============================================================================
# 4. FULL STACK PERSISTENCE AND USER ISOLATION
# ==============================================================================
def test_user_cover_letter_and_chat_isolation(db_session: Session):
    """
    Verify that User A and User B cannot access each other's cover letters or chat sessions.
    """
    # Create User A
    user_a = User(
        email="candidate.a@test.com",
        full_name="Candidate Alpha",
        hashed_password=hash_password("Pass1234!"),
        is_active=True
    )
    # Create User B
    user_b = User(
        email="candidate.b@test.com",
        full_name="Candidate Beta",
        hashed_password=hash_password("Pass1234!"),
        is_active=True
    )
    db_session.add(user_a)
    db_session.add(user_b)
    db_session.commit()
    db_session.refresh(user_a)
    db_session.refresh(user_b)

    token_a = create_access_token({"sub": str(user_a.id)})
    token_b = create_access_token({"sub": str(user_b.id)})

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # User A starts a chat session
    chat_resp_a = client.post(
        "/api/chat/",
        headers=headers_a,
        json={"message": "What internships match Python and FastAPI?"}
    )
    assert chat_resp_a.status_code == 200
    session_id_a = chat_resp_a.json()["session_id"]

    # User B lists sessions: should NOT see User A's session
    sessions_b = client.get("/api/chat/sessions", headers=headers_b)
    assert sessions_b.status_code == 200
    b_session_ids = [s["id"] for s in sessions_b.json()]
    assert session_id_a not in b_session_ids

    # User B cannot access User A's chat history directly
    history_resp_b = client.get(f"/api/chat/history/{session_id_a}", headers=headers_b)
    assert history_resp_b.status_code == 404

    # User A creates a cover letter
    cl_record = CoverLetter(
        user_id=user_a.id,
        internship_id=1,
        content="Alpha private cover letter content",
        version=1
    )
    db_session.add(cl_record)
    db_session.commit()
    db_session.refresh(cl_record)

    # User B lists cover letters: should NOT see User A's cover letter
    cls_b = client.get("/api/cover-letters/", headers=headers_b)
    assert cls_b.status_code == 200
    b_cl_ids = [c["id"] for c in cls_b.json()]
    assert cl_record.id not in b_cl_ids

    # User B cannot get or update User A's cover letter
    single_cl_b = client.get(f"/api/cover-letters/{cl_record.id}", headers=headers_b)
    assert single_cl_b.status_code == 404

    update_cl_b = client.put(
        f"/api/cover-letters/{cl_record.id}",
        headers=headers_b,
        json={"content": "Maliciously modified cover letter"}
    )
    assert update_cl_b.status_code == 404

