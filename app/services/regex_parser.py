import re
from typing import Any, Dict, List, Optional

# Curated technical skills dictionary for normalized matching
SKILL_PATTERNS = [
    # Languages
    "python", "javascript", "typescript", "java", "c\\+\\+", "c#", "c", "go", "golang",
    "rust", "ruby", "php", "swift", "kotlin", "scala", "r", "dart", "sql", "html", "css", "bash",
    # Frameworks & Libraries
    "fastapi", "django", "flask", "react", "react\\.js", "next\\.js", "angular", "vue", "vue\\.js",
    "node\\.js", "express", "spring", "spring boot", "asp\\.net", "\\.net", "laravel",
    "pandas", "numpy", "scipy", "scikit-learn", "tensorflow", "pytorch", "keras",
    "opencv", "nltk", "spacy", "huggingface", "transformers", "langchain", "llamaindex",
    # Databases & Caching
    "postgresql", "postgres", "mysql", "sqlite", "mongodb", "redis", "elasticsearch",
    "cassandra", "dynamodb", "mariadb", "firebase", "supabase", "oracle",
    # Cloud & DevOps
    "docker", "kubernetes", "k8s", "aws", "amazon web services", "azure", "google cloud", "gcp",
    "terraform", "ansible", "jenkins", "github actions", "gitlab ci", "ci/cd", "linux", "nginx",
    # Concepts & Architecture
    "rest", "restful", "rest api", "graphql", "microservices", "system design", "git",
    "machine learning", "deep learning", "nlp", "computer vision", "generative ai",
    "large language models", "llm", "rag", "retrieval augmented generation", "vector database",
    "data science", "data analytics", "data engineering", "agile", "scrum"
]

DEGREE_PATTERNS = [
    r"(?i)\b(b\.?tech(?:nology)?|b\.?e\.?|b\.?s\.?(?:c)?|bachelor(?:'s)?(?:\s+of\s+[\w\s]+)?)\b",
    r"(?i)\b(m\.?tech(?:nology)?|m\.?e\.?|m\.?s\.?(?:c)?|master(?:'s)?(?:\s+of\s+[\w\s]+)?|m\.?b\.?a\.?)\b",
    r"(?i)\b(ph\.?d\.?|doctorate)\b",
    r"(?i)\b(diploma|associate(?:'s)?(?:\s+degree)?|higher secondary|senior secondary|cbse|icse)\b"
]


def extract_name(text: str) -> Optional[str]:
    """Extract candidate name from initial lines of resume."""
    blacklist_words = {
        "resume", "curriculum", "vitae", "cv", "profile", "contact",
        "email", "phone", "address", "education", "experience", "skills",
        "objective", "summary", "page", "developer", "engineer"
    }
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    for line in lines[:5]:
        clean_line = re.sub(r"[^\w\s\.-]", "", line).strip()
        lower = clean_line.lower()
        if any(w in lower for w in blacklist_words):
            continue
        if "@" in line or any(c.isdigit() for c in clean_line):
            continue
        words = clean_line.split()
        if 2 <= len(words) <= 4 and all(w.isalpha() for w in words):
            return clean_line.title()
    return None


