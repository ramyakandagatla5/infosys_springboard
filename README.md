# 🚀 AI Career Companion Agent – Complete 4-Assignment Full-Stack System

A complete, production-grade, modular web application and AI companion platform built with **FastAPI**, **SQLAlchemy ORM**, **PostgreSQL**, **JWT Authentication (PyJWT + Passlib/Bcrypt)**, **Groq Cloud AI (LLaMA-3.3 70B)**, **SentenceTransformers**, **ChromaDB Vector Store**, and a **Tailwind CSS React SaaS Command Center Dashboard** matching the coordinator's presentation interface.

---

## 📌 Table of Contents
1. [Executive Summary & System Architecture](#1-executive-summary--system-architecture)
2. [Complete Requirements Traceability Matrix (All 4 Assignments)](#2-complete-requirements-traceability-matrix)
3. [Coordinator Dashboard UI Layout](#3-coordinator-dashboard-ui-layout)
4. [Data Flow Diagrams (Level 0 Context & Level 1 Decomposition)](#4-data-flow-diagrams-dfd)
5. [Database Design & Schema Specification](#5-database-design--schema-specification)
6. [Assignment 1: Database Design & Models](#6-assignment-1-database-design--models)
7. [Assignment 2: User Management, Profiles & Hybrid Resume Parsing](#7-assignment-2-user-management-profiles--hybrid-resume-parsing)
8. [Assignment 3: RAG-Based Internship Matching Pipeline](#8-assignment-3-rag-based-internship-matching-pipeline)
9. [Assignment 4: Cover Letter Generator & RAG Product Assistant](#9-assignment-4-cover-letter-generator--rag-product-assistant)
10. [REST API Reference (45 Endpoints)](#10-rest-api-reference)
11. [Configuration & Environment (.env)](#11-configuration--environment-env)
12. [Installation, Setup & Quickstart](#12-installation-setup--quickstart)
13. [Automated Verification & Test Suite](#13-automated-verification--test-suite)
14. [Coordinator Presentation & Demonstration Script](#14-coordinator-presentation--demonstration-script)

---

## 1. Executive Summary & System Architecture

The **AI Career Companion Agent** unifies four core milestones of the internship curriculum:

- **Assignment 1 (Database Models & DFD):** 16 relational models with strict 1:1 and 1:N cascades, indexes, unique constraints, and formal Level 0 & Level 1 Data Flow Diagrams.
- **Assignment 2 (User Management, Profiles & Resume Parsing):** Cryptographic JWT authentication, token denylist for logout, password reset with expiring tokens, full CRUD student academic profiles, and hybrid dual-engine resume parsing (Regex + Groq LLM) for both **PDF** and **DOCX** formats.
- **Assignment 3 (RAG Internship Matching):** 384-dimensional dense semantic vector retrieval via SentenceTransformers (`all-MiniLM-L6-v2`) and persistent ChromaDB vector store matching against 32 verified internships, with Groq LLM grounded match explanation and compatibility scoring across 10 candidate test cases.
- **Assignment 4 (Cover Letter & Conversational RAG Assistant):** Fact-grounded personalized cover letter generator, dynamic skill gap analysis with milestone learning roadmaps, AI mock interview simulator, and a conversational RAG product assistant with multi-turn session memory and zero hallucination.

```mermaid
flowchart TD
    Client["Student Web UI / Command Center / REST Clients"]
    
    subgraph "Assignment 2: Auth & Resumes"
        Auth["JWT Auth & Token Denylist"]
        Parser["PDF / DOCX Upload & Hybrid Parser<br/>(pypdf + python-docx + Regex + Groq)"]
    end

    subgraph "Assignment 1: Relational Persistence"
        DB[("PostgreSQL Database<br/>16 Tables & Cascading Relationships")]
    end

    subgraph "Assignment 3: RAG Semantic Retrieval"
        Sanitizer["Candidate Data Sanitizer (PII Excluded)"]
        Embedder["Sentence-Transformers (384-d Dense Vector)"]
        ChromaStore[("ChromaDB Vector Store<br/>32 Indexed Tech Internships")]
        Ranker["Cosine Similarity Ranking Engine"]
    end

    subgraph "Assignment 4: Cover Letters & Chatbot"
        CoverGen["Cover Letter Synthesizer (Groq LLM)"]
        SkillGap["Skill Gap Engine & Milestone Roadmaps"]
        MockInterview["Mock Interview Prep & Scoring"]
        RAGChatbot["RAG Product Assistant with Multi-Turn Memory"]
    end

    Client --> Auth
    Client --> Parser
    Auth --> DB
    Parser --> DB
    DB --> Sanitizer
    Sanitizer --> Embedder
    Embedder --> ChromaStore
    ChromaStore --> Ranker
    Ranker --> CoverGen
    Ranker --> SkillGap
    Client --> MockInterview
    Client --> RAGChatbot
    MockInterview --> DB
    RAGChatbot --> DB
```

---

## 2. Complete Requirements Traceability Matrix

| Req ID | Assignment & Feature | Implementation File(s) | Primary API Endpoint | Test Status |
|---|---|---|---|---|
| **A1-1** | SQLAlchemy models for all entities | `app/models.py` | ORM Layer | ✅ 100% Passed |
| **A1-2** | PostgreSQL connection with dev resilience | `app/database.py`, `.env` | `GET /health` | ✅ Passed |
| **A1-3** | Level 0 & Level 1 DFDs | `documentation/DFD_DATA_FLOW_DIAGRAMS.md` | Documentation | ✅ Verified |
| **A2-1** | User Registration & Unique Emails | `app/services/auth_service.py` | `POST /api/auth/register` | ✅ Passed (`test_user_registration`) |
| **A2-2** | JWT Login & Password Hashing | `app/utils/security.py` | `POST /api/auth/login` | ✅ Passed (`test_login_success`) |
| **A2-3** | Token Denylist / Secure Logout | `app/services/auth_service.py` | `POST /api/auth/logout` | ✅ Passed (`test_logout_and_token_invalidation`) |
| **A2-4** | Forgot & Reset Password with Token Expiry | `app/services/auth_service.py` | `POST /api/auth/forgot-password`, `reset-password` | ✅ Passed (`test_forgot_and_reset_password`) |
| **A2-5** | Change Password with Verification | `app/services/auth_service.py` | `POST /api/auth/change-password` | ✅ Passed |
| **A2-6** | User Profile CRUD & Academic Fields | `app/routers/profiles.py` | `POST /api/profiles/`, `GET /me`, `PUT /me`, `DELETE /me` | ✅ Passed (`test_profile_creation_and_update`, `test_profile_delete_api`) |
| **A2-7** | PDF & DOCX Resume Upload & Validation | `app/routers/resume_routes.py`, `resumes.py` | `POST /resume/upload`, `POST /api/resumes/upload` | ✅ Passed (`test_pdf_resume_upload`, `test_docx_resume_upload`) |
| **A2-8** | Hybrid Dual-Engine Parser (Regex + Groq) | `app/services/hybrid_parser.py` | `POST /resume/parse-text` | ✅ Passed (`test_hybrid_parser_fallback_offline`) |
| **A2-9** | Database Persistence of Extracted Data | `app/models.py` (`ParsedResume`) | `POST /resume/upload` | ✅ Passed (`test_resume_upload_endpoint`) |
| **A3-1** | Candidate Data Sanitization (No PII) | `app/services/resume_preprocessor.py` | RAG Pipeline | ✅ Passed |
| **A3-2** | 32 Curated Internships Dataset | `data/internships.json` | `GET /internships/` | ✅ Loaded & Verified |
| **A3-3** | 384-d Dense Embeddings | `app/services/embedding_service.py` | `POST /internships/load` | ✅ Passed |
| **A3-4** | Persistent ChromaDB Vector Store | `app/services/vector_store.py` | `GET /internships/vector-status` | ✅ Passed (`test_vector_db_populated`) |
| **A3-5** | Semantic Similarity & Hybrid Compatibility | `app/services/internship_matcher.py` | `POST /internships/match` | ✅ Passed (10 Candidate Scenarios) |
| **A3-6** | Connected Workflow via Resume ID | `app/routers/internship_routes.py` | `POST /internships/match/{resume_id}` | ✅ Passed (`test_connect_assignments_via_resume_id`) |
| **A3-7** | Groq LLM Match Explainer & Justification | `app/services/match_explainer.py` | `POST /internships/explain` | ✅ Passed |
| **A3-8** | 10 Candidate Test Cases Evaluation | `tests/test_internship_matching.py` | `outputs/rag_10_test_cases_evaluation.json` | ✅ 10/10 Passed |
| **A4-1** | Tailored Cover Letter Generator | `app/services/cover_letter_service.py` | `POST /api/cover-letters/generate` | ✅ Passed (`test_cover_letter_and_skill_gap_apis`) |
| **A4-2** | Cover Letter CRUD & Storage | `app/routers/cover_letter.py` | `GET /`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}` | ✅ Passed |
| **A4-3** | Dynamic Skill Gap Analysis & Roadmaps | `app/services/skill_gap_service.py` | `POST /api/skills/gap-analysis` | ✅ Passed (`test_cover_letter_and_skill_gap_apis`) |
| **A4-4** | AI Mock Interview Simulator & Scoring | `app/services/interview_service.py` | `POST /api/interviews/generate`, `evaluate` | ✅ Passed (`test_interview_question_generation`, `test_interview_answer_evaluation`) |
| **A4-5** | RAG Product Assistant with Conversational Memory | `app/services/chatbot_service.py` | `POST /api/chat/message`, `GET /sessions` | ✅ Passed (`test_ai_chatbot_and_memory`) |
| **UI**   | Full SaaS Command Center Frontend | `static/index.html` & `frontend/` | `GET /`, `GET /app` | ✅ Deployed & Live |

---

## 3. Coordinator Dashboard UI Layout

The frontend replicates the coordinator presentation screenshots:

1. **Dashboard (Command Center)**:
   - Deep indigo/purple gradient welcome banner with dynamic greetings and target role badge.
   - 4 Live Metric Cards: **Highest Match (%)**, **Skill Gap Analysis Status**, **Verified Skills Count**, **Interview Readiness**.
   - 8 Interactive Module Cards linking seamlessly across the entire workflow.
   - Floating "Ask AI" floating pill.
2. **Profile & Resumes (Module 1)**:
   - Full student academic form (College, University, Degree, Branch, CGPA, Target Role, Location, Work Mode, Portfolio links).
   - Multi-version resume upload panel (.pdf, .docx) with active resume indicator.
3. **Resume Parser & ATS Audit Studio (Module 2)**:
   - Candidate banner with avatar, contact badges, and calculated ATS Score gauge (0-100).
   - Metric pills: Extracted Skills, Active Status, Project Metrics, Roles Parsed.
   - 4 Interactive inspection tabs: *Structured Profile & Skills*, *ATS Audit & Optimization*, *Raw Extracted Text*, *JSON Schema View*.
4. **Internship Opportunities (Module 3)**:
   - "Opportunities AI Assistant" search query engine.
   - Domain filter pills: *All Domains (15)*, *Artificial Intelligence (3)*, *Cloud & DevOps (2)*, *Data Science*, etc.
   - Rich opportunity cards with stipend, duration, work mode, and skills tags.
5. **Job-Resume Matching & Compatibility Scoring (Module 4)**:
   - Dual-progress metrics: **Skills Compatibility (%)** and **Domain & Role Fit (%)**.
   - Color-coded skill boxes: Green (Matching Skills Possessed) and Peach (Skills to Learn / Bridge).
   - AI Compatibility Rationale box explaining why the candidate matches.
   - Action buttons: *Tailor Cover Letter*, *Apply*, *Analyze Skill Gap*, *Prepare Interview*.
6. **Skill Gap Analysis & Career Growth Engine (Module 5)**:
   - Popular industry career paths selector + custom role text analysis.
   - Visual breakdown of Existing Verified Skills vs Missing ATS Hiring Filters.
   - 4-Week Milestone Learning Roadmaps with curated practice project suggestions.
7. **Resume & CV Builder / Cover Letter Tailoring (Module 6)**:
   - AI-generated personalized cover letters tailored to specific company and role.
   - In-place editable letter content, one-click copy to clipboard, and instant `.txt` download.
8. **Interview Preparation (Module 7)**:
   - Generates realistic technical and behavioral interview questions for target roles.
   - Evaluates submitted answers with an AI score (0-10), personalized feedback, and ideal answers.
9. **AI Product Assistant Chatbot (Module 8)**:
   - Grounded RAG Assistant powered by Groq LLaMA-3.3 70B, Sentence-Transformers (384-d), and ChromaDB.
   - Grounded strictly in the official Product Knowledge Base (`documentation/PRODUCT_KNOWLEDGE_DOCUMENT.md`, `.pdf`, `.docx`).
   - Hybrid Search & Reranking (combining dense vector cosine similarity and stemmed lexical keyword matching).
   - Multi-turn conversation memory with pronoun resolution and PostgreSQL persistence.
   - Independent session management (create, list, retrieve history, and delete sessions).
   - Interactive UI with quick question chips, expandable source citation snippets, and session management.

---

## 4. Product Assistant Chatbot & RAG Pipeline Specification

The Product Assistant Chatbot implements a complete 8-stage RAG pipeline with dialogue memory:
1. **Document Ingestion:** Ingests the verified Product Knowledge Base (`documentation/PRODUCT_KNOWLEDGE_DOCUMENT.md`).
2. **Text Cleaning & Semantic Chunking:** Partitions text into 35+ semantic chunks with section and title metadata.
3. **Dense Embeddings:** Encodes each chunk into a 384-dimensional dense vector using `sentence-transformers/all-MiniLM-L6-v2`.
4. **Vector Storage:** Stores vectors in ChromaDB (`product_knowledge_collection`) with JSON+NumPy fallback persistence.
5. **Contextual Query Rewriting:** Resolves follow-up pronouns against recent PostgreSQL chat messages.
6. **Hybrid Search & Reranking:** Computes `0.55 * dense_sim + 0.45 * lexical_sim` to retrieve top grounded context chunks.
7. **Grounded Generation:** Sends user query, history, and retrieved context to Groq LPU (`llama-3.3-70b-versatile`).
8. **Persistence:** Saves user query and assistant reply (including context citations) in PostgreSQL `chat_messages`.

### Product Assistant Chatbot REST APIs

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/chat/` | Send message to assistant; executes RAG retrieval, dialogue memory, and stores to PostgreSQL. |
| `POST` | `/api/chat/sessions` | Explicitly creates a new chat session for authenticated user. |
| `GET` | `/api/chat/sessions` | Lists all chat sessions for the authenticated user, ordered by `updated_at`. |
| `GET` | `/api/chat/history/{session_id}` | Retrieves full message history and context citations for a session (strictly isolated). |
| `DELETE` | `/api/chat/history/{session_id}` | Deletes a single chat session and its messages. |
| `DELETE` | `/api/chat/history` | Clears all chat sessions and history for the authenticated user. |
| `POST` | `/api/chat/knowledge/reindex` | Admin endpoint to re-chunk and index the Product Knowledge Document. |
| `GET` | `/api/chat/knowledge/info` | Inspects indexed document chunk count and sample section titles. |

---

## 4. Data Flow Diagrams (DFD)

Formal Data Flow Diagrams detailing data flows and stores are available in [`documentation/DFD_DATA_FLOW_DIAGRAMS.md`](file:///c:/Users/Ramya/OneDrive/Desktop/ai-career-companion/documentation/DFD_DATA_FLOW_DIAGRAMS.md).

---

## 5. Database Design & Schema Specification

Detailed documentation of all 16 relational models, indexes, and constraints is provided in [`documentation/DATABASE_SCHEMA.md`](file:///c:/Users/Ramya/OneDrive/Desktop/ai-career-companion/documentation/DATABASE_SCHEMA.md).

---

## 11. Configuration & Environment (.env)

The application strictly uses `.env` for configuration. API keys, database credentials, and secrets are read from the environment:

```ini
# Groq Cloud API Key
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# PostgreSQL Connection String (adjust user/password/host/port as needed)
DATABASE_URL=postgresql+psycopg://postgres:vijay374@localhost:5432/ai_internship_agent

# JWT Authentication
SECRET_KEY=change-this-to-a-long-random-secret-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Vector Database & Embeddings
CHROMA_DB_PATH=./vector_db
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
TOP_K=5
```

> **Note on Database Resilience**: If PostgreSQL credentials differ or PostgreSQL is not actively running locally, the application automatically falls back to `./career_companion_dev.db` (SQLite) without crashing, allowing full development and live demonstration without downtime. Once PostgreSQL credentials are confirmed in `.env`, it seamlessly connects to PostgreSQL.

---

## 12. Installation, Setup & Quickstart

### Step 1: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Start the FastAPI Backend & Web UI
```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- 🌐 **Interactive Command Center Web UI:** `http://127.0.0.1:8000/` or `http://127.0.0.1:8000/app`
- 📚 **Interactive Swagger API Documentation:** `http://127.0.0.1:8000/docs`
- 📑 **Redoc API Documentation:** `http://127.0.0.1:8000/redoc`

---

## 13. Automated Verification & Test Suite

Run the complete 43-test automated test suite across all 4 assignments:

```bash
python -m pytest tests/ -v
```

### Verified Test Results:
```
tests/test_all_features.py (15/15 Passed)
tests/test_internship_matching.py (13/13 Passed)
tests/test_phase1_new_apis.py (4/4 Passed)
tests/test_resume_parser.py (11/11 Passed)
======================= 43 passed, 58 warnings in 7.75s =======================
```

---

## 14. Coordinator Presentation & Demonstration Script

1. **Architecture & Database (Assignment 1)**:
   - Highlight the 16-table relational schema with SQLAlchemy 2.0 ORM, foreign keys, and cascade deletion.
   - Reference `documentation/DATABASE_SCHEMA.md` and Level 0/1 DFDs in `documentation/DFD_DATA_FLOW_DIAGRAMS.md`.
2. **User Management & Hybrid Resume Parser (Assignment 2)**:
   - Demonstrate candidate registration and login with JWT and token revocation.
   - Upload sample PDF or DOCX resume. Show instantaneous entity extraction, contact coordinate parsing, and ATS score computation.
3. **RAG Semantic Matching (Assignment 3)**:
   - Demonstrate 384-dimensional dense embeddings (`sentence-transformers/all-MiniLM-L6-v2`) in ChromaDB.
   - Show similarity scores and domain fit percentages matching the candidate to target internships, verified across 10 evaluation scenarios.
4. **Cover Letters & RAG Chatbot (Assignment 4)**:
   - Demonstrate one-click tailored cover letter generation grounded in the candidate's actual resume facts.
   - Open the **AI Career Companion Chatbot**, ask multi-turn questions about internship opportunities, and show conversational memory without hallucination.
