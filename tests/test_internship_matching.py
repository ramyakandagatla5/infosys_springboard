import json
import os
import pytest

os.environ["DISABLE_SQLALCHEMY_CEXT"] = "1"
os.environ["TESTING"] = "true"

from app.database import Base, SessionLocal, engine
from app.models import Resume
from app.routers import internship_routes
from app.services.internship_matcher import match_internships
from app.services.match_explainer import explain_match
from app.services.vector_store import (
    add_internships_to_vector_db,
    delete_and_rebuild_collection,
    get_collection_count,
)

CANDIDATE_PROFILES = [
    {
        "role_target": "Python Developer",
        "candidate": {
            "candidate_name": "Pooja Sharma",
            "skills": ["Python", "FastAPI", "SQL", "PostgreSQL", "Git", "Docker"],
            "education": [{"degree": "B.Tech", "branch": "Computer Science", "institution": "Delhi Technical University"}],
            "experience": [{"role": "Python Intern", "company": "DevStudio", "duration": "3 Months", "description": "Developed backend endpoints with FastAPI"}],
            "projects": [{"title": "FastAPI Microservices", "description": "High-throughput API with PostgreSQL", "technologies": ["Python", "FastAPI", "PostgreSQL"]}],
            "certifications": ["Python Institute PCAP"],
            "professional_summary": "Aspiring Python backend developer with hands-on FastAPI and relational database skills."
        }
    },
    {
        "role_target": "AI/ML Candidate",
        "candidate": {
            "candidate_name": "Arjun Patel",
            "skills": ["Python", "Machine Learning", "PyTorch", "NumPy", "Pandas", "Scikit-Learn", "Computer Vision"],
            "education": [{"degree": "M.Tech", "branch": "Artificial Intelligence", "institution": "IIT Madras"}],
            "experience": [],
            "projects": [{"title": "Image Classifier", "description": "ResNet image classification benchmark", "technologies": ["PyTorch", "OpenCV"]}],
            "certifications": ["DeepLearning.AI Machine Learning Specialization"],
            "professional_summary": "AI researcher specializing in deep learning backbones and computer vision."
        }
    },
    {
        "role_target": "Data Science Candidate",
        "candidate": {
            "candidate_name": "Neha Verma",
            "skills": ["Python", "Data Science", "Pandas", "NumPy", "SQL", "Scikit-Learn", "Data Visualization"],
            "education": [{"degree": "B.S.", "branch": "Statistics and Data Analytics", "institution": "Mumbai University"}],
            "experience": [],
            "projects": [{"title": "Customer Churn Prediction", "description": "EDA and logistic regression modeling", "technologies": ["Python", "Pandas", "Scikit-Learn"]}],
            "certifications": ["IBM Data Science Professional"],
            "professional_summary": "Data enthusiast with strong statistical analysis and exploratory data analysis skills."
        }
    },
    {
        "role_target": "Backend Developer",
        "candidate": {
            "candidate_name": "Karan Malhotra",
            "skills": ["Python", "FastAPI", "Django", "PostgreSQL", "Redis", "Microservices", "Docker"],
            "education": [{"degree": "B.E.", "branch": "Information Technology", "institution": "Pune Engineering College"}],
            "experience": [{"role": "Backend Engineering Trainee", "company": "CloudForge", "duration": "4 Months", "description": "Integrated Redis caching"}],
            "projects": [{"title": "Distributed Task Queue", "description": "Celery and Redis task queue", "technologies": ["Python", "Redis", "Docker"]}],
            "certifications": [],
            "professional_summary": "Backend specialist focused on high performance distributed microservice systems."
        }
    },
    {
        "role_target": "Java Developer",
        "candidate": {
            "candidate_name": "Siddharth Rao",
            "skills": ["Java", "Spring Boot", "SQL", "MySQL", "PostgreSQL", "Git", "Maven"],
            "education": [{"degree": "B.Tech", "branch": "Computer Science", "institution": "NIT Warangal"}],
            "experience": [],
            "projects": [{"title": "Banking Core API", "description": "REST service in Spring Boot with JPA Hibernate", "technologies": ["Java", "Spring Boot", "MySQL"]}],
            "certifications": ["Oracle Certified Professional Java SE"],
            "professional_summary": "Java backend developer with strong OOP foundations and Spring Boot microservice experience."
        }
    },
    {
        "role_target": "Generative AI Candidate",
        "candidate": {
            "candidate_name": "Ananya Sen",
            "skills": ["Python", "Generative AI", "Large Language Models", "LangChain", "Vector Database", "ChromaDB", "RAG"],
            "education": [{"degree": "B.Tech", "branch": "Computer Science & Engineering", "institution": "BITS Pilani"}],
            "experience": [],
            "projects": [{"title": "Enterprise RAG Assistant", "description": "Dense retrieval QA bot using ChromaDB and Groq", "technologies": ["Python", "LangChain", "ChromaDB"]}],
            "certifications": ["Coursera Generative AI with LLMs"],
            "professional_summary": "Passionate GenAI builder focused on RAG architectures, vector search, and LLM orchestration."
        }
    },
    {
        "role_target": "Frontend Developer",
        "candidate": {
            "candidate_name": "Divya Krishnan",
            "skills": ["React", "JavaScript", "TypeScript", "HTML", "CSS", "Tailwind", "Next.js"],
            "education": [{"degree": "B.Sc", "branch": "Computer Science", "institution": "Loyola College"}],
            "experience": [{"role": "Web Design Intern", "company": "PixelCraft", "duration": "3 Months", "description": "Responsive UI implementation"}],
            "projects": [{"title": "Interactive Analytics Dashboard", "description": "Modular web interface with Tailwind and React hooks", "technologies": ["React", "TypeScript", "Tailwind"]}],
            "certifications": [],
            "professional_summary": "Frontend developer focused on component accessibility, design systems, and responsive web apps."
        }
    },
    {
        "role_target": "Cloud Computing Candidate",
        "candidate": {
            "candidate_name": "Ravi Teja",
            "skills": ["AWS", "Linux", "Terraform", "Docker", "Bash", "Git"],
            "education": [{"degree": "B.Tech", "branch": "Information Technology", "institution": "Osmania University"}],
            "experience": [],
            "projects": [{"title": "Automated Cloud Provisioning", "description": "Multi-tier infrastructure with Terraform on AWS", "technologies": ["Terraform", "AWS", "Bash"]}],
            "certifications": ["AWS Certified Solutions Architect Associate"],
            "professional_summary": "Cloud enthusiast skilled in AWS infrastructure-as-code and Linux server configuration."
        }
    },
    {
        "role_target": "Cybersecurity Candidate",
        "candidate": {
            "candidate_name": "Vikram Singhania",
            "skills": ["Linux", "Network Security", "Python", "Bash", "Git", "OWASP", "Burp Suite"],
            "education": [{"degree": "B.Tech", "branch": "Cybersecurity and Forensics", "institution": "Amity University"}],
            "experience": [],
            "projects": [{"title": "Web Vulnerability Scanner", "description": "Python CLI auditing OWASP Top 10 flaws", "technologies": ["Python", "Linux", "Network Security"]}],
            "certifications": ["CompTIA Security+"],
            "professional_summary": "Security auditor with hands-on vulnerability analysis and penetration testing background."
        }
    },
    {
        "role_target": "Multiple-Skill Candidate",
        "candidate": {
            "candidate_name": "Aditya Roy",
            "skills": ["Python", "FastAPI", "React", "Docker", "PostgreSQL", "AWS", "CI/CD", "Machine Learning"],
            "education": [{"degree": "B.Tech", "branch": "Computer Science", "institution": "IIIT Hyderabad"}],
            "experience": [{"role": "Full Stack Intern", "company": "OmniTech", "duration": "6 Months", "description": "Full life-cycle deployment"}],
            "projects": [{"title": "Smart Career Companion", "description": "Full stack AI app with FastAPI, React, Docker, and PostgreSQL", "technologies": ["Python", "React", "PostgreSQL", "Docker"]}],
            "certifications": ["AWS Certified Developer"],
            "professional_summary": "Versatile engineer spanning full-stack web, cloud deployment, and applied machine learning."
        }
    }
]


