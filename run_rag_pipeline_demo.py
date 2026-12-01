"""
AI Career Companion - Assignment 2: RAG-based Internship Matching System Demo
=============================================================================
This script demonstrates the complete RAG pipeline:
1. Candidate Resume Preparation & Preprocessing (PII sanitized)
2. Internship Dataset loading (32 synthetic listings)
3. Dense vector embeddings (SentenceTransformers 384-d)
4. Vector Database querying (ChromaDB persistent collection)
5. Semantic similarity ranking & threshold categorization
6. Groq LLM-powered match explanation & skill gap analysis
7. 10 Comprehensive Candidate Test Scenarios
"""

import json
import os
import sys

# Ensure project root is in python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Disable SQLAlchemy Cython extension for Windows compatibility
os.environ["DISABLE_SQLALCHEMY_CEXT"] = "1"
os.environ["TESTING"] = "true"

from app.services.embedding_service import EMBEDDING_DIM, generate_embedding
from app.services.internship_matcher import match_internships
from app.services.match_explainer import explain_match
from app.services.resume_preprocessor import candidate_to_text, prepare_candidate_data
from app.services.vector_store import (
    add_internships_to_vector_db,
    get_collection_count,
    search_similar_internships,
)

TEST_CANDIDATES = [
    {
        "scenario": "Scenario 1: Python Backend (Skill & Microservice Matching)",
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
        "scenario": "Scenario 2: AI / ML Research (Education & Computer Vision Matching)",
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
        "scenario": "Scenario 3: Data Science & Analytics (Statistical & EDA Matching)",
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
        "scenario": "Scenario 4: High-Performance Backend (Experience-based Matching)",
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
        "scenario": "Scenario 5: Generative AI & LLMs (RAG & LangChain Matching)",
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
        "scenario": "Scenario 6: Java Microservices (OOP & Enterprise Framework Matching)",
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
        "scenario": "Scenario 7: Modern Frontend Development (React & Design Systems)",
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
        "scenario": "Scenario 8: Cloud Infrastructure & DevOps (IaC & Terraform)",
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
        "scenario": "Scenario 9: Cybersecurity & Penetration Testing (OWASP & Network Security)",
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
        "scenario": "Scenario 10: Multi-Skill Versatile Engineer (Full-Stack + Cloud + ML)",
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


def run_pipeline():
    print("=" * 78)
    print("AI CAREER COMPANION - ASSIGNMENT 2: RAG INTERNSHIP MATCHING PIPELINE")
    print("=" * 78)

    # 1. Load Internship Dataset
    dataset_file = os.path.join("data", "internships.json")
    with open(dataset_file, "r", encoding="utf-8") as f:
        internships = json.load(f)
    print(f"\n[Step 1] Loaded {len(internships)} synthetic internships from {dataset_file}")

    # 2. Vector DB population
    print(f"[Step 2] Indexing internships in ChromaDB vector store...")
    add_internships_to_vector_db(internships)
    count = get_collection_count()
    print(f"[Step 2] Vector DB ready: {count} listings indexed (Embeddings Dim: {EMBEDDING_DIM}-d)")

    # 3. Run all 10 Test Cases
    print(f"\n[Step 3] Evaluating 10 Candidate Scenarios with Dense Semantic Retrieval & LLM Explainer:")
    print("-" * 78)

    evaluation_summary = []

    for idx, test_case in enumerate(TEST_CANDIDATES, start=1):
        scenario_name = test_case["scenario"]
        candidate = test_case["candidate"]
        print(f"\n>>> [{idx}/10] {scenario_name}")
        print(f"    Candidate: {candidate['candidate_name']} ({', '.join(candidate['skills'][:4])}...)")

        # Semantic Matching
        results = match_internships(candidate, top_k=3)
        top_match = results["matches"][0]
        score = top_match["similarity_score"]
        pct = round(score * 100, 1)
        category = "High Match" if score >= 0.65 else ("Medium Match" if score >= 0.45 else "Low Match")

        # LLM Match Explainer
        explanation = explain_match(candidate, top_match)

        print(f"    Top Match:  {top_match['internship_title']} at {top_match['company_name']}")
        print(f"    Similarity: {pct:.1f}% ({category})")
        print(f"    Matching Skills: {', '.join(explanation['matching_skills'])}")
        print(f"    Missing Skills:  {', '.join(explanation['missing_skills']) if explanation['missing_skills'] else 'None'}")
        print(f"    Summary:    {explanation['match_summary']}")

        evaluation_summary.append({
            "test_case": idx,
            "scenario": scenario_name,
            "candidate_name": candidate["candidate_name"],
            "top_match_title": top_match["internship_title"],
            "company_name": top_match["company_name"],
            "similarity_score": score,
            "match_percentage": pct,
            "match_category": category,
            "matching_skills": explanation["matching_skills"],
            "missing_skills": explanation["missing_skills"],
            "advice": explanation["improvement_suggestions"]
        })

    # Save evaluation summary
    out_file = os.path.join("outputs", "rag_10_test_cases_evaluation.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(evaluation_summary, f, indent=2)

    print("\n" + "=" * 78)
    print(f"SUCCESS: All 10 candidate scenarios evaluated and saved to {out_file}!")
    print("=" * 78)


if __name__ == "__main__":
    run_pipeline()
