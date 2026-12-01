# Data Flow Diagrams (DFD) - AI Career Companion Agent

This document provides formal Level 0 (Context Diagram) and Level 1 Data Flow Diagrams for the **AI Career Companion Agent**, detailing user authentication, profile management, resume upload and hybrid parsing, dense vector embeddings, vector database persistence, semantic internship retrieval, skill gap analysis, personalized cover letter synthesis, AI mock interview preparation, and the conversational RAG product assistant.

---

## 1. Level 0 DFD: Context Diagram

The Level 0 Context Diagram represents the entire AI Career Companion application as a single centralized system process (`Process 0.0`), interacting with external entities (Candidate/User, Groq Cloud LLM Service, and Internship Data Providers).

```mermaid
flowchart TD
    Candidate(["Candidate / Student User"])
    System["0.0 AI Career Companion Agent System"]
    GroqLLM(["Groq AI (LLaMA-3.3 70B Service)"])
    InternshipCatalog(["Internship Opportunity Providers"])

    Candidate -->|"1. Credentials (Register / Login / Reset)"| System
    Candidate -->|"2. Profile Details & Career Preferences"| System
    Candidate -->|"3. PDF / DOCX Resume Upload"| System
    Candidate -->|"4. Matching Queries, Cover Letter Prompts & Chat Questions"| System
    Candidate -->|"5. Mock Interview Answers"| System

    System -->|"6. JWT Access Token & Auth Status"| Candidate
    System -->|"7. Structured Resume JSON & ATS Audit Metrics"| Candidate
    System -->|"8. Top-K Matched Internships + Compatibility Scores"| Candidate
    System -->|"9. Skill Gap Analysis & Custom Learning Roadmaps"| Candidate
    System -->|"10. Tailored Cover Letters & Instant Download"| Candidate
    System -->|"11. AI Interview Evaluation & Scored Feedback"| Candidate
    System -->|"12. RAG Product Assistant Answers with Conversational Memory"| Candidate

    System -->|"13. Raw Text & Structured Extraction Prompts"| GroqLLM
    GroqLLM -->|"14. Parsed Entities, Skills & Summaries"| System
    System -->|"15. RAG Synthesis Prompts (Matching, Gaps, Letters, Chat)"| GroqLLM
    GroqLLM -->|"16. Contextual AI Rationale, Cover Letters & Answers"| System

    InternshipCatalog -->|"17. Verified Tech Listings, Stipends & Job Metadata"| System
```

---

## 2. Level 1 DFD: Decomposed Process Diagram

The Level 1 DFD decomposes the system into eight core functional sub-processes, identifying all intermediate data flows and persistent data stores (PostgreSQL relational tables, ChromaDB vector store, and disk upload repository).

```mermaid
flowchart TB
    User(["Candidate / Student User"])

    subgraph Processes ["Core Functional Processes"]
        P1["1.0 User Authentication & JWT Session Security"]
        P2["2.0 Academic Profile & Preferences Management"]
        P3["3.0 Resume Upload, Validation & Hybrid Parsing"]
        P4["4.0 Dense Embedding & ChromaDB Vector Store Indexing"]
        P5["5.0 Semantic Similarity Search & Hybrid Compatibility Scoring"]
        P6["6.0 Dynamic Skill Gap Analysis & Roadmap Generation"]
        P7["7.0 Tailored Cover Letter Synthesis & CV Customization"]
        P8["8.0 AI Mock Interview Simulation & Answer Evaluation"]
        P9["9.0 Conversational RAG Product Assistant & Multi-Turn Memory"]
    end

    subgraph DataStores ["Data Stores"]
        D1[("D1: PostgreSQL Relational DB (Users, Profiles, Resumes, Parsed Entities)")]
        D2[("D2: Secure File Store (uploads/)")]
        D3[("D3: ChromaDB Vector Store (384-d Cosine Embeddings)")]
        D4[("D4: Security Tokens & Denylist")]
        D5[("D5: Career Artifacts (Cover Letters, Applications, Mock Interviews)")]
        D6[("D6: Conversational Memory Store (Chat Sessions & Messages)")]
        D7[("D7: In-Memory Product & Knowledge Base Vectors")]
    end

    subgraph External ["External Services"]
        Groq["Groq Cloud API (LLaMA-3.3 70B Versatile)"]
    end

    %% Flows for 1.0 Auth
    User -->|"Credentials (email, password)"| P1
    P1 -->|"JWT Token / Status"| User
    P1 <-->|"Verify & Store User Records"| D1
    P1 -->|"Revoked Tokens / Denylist"| D4

    %% Flows for 2.0 Profile
    User -->|"Academic Info (college, degree, CGPA, target role)"| P2
    P2 -->|"Profile Confirmation"| User
    P2 <-->|"Read / Update Profiles"| D1

    %% Flows for 3.0 Resume Parser
    User -->|"PDF / DOCX Resume"| P3
    P3 -->|"Save Physical Binary"| D2
    P3 -->|"Extract Text (pypdf / python-docx)"| P3
    P3 -->|"Clean & Normalize Text"| P3
    P3 <-->|"LLM Structured Extraction"| Groq
    P3 -->|"Save Parsed JSON, Skills & ATS Score"| D1
    P3 -->|"Return Parsed Candidate JSON & ATS Score"| User

    %% Flows for 4.0 Vector DB
    D1 -->|"Internship Listings & Requirements"| P4
    P4 -->|"Generate 384-d Dense Vectors (Sentence-Transformers)"| P4
    P4 -->|"Index & Persist Embeddings + Metadata"| D3

    %% Flows for 5.0 Matching
    D1 -->|"Sanitized Candidate Skills & Projects"| P5
    P5 -->|"Dense Candidate Query Vector"| D3
    D3 -->|"Nearest Neighbor Matches & Cosine Distances"| P5
    P5 <-->|"Compatibility Rationale Synthesis"| Groq
    P5 -->|"Ranked Top-K Internships & Match Badges"| User

    %% Flows for 6.0 Skill Gap
    User -->|"Target Career Path or Custom Role"| P6
    D1 -->|"Candidate Verified Skills"| P6
    P6 <-->|"Benchmark Skills & Milestone Roadmaps"| Groq
    P6 -->|"Existing vs Missing Skills & Roadmaps"| User

    %% Flows for 7.0 Cover Letter
    User -->|"Target Internship Selection"| P7
    D1 -->|"Resume Experience & Skills"| P7
    P7 <-->|"Synthesize Tailored Professional Letter"| Groq
    P7 -->|"Persist Cover Letter"| D5
    P7 -->|"Editable Letter Content & Download"| User

    %% Flows for 8.0 Mock Interview
    User -->|"Role Choice & Candidate Answers"| P8
    P8 <-->|"Generate Questions & Score Answers (0-100)"| Groq
    P8 -->|"Persist Interview Session & Evaluation"| D5
    P8 -->|"Scored Feedback & Ideal Responses"| User

    %% Flows for 9.0 Chatbot
    User -->|"Conversational Questions & Follow-ups"| P9
    P9 <-->|"Semantic Search Relevant Docs"| D7
    P9 <-->|"Retrieve Prior Dialogue Turns"| D6
    P9 <-->|"Synthesize Grounded Response"| Groq
    P9 -->|"Store Interaction Memory"| D6
    P9 -->|"AI Mentor Response"| User
```

