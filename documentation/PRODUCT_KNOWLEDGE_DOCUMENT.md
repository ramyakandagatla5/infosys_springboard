# AI Career Companion Agent – Product Knowledge Document

## 1. Product Overview
The **AI Career Companion Agent** is an enterprise-grade, end-to-end career transition and readiness platform designed specifically for students, recent graduates, and entry-level professionals seeking internships and jobs in modern technology sectors. The platform unifies the entire career preparation lifecycle into a single intelligent workspace: candidate profile management, intelligent multi-format resume parsing (PDF/DOCX), semantic Retrieval-Augmented Generation (RAG) internship matching, precision skill gap analysis, personalized cover letter generation, interactive AI mock interview simulations with real-time scoring, and dynamic job application lifecycle tracking.

Built on modern software engineering principles, the application features an asynchronous FastAPI backend, a transactional PostgreSQL database, a ChromaDB vector database with dense semantic embeddings, an ultra-fast Groq LPU inference engine running Llama-3.3-70B, and a responsive React frontend styled with Tailwind CSS.

---

## 2. Product Description
Modern internship hunting is fragmented and discouraging for students. Candidates often submit generic resumes to hundreds of postings without knowing if their skills align, receive zero actionable feedback upon rejection, struggle to articulate their project experience in cover letters, and enter technical interviews unprepared.

The AI Career Companion Agent addresses this challenge by functioning as an autonomous personal career mentor. It ingests the candidate's actual resume, strips sensitive personal identifiable information (PII) for privacy, converts candidate qualifications into mathematical vector embeddings, and performs sub-millisecond semantic search against indexed internship listings. Instead of opaque keyword matching, the system presents transparent compatibility scores, highlights exact missing skills with custom learning roadmaps, generates grounded cover letters tailored to specific job descriptions without hallucinating experiences, and conducts realistic mock interviews with instant grading and critique.

---

## 3. Problem Statement
1. **High Rejection Rates Due to Generic Applications:** Students struggle to tailor resumes and cover letters for individual job descriptions, resulting in automated Applicant Tracking System (ATS) rejections.
2. **Opaque Keyword Matching:** Traditional job portals rely on exact lexical keyword matches, failing when candidate project descriptions use synonyms or alternative technical phrasing (e.g., "FastAPI microservices" vs. "Python web development").
3. **Lack of Actionable Skill Gap Guidance:** When candidates do not qualify for a desired position, job portals do not explain *why* or offer a structured curriculum to bridge the gap.
4. **Ineffective Interview Preparation:** Practice interviews are expensive, stressful, and rarely tailored to the specific role and difficulty level a student is targeting.
5. **Disconnected Tools:** Job seekers currently juggle separate tools for resume building, job searching, note-taking, application tracking, and interview prep.

---

## 4. Target Users
- **Undergraduate & Graduate Students:** Seeking summer internships, co-ops, and campus placement opportunities.
- **Career Switchers & Bootcamp Graduates:** Transitioning into software engineering, data science, machine learning, cloud computing, and DevOps.
- **University Career Centers & Mentors:** Monitoring student readiness, resume quality, and internship conversion rates.
- **Internship Recruiters & Hiring Managers:** Establishing benchmark skill profiles and evaluating candidate-internship semantic compatibility.

---

## 5. Main Objectives
1. **Automate Resume Ingestion:** Reliably extract structured entities (contact info, skills, education, work experience, projects) from PDF and DOCX files without hallucination using a hybrid Regex + Groq LLM architecture.
2. **Semantic Internship Retrieval:** Index internship roles into a dense vector space using Sentence-Transformers and ChromaDB, enabling semantic matching that understands contextual technical equivalence.
3. **Transparent Compatibility Scoring:** Provide mathematically grounded cosine similarity rankings coupled with rule-based qualification matching, eliminating fabricated match metrics.
4. **Personalized Skill Gap Roadmaps:** Identify missing technical and soft skills for any selected role, prioritizing competencies and suggesting concrete learning milestones and projects.
5. **Grounded Document Generation:** Produce tailored, professional cover letters using only verified candidate experiences, completely preventing AI hallucinations.
6. **Adaptive Mock Interviews:** Simulate technical and behavioral interviews with dynamic questions, scoring candidate answers from 0 to 10 with actionable feedback.
7. **Interactive Product Guidance:** Provide a conversational RAG-based Product Assistant Chatbot with persistent dialogue memory to guide users on platform capabilities and workflows.

