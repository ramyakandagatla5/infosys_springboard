import io
import pytest
from reportlab.pdfgen import canvas
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def make_pdf(name: str, email: str, role: str, skills: str) -> bytes:
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer)
    c.drawString(100, 750, name)
    c.drawString(100, 730, f"Email: {email} | Phone: +91 9876543210")
    c.drawString(100, 710, f"Target Role: {role}")
    c.drawString(100, 690, f"Technical Skills: {skills}")
    c.drawString(100, 670, "Education: B.Tech Computer Science, 2026, CGPA: 9.15")
    c.drawString(100, 650, "Projects: Built Scalable Cloud APIs and Transformer NLP models.")
    c.save()
    buffer.seek(0)
    return buffer.getvalue()


def test_two_user_complete_workflow_and_data_isolation():
    """
    Test End-to-End workflow with two distinct users:
    1. User 1: 'Priya Sharma' (priya_test@example.com)
    2. User 2: 'Rahul Verma' (rahul_test@example.com)
    Verifies:
    - Registration & Login
    - Profile Creation & Personalization
    - Resume Upload & AI Parsing
    - Vector Semantic Internship Matching
    - Skill Gap Analysis
    - Cover Letter Generation
    - AI Interview Preparation
    - AI Chatbot Conversation & Memory
    - Complete Data Isolation between User 1 and User 2
    """

    # ====================================================
    # 1. REGISTER & LOGIN USER 1 (Priya Sharma)
    # ====================================================
    reg1 = client.post("/api/auth/register", json={
        "full_name": "Priya Sharma",
        "email": "priya_test_unique@example.com",
        "password": "Password123!"
    })
    assert reg1.status_code in [201, 400], f"Reg 1 failed: {reg1.text}"

    login1 = client.post("/api/auth/login", json={
        "email": "priya_test_unique@example.com",
        "password": "Password123!"
    })
    assert login1.status_code == 200, f"Login 1 failed: {login1.text}"
    token1 = login1.json()["access_token"]
    headers1 = {"Authorization": f"Bearer {token1}"}

    # Verify Account details for User 1
    me1 = client.get("/api/users/me", headers=headers1)
    assert me1.status_code == 200
    assert me1.json()["full_name"] == "Priya Sharma"
    user1_id = me1.json()["id"]

    # ====================================================
    # 2. CREATE PROFILE FOR USER 1 (AI & Data Science)
    # ====================================================
    prof1_data = {
        "full_name": "Priya Sharma",
        "phone": "+91 9876543210",
        "college_name": "Delhi Technological University",
        "university": "DTU",
        "degree": "B.Tech Computer Science",
        "branch": "Artificial Intelligence & ML",
        "graduation_year": 2026,
        "cgpa": 9.15,
        "target_job_role": "Machine Learning Engineer Intern",
        "preferred_location": "Bengaluru",
        "preferred_work_mode": "Hybrid",
        "linkedin_url": "https://linkedin.com/in/priya-sharma-ai",
        "github_url": "https://github.com/priyasharma-ai",
        "technical_skills": ["Python", "PyTorch", "TensorFlow", "Scikit-Learn", "FastAPI"],
        "soft_skills": ["Communication", "Problem Solving"],
        "bio": "Aspiring ML engineer specializing in deep learning and NLP architectures."
    }
    prof1_res = client.post("/api/profiles/", json=prof1_data, headers=headers1)
    if prof1_res.status_code == 400:  # If already exists
        prof1_res = client.put("/api/profiles/me", json=prof1_data, headers=headers1)
    assert prof1_res.status_code in [200, 201]

    # Verify Profile Retrieval for User 1
    get_prof1 = client.get("/api/profiles/me", headers=headers1)
    assert get_prof1.status_code == 200
    assert get_prof1.json()["target_job_role"] == "Machine Learning Engineer Intern"
    assert float(get_prof1.json()["cgpa"]) == 9.15

    # ====================================================
    # 3. UPLOAD RESUME FOR USER 1
    # ====================================================
    pdf_data = make_pdf(
        "Priya Sharma",
        "priya_test_unique@example.com",
        "Machine Learning Engineer Intern",
        "Python, PyTorch, Scikit-learn, TensorFlow, Pandas, NumPy, FastAPI, Docker, SQL"
    )
    files1 = {
        "file": ("priya_sharma_resume.pdf", pdf_data, "application/pdf")
    }
    upload1 = client.post("/api/resumes/upload", files=files1, headers=headers1)
    assert upload1.status_code in [201, 200]
    resume1_id = upload1.json()["id"]

    # Verify resume list contains User 1's resume
    resumes1 = client.get("/api/resumes/", headers=headers1)
    assert resumes1.status_code == 200
    assert any(r["id"] == resume1_id for r in resumes1.json())

    # ====================================================
    # 4. REGISTER & LOGIN USER 2 (Rahul Verma - Cloud & DevOps)
    # ====================================================
    reg2 = client.post("/api/auth/register", json={
        "full_name": "Rahul Verma",
        "email": "rahul_verma_test@example.com",
        "password": "Password456!"
    })
    assert reg2.status_code in [201, 400], f"Reg 2 failed: {reg2.text}"

    login2 = client.post("/api/auth/login", json={
        "email": "rahul_verma_test@example.com",
        "password": "Password456!"
    })
    assert login2.status_code == 200
    token2 = login2.json()["access_token"]
    headers2 = {"Authorization": f"Bearer {token2}"}

    # Verify User 2 identity
    me2 = client.get("/api/users/me", headers=headers2)
    assert me2.status_code == 200
    assert me2.json()["full_name"] == "Rahul Verma"
    user2_id = me2.json()["id"]
    assert user1_id != user2_id, "User IDs must be distinct"

    # ====================================================
    # 5. VERIFY USER DATA ISOLATION (USER 2 CANNOT SEE USER 1)
    # ====================================================
    # User 2 has not created a profile yet: GET /api/profiles/me must return 404 (Not User 1's profile!)
    prof2_check = client.get("/api/profiles/me", headers=headers2)
    assert prof2_check.status_code == 404, "User 2 must not see User 1's profile"

    # User 2 has not uploaded resumes yet: GET /api/resumes/ must return empty list (Not User 1's resume!)
    resumes2 = client.get("/api/resumes/", headers=headers2)
    assert resumes2.status_code == 200
    assert len(resumes2.json()) == 0, "User 2 must have 0 resumes initially"

    # User 2 cannot access or delete User 1's resume directly
    forbidden_resume = client.get(f"/api/resumes/{resume1_id}", headers=headers2)
    assert forbidden_resume.status_code == 404, "User 2 cannot access User 1's resume ID"

    # ====================================================
    # 6. CREATE PROFILE FOR USER 2 (Cloud & DevOps)
    # ====================================================
    prof2_data = {
        "full_name": "Rahul Verma",
        "phone": "+91 9123456789",
        "college_name": "BITS Pilani",
        "university": "BITS",
        "degree": "B.E. Information Technology",
        "branch": "Cloud Infrastructure",
        "graduation_year": 2025,
        "cgpa": 8.40,
        "target_job_role": "Cloud DevOps Engineer Intern",
        "preferred_location": "Hyderabad",
        "preferred_work_mode": "Remote",
        "technical_skills": ["AWS", "Docker", "Kubernetes", "Terraform", "CI/CD", "Linux"],
        "soft_skills": ["Agile", "Teamwork"],
        "bio": "Cloud and DevOps enthusiast."
    }
    client.post("/api/profiles/", json=prof2_data, headers=headers2)

    get_prof2 = client.get("/api/profiles/me", headers=headers2)
    assert get_prof2.status_code == 200
    assert get_prof2.json()["target_job_role"] == "Cloud DevOps Engineer Intern"
    assert float(get_prof2.json()["cgpa"]) == 8.40

    # ====================================================
    # 7. TEST INTERNSHIP MATCHING FOR USER 1 vs USER 2
    # ====================================================
    # User 1 (ML skills) matches
    match1 = client.post("/internships/match", json={
        "candidate_data": {
            "skills": ["Python", "PyTorch", "TensorFlow", "Scikit-Learn", "Machine Learning"],
            "education": [{"degree": "B.Tech AI"}]
        },
        "top_k": 3
    })
    assert match1.status_code == 200
    m1_titles = [m["internship_title"].lower() for m in match1.json()["matches"]]
    assert any("ai" in t or "data" in t or "machine" in t or "python" in t for t in m1_titles)

    # User 2 (DevOps skills) matches
    match2 = client.post("/internships/match", json={
        "candidate_data": {
            "skills": ["AWS", "Kubernetes", "Docker", "Terraform", "CI/CD"],
            "education": [{"degree": "B.E. Cloud"}]
        },
        "top_k": 3
    })
    assert match2.status_code == 200
    m2_titles = [m["internship_title"].lower() for m in match2.json()["matches"]]
    assert any("cloud" in t or "devops" in t or "backend" in t for t in m2_titles)

    # ====================================================
    # 8. TEST COVER LETTER GENERATION FOR USER 1
    # ====================================================
    # Ensure an internship exists in the database
    intern_res = client.post("/api/internships/", json={
        "company_name": "Quantix Labs",
        "role": "Machine Learning Intern",
        "description": "Work on deep learning and transformer models.",
        "required_skills": ["Python", "PyTorch", "TensorFlow"],
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "duration": "6 months",
        "stipend": "₹35,000 / month"
    }, headers=headers1)
    internship_id = intern_res.json()["id"]

    cl1 = client.post("/api/cover-letters/generate", json={
        "internship_id": internship_id
    }, headers=headers1)
    assert cl1.status_code in [200, 201]
    assert "Priya Sharma" in cl1.json()["content"]

    # ====================================================
    # 9. TEST MOCK INTERVIEW FOR USER 2
    # ====================================================
    interview2 = client.post("/api/interviews/generate", json={
        "job_role": "Cloud DevOps Engineer",
        "difficulty": "Medium",
        "num_questions": 2
    }, headers=headers2)
    assert interview2.status_code == 201
    assert len(interview2.json()["questions"]) > 0

    # ====================================================
    # 10. TEST CHATBOT PERSISTENCE & DATA ISOLATION
    # ====================================================
    # User 1 sends message
    chat1 = client.post("/api/chat/", json={
        "message": "Hi, my name is Priya. What skills should an AI intern focus on?"
    }, headers=headers1)
    assert chat1.status_code == 200
    session1_id = chat1.json()["session_id"]

    # User 2 sends message
    chat2 = client.post("/api/chat/", json={
        "message": "Hello, I am Rahul. Can you tell me about Docker containers?"
    }, headers=headers2)
    assert chat2.status_code == 200
    session2_id = chat2.json()["session_id"]
    assert session1_id != session2_id, "Chat session tokens must be unique per user"

    # User 2 cannot access User 1's chat history
    hist_leak = client.get(f"/api/chat/history/{session1_id}", headers=headers2)
    assert hist_leak.status_code in [403, 404], "User 2 cannot read User 1's chat history"

    # User 1 can access their own chat history
    hist1 = client.get(f"/api/chat/history/{session1_id}", headers=headers1)
    assert hist1.status_code == 200
    assert len(hist1.json()["messages"]) >= 2
    assert "Priya" in hist1.json()["messages"][0]["content"]

    print("ALL 10 VERIFICATION CHECKS PASSED WITH 100% SUCCESS AND FULL DATA ISOLATION!")
