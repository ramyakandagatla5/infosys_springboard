# System Architecture – AI Career Companion & Product Assistant

## 1. High-Level Architectural Overview

The **AI Career Companion Agent** is architected as an asynchronous, microservice-ready 3-tier system with dedicated Vector Search and Generative AI inference layers:

```mermaid
flowchart TB
    subgraph Client ["Client Layer (Presentation & SPA)"]
        Browser["User Web Browser"]
        ReactSPA["React 18 Single Page Application (Vite)"]
        TailwindUI["Tailwind CSS 3.4 Responsive Components"]
        AuthContext["AuthContext (JWT Bearer Token Management)"]
        APIClient["Native Fetch API Client with 401 Interceptors"]
        
        Browser --> ReactSPA
        ReactSPA --- TailwindUI
        ReactSPA --- AuthContext
        ReactSPA --- APIClient
    end

    subgraph Gateway ["API Gateway & Controller Layer (FastAPI)"]
        FastAPIApp["FastAPI ASGI Application (Uvicorn)"]
        CORS["CORS Middleware"]
        AuthMiddleware["JWT Authentication & Role Dependency (get_current_user)"]
        
        APIClient -->|JSON REST over HTTP/HTTPS| FastAPIApp
        FastAPIApp --- CORS
        FastAPIApp --> AuthMiddleware
    end

    subgraph ServiceModules ["Domain Service Layer"]
        AuthService["Auth Service (Bcrypt + PyJWT)"]
        ResumeParserService["Hybrid Resume Parser (Regex + Groq LLM)"]
        MatchingService["RAG Internship Matching Engine"]
        SkillGapService["Skill Gap Analysis & Roadmap Generator"]
        CoverLetterService["Grounded Cover Letter Generator"]
        InterviewService["Mock Interview Simulator & Scoring Engine"]
        ProductRAGService["Product Assistant Chatbot (RAG + Memory)"]
        
        AuthMiddleware --> AuthService
        AuthMiddleware --> ResumeParserService
        AuthMiddleware --> MatchingService
        AuthMiddleware --> SkillGapService
        AuthMiddleware --> CoverLetterService
        AuthMiddleware --> InterviewService
        AuthMiddleware --> ProductRAGService
    end

    subgraph DataStorage ["Data & Persistence Layer"]
        PG[("PostgreSQL 15+ Relational Database<br/>(Users, Profiles, Resumes, Cover Letters,<br/>Chat Sessions, Chat Messages, Applications)")]
        VectorStore[("ChromaDB / Persistent Vector Store<br/>(384-d Cosine Embeddings for Internships<br/>& Product Knowledge Chunks)")]
        LocalFiles["Local File Storage<br/>(uploads/, outputs/, vector_db/)"]
        
        ServiceModules -->|SQLAlchemy 2.0 ORM| PG
        ProductRAGService -->|Hybrid Search & Reranking| VectorStore
        MatchingService -->|Dense Cosine Similarity| VectorStore
        ResumeParserService --> LocalFiles
    end

    subgraph ExternalAI ["External AI & Inference Layer"]
        GroqCloud["Groq Cloud LPU Inference<br/>Model: llama-3.3-70b-versatile<br/>Latency: < 500ms"]
        EmbeddingEngine["Sentence-Transformers<br/>Model: all-MiniLM-L6-v2<br/>Dimensions: 384"]
        
        ResumeParserService -->|JSON Extraction| GroqCloud
        CoverLetterService -->|Grounded Synthesis| GroqCloud
        InterviewService -->|Evaluation & Scoring| GroqCloud
        ProductRAGService -->|Grounded Response Generation| GroqCloud
        
        MatchingService -->|Dense Encoding| EmbeddingEngine
        ProductRAGService -->|Query & Document Encoding| EmbeddingEngine
    end
```

---

## 2. Component Responsibility Matrix

| Component | Technology | Primary Responsibilities |
|---|---|---|
| **Presentation Tier** | React 18, Vite, Tailwind CSS | Responsive dashboard, 9 sidebar command centers, chat session management, floating AI assistant modal, citation badges. |
| **API Controller** | FastAPI, Pydantic v2 | Endpoint routing, parameter validation, automatic Swagger documentation (`/docs`), error formatting. |
| **Security & Identity** | PyJWT, Passlib, Bcrypt | Password hashing, JWT token issue/verification, server-side token denylist on logout, per-user data isolation. |
| **Relational Database** | PostgreSQL, SQLAlchemy 2.0 | ACID transactions, foreign key cascades, multi-session conversation storage (`chat_sessions`, `chat_messages`). |
| **Vector Database** | ChromaDB / Persistent Store | Sub-millisecond ANN cosine similarity search across 384-dimensional dense vectors. |
| **Embedding Generation** | Sentence-Transformers | Encodes technical narratives and product documentation into dense semantic vector representations. |
| **Language Model** | Groq LPU (Llama-3.3-70B) | High-speed LLM generation, grounded product assistance, resume parsing, cover letter drafting, interview evaluation. |

---

## 3. Multi-Tenant User & Session Isolation Architecture

```mermaid
erDiagram
    USERS ||--o{ CHAT_SESSIONS : owns
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contains

    USERS {
        int id PK
        string email UK
        string full_name
        string hashed_password
        boolean is_active
        datetime created_at
    }

    CHAT_SESSIONS {
        int id PK
        int user_id FK
        string title
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    CHAT_MESSAGES {
        int id PK
        int session_id FK
        string role
        text content
        json context_docs
        datetime created_at
    }
```

Every database query enforces `ChatSession.user_id == current_user.id`. Even if a user knows another user's session ID, the API returns `404 Not Found`, completely preventing unauthorized cross-tenant data access.