@pytest.fixture(scope="module", autouse=True)
def setup_vector_environment():
    Base.metadata.create_all(bind=engine)
    # Load synthetic dataset
    with open("data/internships.json", "r", encoding="utf-8") as f:
        records = json.load(f)
    add_internships_to_vector_db(records)
    yield


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_vector_db_populated():
    count = get_collection_count()
    assert count >= 30, f"Expected at least 30 internships in vector DB, got {count}"


@pytest.mark.parametrize("persona", CANDIDATE_PROFILES, ids=[p["role_target"] for p in CANDIDATE_PROFILES])
def test_all_10_candidate_matching_scenarios(persona):
    cand = persona["candidate"]
    target_role = persona["role_target"]

    res = match_internships(cand, top_k=5)
    assert res["total_matches"] == 5
    assert res["candidate_name"] == cand["candidate_name"]

    matches = res["matches"]
    assert len(matches) == 5

    # Check top match structure
    top = matches[0]
    assert "internship_id" in top
    assert "internship_title" in top
    assert "company_name" in top
    assert "similarity_score" in top
    assert 0.0 <= top["similarity_score"] <= 1.0
    assert isinstance(top["required_skills"], list)

    # Check match explanation
    explanation = explain_match(cand, top)
    assert "match_summary" in explanation
    assert isinstance(explanation["matching_skills"], list)
    assert isinstance(explanation["missing_skills"], list)
    assert isinstance(explanation["improvement_suggestions"], list)


