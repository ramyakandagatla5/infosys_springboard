# Database Architecture and Schema Specification

## AI Career Companion Agent for Internship Matching and Interview Preparation

---

## 1. Architectural Overview & Design Philosophy

The database layer of the **AI Career Companion Agent** is engineered with **PostgreSQL** (with dynamic development resilience) using **SQLAlchemy 2.0 ORM** and typed Pydantic models. 

### Key Principles:
1. **Third Normal Form (3NF) Compliance**: Ensures zero data redundancy for relational entities while utilizing optimized JSONB/JSON columns for structured schema flexibility (e.g., dynamic skill lists, AI rationale payloads).
2. **Referential Integrity & Cascading**: Foreign keys (`user_id`, `resume_id`, `internship_id`, `interview_id`, `session_id`) enforce strict parent-child hierarchies with `ON DELETE CASCADE` where appropriate to prevent orphaned records.
3. **Optimized Indexing**: Fast B-tree indexing on unique constraints (`email`, `username`, `file_hash`, `jti`, `token`), foreign keys, and candidate status lookups.
4. **Data Isolation & Security**: Every candidate data point (resumes, applications, cover letters, mock interviews, chat logs) is strictly scoped to the authenticated `user_id`.

---

## 2. Complete Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    USERS ||--o| USER_PROFILES : "has profile"
    USERS ||--o{ RESUMES : "owns"
    USERS ||--o{ APPLICATION_TRACKING : "tracks"
    USERS ||--o{ MOCK_INTERVIEWS : "conducts"
    USERS ||--o{ COVER_LETTERS : "creates"
    USERS ||--o{ CHAT_SESSIONS : "holds"
    USERS ||--o{ TOKEN_DENYLIST : "revokes"
    USERS ||--o{ PASSWORD_RESETS : "requests"

    RESUMES ||--o| PARSED_RESUMES : "parsed into"
    PARSED_RESUMES ||--o{ RESUME_EDUCATION : "contains"
    PARSED_RESUMES ||--o{ RESUME_EXPERIENCE : "contains"
    PARSED_RESUMES ||--o{ RESUME_PROJECTS : "contains"
    PARSED_RESUMES ||--o{ RESUME_CERTIFICATIONS : "contains"

    INTERNSHIPS ||--o{ APPLICATION_TRACKING : "applied for"
    INTERNSHIPS ||--o{ COVER_LETTERS : "tailored for"

    MOCK_INTERVIEWS ||--o{ INTERVIEW_QUESTIONS : "consists of"
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : "contains"

    USERS {
        int id PK
        string email UK
        string username UK
        string hashed_password
        boolean is_active
        boolean is_verified
        datetime created_at
        datetime updated_at
    }

    USER_PROFILES {
        int id PK
        int user_id FK, UK
        string full_name
        string phone_number
        string address
        string college_name
        string university
        string degree
        string branch
        int graduation_year
        float cgpa
        string target_job_role
        string linkedin_url
        string github_url
        string portfolio_url
        string preferred_location
        string preferred_work_mode
        datetime created_at
        datetime updated_at
    }

    RESUMES {
        int id PK
        int user_id FK
        string file_name
        string file_path
        string file_type
        int file_size
        string file_hash UK
        int version
        boolean is_active
        datetime uploaded_at
    }

    PARSED_RESUMES {
        int id PK
        int resume_id FK, UK
        string full_name
        string email
        string phone
        string professional_summary
        json technical_skills
        json soft_skills
        json languages
        json achievements
        text raw_text
        int ats_score
        json ats_feedback
        datetime parsed_at
    }

    INTERNSHIPS {
        int id PK
        string title
        string company
        string location
        string domain
        string work_mode
        text description
        string stipend
        string duration
        json required_skills
        json preferred_skills
        json responsibilities
        string education_requirements
        string experience_requirements
        datetime application_deadline
        boolean is_sample_data
        datetime created_at
    }

    APPLICATION_TRACKING {
        int id PK
        int user_id FK
        int internship_id FK
        string status
        string notes
        datetime applied_at
        datetime updated_at
    }

    MOCK_INTERVIEWS {
        int id PK
        int user_id FK
        string target_role
        int overall_score
        text overall_feedback
        string status
        datetime created_at
        datetime completed_at
    }

    INTERVIEW_QUESTIONS {
        int id PK
        int interview_id FK
        text question
        string question_type
        text user_answer
        int score
        text feedback
        text ideal_answer
        datetime answered_at
    }

    COVER_LETTERS {
        int id PK
        int user_id FK
        int internship_id FK
        string company_name
        string role_title
        text letter_content
        text key_highlights
        datetime created_at
        datetime updated_at
    }

    CHAT_SESSIONS {
        int id PK
        int user_id FK
        string session_token UK
        string title
        datetime created_at
        datetime updated_at
    }

    CHAT_MESSAGES {
        int id PK
        int session_id FK
        string sender
        text content
        datetime timestamp
    }
```

---

## 3. Table-by-Table Schema Specification

### 3.1 `users` Table
Stores primary authentication identities and system-wide security flags.
- `id` (INTEGER, Primary Key, Auto-increment)
- `email` (VARCHAR(255), Unique, Not Null, Indexed): Standardized lower-case email address.
- `username` (VARCHAR(100), Unique, Not Null, Indexed): System identifier.
- `hashed_password` (VARCHAR(255), Not Null): Argon2/Bcrypt salted hash.
- `is_active` (BOOLEAN, Default True): Soft-deletion and deactivation state.
- `is_verified` (BOOLEAN, Default False): Email confirmation status.
- `created_at` / `updated_at` (TIMESTAMP): Audit timestamps.

### 3.2 `user_profiles` Table
Stores extended student academic profile and internship preferences.
- `id` (INTEGER, Primary Key, Auto-increment)
- `user_id` (INTEGER, Foreign Key to `users.id`, Unique, Not Null): 1-to-1 relationship.
- `full_name` (VARCHAR(200)): Candidate's formal name.
- `phone_number` (VARCHAR(50)): E.164 or national phone formatting.
- `college_name` (VARCHAR(255)): Institution of current enrollment.
- `university` (VARCHAR(255)): Affiliated university board.
- `degree` (VARCHAR(100)): e.g., B.Tech, B.E., M.S., B.C.A.
- `branch` (VARCHAR(150)): Major specialization (e.g., Computer Science, AI & DS).
- `graduation_year` (INTEGER): Target completion year.
- `cgpa` (FLOAT): Academic performance score on a 10.0 scale.
- `target_job_role` (VARCHAR(150)): Primary career aspiration (e.g., Backend Developer Intern).
- `linkedin_url`, `github_url`, `portfolio_url` (VARCHAR(255)): Social and project links.
- `preferred_location` (VARCHAR(150)): Desired internship city.
- `preferred_work_mode` (VARCHAR(50)): "Remote", "Hybrid", or "On-site".

### 3.3 `resumes` Table
Manages multi-version resume file uploads.
- `id` (INTEGER, Primary Key, Auto-increment)
- `user_id` (INTEGER, Foreign Key to `users.id`, Not Null)
- `file_name` (VARCHAR(255), Not Null): Original uploaded file name.
- `file_path` (VARCHAR(500), Not Null): Local storage location under `uploads/`.
- `file_type` (VARCHAR(20), Not Null): `.pdf` or `.docx`.
- `file_size` (INTEGER, Not Null): Byte count.
- `file_hash` (VARCHAR(64), Unique, Not Null): SHA-256 content digest for deduplication.
- `version` (INTEGER, Default 1): Incremental candidate version number.
- `is_active` (BOOLEAN, Default True): Marks the candidate's primary active resume.
- `uploaded_at` (TIMESTAMP): Upload timestamp.

### 3.4 `parsed_resumes` Table
Houses structured candidate entities extracted via PyMuPDF/python-docx, regex, and Groq LLM.
- `id` (INTEGER, Primary Key, Auto-increment)
- `resume_id` (INTEGER, Foreign Key to `resumes.id`, Unique, Not Null)
- `full_name`, `email`, `phone` (VARCHAR): Contact coordinates extracted from document header.
- `professional_summary` (TEXT): High-level candidate executive summary.
- `technical_skills` (JSONB): Parsed technical competencies categorized into frameworks, languages, tools.
- `soft_skills` (JSONB): Interpersonal and communication competencies.
- `languages` (JSONB): Spoken and written natural languages.
- `achievements` (JSONB): Awards, hackathons, and recognitions.
- `raw_text` (TEXT): Preprocessed document text.
- `ats_score` (INTEGER): Calculated ATS compliance benchmark (0-100).
- `ats_feedback` (JSONB): Actionable bullet points for formatting, verbs, and keyword density.

### 3.5 `internships` Table
Catalog of active internship listings matched against candidate vectors.
- `id` (INTEGER, Primary Key, Auto-increment)
- `title` (VARCHAR(200), Not Null): Role designation.
- `company` (VARCHAR(200), Not Null): Sponsoring organization.
- `location` (VARCHAR(150), Not Null): City/region.
- `domain` (VARCHAR(100), Not Null): e.g., "Artificial Intelligence", "Backend", "Cloud & DevOps".
- `work_mode` (VARCHAR(50), Not Null): "Remote", "Hybrid", or "On-site".
- `stipend` (VARCHAR(100)): Monthly compensation (e.g., "₹35,000 / month").
- `duration` (VARCHAR(100)): Internship duration (e.g., "6 months").
- `required_skills` (JSONB): Mandatory qualification skill keywords.
- `preferred_skills` (JSONB): Supplementary or bonus skill keywords.
- `responsibilities` (JSONB): Key role duties.
- `education_requirements` (VARCHAR(255)): Minimum academic qualification.
- `experience_requirements` (VARCHAR(255)): Project or work thresholds.
- `application_deadline` (TIMESTAMP): Expiry date.
- `is_sample_data` (BOOLEAN, Default False): Indicator for coordinator seed data.

### 3.6 `cover_letters` Table
Stores personalized, AI-synthesized cover letters tailored to specific internships.
- `id` (INTEGER, Primary Key, Auto-increment)
- `user_id` (INTEGER, Foreign Key to `users.id`, Not Null)
- `internship_id` (INTEGER, Foreign Key to `internships.id`, Nullable)
- `company_name` (VARCHAR(200), Not Null)
- `role_title` (VARCHAR(200), Not Null)
- `letter_content` (TEXT, Not Null): Fully drafted professional cover letter body.
- `key_highlights` (TEXT): Bullet points summarizing candidate match alignment.
- `created_at` / `updated_at` (TIMESTAMP)

### 3.7 `chat_sessions` & `chat_messages` Tables
Maintains conversational memory for the RAG Product Assistant.
- **`chat_sessions`**:
  - `id` (INTEGER, PK), `user_id` (INTEGER, FK), `session_token` (VARCHAR(64), Unique), `title` (VARCHAR(255)), `created_at`, `updated_at`.
- **`chat_messages`**:
  - `id` (INTEGER, PK), `session_id` (INTEGER, Foreign Key to `chat_sessions.id`), `sender` (VARCHAR(20): 'user' | 'assistant'), `content` (TEXT), `timestamp` (TIMESTAMP).

### 3.8 `mock_interviews` & `interview_questions` Tables
Tracks AI-generated behavioral and technical mock interviews.
- **`mock_interviews`**:
  - `id` (INTEGER, PK), `user_id` (INTEGER, FK), `target_role` (VARCHAR(150)), `overall_score` (INTEGER 0-100), `overall_feedback` (TEXT), `status` (VARCHAR(50): 'in_progress' | 'completed').
- **`interview_questions`**:
  - `id` (INTEGER, PK), `interview_id` (INTEGER, FK), `question` (TEXT), `question_type` (VARCHAR(50)), `user_answer` (TEXT), `score` (INTEGER 0-100), `feedback` (TEXT), `ideal_answer` (TEXT).

---

## 4. Vector Storage Specification (ChromaDB)

While relational metadata resides in PostgreSQL, high-dimensional vector embeddings are stored in **ChromaDB**:
- **Collection Name**: `internships_collection`
- **Embedding Dimensions**: 384 dimensions (`sentence-transformers/all-MiniLM-L6-v2`)
- **Metric Space**: Cosine similarity (`hnsw:space = cosine`)
- **Payload Document**: Composite string:
  ```
  Title: {title} | Company: {company} | Domain: {domain} | Required Skills: {skills} | Description: {description}
  ```
- **Metadata Fields**: `id`, `title`, `company`, `domain`, `work_mode`, `stipend`, `location`.

