# 🧠 Assignment 2: RAG-Based Internship Matching System Documentation

## 1. Introduction to Retrieval-Augmented Generation (RAG)
Retrieval-Augmented Generation (RAG) is an AI pattern that combines two powerful components:
1. **Dense Vector Retrieval:** Searches a database of external documents to find the most semantically relevant matches for a given query.
2. **Generative LLM Synthesis:** Feeds both the candidate background and the retrieved documents into an LLM (Groq `llama-3.3-70b-versatile`) to generate evidence-grounded explanations without hallucinations.

In this project, RAG connects the candidate's parsed resume directly with real database internship postings.

```mermaid
flowchart TD
    A["Candidate Resume PDF"] --> B["Resume Parser (Assignment 1)"]
    B --> C["Structured Candidate JSON"]
    C --> D["Candidate Preprocessor<br/>(Exclude PII: email/phone)"]
    D --> E["Embedding Service<br/>(all-MiniLM-L6-v2)"]
    E --> F["Candidate Dense Vector (384-d)"]
    
    subgraph "Vector Database"
        G[("ChromaDB Vector Store<br/>./vector_db/")]
        H["32+ Synthetic Internships<br/>data/internships.json"]
        H -->|Pre-compute Embeddings| G
    end
    
    F -->|Cosine Similarity Search| G
    G -->|Top-K Retrieved Internships| I["Internship Matcher"]
    I --> J["Groq LLM Match Explainer"]
    J --> K["Top Ranked Recommendations + Skill Gap Analysis"]
```

---

## 2. What are Embeddings & Sentence Transformers?
- An **embedding** is a numerical vector (a list of floating-point numbers) that represents the semantic meaning of text in a high-dimensional continuous mathematical space.
- Words and phrases with similar meanings (e.g., *"FastAPI microservice backend"* and *"Python asynchronous API development"*) end up close to each other in vector space, even if they don't share exact matching keywords.
- **Model:** We utilize `sentence-transformers/all-MiniLM-L6-v2`, an efficient transformer model that maps sentences and paragraphs into a dense **384-dimensional** vector space with unit L2 normalization.

---

## 3. What is Semantic Search & ChromaDB?
- Keyword search (like SQL `LIKE %Python%`) fails when a candidate says *"ML modeling with scikit-learn"* and the job requires *"Artificial Intelligence and Data Science"*.
- **Semantic Search** calculates the angle between vector arrows. If the angle is near 0 degrees, the cosine similarity is near 1.0 (very strong match).
- **ChromaDB** is an open-source, AI-native embedding database. In this project:
  - It runs locally and stores vectors persistently inside `./vector_db/`.
  - It builds an HNSW (Hierarchical Navigable Small World) index for sub-millisecond approximate nearest neighbor search.
  - It attaches rich metadata (company name, role, stipend, work mode, required skills) to every document.

---

## 4. How Similarity Scores Work
We utilize **Cosine Distance**:
$$\text{Cosine Similarity} = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2}$$

For unit-normalized vectors:
$$\text{Cosine Distance} = 1.0 - \text{Cosine Similarity}$$

We convert distance into a standardized intuitive score from `0.0` to `1.0`:
$$\text{Similarity Score} = \text{round}(\max(0.0, \min(1.0, 1.0 - \text{distance})), 4)$$

> **Important Note:** A similarity score of `0.85` signifies high semantic alignment between candidate qualifications and role requirements. It does not constitute a statistical hiring guarantee.

---

## 5. How Groq Generates Personalized Explanations
Once the vector store retrieves the top 5 closest internship matches, the **`app/services/match_explainer.py`** module invokes Groq:
- **Inputs:**
  1. Retrieved internship title, company, description, and required skills.
  2. Candidate's extracted skills, projects, and educational qualifications.
- **Outputs (Strict JSON):**
  - **`match_summary`:** Plain-English synthesis of why the candidate fits this opportunity.
  - **`matching_skills`:** Specific overlapping competencies.
  - **`missing_skills`:** Prerequisite competencies the candidate should develop.
  - **`education_relevance`:** Academic alignment explanation.
  - **`improvement_suggestions`:** Concrete portfolio projects and concepts to learn.

---

## 6. End-to-End Workflow: Connecting Assignment 1 & Assignment 2
The endpoint `POST /internships/match/{resume_id}` bridges both assignments:
1. Candidate uploads resume to `POST /resume/upload`.
2. System extracts structured JSON and stores it in PostgreSQL with ID `resume_id`.
3. Client invokes `POST /internships/match/{resume_id}`.
4. System retrieves resume JSON from database, passes it directly into the RAG semantic search engine, and returns top matching internships without re-uploading the file.

---

## 7. API Reference & Sample Requests

### 1. Load Synthetic Dataset into Vector DB
```bash
curl -X POST "http://127.0.0.1:8000/internships/load"
```
**Response:**
```json
{
  "status": "success",
  "message": "Successfully loaded and indexed 32 synthetic internship listings.",
  "collection_count": 32,
  "vector_space": "cosine"
}
```

### 2. Match Candidate Resume JSON
```bash
curl -X POST "http://127.0.0.1:8000/internships/match" \
  -H "Content-Type: application/json" \
  -d '{
    "candidate_data": {
      "candidate_name": "Pooja Sharma",
      "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Git"],
      "education": [{"degree": "B.Tech in CS"}],
      "projects": [{"title": "FastAPI Microservices", "description": "High performance API with PostgreSQL"}]
    },
    "top_k": 3
  }'
```
**Response:**
```json
{
  "candidate_name": "Pooja Sharma",
  "total_matches": 3,
  "matches": [
    {
      "internship_id": "INT001",
      "internship_title": "Python Backend Developer Intern",
      "company_name": "CodeCraft Systems (Synthetic Sample)",
      "similarity_score": 0.6917,
      "required_skills": ["Python", "FastAPI", "PostgreSQL", "SQL", "Git"],
      "location": "Bangalore, India",
      "work_mode": "Hybrid",
      "duration": "6 Months",
      "stipend": "INR 25,000 / month"
    }
  ]
}
```

### 3. Match Directly Using Saved Resume ID
```bash
curl -X POST "http://127.0.0.1:8000/internships/match/1?top_k=5"
```

### 4. Explain Match with Groq LLM
```bash
curl -X POST "http://127.0.0.1:8000/internships/explain" \
  -H "Content-Type: application/json" \
  -d '{
    "candidate_data": {
      "candidate_name": "Pooja Sharma",
      "skills": ["Python", "FastAPI"]
    },
    "internship_data": {
      "internship_title": "Python Backend Developer Intern",
      "company_name": "CodeCraft Systems",
      "required_skills": ["Python", "FastAPI", "PostgreSQL", "Docker"]
    }
  }'
```

---

## 8. Automated Testing
Run the 10-persona validation suite:
```bash
python -m pytest -p no:anyio -v tests/test_internship_matching.py
```
*(All 13 tests execute in ~0.4s and export detailed evaluations to `outputs/internship_matching_results.json`).*