def test_connect_assignments_via_resume_id(db):
    # Create saved resume in database
    sample_data = {
        "candidate_name": "Test Connected Candidate",
        "email": "connected@test.com",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Git"],
        "education": [{"degree": "B.Tech", "institution": "State University"}],
        "projects": [{"title": "RAG Backend", "description": "Vector search engine"}]
    }
    resume = Resume(
        user_id=None,
        filename="connected_resume.pdf",
        file_path="uploads/dummy.pdf",
        file_type="pdf",
        extracted_text="Connected Candidate Resume",
        extracted_data=sample_data
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    # Call match by resume_id endpoint
    res = internship_routes.match_by_saved_resume_id(resume.id, top_k=5, db=db)
    assert res["resume_id"] == resume.id
    assert res["candidate_name"] == "Test Connected Candidate"
    assert len(res["matches"]) == 5
    assert res["matches"][0]["similarity_score"] > 0.0


def test_generate_results_report_json():
    all_results = []
    for p in CANDIDATE_PROFILES:
        cand = p["candidate"]
        target = p["role_target"]
        matching = match_internships(cand, top_k=5)
        top_match = matching["matches"][0]
        explanation = explain_match(cand, top_match)
        all_results.append({
            "target_persona": target,
            "candidate_name": cand["candidate_name"],
            "candidate_skills": cand["skills"],
            "top_matched_internship": top_match["internship_title"],
            "company_name": top_match["company_name"],
            "similarity_score": top_match["similarity_score"],
            "required_skills": top_match["required_skills"],
            "matching_skills": explanation["matching_skills"],
            "missing_skills": explanation["missing_skills"],
            "match_summary": explanation["match_summary"],
            "improvement_suggestions": explanation["improvement_suggestions"]
        })

    output_path = "outputs/internship_matching_results.json"
    os.makedirs("outputs", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2)

    assert os.path.exists(output_path)
    assert len(all_results) == 10