---

## 6. Features and Functionalities

The AI Career Companion Agent provides nine modular command center capabilities accessible via the unified sidebar:

### Module 1: Dashboard (Executive Command Center)
- **Purpose:** Centralized hub displaying real-time career readiness metrics, application pipeline progress, and quick actions.
- **Key Indicators:**
  - Verified Skills Count: Total technical and soft skills parsed and approved in the student's profile.
  - Top Match Percentage: Highest calculated semantic match score across available internship listings.
  - Active Applications Count: Number of internships currently in progress (Saved, Applied, Interviewing).
  - Average Mock Interview Score: Aggregated performance metric across completed interview sessions.
- **User Interaction:** Interactive metric cards, quick-navigation buttons to resume parsing, job matching, and interview practice.
- **Output:** Live visual overview of candidate readiness and recommended next steps.

### Module 2: Profile & Resumes (Student Identity Management)
- **Purpose:** Comprehensive management of student academic background, contact links, and versioned resume storage.
- **Key Capabilities:**
  - Profile fields: Full name, university, degree, branch/major, graduation year, CGPA, target job role, preferred work mode (Remote/Hybrid/Onsite), and preferred location.
  - Social Profiles: Verified links to LinkedIn, GitHub, and Portfolio websites.
  - Resume Library: Uploaded resumes history with file metadata, timestamp, file size, and deletion capabilities.
- **User Interaction:** Edit form with real-time validation and persistent PostgreSQL synchronization.
- **Output:** Structured candidate profile utilized across all downstream AI matching engines.

### Module 3: Resume Parser (Assignment 1 – Hybrid Regex + LLM Extraction)
- **Purpose:** Parse complex, multi-column PDF and DOCX resumes into structured, schema-validated JSON.
- **Architecture:** Two-stage hybrid parsing engine:
  - *Stage 1 (Regex Engine):* Deterministic regular expressions extract email addresses, phone numbers, LinkedIn URLs, and GitHub profiles with 100% precision and zero LLM hallucination.
  - *Stage 2 (Groq LLM Engine):* Llama-3.3-70B extracts contextual semantic blocks: professional summary, technical skills, soft skills, educational history (degree, institution, dates, CGPA), work experience, projects, and certifications.
- **User Interaction:** Drag-and-drop file upload zone supporting files up to 10MB.
- **Output:** Fully structured JSON view, formatted preview, and immediate persistence to PostgreSQL database with assigned `resume_id`.

### Module 4: Internship Opportunities (Synthetic Industry Dataset)
- **Purpose:** Curated catalog of 32+ realistic technical internship listings across key domains:
  - Python / Backend Engineering
  - Full-Stack Web Development (React, Node.js, Next.js)
  - Data Science & Machine Learning
  - AI & LLM Engineering
  - Cloud, DevOps & Infrastructure
- **Data Attributes:** Role title, company name, domain category, job description, required technical skills, preferred qualifications, education requirements, experience level, location, work mode, and stipend range.
- **User Interaction:** Search bar, domain category filters, detailed modal preview, and "One-Click Match" triggers.

### Module 5: Job Matching (Assignment 2 – Semantic RAG Retrieval & Compatibility Scoring)
- **Purpose:** Compare candidate resumes against internship listings using dense vector embeddings and semantic cosine similarity.
- **Pipeline:**
  1. Candidate resume text is preprocessed to remove personal contact data (PII protection).
  2. The preprocessed narrative is transformed into a 384-dimensional dense vector via `sentence-transformers/all-MiniLM-L6-v2`.
  3. ChromaDB executes sub-millisecond approximate nearest neighbor (ANN) search across indexed internship vectors.
  4. Top-K retrieved internships are evaluated against candidate skills for required skill overlap, preferred skill bonus, and academic relevance.
  5. Groq Llama-3.3-70B synthesizes a human-readable match summary, itemizing matching skills, missing skills, and personalized improvement advice.
- **User Interaction:** Select candidate resume → click "Find Matching Internships" → view ranked cards with match badges.
- **Output:** Ranked internship recommendations with semantic similarity scores, skill alignment breakdowns, and AI match explanations.

