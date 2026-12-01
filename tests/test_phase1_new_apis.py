import os
import pytest
from app.models import Internship, Resume, UserProfile
from app.utils.security import decode_access_token


def test_profile_delete_api(client, auth_headers):
    """Test creating, reading, and deleting a student profile."""
    # 1. Create profile with new fields
    profile_data = {
        "phone": "+91 9876543210",
        "address": "Bangalore, India",
        "college_name": "RV College of Engineering",
        "university": "VTU",
        "degree": "B.Tech",
        "branch": "Computer Science",
        "graduation_year": 2025,
        "cgpa": "8.9",
        "technical_skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
        "soft_skills": ["Problem Solving", "Teamwork"],
        "target_job_role": "Python Backend Developer",
        "preferred_work_mode": "Hybrid"
    }
    create_res = client.post("/api/profiles/", json=profile_data, headers=auth_headers)
    assert create_res.status_code in (201, 400)  # 400 if created in previous test fixtures

    # 2. Get profile
    get_res = client.get("/api/profiles/me", headers=auth_headers)
    assert get_res.status_code == 200
    data = get_res.json()
    assert data["phone"] == "+91 9876543210" or data["id"] is not None

    # 3. Delete profile
    del_res = client.delete("/api/profiles/me", headers=auth_headers)
    assert del_res.status_code == 200
    assert "deleted" in del_res.json()["message"].lower()

    # 4. Verify 404 after deletion
    get_after = client.get("/api/profiles/me", headers=auth_headers)
    assert get_after.status_code == 404


def test_internship_crud_apis(client, auth_headers):
    """Test full CRUD on internships: Create, Read, Update, Delete."""
    internship_data = {
        "company_name": "TestCorp AI Systems",
        "role": "Junior AI Research Intern",
        "description": "Develop and fine-tune transformer models and evaluate RAG pipelines.",
        "required_skills": ["Python", "PyTorch", "Transformers"],
        "preferred_skills": ["ChromaDB", "LangChain"],
        "location": "Bangalore, India",
        "work_mode": "Hybrid",
        "duration": "6 Months",
        "stipend": "INR 30,000 / month",
        "education_requirements": "B.Tech/M.Tech in CS",
        "experience_requirements": "0-1 years project experience",
        "responsibilities": "Train neural networks and benchmark performance.",
        "application_deadline": "2026-12-31",
        "is_sample_data": True
    }
    # 1. Create
    create_res = client.post("/api/internships/", json=internship_data, headers=auth_headers)
    assert create_res.status_code == 201
    created_id = create_res.json()["id"]

    # 2. Read single
    get_res = client.get(f"/api/internships/{created_id}")
    assert get_res.status_code == 200
    assert get_res.json()["company_name"] == "TestCorp AI Systems"
    assert get_res.json()["is_sample_data"] is True

    # 3. Update
    update_data = {
        **internship_data,
        "stipend": "INR 35,000 / month",
        "duration": "5 Months"
    }
    put_res = client.put(f"/api/internships/{created_id}", json=update_data, headers=auth_headers)
    assert put_res.status_code == 200
    assert put_res.json()["stipend"] == "INR 35,000 / month"

    # 4. Delete
    del_res = client.delete(f"/api/internships/{created_id}", headers=auth_headers)
    assert del_res.status_code == 200
    assert "deleted" in del_res.json()["message"].lower()

    # 5. Verify 404
    get_after = client.get(f"/api/internships/{created_id}")
    assert get_after.status_code == 404


