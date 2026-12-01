import json
import os
import re
from typing import Any, Dict, List, Optional
import httpx

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


def _clean_json_response(raw_text: str) -> str:
    """Clean markdown code fences and extraneous text from LLM JSON responses."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    return cleaned.strip()


def _call_groq_api(
    messages: List[Dict[str, str]],
    temperature: float = 0.2,
    json_mode: bool = True,
) -> Optional[str]:
    """Call Groq API using LangChain ChatGroq, Groq SDK, or httpx fallback."""
    if os.getenv("TESTING") == "true":
        return None

    api_key = os.getenv("GROQ_API_KEY") or GROQ_API_KEY
    if not api_key or api_key.startswith("your_"):
        return None

    model_name = os.getenv("GROQ_MODEL") or GROQ_MODEL
    combined_text = " ".join(str(m.get("content", "")) for m in messages).lower()
    use_json_format = json_mode and ("json" in combined_text)

    extra_kwargs: Dict[str, Any] = {}
    if use_json_format:
        extra_kwargs["response_format"] = {"type": "json_object"}

    # Primary orchestrator: LangChain ChatGroq
    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

        lc_messages = []
        for m in messages:
            role = m.get("role")
            content = m.get("content", "")
            if role == "system":
                lc_messages.append(SystemMessage(content=content))
            elif role == "assistant":
                lc_messages.append(AIMessage(content=content))
            else:
                lc_messages.append(HumanMessage(content=content))

        model_kwargs = {"response_format": {"type": "json_object"}} if use_json_format else {}
        llm = ChatGroq(
            api_key=api_key,
            model=model_name,
            temperature=temperature,
            model_kwargs=model_kwargs,
            timeout=30.0,
        )
        result = llm.invoke(lc_messages)
        if result and getattr(result, "content", None):
            return str(result.content)
    except Exception:
        pass

    # Second attempt: groq official package if installed
    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=temperature,
            **extra_kwargs,
        )
        return response.choices[0].message.content
    except Exception:
        pass

    # Third attempt: OpenAI SDK pointing to Groq base_url
    try:
        from openai import OpenAI
        client = OpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=api_key
        )
        response = client.chat.completions.create(
            model=model_name,
            messages=messages,
            temperature=temperature,
            **extra_kwargs,
        )
        return response.choices[0].message.content
    except Exception:
        pass

    # Fourth attempt: direct HTTP request via httpx
    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload: Dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
        }
        if use_json_format:
            payload["response_format"] = {"type": "json_object"}
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(GROQ_API_URL, headers=headers, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                return data["choices"][0]["message"]["content"]
    except Exception:
        pass

    return None


def invoke_langchain_rag_chain(
    system_prompt: str,
    conversation_history: List[Dict[str, str]],
    user_message: str,
    temperature: float = 0.25,
) -> Optional[str]:
    """
    Execute a LangChain LCEL conversational RAG prompt chain:
    ChatPromptTemplate (system + MessagesPlaceholder + human) | ChatGroq | StrOutputParser.
    """
    if os.getenv("TESTING") == "true":
        return None
    api_key = os.getenv("GROQ_API_KEY") or GROQ_API_KEY
    if not api_key or api_key.startswith("your_"):
        return None
    model_name = os.getenv("GROQ_MODEL") or GROQ_MODEL

    try:
        from langchain_core.messages import AIMessage, HumanMessage
        from langchain_core.output_parsers import StrOutputParser
        from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
        from langchain_groq import ChatGroq

        history_msgs = []
        for msg in conversation_history[-10:]:
            role = msg.get("role")
            content = msg.get("content")
            if role == "user" and content:
                history_msgs.append(HumanMessage(content=content))
            elif role == "assistant" and content:
                history_msgs.append(AIMessage(content=content))

        prompt = ChatPromptTemplate.from_messages([
            ("system", "{system_prompt}"),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{question}"),
        ])
        llm = ChatGroq(api_key=api_key, model=model_name, temperature=temperature, timeout=30.0)
        chain = prompt | llm | StrOutputParser()
        output = chain.invoke({
            "system_prompt": system_prompt,
            "history": history_msgs,
            "question": user_message,
        })
        return output.strip() if output and len(output.strip()) > 10 else None
    except Exception:
        return None


def _heuristic_resume_parse(text: str) -> Dict[str, Any]:
    """
    Fallback deterministic parser when LLM is offline or unreachable.
    Extracts key resume components using regex & keyword heuristics without inventing details.
    """
    email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text)
    phone_match = re.search(r"(\+?\d{1,3}[-.\s]?)?(\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}", text)
    linkedin_match = re.search(r"(https?://)?(www\.)?linkedin\.com/in/[\w\-]+", text)
    github_match = re.search(r"(https?://)?(www\.)?github\.com/[\w\-]+", text)

    known_skills = [
        "python", "fastapi", "django", "flask", "postgresql", "sql", "sqlite",
        "mysql", "docker", "kubernetes", "aws", "git", "react", "javascript",
        "typescript", "html", "css", "machine learning", "nlp", "rest api",
        "graphql", "redis", "mongodb", "linux", "c++", "java", "node.js"
    ]
    detected_tech: List[str] = []
    text_lower = text.lower()
    for skill in known_skills:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text_lower):
            detected_tech.append(skill.title() if len(skill) > 3 else skill.upper())

    soft_skills_list = ["communication", "teamwork", "leadership", "problem solving", "adaptability", "critical thinking"]
    detected_soft: List[str] = []
    for soft in soft_skills_list:
        if soft in text_lower:
            detected_soft.append(soft.title())

    # First non-empty line can be candidate name if plausible
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    candidate_name = lines[0] if lines and len(lines[0].split()) <= 4 and "@" not in lines[0] else None

    return {
        "full_name": candidate_name,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0) if phone_match else None,
        "address": None,
        "linkedin": linkedin_match.group(0) if linkedin_match else None,
        "github": github_match.group(0) if github_match else None,
        "portfolio": None,
        "professional_summary": lines[1] if len(lines) > 1 and len(lines[1]) > 30 else None,
        "technical_skills": list(set(detected_tech)),
        "soft_skills": list(set(detected_soft)),
        "education": [],
        "work_experience": [],
        "projects": [],
        "certifications": [],
        "internships": [],
        "languages": [],
        "achievements": [],
        "other_information": []
    }


def parse_resume_with_ai(extracted_text: str) -> Dict[str, Any]:
    """
    Parse resume text into structured JSON matching ResumeDataSchema using Groq LLM.
    Strictly forbids hallucinating or inventing missing details.
    """
    empty_schema = {
        "full_name": None,
        "email": None,
        "phone": None,
        "address": None,
        "linkedin": None,
        "github": None,
        "portfolio": None,
        "professional_summary": None,
        "technical_skills": [],
        "soft_skills": [],
        "education": [],
        "work_experience": [],
        "projects": [],
        "certifications": [],
        "internships": [],
        "languages": [],
        "achievements": [],
        "other_information": []
    }

    if not extracted_text or not extracted_text.strip():
        return empty_schema

    system_prompt = (
        "You are an expert HR and Technical Resume Extraction Engine. "
        "Extract information from the given resume text into exact JSON format. "
        "CRITICAL RULES:\n"
        "1. Do NOT invent, assume, or hallucinate any information.\n"
        "2. If an item is missing or not clearly specified, return null for string fields and empty array [] for lists.\n"
        "3. Output ONLY a valid JSON object matching this schema:\n"
        "{\n"
        '  "full_name": string or null,\n'
        '  "email": string or null,\n'
        '  "phone": string or null,\n'
        '  "address": string or null,\n'
        '  "linkedin": string or null,\n'
        '  "github": string or null,\n'
        '  "portfolio": string or null,\n'
        '  "professional_summary": string or null,\n'
        '  "technical_skills": [string],\n'
        '  "soft_skills": [string],\n'
        '  "education": [{"degree": string, "institution": string, "graduation_year": string/int, "gpa": string/null}],\n'
        '  "work_experience": [{"role": string, "company": string, "duration": string, "description": string}],\n'
        '  "projects": [{"title": string, "technologies": [string], "description": string}],\n'
        '  "certifications": [string],\n'
        '  "internships": [{"role": string, "company": string, "duration": string, "description": string}],\n'
        '  "languages": [string],\n'
        '  "achievements": [string],\n'
        '  "other_information": [string]\n'
        "}"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Extract resume details from this text:\n\n{extracted_text[:12000]}"}
    ]

    llm_output = _call_groq_api(messages, temperature=0.1)
    if llm_output:
        try:
            cleaned = _clean_json_response(llm_output)
            parsed = json.loads(cleaned)
            # Ensure all required keys exist
            for k, default_val in empty_schema.items():
                if k not in parsed or parsed[k] is None:
                    parsed[k] = default_val
            return parsed
        except Exception:
            pass

    # Fallback to heuristic parser
    return _heuristic_resume_parse(extracted_text)


def generate_internship_recommendation_ai(
    role: str,
    company: str,
    matching_skills: List[str],
    missing_skills: List[str],
    match_score: float
) -> Dict[str, Any]:
    """Generate personalized recommendations and learning roadmap using Groq LLM."""
    system_prompt = (
        "You are an AI Career Advisor assisting students and internship seekers. "
        "Analyze the candidate's skill match against the internship role and generate "
        "actionable career advice. Return a valid JSON object with:\n"
        '{"recommendation": "detailed personalized paragraph", "suggested_skills_to_learn": ["skill1", "skill2"]}'
    )

    user_prompt = (
        f"Internship Role: {role} at {company}\n"
        f"Match Score: {match_score:.1f}%\n"
        f"Candidate Matching Skills: {', '.join(matching_skills) if matching_skills else 'None'}\n"
        f"Missing Skills: {', '.join(missing_skills) if missing_skills else 'None'}\n"
        "Provide constructive advice and prioritize the most important skills to learn."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    llm_output = _call_groq_api(messages, temperature=0.3)
    if llm_output:
        try:
            cleaned = _clean_json_response(llm_output)
            data = json.loads(cleaned)
            return {
                "recommendation": data.get("recommendation", ""),
                "suggested_skills_to_learn": data.get("suggested_skills_to_learn", missing_skills)
            }
        except Exception:
            pass

    # Deterministic fallback
    if match_score >= 70:
        rec = f"Great match! You possess strong foundational skills for the {role} position at {company}. Focus on brushing up on {', '.join(missing_skills[:3]) if missing_skills else 'advanced domain patterns'} to ace your interview."
    elif match_score >= 40:
        rec = f"Moderate match for {role} at {company}. You have key matching competencies in {', '.join(matching_skills[:3])}, but closing the gap in {', '.join(missing_skills[:3])} will significantly boost your selection chances."
    else:
        rec = f"You are currently building up skills for {role} at {company}. We recommend prioritizing {', '.join(missing_skills[:4])} through practical hands-on projects before applying."

    return {
        "recommendation": rec,
        "suggested_skills_to_learn": missing_skills[:5]
    }


def generate_interview_questions_ai(
    job_role: str,
    difficulty: str = "Medium",
    count: int = 5,
    candidate_skills: Optional[List[str]] = None,
    resume_context: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Generate role-specific technical, HR, behavioral, and project-based interview questions using Groq LLM."""
    system_prompt = (
        "You are a Senior Technical Interviewer and Hiring Manager. "
        "Generate a curated mix of technical, behavioral, project-based, and HR interview questions "
        "tailored to the given role, difficulty level, and candidate's verified resume skills & projects. "
        "Return a valid JSON object:\n"
        '{"questions": [{"id": 1, "question": "text", "type": "technical" | "hr" | "behavioral" | "project-based", "category": "topic"}]}'
    )

    context_lines = []
    if candidate_skills:
        context_lines.append(f"Candidate's Known Skills: {', '.join(candidate_skills[:20])}.")
    if resume_context:
        if resume_context.get("projects"):
            proj_names = [p.get("title", "") for p in resume_context["projects"][:3] if isinstance(p, dict) and p.get("title")]
            if proj_names:
                context_lines.append(f"Candidate Projects: {', '.join(proj_names)}.")
        if resume_context.get("degree"):
            context_lines.append(f"Education: {resume_context['degree']}.")
        if resume_context.get("experience"):
            context_lines.append(f"Experience: {json.dumps(resume_context['experience'][:2])}.")

    skills_context = ("\n" + "\n".join(context_lines)) if context_lines else ""

    user_prompt = (
        f"Generate {count} interview questions for the role: '{job_role}'.\n"
        f"Difficulty: {difficulty}.{skills_context}\n"
        "Include a balanced mix of technical, project-based (referencing candidate's projects/skills when provided), behavioral, and HR questions."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    llm_output = _call_groq_api(messages, temperature=0.4)
    if llm_output:
        try:
            cleaned = _clean_json_response(llm_output)
            data = json.loads(cleaned)
            questions = data.get("questions", [])
            if isinstance(questions, list) and len(questions) > 0:
                for idx, q in enumerate(questions, start=1):
                    q["id"] = idx
                return questions[:count]
        except Exception:
            pass

    # Heuristic / deterministic fallback bank based on role, difficulty, and skills
    skill_hint = candidate_skills[0] if candidate_skills else job_role
    fallback_questions = [
        {
            "id": 1,
            "question": f"Can you explain your core architectural approach and design decisions when working with {skill_hint} for a {job_role} role?",
            "type": "technical",
            "category": "Architecture & Fundamentals"
        },
        {
            "id": 2,
            "question": f"Describe a challenging bug, edge case, or performance bottleneck you diagnosed in a {job_role} project and how you resolved it.",
            "type": "project-based",
            "category": "Project Deep Dive"
        },
        {
            "id": 3,
            "question": f"How do you ensure data integrity, security, testing coverage, and scalability in a {job_role} system?",
            "type": "technical",
            "category": "System Design"
        },
        {
            "id": 4,
            "question": "Tell me about a time you faced conflicting requirements or a technical disagreement in a team. How did you handle it using the STAR method?",
            "type": "behavioral",
            "category": "Behavioral & Teamwork"
        },
        {
            "id": 5,
            "question": f"Why are you interested in this {job_role} position, and how do your verified skills prepare you to contribute from week one?",
            "type": "hr",
            "category": "Career Motivation"
        }
    ]
    return fallback_questions[:count]


def evaluate_interview_answer_ai(
    job_role: str,
    difficulty: str,
    question: str,
    answer: str
) -> Dict[str, Any]:
    """Evaluate candidate's answer using Groq LLM, returning score (0-10), strengths, weaknesses, and improvement suggestions."""
    system_prompt = (
        "You are an expert Technical Interview Evaluator. Evaluate the candidate's answer to the given question. "
        "Provide an objective score from 0.0 to 10.0, highlight key strengths, identify weaknesses/gaps, and give concrete suggestions for improvement. "
        "Return a valid JSON object formatted as:\n"
        "{\n"
        '  "score": float (between 0.0 and 10.0),\n'
        '  "strengths": [string],\n'
        '  "weaknesses": [string],\n'
        '  "improvement_suggestions": [string],\n'
        '  "detailed_critique": string\n'
        "}"
    )

    user_prompt = (
        f"Job Role: {job_role}\n"
        f"Difficulty: {difficulty}\n"
        f"Question: {question}\n"
        f"Candidate Answer: {answer}\n"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    llm_output = _call_groq_api(messages, temperature=0.2)
    if llm_output:
        try:
            cleaned = _clean_json_response(llm_output)
            data = json.loads(cleaned)
            raw_score = float(data.get("score", 7.0))
            score = max(0.0, min(10.0, round(raw_score, 1)))
            return {
                "score": score,
                "strengths": data.get("strengths", []),
                "weaknesses": data.get("weaknesses", []),
                "improvement_suggestions": data.get("improvement_suggestions", []),
                "detailed_critique": data.get("detailed_critique", "")
            }
        except Exception:
            pass

    # Deterministic fallback evaluation based on answer length and depth
    words = answer.split()
    word_count = len(words)
    if word_count < 10:
        score = 4.0
        strengths = ["Answered directly."]
        weaknesses = ["Lacks concrete examples, technical terminology, and measurable outcomes."]
        suggestions = ["Provide concrete examples, technical depth, and describe outcomes."]
        critique = "The answer is too brief. Elaborate on the reasoning, technologies used, and real-world considerations."
    elif word_count < 40:
        score = 6.5
        strengths = ["Clear and concise response.", "Addresses the main question."]
        weaknesses = ["Could expand further on edge cases and architectural trade-offs."]
        suggestions = ["Include architectural trade-offs and specific metrics or results."]
        critique = "Good baseline answer, but could be enhanced with specific implementation examples or the STAR method."
    else:
        score = 8.5
        strengths = ["Comprehensive explanation with good technical depth.", "Structured thought process."]
        weaknesses = ["Minor opportunity to mention monitoring or failure-recovery metrics."]
        suggestions = ["Consider mentioning edge cases and monitoring/maintenance strategies."]
        critique = "Strong and thorough answer showing relevant domain understanding."

    return {
        "score": score,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "improvement_suggestions": suggestions,
        "detailed_critique": critique
    }


def review_resume_ai(extracted_text: str, target_role: Optional[str] = None) -> Dict[str, Any]:
    """Generate ATS score and resume improvement recommendations using Groq LLM."""
    system_prompt = (
        "You are an ATS (Applicant Tracking System) and Resume Review Specialist. "
        "Analyze the provided resume text and evaluate its ATS compatibility, structure, and impact. "
        "Return a valid JSON object formatted as:\n"
        "{\n"
        '  "ats_score": float (between 0.0 and 100.0),\n'
        '  "summary": string,\n'
        '  "strengths": [string],\n'
        '  "weaknesses": [string],\n'
        '  "formatting_tips": [string],\n'
        '  "keyword_suggestions": [string]\n'
        "}"
    )

    user_prompt = (
        f"Target Role: {target_role or 'Software Engineer / Technology Role'}\n\n"
        f"Resume Content:\n{extracted_text[:12000]}"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    llm_output = _call_groq_api(messages, temperature=0.2)
    if llm_output:
        try:
            cleaned = _clean_json_response(llm_output)
            data = json.loads(cleaned)
            return {
                "ats_score": round(float(data.get("ats_score", 75.0)), 1),
                "summary": data.get("summary", "Resume evaluated for ATS compatibility."),
                "strengths": data.get("strengths", []),
                "weaknesses": data.get("weaknesses", []),
                "formatting_tips": data.get("formatting_tips", []),
                "keyword_suggestions": data.get("keyword_suggestions", [])
            }
        except Exception:
            pass

    # Heuristic fallback ATS evaluation
    word_count = len(extracted_text.split())
    has_skills = any(k in extracted_text.lower() for k in ["python", "sql", "api", "git", "docker"])
    has_contact = "@" in extracted_text

    base_score = 50.0
    if has_contact:
        base_score += 15.0
    if has_skills:
        base_score += 20.0
    if word_count > 150:
        base_score += 10.0

    return {
        "ats_score": min(95.0, base_score),
        "summary": "Resume parsed with good baseline formatting and core technical skills detected.",
        "strengths": [
            "Includes clear contact details.",
            "Relevant technical keywords identified."
        ],
        "weaknesses": [
            "Quantify achievements with measurable business impact metrics where possible.",
            "Ensure standard single-column ATS readable headers."
        ],
        "formatting_tips": [
            "Use clear standard section headers: Experience, Skills, Education.",
            "Avoid multi-column tables or complex graphical bars."
        ],
        "keyword_suggestions": [
            "CI/CD", "Unit Testing", "RESTful APIs", "System Architecture"
        ]
    }


def generate_learning_roadmap_ai(target_role: str, skills_to_learn: List[str]) -> Dict[str, Any]:
    """Generate structured learning roadmap and recommended resources using Groq LLM."""
    system_prompt = (
        "You are an AI Tech Career Mentor. Create a structured learning roadmap "
        "to help a student master the required missing skills for their target role. "
        "Return a valid JSON object formatted as:\n"
        "{\n"
        '  "title": string,\n'
        '  "description": string,\n'
        '  "resources": [\n'
        '    {"title": string, "skill": string, "provider": string, "url": string, "resource_type": string, "estimated_hours": float}\n'
        '  ]\n'
        "}"
    )

    user_prompt = (
        f"Target Role: {target_role}\n"
        f"Skills to cover: {', '.join(skills_to_learn) if skills_to_learn else 'Core foundations'}\n"
        "Provide 3-6 curated, actionable learning milestones with estimated hours."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    llm_output = _call_groq_api(messages, temperature=0.3)
    if llm_output:
        try:
            cleaned = _clean_json_response(llm_output)
            data = json.loads(cleaned)
            return {
                "title": data.get("title", f"Mastery Roadmap for {target_role}"),
                "description": data.get("description", f"Targeted learning path to achieve proficiency in {target_role}."),
                "resources": data.get("resources", [])
            }
        except Exception:
            pass

    # Heuristic fallback roadmap
    resources = []
    skills = skills_to_learn if skills_to_learn else ["Core Foundations", "Database Design", "API Architecture"]
    for s in skills[:5]:
        resources.append({
            "title": f"Mastering {s} for {target_role}",
            "skill": s,
            "provider": "Official Documentation & Practical Lab",
            "url": f"https://developer.mozilla.org/search?q={s}",
            "resource_type": "Tutorial & Project",
            "estimated_hours": 12.0
        })

    return {
        "title": f"{target_role} Acceleration Roadmap",
        "description": f"Curated roadmap focusing on key high-demand competencies for {target_role}.",
        "resources": resources
    }
