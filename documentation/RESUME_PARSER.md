# 📄 Assignment 1: AI Resume Parser Documentation

## 1. Introduction to Resume Parsing
Resume parsing is the automated process of converting an unstructured document (such as a PDF or Word file) into a clean, queryable, and machine-readable structured JSON format. Rather than manually reading each resume, the Resume Parser extracts:
- Candidate contact details (Full Name, Email, Phone Number, Portfolio/Social Links)
- Core technical and soft skills
- Educational background (Degrees, Institutions, Branches)
- Prior work and internship experience
- Personal and academic projects
- Professional certifications and achievements

```mermaid
flowchart LR
    A["Resume PDF File"] --> B["PDF Text Extractor<br/>(pypdf / PyMuPDF)"]
    B --> C["Text Normalization<br/>& Cleaner"]
    C --> D["Regex Engine<br/>(Deterministic)"]
    C --> E["Groq LLM Engine<br/>(Contextual)"]
    D --> F["Hybrid Merge Engine"]
    E --> F
    F --> G["Structured JSON Output"]
    G --> H[("PostgreSQL Database")]
```

---

## 2. How PDF Text Extraction Works
Resumes uploaded in PDF format store textual characters within encoded PDF content streams.
1. The **`app/services/resume_reader.py`** module uses `pypdf` (and checks for `fitz`/`pdfplumber`) to iterate through all document pages.
2. For each page, character coordinates and textual strings are extracted while preserving paragraph line breaks.
3. **Scanned PDF Handling:** If a PDF was created by scanning a physical sheet or flattening graphics into images, it contains image bitmaps rather than textual characters. The reader detects when 0 characters are extracted from valid pages and raises a clear HTTP 422 error indicating that OCR (Optical Character Recognition) is required, rather than silently returning empty candidate information.

---

## 3. What is Regex Parsing?
Regular Expressions (Regex) are formalized pattern-matching rules in Python (`re` module).
- **Email:** `\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b`
- **Phone:** `(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,5}[-.\s]?\d{4,5}`
- **LinkedIn / GitHub:** Regex matches specific domains and candidate profile handles.
- **Skills Extraction:** A curated technical dictionary of 70+ terms (`Python`, `FastAPI`, `Docker`, `PostgreSQL`, `React`, etc.) is matched against the text using word boundary assertions `\b`, ensuring zero hallucination.

Regex is fast, runs in under 5 milliseconds, requires zero internet connectivity, and never invents fake details.

---

## 4. What is LLM Parsing?
Large Language Models (LLMs) excel at semantic context and unstructured narratives:
- Understanding free-form project descriptions and mapping them to relevant technologies.
- Distinguishing company names from role titles in complex, non-standard resume layouts.
- Extracting nuanced achievements and academic majors.

The **`app/services/llm_parser.py`** module sends the resume text to Groq LLM (`llama-3.3-70b-versatile`) with a strict system prompt forbidding hallucination. It requests a verified JSON object.

---

## 5. What is Hybrid Parsing?
Neither Regex nor LLMs alone are perfect:
- Regex cannot understand varied project stories or contextual responsibilities.
- LLMs can occasionally alter a digit in a phone number or invent a missing field.

The **Hybrid Parser (`app/services/hybrid_parser.py`)** takes the best of both worlds:
1. **Deterministic Accuracy:** Regex results are strictly prioritized for contact coordinates (email, phone, LinkedIn, GitHub).
2. **Contextual Understanding:** LLM results provide deep extraction for project summaries, work experience, and educational degrees.
3. **Skill Deduplication:** Skills identified by both Regex and LLM are unified, case-normalized, and deduplicated.
4. **Offline Resilience:** If Groq LLM API is unavailable, network is restricted, or in test mode, the Hybrid Parser falls back gracefully to 100% regex output without breaking the application.

---

## 6. Structured JSON Output Schema
```json
{
  "candidate_name": "Alex Kumar",
  "email": "alex.kumar@example.com",
  "phone": "+91 9876543210",
  "skills": [
    "FastAPI",
    "PostgreSQL",
    "Python",
    "SQL"
  ],
  "education": [
    {
      "degree": "B.Tech",
      "branch": "Computer Science",
      "institution": "National Institute of Technology"
    }
  ],
  "experience": [
    {
      "role": "Backend Intern",
      "company": "TechNova Solutions",
      "duration": "6 Months",
      "description": "Built REST APIs with FastAPI."
    }
  ],
  "projects": [
    {
      "title": "AI Resume Parser",
      "description": "Resume information extraction system.",
      "technologies": ["Python", "FastAPI"]
    }
  ],
  "certifications": [
    "AWS Certified Cloud Practitioner"
  ],
  "achievements": [],
  "linkedin": "https://linkedin.com/in/alexkumar",
  "github": "https://github.com/alexkumar",
  "professional_summary": "Aspiring Python backend engineer."
}
```

---

## 7. How to Test the Resume Parser APIs

### 1. Upload Resume PDF
```bash
curl -X POST "http://127.0.0.1:8000/resume/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@sample_resume.pdf;type=application/pdf"
```

### 2. Parse Raw Text (Direct Testing)
```bash
curl -X POST "http://127.0.0.1:8000/resume/parse-text" \
  -H "Content-Type: application/json" \
  -d '{"text": "John Doe\nEmail: john@example.com\nSkills: Python, FastAPI\nEducation: B.Tech in CS"}'
```

### 3. Retrieve Resume by ID
```bash
curl -X GET "http://127.0.0.1:8000/resume/1"
```

### 4. Run Automated Pytest
```bash
python -m pytest -p no:anyio -v tests/test_resume_parser.py
```
*(All 11 tests execute in ~0.5s).*