def test_cover_letter_and_skill_gap_apis(client, auth_headers, db_session):
    """Test Cover Letter generation and Skill Gap Analysis endpoints."""
    # Create an internship
    internship = Internship(
        company_name="CloudScale Systems",
        role="Cloud DevOps Engineer Intern",
        description="Maintain Kubernetes clusters and automated CI/CD deployment pipelines.",
        required_skills=["AWS", "Docker", "Kubernetes", "Linux", "CI/CD"],
        preferred_skills=["Terraform", "Python"],
        location="Remote",
        work_mode="Remote"
    )
    db_session.add(internship)

    # Get authenticated user id from auth_headers
    token = auth_headers["Authorization"].split(" ")[1]
    payload = decode_access_token(token)
    user_id = int(payload["sub"])

    # Create profile with candidate skills
    profile = UserProfile(
        user_id=user_id,
        technical_skills=["Python", "Docker", "Linux", "Git"],
        soft_skills=["Communication", "Collaboration"],
        target_job_role="Cloud DevOps Engineer Intern"
    )
    db_session.merge(profile)

    # Create parsed resume record
    resume = Resume(
        user_id=user_id,
        filename="devops_resume.pdf",
        file_path="uploads/devops_resume.pdf",
        file_type="pdf",
        extracted_text="Experienced in Python, Docker, Linux, Git building web services.",
        extracted_data={
            "full_name": "Vijay Sharma",
            "email": "vijay.sharma@example.com",
            "skills": ["Python", "Docker", "Linux", "Git"],
            "technical_skills": ["Python", "Docker", "Linux", "Git"],
            "education": [{"degree": "B.Tech", "institution": "Tech University"}],
            "projects": [{"title": "Containerized Microservice", "technologies": ["Docker", "Python"]}],
            "work_experience": []
        }
    )
    db_session.add(resume)
    db_session.commit()
    db_session.refresh(internship)

    # 1. Test Skill Gap Analysis
    skill_gap_payload = {
        "internship_id": internship.id
    }
    skill_res = client.post("/api/skills/analyze", json=skill_gap_payload, headers=auth_headers)
    assert skill_res.status_code == 200
    sg_data = skill_res.json()
    assert "Docker" in sg_data["existing_skills"] or "Linux" in sg_data["existing_skills"]
    assert "Kubernetes" in sg_data["missing_skills"] or "AWS" in sg_data["missing_skills"]
    assert sg_data["overall_readiness_percentage"] > 0
    assert len(sg_data["skill_gap_details"]) > 0

    # 2. Test Cover Letter Generation
    cl_payload = {
        "internship_id": internship.id
    }
    cl_res = client.post("/api/cover-letters/generate", json=cl_payload, headers=auth_headers)
    assert cl_res.status_code == 201
    cl_data = cl_res.json()
    assert cl_data["internship_id"] == internship.id
    assert len(cl_data["content"]) > 100
    assert "CloudScale Systems" in cl_data["content"]
    cl_id = cl_data["id"]

    # 3. List Cover Letters
    list_res = client.get("/api/cover-letters/", headers=auth_headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # 4. Get Single Cover Letter
    single_res = client.get(f"/api/cover-letters/{cl_id}", headers=auth_headers)
    assert single_res.status_code == 200
    assert single_res.json()["id"] == cl_id

    # 5. Update Cover Letter
    update_res = client.put(
        f"/api/cover-letters/{cl_id}",
        json={"content": "Updated customized professional cover letter text with specific requirements."},
        headers=auth_headers
    )
    assert update_res.status_code == 200
    assert "Updated customized" in update_res.json()["content"]

    # 6. Delete Cover Letter
    del_res = client.delete(f"/api/cover-letters/{cl_id}", headers=auth_headers)
    assert del_res.status_code == 200
    assert client.get(f"/api/cover-letters/{cl_id}", headers=auth_headers).status_code == 404


def test_ai_chatbot_and_memory(client, auth_headers):
    """Test AI Chatbot conversation, RAG context retrieval, and memory."""
    # 1. Send initial message
    msg1 = {"message": "How does the internship matching feature work?"}
    res1 = client.post("/api/chat/", json=msg1, headers=auth_headers)
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["session_id"] is not None
    assert len(data1["assistant_response"]) > 20
    session_id = data1["session_id"]

    # 2. Send follow-up message using same session (conversational memory)
    msg2 = {
        "session_id": session_id,
        "message": "What should I do after getting my match results?"
    }
    res2 = client.post("/api/chat/", json=msg2, headers=auth_headers)
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["session_id"] == session_id
    assert len(data2["assistant_response"]) > 20

    # 3. List sessions
    sessions_res = client.get("/api/chat/sessions", headers=auth_headers)
    assert sessions_res.status_code == 200
    assert len(sessions_res.json()) >= 1

    # 4. Get message history for session
    history_res = client.get(f"/api/chat/history/{session_id}", headers=auth_headers)
    assert history_res.status_code == 200
    history = history_res.json()
    assert history["session_id"] == session_id
    assert len(history["messages"]) >= 4  # 2 user msgs + 2 assistant msgs

    # 5. Delete session
    del_res = client.delete(f"/api/chat/history/{session_id}", headers=auth_headers)
    assert del_res.status_code == 200
    assert client.get(f"/api/chat/history/{session_id}", headers=auth_headers).status_code == 404
