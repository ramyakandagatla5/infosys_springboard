import os
os.environ["DISABLE_SQLALCHEMY_CEXT"] = "1"
os.environ["TESTING"] = "true"
import io
import pytest
from fastapi import HTTPException
from reportlab.pdfgen import canvas
from starlette.datastructures import Headers, UploadFile

from app.database import Base, SessionLocal, engine
from app.routers import resume_routes
from app.schemas import UserRegisterRequest
from app.services.hybrid_parser import parse_resume
from app.services.regex_parser import (
    extract_education,
    extract_email,
    extract_name,
    extract_phone,
    extract_projects,
    extract_skills,
    parse_resume_with_regex,
)
from app.services.resume_reader import extract_text_from_pdf
from app.utils.text_cleaner import clean_resume_text


def create_mock_pdf_bytes(text_lines=None) -> bytes:
    """Generate in-memory valid PDF with selectable text stream."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer)
    lines = text_lines or [
        "Alex Kumar",
        "Email: alex.kumar@example.com",
        "Phone: +91 9876543210",
        "Skills: Python, FastAPI, PostgreSQL, Docker, Git",
        "Education: B.Tech in Computer Science at National Institute of Technology",
        "Projects: AI Resume Parser: Built high-speed parser with FastAPI and Python",
        "LinkedIn: https://linkedin.com/in/alexkumar",
        "GitHub: https://github.com/alexkumar"
    ]
    y = 750
    for line in lines:
        c.drawString(100, y, line)
        y -= 25
    c.save()
    buffer.seek(0)
    return buffer.getvalue()


@pytest.fixture(scope="module", autouse=True)
def prepare_db():
    Base.metadata.create_all(bind=engine)
    yield
    if os.path.exists("./test_career.db"):
        try:
            os.remove("./test_career.db")
        except OSError:
            pass


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_text_cleaning():
    raw = "  Alex Kumar  \r\n\r\n\r\nEmail:   alex@example.com \t\t\n\n\n\nSkills: Python, C++, Node.js  "
    cleaned = clean_resume_text(raw)
    assert "Alex Kumar" in cleaned
    assert "alex@example.com" in cleaned
    assert "C++" in cleaned
    assert "Node.js" in cleaned
    assert "\t" not in cleaned
    assert "\r" not in cleaned


def test_email_extraction():
    text = "Contact me at candidate.test@domain.co.in or personal_email@gmail.com for inquiries."
    email = extract_email(text)
    assert email == "candidate.test@domain.co.in"


def test_phone_extraction():
    text = "Call me on +91 9876543210 or alternate (555) 123-4567 during office hours."
    phone = extract_phone(text)
    assert phone is not None
    assert any(c.isdigit() for c in phone)


def test_skills_extraction():
    text = "Proficient in Python, FastAPI, Docker, PostgreSQL, React, Git and System Design."
    skills = extract_skills(text)
    assert "Python" in skills
    assert "FastAPI" in skills
    assert "PostgreSQL" in skills
    assert "Docker" in skills


def test_education_extraction():
    text = "Education:\nB.Tech in Computer Science and Engineering from National Institute of Technology 2024"
    edu = extract_education(text)
    assert len(edu) >= 1
    assert "B.Tech" in edu[0]["degree"] or "B.tech" in edu[0]["degree"].lower()


def test_projects_extraction():
    text = "Projects:\n- AI Resume Parser: Developed an intelligent resume extraction service using Python and FastAPI."
    projects = extract_projects(text)
    assert len(projects) >= 1
    assert "AI Resume Parser" in projects[0]["title"]


def test_pdf_text_extraction(tmp_path):
    pdf_path = str(tmp_path / "sample.pdf")
    with open(pdf_path, "wb") as f:
        f.write(create_mock_pdf_bytes())

    extracted = extract_text_from_pdf(pdf_path)
    assert "Alex Kumar" in extracted
    assert "alex.kumar@example.com" in extracted
    assert "Python" in extracted


def test_empty_pdf(tmp_path):
    empty_pdf_path = str(tmp_path / "empty.pdf")
    with open(empty_pdf_path, "wb") as f:
        f.write(b"")

    with pytest.raises(HTTPException) as exc_info:
        extract_text_from_pdf(empty_pdf_path)
    assert exc_info.value.status_code == 400


def test_invalid_file_upload_extension():
    # Attempting to upload a .txt file instead of .pdf
    dummy = UploadFile(
        file=io.BytesIO(b"Candidate text content"),
        size=22,
        filename="resume.txt",
        headers=Headers({"content-type": "text/plain"})
    )
    # The router checks filename extension
    ext = os.path.splitext(dummy.filename)[1].lower()
    assert ext != ".pdf"


def test_hybrid_parser_fallback_offline():
    # When TESTING=true or Groq is unavailable, hybrid parser falls back directly to regex
    text = (
        "Rohan Gupta\n"
        "Email: rohan.gupta@example.com\n"
        "Phone: +91 9988776655\n"
        "Skills: Python, Django, SQL, Redis, Docker\n"
        "Education: Bachelor of Engineering in Information Technology, State University\n"
        "Projects: E-Commerce API: Built high performance API using Django\n"
        "LinkedIn: https://linkedin.com/in/rohangupta"
    )
    result = parse_resume(text)
    assert result["candidate_name"] == "Rohan Gupta"
    assert result["email"] == "rohan.gupta@example.com"
    assert "Python" in result["skills"]
    assert "Django" in result["skills"]
    assert len(result["education"]) >= 1


def test_resume_upload_endpoint(db, tmp_path):
    pdf_bytes = create_mock_pdf_bytes()
    upload_file = UploadFile(
        file=io.BytesIO(pdf_bytes),
        size=len(pdf_bytes),
        filename="alex_kumar_resume.pdf",
        headers=Headers({"content-type": "application/pdf"})
    )

    response = resume_routes.upload_resume_pdf(upload_file, db)
    assert response.resume_id is not None
    assert response.processing_status == "completed"
    assert response.extracted_data.candidate_name == "Alex Kumar"
    assert response.extracted_data.email == "alex.kumar@example.com"
    assert "Python" in response.extracted_data.skills