def extract_email(text: str) -> Optional[str]:
    """Extract email address."""
    match = re.search(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", text)
    return match.group(0).lower() if match else None


def extract_phone(text: str) -> Optional[str]:
    """Extract phone number."""
    # Match patterns like +91 9876543210, (123) 456-7890, +1-555-0199, 9876543210
    pattern = r"(?:(?:\+|0{0,2})\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)?\d{3,5}[-.\s]?\d{4,5}"
    matches = re.findall(pattern, text)
    for m in matches:
        cleaned = re.sub(r"[^\d+]", "", m)
        if 10 <= len(cleaned) <= 15:
            return m.strip()
    return None


def extract_links(text: str) -> Dict[str, Optional[str]]:
    """Extract LinkedIn, GitHub, and Portfolio URLs."""
    linkedin_match = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+/?", text, re.IGNORECASE)
    github_match = re.search(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_-]+/?", text, re.IGNORECASE)
    portfolio_match = re.search(r"(?:https?://)?(?:www\.)?[A-Za-z0-9_-]+\.(?:dev|me|io|tech|app|com)(?:/[^\s]*)?", text, re.IGNORECASE)

    linkedin = linkedin_match.group(0).rstrip("/") if linkedin_match else None
    github = github_match.group(0).rstrip("/") if github_match else None
    portfolio = None
    if portfolio_match:
        cand = portfolio_match.group(0).rstrip("/")
        if not ("linkedin.com" in cand or "github.com" in cand):
            portfolio = cand

    return {"linkedin": linkedin, "github": github, "portfolio": portfolio}


def extract_skills(text: str) -> List[str]:
    """Extract technical and soft skills by matching against known skill dictionary."""
    text_lower = text.lower()
    found_skills = set()

    for pattern in SKILL_PATTERNS:
        regex = r"(?<!\w)" + pattern + r"(?!\w)"
        if re.search(regex, text_lower):
            # Format nicely
            cleaned = pattern.replace("\\.", ".").replace("\\+", "+")
            if cleaned in {"c++", "c#", "ci/cd", "nlp", "llm", "rag", "sql", "html", "css", "aws", "gcp", "k8s"}:
                found_skills.add(cleaned.upper() if cleaned != "ci/cd" else "CI/CD")
            elif cleaned == "javascript":
                found_skills.add("JavaScript")
            elif cleaned == "typescript":
                found_skills.add("TypeScript")
            elif cleaned == "postgresql":
                found_skills.add("PostgreSQL")
            elif cleaned == "fastapi":
                found_skills.add("FastAPI")
            elif cleaned == "react.js" or cleaned == "react":
                found_skills.add("React")
            elif cleaned == "node.js":
                found_skills.add("Node.js")
            else:
                found_skills.add(cleaned.title())

    return sorted(list(found_skills))


def extract_education(text: str) -> List[Dict[str, Any]]:
    """Extract degree, institution, and branch using regex heuristics."""
    education_list: List[Dict[str, Any]] = []
    lines = text.split("\n")

    in_edu_section = False
    for i, line in enumerate(lines):
        line_clean = line.strip()
        if not line_clean:
            continue
        if re.search(r"(?i)\b(education|academic(?:s)?|qualification(?:s)?)\b", line_clean):
            in_edu_section = True
            # Don't continue immediately if the same line contains the degree
            after_colon = line_clean.split(":", 1)[-1].strip() if ":" in line_clean else ""
            if not after_colon or after_colon.lower() in {"education", "academics"}:
                continue
            line_clean = after_colon

        if in_edu_section and re.search(r"(?i)^(?:experience|skills|projects|certifications|awards|achievements)\b", line_clean):
            in_edu_section = False
            break

        # Check for degree mention (in edu section or anywhere degree is prominent)
        for deg_pat in DEGREE_PATTERNS:
            deg_match = re.search(deg_pat, line_clean)
            if deg_match:
                degree_name = deg_match.group(0).strip()
                institution = None
                branch = None

                # Check branch like Computer Science, Information Technology, etc.
                branch_match = re.search(
                    r"(?i)(?:in|of)\s+([A-Za-z\s]+(?:Engineering|Science|Technology|Arts|Commerce|Business|Computer))",
                    line_clean
                )
                if branch_match:
                    branch = branch_match.group(1).strip()

                # Look for University/College/Institute
                inst_match = re.search(
                    r"([A-Za-z\s]+(?:University|College|Institute|School|Academy|IIT|NIT|BITS))",
                    line_clean,
                    re.IGNORECASE
                )
                if inst_match:
                    institution = inst_match.group(1).strip()
                elif i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    inst_match_next = re.search(
                        r"([A-Za-z\s]+(?:University|College|Institute|School|Academy|IIT|NIT|BITS))",
                        next_line,
                        re.IGNORECASE
                    )
                    if inst_match_next:
                        institution = inst_match_next.group(1).strip()

                edu_entry = {
                    "degree": degree_name.title(),
                    "branch": branch.title() if branch else None,
                    "institution": institution.title() if institution else None
                }
                if not any(e["degree"].lower() == edu_entry["degree"].lower() for e in education_list):
                    education_list.append(edu_entry)
                break

    return education_list


def extract_projects(text: str) -> List[Dict[str, Any]]:
    """Extract project titles and descriptions."""
    projects: List[Dict[str, Any]] = []
    lines = text.split("\n")
    in_proj_section = False
    current_project: Optional[Dict[str, Any]] = None

    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            continue
        if re.search(r"(?i)^(?:personal\s+)?projects?\b", line_clean):
            in_proj_section = True
            continue
        if in_proj_section and re.search(r"(?i)^(?:experience|skills|education|certifications|achievements)\b", line_clean):
            in_proj_section = False
            if current_project:
                projects.append(current_project)
                current_project = None
            break

        if in_proj_section:
            # Bullet point or header
            if line_clean.startswith(("-", "•", "*")) or (len(line_clean) < 60 and ":" in line_clean):
                if current_project and len(current_project.get("description", "")) > 10:
                    projects.append(current_project)
                parts = line_clean.lstrip("-•* ").split(":", 1)
                title = parts[0].strip()
                desc = parts[1].strip() if len(parts) > 1 else ""
                current_project = {
                    "title": title,
                    "description": desc,
                    "technologies": []
                }
            elif current_project:
                if current_project["description"]:
                    current_project["description"] += " " + line_clean
                else:
                    current_project["description"] = line_clean

    if current_project and len(current_project.get("title", "")) > 2:
        projects.append(current_project)

    return projects[:5]


def extract_certifications(text: str) -> List[str]:
    """Extract certifications."""
    certs = []
    lines = text.split("\n")
    in_cert = False

    for line in lines:
        line_clean = line.strip()
        if re.search(r"(?i)\b(certifications?|licenses?|credentials?)\b", line_clean):
            in_cert = True
            continue
        if in_cert and re.search(r"(?i)\b(experience|education|skills|projects|achievements)\b", line_clean):
            in_cert = False
            break
        if in_cert and line_clean:
            cert_item = line_clean.lstrip("-•* ").strip()
            if 3 < len(cert_item) < 100:
                certs.append(cert_item)

    return certs[:6]


def parse_resume_with_regex(text: str) -> Dict[str, Any]:
    """
    Pure Python Regex-based Resume Information Extractor.
    Extracts candidate name, contact, links, skills, education, projects, certifications.
    Never hallucinates missing data.
    """
    links = extract_links(text)

    # Summary extraction
    summary_match = re.search(
        r"(?i)(?:summary|professional\s+summary|profile|about\s+me)\s*[:\n]\s*([^\n]+(?:\n[^\n]+){1,3})",
        text
    )
    summary = summary_match.group(1).strip() if summary_match else None

    parsed = {
        "candidate_name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "skills": extract_skills(text),
        "education": extract_education(text),
        "experience": [],
        "projects": extract_projects(text),
        "certifications": extract_certifications(text),
        "achievements": [],
        "linkedin": links["linkedin"],
        "github": links["github"],
        "professional_summary": summary
    }
    return parsed