### Module 6: Skill Gap Analysis & Learning Roadmaps
- **Purpose:** Diagnostic tool that highlights technical deficits between the candidate's profile and target internship roles.
- **Analysis Categories:**
  - *Verified Skills:* Competencies present in both the candidate's resume and job requirements.
  - *Missing Critical Skills:* Required competencies absent from the candidate's resume.
  - *Bonus/Preferred Skills:* Non-mandatory skills that give the candidate a competitive edge.
- **Personalized Roadmap Generation:** For every missing skill, the AI generates:
  - Rationale: Why the skill is critical for the target role.
  - Learning Curriculum: Recommended documentation, free courses, and key concepts to master.
  - Hands-On Project: Practical project ideas to demonstrate the newly acquired skill.
  - Priority Level: High, Medium, or Low urgency.
- **User Interaction:** Select target internship or custom role → click "Analyze Skill Gap".
- **Output:** Visual progress bars, skill badges, and step-by-step weekly learning roadmaps.

### Module 7: Resume & CV Builder / Personalized Cover Letter Generator
- **Purpose:** AI-powered generator that produces compelling, tailored cover letters for specific internship listings without fabricating qualifications.
- **Safety & Grounding:** Strictly references verified candidate resume data and selected internship requirements. Will not invent past employers or unverified projects.
- **Features:**
  - Real-time inline markdown editor to review, refine, and edit generated letters.
  - One-click "Copy to Clipboard" and versioned storage in PostgreSQL.
  - Resume keyword optimization suggestions to increase ATS compatibility.
- **User Interaction:** Select target internship → click "Generate Tailored Cover Letter" → review, edit, and save.
- **Output:** Professional, multi-paragraph cover letter saved in the database under `cover_letters`.

### Module 8: AI Mock Interview Preparation & Answer Evaluation
- **Purpose:** Interactive technical and behavioral interview simulator tailored to candidate domain and seniority level.
- **Workflow:**
  1. Candidate selects target role (e.g., Python Backend Intern) and difficulty level (Easy, Medium, Hard).
  2. Groq LLM generates realistic interview questions (70% technical fundamentals, algorithms, system design; 30% behavioral/STAR method).
  3. Candidate types comprehensive answers into the interactive test environment.
  4. Groq LLM evaluates the answer, assigning a score from 0 to 10, highlighting key strengths, pinpointing missing technical points, and providing a model answer.
  5. Session summary aggregates question scores into an overall performance index.
- **User Interaction:** Question-by-question response submission with instant scoring feedback.
- **Output:** Detailed scorecards, constructive critique, and historical session logs saved in PostgreSQL.

### Module 9: AI Career Companion Product Assistant Chatbot (New Core Feature)
- **Purpose:** Conversational RAG assistant grounded strictly in verified platform documentation with conversational dialogue memory.
- **Capabilities:**
  - Explains platform features, architecture, and algorithms.
  - Answers user questions about resume parsing, semantic matching, and interview scoring.
  - Maintains conversation history across multiple turns and sessions per user.
  - Seamlessly handles contextual follow-up questions.
  - Strictly prevents hallucinations; clearly indicates when documentation does not contain requested details.
- **User Interaction:** Dedicated full-page chat interface with multi-session sidebar, new chat creation, session switching, and floating Ask AI modal.
- **Output:** Grounded, accurate markdown responses with retrieved knowledge base citations.

### Module 10: Internship Applications Tracker
- **Purpose:** Kanban-style and list-based application lifecycle tracking system.
- **Stages:** Saved → Applied → Online Assessment → Interview Scheduled → Offer Received → Rejected → Withdrawn.
- **Attributes:** Company, role, applied date, application URL, salary/stipend, status tags, and private notes.
- **User Interaction:** Create applications directly from matching internships, drag-and-drop or dropdown status updates, add interview notes.
- **Output:** Real-time application funnel analytics and deadline reminders.

---

## 7. How to Use the Product (Step-by-Step User Guide)

### Step 1: Account Creation & Login
1. Navigate to the login screen at `http://localhost:5173`.
2. Click **Create an Account**, enter your full name, email address, and secure password (minimum 8 characters).
3. Log in with your credentials to receive an authenticated JWT bearer token stored securely in browser local storage.