---

## 3. Data Flow Elements Dictionary

| Data Flow ID | Flow Name | Source | Destination | Data Structure / Content |
|---|---|---|---|---|
| `DF-01` | Registration / Login Data | User | Process 1.0 | Email, username, plaintext password |
| `DF-02` | JWT Token | Process 1.0 | User | HS256 JWT containing `sub`, `exp`, `iat` |
| `DF-03` | Resume File | User | Process 3.0 | Binary stream (PDF or DOCX), up to 10MB |
| `DF-04` | Cleaned Text | Process 3.0 | Groq API / Regex | Sanitized text string without blank loops |
| `DF-05` | Structured Resume JSON | Process 3.0 | Store D1 | Name, skills, education, experience, projects, links |
| `DF-06` | ATS Score & Feedback | Process 3.0 | User | Score (0-100), keyword density, verb recommendations |
| `DF-07` | Internship Catalog | Process 4.0 | Store D3 | 32 listings with title, skills, stipend, location |
| `DF-08` | Candidate Query Vector | Process 5.0 | Store D3 | 384-dimensional dense float vector |
| `DF-09` | Ranked Top-K Matches | Store D3 | Process 5.0 | Top-K documents with cosine similarity scores [0.0, 1.0] |
| `DF-10` | LLM Match Rationale | Groq API | Process 5.0 | Matching skills, missing skills, justification |
| `DF-11` | Skill Gap Analysis | Process 6.0 | User | Existing vs missing skills, milestone roadmap, learning links |
| `DF-12` | Tailored Cover Letter | Process 7.0 | User / Store D5 | Company, role, tailored markdown text, key highlights |
| `DF-13` | Interview Evaluation | Process 8.0 | User / Store D5 | Technical score (0-100), feedback, ideal answer |
| `DF-14` | Conversational Memory | Process 9.0 | Store D6 | Multi-turn dialog context and session tokens |
| `DF-15` | Grounded AI Mentor Advice| Process 9.0 | User | Fact-grounded product and career guidance |

---

## 4. Entity-Relationship & Store Mapping

1. **`D1: PostgreSQL Relational Database`**:
   - `users`: Authentication identities, password hashes, timestamps.
   - `user_profiles`: Contact coordinates, college, degree, branch, CGPA, target role.
   - `resumes`: Original filename, disk filepath, MIME type, file hash, version, active state.
   - `parsed_resumes`: Extracted skills (technical & soft), education, projects, ATS score, feedback.
   - `internships`: 32 curated opportunities (roles, companies, required/preferred skills, stipends).
2. **`D2: Disk Storage (uploads/)`**:
   - Secure UUID-prefixed file copies of uploaded PDF and DOCX files.
3. **`D3: Vector Store (vector_db/)`**:
   - ChromaDB persistent collection indexed with HNSW cosine space and 384-d dense embeddings.
4. **`D4: Security Tokens & Denylist`**:
   - Invalided JWT JTIs and password reset tokens.
5. **`D5: Career Artifacts Store`**:
   - `cover_letters`, `application_tracking`, `mock_interviews`, `interview_questions`.
6. **`D6: Conversational Memory Store`**:
   - `chat_sessions` and `chat_messages` maintaining stateful multi-turn agent dialogues.
7. **`D7: Knowledge Base Embeddings`**:
   - In-memory vector index for RAG product assistant documents avoiding hallucination.
