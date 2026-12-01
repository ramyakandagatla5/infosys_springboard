import io
import os
import docx
import pytest
from fastapi import HTTPException
from reportlab.pdfgen import canvas
from starlette.datastructures import Headers, UploadFile

from app.dependencies import get_current_user
from app.routers import auth, internships, interviews, profiles, resumes, users
from app.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    InternshipCreate,
    InterviewAnswerRequest,
    InterviewGenerateRequest,
    ProfileCreate,
    ProfileUpdate,
    ResetPasswordRequest,
    UserLoginRequest,
    UserRegisterRequest,
)
from app.services.ai_service import parse_resume_with_ai
from app.services.resume_parser import (
    extract_text_from_docx,
    extract_text_from_pdf,
    process_and_save_resume,
)
from app.utils.validators import validate_file_size, validate_resume_file


def create_sample_pdf_bytes() -> bytes:
    """Generate in-memory valid PDF with selectable text."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer)
    c.drawString(100, 750, "Jane Doe")
    c.drawString(100, 730, "Email: jane.doe@example.com")
    c.drawString(100, 710, "Phone: +1-555-0199")
    c.drawString(100, 690, "Technical Skills: Python, FastAPI, PostgreSQL, Docker, Git")
    c.drawString(100, 670, "Soft Skills: Communication, Problem Solving, Teamwork")
    c.drawString(100, 650, "Education: B.S. in Computer Science, Tech University, 2024")
    c.drawString(100, 630, "Experience: Backend Intern at Tech Corp building REST APIs with Python")
    c.save()
    buffer.seek(0)
    return buffer.getvalue()


def create_sample_docx_bytes() -> bytes:
    """Generate in-memory valid DOCX document."""
    buffer = io.BytesIO()
    doc = docx.Document()
    doc.add_heading("John Smith", 0)
    doc.add_paragraph("Email: john.smith@example.com")
    doc.add_paragraph("Phone: +1-555-0144")
    doc.add_paragraph("Technical Skills: React, TypeScript, JavaScript, Python, Tailwind")
    doc.add_paragraph("Soft Skills: Leadership, Adaptability")
    doc.add_paragraph("Experience: Frontend Engineering Intern at WebStudio")
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


# -------------------------------------------------------------
# 1. User Registration & Duplicate Email Validation
# -------------------------------------------------------------
def test_user_registration(db_session):
    payload = UserRegisterRequest(
        full_name="Alice Wonderland",
        email="alice@example.com",
        password="SecurePassword123!"
    )
    user = auth.register(payload, db_session)
    assert user.id is not None
    assert user.email == "alice@example.com"
    assert user.full_name == "Alice Wonderland"
    assert user.hashed_password != "SecurePassword123!"


def test_duplicate_email_registration(db_session):
    payload = UserRegisterRequest(
        full_name="Bob Builder",
        email="bob@example.com",
        password="Password123!"
    )
    auth.register(payload, db_session)

    # Duplicate registration must raise HTTP 400
    with pytest.raises(HTTPException) as exc_info:
        auth.register(payload, db_session)
    assert exc_info.value.status_code == 400
    assert "already exists" in exc_info.value.detail


# -------------------------------------------------------------
# 2. Login (Success & Failure)
# -------------------------------------------------------------
def test_login_success(db_session):
    reg = UserRegisterRequest(
        full_name="User Login Test",
        email="login.test@example.com",
        password="CorrectPassword123!"
    )
    auth.register(reg, db_session)

    token_resp = auth.login(
        UserLoginRequest(email="login.test@example.com", password="CorrectPassword123!"),
        db_session
    )
    assert token_resp.access_token is not None
    assert token_resp.token_type == "bearer"


def test_login_failure(db_session):
    reg = UserRegisterRequest(
        full_name="User Login Fail",
        email="login.fail@example.com",
        password="CorrectPassword123!"
    )
    auth.register(reg, db_session)

    with pytest.raises(HTTPException) as exc_info:
        auth.login(
            UserLoginRequest(email="login.fail@example.com", password="WrongPassword!"),
            db_session
        )
    assert exc_info.value.status_code == 401
    assert "Invalid email or password" in exc_info.value.detail


# -------------------------------------------------------------
# 3. Accessing Protected APIs (Unauthorized vs Authorized)
# -------------------------------------------------------------
def test_accessing_protected_apis_without_token(db_session):
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(token="invalid_or_missing_token", db=db_session)
    assert exc_info.value.status_code == 401


def test_accessing_protected_apis_with_valid_token(db_session):
    reg = UserRegisterRequest(
        full_name="Protected User",
        email="protected@example.com",
        password="Password123!"
    )
    user = auth.register(reg, db_session)
    token_resp = auth.login(
        UserLoginRequest(email="protected@example.com", password="Password123!"),
        db_session
    )
    authenticated_user = get_current_user(token=token_resp.access_token, db=db_session)
    assert authenticated_user.id == user.id
    assert authenticated_user.email == user.email


# -------------------------------------------------------------
# 4. Logout & Token Invalidation
# -------------------------------------------------------------
def test_logout_and_token_invalidation(db_session):
    reg = UserRegisterRequest(
        full_name="Logout User",
        email="logout.user@example.com",
        password="Password123!"
    )
    user = auth.register(reg, db_session)
    token_resp = auth.login(
        UserLoginRequest(email="logout.user@example.com", password="Password123!"),
        db_session
    )
    token = token_resp.access_token

    # Verify token works before logout
    user_before = get_current_user(token=token, db=db_session)
    assert user_before.id == user.id

    # Call logout
    auth.logout(current_user=user, token=token, db=db_session)

    # Calling with revoked token must raise 401
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(token=token, db=db_session)
    assert exc_info.value.status_code == 401
    assert "revoked" in exc_info.value.detail.lower()


# -------------------------------------------------------------
# 5. Forgot Password & Reset Password
# -------------------------------------------------------------
def test_forgot_and_reset_password(db_session):
    email = "david@example.com"
    auth.register(
        UserRegisterRequest(full_name="David Bowie", email=email, password="OldPassword123!"),
        db_session
    )

    # Request reset token
    forgot_resp = auth.forgot_password(ForgotPasswordRequest(email=email), db_session)
    assert forgot_resp.reset_token is not None
    token = forgot_resp.reset_token

    # Reset password
    new_password = "NewSecurePassword456!"
    reset_resp = auth.reset_password(
        ResetPasswordRequest(token=token, new_password=new_password),
        db_session
    )
    assert "reset successfully" in reset_resp.message

    # Login with new password must succeed
    new_login = auth.login(UserLoginRequest(email=email, password=new_password), db_session)
    assert new_login.access_token is not None

    # Login with old password must fail
    with pytest.raises(HTTPException) as exc_info:
        auth.login(UserLoginRequest(email=email, password="OldPassword123!"), db_session)
    assert exc_info.value.status_code == 401


# -------------------------------------------------------------
# 6. User Profile (Create & Update)
# -------------------------------------------------------------
def test_profile_creation_and_update(db_session):
    reg = UserRegisterRequest(
        full_name="Profile User",
        email="profile.user@example.com",
        password="Password123!"
    )
    user = auth.register(reg, db_session)

    # Create profile
    prof_in = ProfileCreate(
        phone="+1-555-123-4567",
        education="Bachelor of Computer Science",
        university="State University",
        graduation_year=2025,
        technical_skills=["Python", "FastAPI", "PostgreSQL"],
        soft_skills=["Communication", "Teamwork"],
        linkedin_url="https://linkedin.com/in/testuser"
    )
    created_profile = profiles.create_profile(prof_in, user, db_session)
    assert created_profile.user_id == user.id
    assert created_profile.university == "State University"
    assert "Python" in created_profile.technical_skills

    # Fetch profile
    fetched_profile = profiles.get_my_profile(user, db_session)
    assert fetched_profile.phone == "+1-555-123-4567"

    # Update profile
    update_in = ProfileUpdate(
        phone="+1-555-999-8888",
        graduation_year=2026
    )
    updated_profile = profiles.update_my_profile(update_in, user, db_session)
    assert updated_profile.phone == "+1-555-999-8888"
    assert updated_profile.graduation_year == 2026


# -------------------------------------------------------------
# 7. PDF Resume Upload & Parsing
# -------------------------------------------------------------
def test_pdf_resume_upload(db_session):
    pdf_bytes = create_sample_pdf_bytes()
    temp_pdf_path = "temp_test_resume.pdf"
    with open(temp_pdf_path, "wb") as f:
        f.write(pdf_bytes)

    extracted_text = extract_text_from_pdf(temp_pdf_path)
    assert "Jane Doe" in extracted_text
    assert "Python" in extracted_text

    parsed_data = parse_resume_with_ai(extracted_text)
    assert "technical_skills" in parsed_data
    assert any("python" in s.lower() for s in parsed_data["technical_skills"])

    if os.path.exists(temp_pdf_path):
        os.remove(temp_pdf_path)


# -------------------------------------------------------------
# 8. DOCX Resume Upload & Parsing
# -------------------------------------------------------------
def test_docx_resume_upload(db_session):
    docx_bytes = create_sample_docx_bytes()
    temp_docx_path = "temp_test_resume.docx"
    with open(temp_docx_path, "wb") as f:
        f.write(docx_bytes)

    extracted_text = extract_text_from_docx(temp_docx_path)
    assert "John Smith" in extracted_text
    assert "React" in extracted_text

    parsed_data = parse_resume_with_ai(extracted_text)
    assert "technical_skills" in parsed_data
    assert any("react" in s.lower() for s in parsed_data["technical_skills"])

    if os.path.exists(temp_docx_path):
        os.remove(temp_docx_path)


# -------------------------------------------------------------
# 9. Invalid File Upload
# -------------------------------------------------------------
def test_invalid_file_upload():
    # Test invalid extension
    dummy_file = UploadFile(
        file=io.BytesIO(b"malicious script"),
        size=16,
        filename="hack.sh",
        headers=Headers({"content-type": "text/x-shellscript"})
    )
    with pytest.raises(HTTPException) as exc_info:
        validate_resume_file(dummy_file)
    assert exc_info.value.status_code == 400
    assert "Unsupported file format" in exc_info.value.detail

    # Test file size limit validation
    oversized_bytes = b"x" * (11 * 1024 * 1024)  # 11MB exceeds 10MB limit
    with pytest.raises(HTTPException) as size_exc:
        validate_file_size(oversized_bytes)
    assert size_exc.value.status_code == 413


# -------------------------------------------------------------
# 10. Internship Matching & Recommendations
# -------------------------------------------------------------
def test_internship_matching(db_session):
    reg = UserRegisterRequest(
        full_name="Intern Candidate",
        email="candidate@example.com",
        password="Password123!"
    )
    user = auth.register(reg, db_session)

    # Set candidate skills in profile
    profiles.create_profile(
        ProfileCreate(technical_skills=["Python", "FastAPI", "SQLAlchemy"]),
        user,
        db_session
    )

    # Create internship
    internship_in = InternshipCreate(
        company_name="InnovateTech",
        role="Backend Engineer Intern",
        description="Develop scalable cloud APIs using FastAPI and PostgreSQL",
        required_skills=["Python", "FastAPI", "PostgreSQL", "Docker"]
    )
    created_intern = internships.create_internship(internship_in, user, db_session)
    assert created_intern.id is not None

    # Get recommendations
    recs = internships.get_recommendations(user, db_session)
    assert len(recs) >= 1
    top_match = recs[0]
    assert top_match.match_score == 50.0  # 2 of 4 skills matched
    assert "Python" in top_match.matching_skills
    assert "FastAPI" in top_match.matching_skills
    assert "Docker" in top_match.missing_skills
    assert top_match.recommendation != ""


# -------------------------------------------------------------
# 11. Interview Question Generation
# -------------------------------------------------------------
def test_interview_question_generation(db_session):
    reg = UserRegisterRequest(
        full_name="Interview Candidate",
        email="interview.user@example.com",
        password="Password123!"
    )
    user = auth.register(reg, db_session)

    gen_req = InterviewGenerateRequest(
        job_role="Python Backend Developer",
        difficulty="Medium",
        question_count=3
    )
    session = interviews.generate_questions(gen_req, user, db_session)
    assert session.id is not None
    assert session.job_role == "Python Backend Developer"
    assert len(session.questions) == 3
    assert "question" in session.questions[0]


# -------------------------------------------------------------
# 12. Interview Answer Evaluation
# -------------------------------------------------------------
def test_interview_answer_evaluation(db_session):
    reg = UserRegisterRequest(
        full_name="Answer Candidate",
        email="answer.user@example.com",
        password="Password123!"
    )
    user = auth.register(reg, db_session)

    gen_req = InterviewGenerateRequest(
        job_role="Data Engineer",
        difficulty="Hard",
        question_count=2
    )
    session = interviews.generate_questions(gen_req, user, db_session)

    # Submit answer
    question_text = session.questions[0]["question"]
    candidate_answer = (
        "In my previous project, I designed an ETL pipeline using Python and Kafka. "
        "I ensured idempotency with unique database constraints and monitored latency with Prometheus."
    )
    ans_record = interviews.submit_answer(
        session.id,
        InterviewAnswerRequest(question=question_text, answer=candidate_answer),
        user,
        db_session
    )
    assert ans_record.score >= 0.0
    assert ans_record.score <= 10.0
    assert "ai_feedback" in ans_record.__dict__ or ans_record.ai_feedback is not None

    # Check overall session feedback
    feedback_summary = interviews.get_session_feedback(session.id, user, db_session)
    assert feedback_summary.session_id == session.id
    assert feedback_summary.answered_questions == 1
    assert feedback_summary.average_score > 0.0