### Step 2: Complete Your Student Profile
1. Navigate to **Profile & Resumes** (MOD 01) from the sidebar.
2. Enter your academic details: University, Degree, Major, Graduation Year, and CGPA.
3. Add your target job role (e.g., "AI/ML Engineer Intern") and preferred work mode (Remote/Hybrid/Onsite).
4. Save your profile. These details form the baseline for personalization across all modules.

### Step 3: Upload and Parse Your Resume
1. Navigate to **Resume Parser** (MOD 02).
2. Drag and drop your latest resume file (PDF or DOCX format, up to 10MB).
3. The system executes the Hybrid Parser: Regex extracts verified contact links, while Groq LLM extracts skills, experience, and education.
4. Review the structured JSON output and verify the parsed technical skills.

### Step 4: Explore Internships and Find Matches
1. Navigate to **Internship Opportunities** (MOD 03) to browse available roles.
2. Navigate to **Job Matching** (MOD 04) to run the RAG matching engine.
3. Select your parsed resume and click **Find Matching Internships**.
4. The system calculates 384-dimensional cosine embeddings and returns top-ranked roles with compatibility scores and Groq-generated match explanations.

### Step 5: Identify Skill Deficits & Generate Roadmap
1. In Job Matching or **Skill Gap Analysis** (MOD 05), select an internship of interest.
2. Review the breakdown: Verified Skills vs. Missing Skills.
3. Click **Generate Learning Roadmap** to view structured study milestones, project prompts, and curated learning resources.

### Step 6: Create Tailored Cover Letters
1. Navigate to **Resume & CV Builder** (MOD 06).
2. Select the target internship from the dropdown.
3. Click **Generate Cover Letter**.
4. Groq synthesizes a personalized cover letter using verified points from your resume. Review, edit in the editor, and copy or save.

### Step 7: Practice AI Mock Interviews
1. Navigate to **Interview Preparation** (MOD 07).
2. Choose your role and difficulty level (Easy, Medium, Hard).
3. Click **Start Interview Session** to generate questions.
4. Submit your written answer to each question. Receive instant 0-10 scoring, strengths, and specific areas for improvement.

### Step 8: Consult the AI Career Companion Chatbot
1. Click **AI Career Companion** (MOD 08) in the sidebar or the floating **Ask AI 🤖** button.
2. Ask questions such as:
   - *"How does the resume parser extract contact details without hallucinating?"*
   - *"What embedding model is used for internship matching?"*
   - *"How can I improve my mock interview score?"*
3. Ask follow-up questions naturally; the assistant remembers the conversation context.
4. Create new chat sessions or revisit past conversations in the history sidebar.

### Step 9: Track Application Milestones
1. Add target internships to the **Application Tracker** directly from the match cards.
2. Update statuses as you progress from "Applied" to "Interview Scheduled" and "Offer Received".

---

## 8. Product Architecture

The system follows a modular, decoupled 3-tier client-server architecture with specialized AI and vector data layers:

```mermaid
flowchart TB
    subgraph ClientLayer ["Client Layer (Presentation)"]
        UI["React 18 SPA (Vite)"]
        TW["Tailwind CSS UI Components"]
        STATE["AuthContext & API Client"]
        UI --- TW
        UI --- STATE
    end

    subgraph APILayer ["API & Business Logic Layer (FastAPI)"]
        ROUTER["FastAPI Router Gateway"]
        AUTH_M["JWT Auth & Security (bcrypt)"]
        PARSER_M["Hybrid Resume Parser (Regex + Groq)"]
        MATCH_M["RAG Matching Engine"]
        SKILL_M["Skill Gap & Roadmap Service"]
        COVER_M["Cover Letter Generator"]
        INTERVIEW_M["Mock Interview Evaluator"]
        CHAT_M["Product Assistant Chatbot & Memory"]
        ROUTER --> AUTH_M
        ROUTER --> PARSER_M
        ROUTER --> MATCH_M
        ROUTER --> SKILL_M
        ROUTER --> COVER_M
        ROUTER --> INTERVIEW_M
        ROUTER --> CHAT_M
    end

    subgraph DataLayer ["Data & Persistence Layer"]
        PG[("PostgreSQL Relational DB<br/>Users, Profiles, Resumes,<br/>Sessions, Messages, Trackers")]
        CHROMA[("ChromaDB Vector Store<br/>384-d Cosine Embeddings<br/>Internships & Product Docs")]
    end

    subgraph AIEngineLayer ["AI & Inference Infrastructure"]
        GROQ["Groq LPU Cloud Inference<br/>Llama-3.3-70B-Versatile"]
        EMBED["Sentence-Transformers<br/>all-MiniLM-L6-v2 (384-d)"]
    end

    STATE -->|REST API over HTTP/JSON| ROUTER
    APILayer -->|SQLAlchemy 2.0 ORM| PG
    MATCH_M -->|Query & Search Vectors| CHROMA
    CHAT_M -->|RAG Context Retrieval| CHROMA
    MATCH_M -->|Inference Prompts| GROQ
    PARSER_M -->|Extraction Prompts| GROQ
    COVER_M -->|Generation Prompts| GROQ
    INTERVIEW_M -->|Evaluation Prompts| GROQ
    CHAT_M -->|Conversational RAG Prompts| GROQ
    MATCH_M -->|Generate Embeddings| EMBED
    CHAT_M -->|Generate Embeddings| EMBED
```

---

## 9. Technology Stack

| Layer | Component | Technology / Library | Version / Specification |
|---|---|---|---|
| **Frontend** | Framework | React.js (Vite build tool) | 18.2.0 |
| **Frontend** | Styling | Tailwind CSS | 3.4.1 |
| **Frontend** | Icons | Lucide React | 0.344.0 |
| **Frontend** | HTTP Client | Native Fetch with Auth Interceptors | ES2022 |
| **Backend** | Web Framework | FastAPI | >= 0.110.0 |
| **Backend** | ASGI Server | Uvicorn (standard) | >= 0.28.0 |
| **Backend** | Data Validation | Pydantic v2 & Pydantic-Settings | >= 2.5.0 |
| **Backend** | ORM | SQLAlchemy | >= 2.0.0 |
| **Backend** | Database Drivers | `psycopg` (binary) & `psycopg2-binary` | >= 3.1.0 |
| **Security** | Authentication | PyJWT (HMAC-SHA256) & Passlib/Bcrypt | >= 2.8.0 |
| **AI / LLM** | LLM Inference | Groq SDK (Llama-3.3-70B-Versatile) | >= 0.9.0 |
| **AI / NLP** | Embeddings | Sentence-Transformers (`all-MiniLM-L6-v2`) | >= 2.2.2 |
| **Vector DB** | Vector Storage | ChromaDB with Persistent JSON/NumPy Store | >= 0.4.22 |
| **Document Processing**| PDF & DOCX Extraction | `pypdf`, `python-docx`, `reportlab` | Latest |
| **Testing** | Automated Test Suite | Pytest & FastAPI TestClient (HTTPX) | >= 8.0.0 |

---

## 10. Frontend Technologies
- **React 18:** Modern declarative component architecture utilizing functional components and React Hooks (`useState`, `useEffect`, `useRef`, `useContext`).
- **Vite:** High-performance frontend tooling with lightning-fast Hot Module Replacement (HMR).
- **Tailwind CSS:** Utility-first styling framework providing responsive layouts, accessible typography, custom scrollbars, and an indigo/slate executive color palette.
- **Lucide React:** Consistent, lightweight icon set illustrating modules, actions, and system states.
- **AuthContext:** React context provider managing JWT authentication state, token refresh, auto-logout on 401 responses, and user profile cache.
- **Modular Page Structure:** 9 distinct page components matching the application sidebar plus a responsive floating ChatModal.

---

## 11. Backend Technologies
- **FastAPI:** Asynchronous, high-throughput Python web framework providing automatic OpenAPI (Swagger) schema generation and strict endpoint typing.
- **SQLAlchemy 2.0 ORM:** Modern mapped declarative models with explicit foreign keys, cascading deletions, connection pooling (`pool_pre_ping`), and transaction safety.
- **Pydantic v2:** High-speed data parsing, serialization, and runtime schema validation for incoming HTTP payloads and outgoing API responses.
- **Uvicorn:** Production-grade ASGI web server running asynchronous event loops for maximum I/O concurrency.
- **Modular Router Design:** Clean separation of concerns with dedicated routers for `auth`, `users`, `profiles`, `resumes`, `internships`, `skills`, `cover_letter`, `interviews`, `applications`, and `chatbot`.

---

## 12. AI and LLM Technologies
- **Groq LPU Inference Engine:** Cloud-hosted Language Processing Unit (LPU) delivering ultra-low token latency (< 500ms response times) for `llama-3.3-70b-versatile`.
- **Hybrid Parsing (Regex + LLM):** Regex guarantees 100% precision on deterministic patterns (email, phone, URLs), while Llama-3.3-70B handles complex contextual parsing (summaries, skills, projects, work experience).
- **Dense Sentence Embeddings:** Sentence-Transformers `all-MiniLM-L6-v2` maps textual narratives into 384-dimensional unit-normalized vector representations preserving semantic relationships.
- **Deterministic Dense Fallback:** SHA-256 multi-projection term-frequency dense vector generator with L2 normalization, ensuring continuous operation even in restricted offline environments.
- **Zero-Hallucination Grounding:** System prompts mandate strict grounding in retrieved context; LLM explicitly reports when knowledge documents lack requested details.

---

## 13. Database Technologies
- **PostgreSQL (Primary Relational Database):** Enterprise-grade ACID-compliant database storing all relational records: users, profiles, resumes, parsed resume entities, internships, matches, cover letters, mock interview sessions, answers, applications, chat sessions, and chat messages.
- **Multi-Tenant User Isolation:** Every entity is tied to `user_id` via foreign key with `CASCADE` deletion, ensuring complete isolation and data privacy.
- **Graceful Dual-Engine Architecture:** Defaults to PostgreSQL via `psycopg` driver; seamlessly falls back to persistent local SQLite database (`career_companion_dev.db`) if local PostgreSQL credentials require reconfiguration, maintaining full model and schema parity.

---

## 14. Vector Database
- **ChromaDB:** AI-native open-source embedding database storing indexed vectors for internships and product knowledge chunks.
- **Indexing & Distance Metric:** Employs Hierarchical Navigable Small World (HNSW) graph indexing with **Cosine Distance** metric for fast, accurate similarity search.
- **Persistent Fallback Vector Store:** Integrated JSON + NumPy vector store maintaining identical API semantics (upsert, batch upsert, cosine search, metadata storage) to guarantee vector persistence across server restarts.
- **Dedicated Product Knowledge Collection:** Separate vector collection (`product_knowledge_collection`) dedicated to indexing product documentation chunks, ensuring clean separation from internship job vectors.

---

## 15. Reasons for Technology Selection

1. **Why FastAPI over Flask or Django?**
   FastAPI provides asynchronous request handling, native Pydantic typing, automatic interactive API documentation (`/docs`), and substantially lower latency, making it ideal for AI-heavy microservice endpoints.

2. **Why PostgreSQL for Conversation & User Storage?**
   Relational integrity is paramount: users have multiple chat sessions, sessions have ordered messages, and accounts have versioned resumes and applications. PostgreSQL ensures ACID transactions, row-level locking, foreign key constraints, and horizontal scalability.

3. **Why ChromaDB for Vector Search?**
   ChromaDB is lightweight, open-source, operates locally without requiring expensive cloud vector subscriptions, and integrates natively with Python and Sentence-Transformers.

4. **Why `all-MiniLM-L6-v2` for Embeddings?**
   With 384 dimensions and only ~80MB footprint, `all-MiniLM-L6-v2` achieves near state-of-the-art semantic retrieval performance on technical texts with negligible CPU overhead and fast encoding speed.

5. **Why Groq LPU with Llama-3.3-70B?**
   Groq delivers up to 300+ tokens per second—drastically faster than standard cloud GPU providers. This eliminates the sluggish 5-10 second chatbot lag, creating a near-instant conversational experience.

6. **Why Hybrid Parsing instead of pure LLM?**
   Pure LLMs can hallucinate digits in phone numbers or scramble email characters. Running deterministic regular expressions first guarantees 100% accuracy on contact PII, while the LLM parses complex semantic sections.

---

*Document compiled and verified against the production codebase of the AI Career Companion Agent.*

