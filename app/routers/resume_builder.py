import io
import json
import re
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Resume, User, UserProfile
from app.services.ai_service import _call_groq_api, _clean_json_response

router = APIRouter(prefix="/api/resume-builder", tags=["Resume & CV Builder"])


class TailorResumeRequest(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=200)
    job_description: Optional[str] = ""


class CustomCoverLetterRequest(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=200)
    target_role: str = Field(..., min_length=2, max_length=200)
    letter_tone: Optional[str] = "Professional & Polished"
    job_description: Optional[str] = ""


class ExportPdfRequest(BaseModel):
    mode: str = Field("cv", description="cv | tailored | cover_letter")
    target_role: Optional[str] = None
    tailored_summary: Optional[str] = None
    ats_keywords: Optional[List[str]] = None
    impact_bullets: Optional[List[str]] = None
    cover_letter_text: Optional[str] = None
    company_name: Optional[str] = None


def _collect_user_cv_context(db: Session, user: User) -> Dict[str, Any]:
    """Merge User, UserProfile, and latest Resume extracted_data into a single unified dict."""
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )
    ext = (latest_resume.extracted_data or {}) if latest_resume else {}

    tech_skills = list(
        dict.fromkeys(
            [
                s.strip()
                for s in (
                    list(ext.get("technical_skills") or [])
                    + list(ext.get("skills") or [])
                    + list(profile.technical_skills or [] if profile else [])
                )
                if isinstance(s, str) and s.strip()
            ]
        )
    )
    soft_skills = list(
        dict.fromkeys(
            [
                s.strip()
                for s in (
                    list(ext.get("soft_skills") or [])
                    + list(profile.soft_skills or [] if profile else [])
                )
                if isinstance(s, str) and s.strip()
            ]
        )
    )

    education = list(ext.get("education") or [])
    if not education and profile and (profile.university or profile.degree or profile.college_name):
        education = [
            {
                "degree": profile.degree or "Degree",
                "institution": profile.university or profile.college_name or "",
                "graduation_year": str(profile.graduation_year or ""),
                "gpa": profile.cgpa,
            }
        ]

    experience = list(ext.get("work_experience") or ext.get("experience") or [])
    internships = list(ext.get("internships") or [])
    projects = list(ext.get("projects") or [])
    certifications = list(ext.get("certifications") or [])
    achievements = list(ext.get("achievements") or [])
    languages = list(ext.get("languages") or [])

    return {
        "full_name": user.full_name,
        "email": user.email,
        "phone": (profile.phone if profile and profile.phone else None) or ext.get("phone") or "",
        "location": (profile.address if profile and profile.address else None) or ext.get("address") or "",
        "linkedin_url": (profile.linkedin_url if profile and profile.linkedin_url else None) or ext.get("linkedin") or "",
        "github_url": (profile.github_url if profile and profile.github_url else None) or ext.get("github") or "",
        "portfolio_url": (profile.portfolio_url if profile and profile.portfolio_url else None) or ext.get("portfolio") or "",
        "university": (profile.university if profile else None) or (profile.college_name if profile else None) or "",
        "degree": (profile.degree if profile else None) or "",
        "graduation_year": str(profile.graduation_year) if profile and profile.graduation_year else "",
        "target_role": (profile.target_job_role or profile.preferred_role) if profile else "",
        "summary": (profile.bio if profile and profile.bio else None) or ext.get("professional_summary") or "",
        "technical_skills": tech_skills,
        "soft_skills": soft_skills,
        "education": education,
        "experience": experience + internships,
        "projects": projects,
        "certifications": certifications,
        "achievements": achievements,
        "languages": languages,
        "resume_filename": latest_resume.filename if latest_resume else None,
        "has_resume": bool(latest_resume),
    }


def _extract_jd_keywords(job_description: str, target_role: str) -> List[str]:
    """Extract clean role & job-description technical keywords deterministically."""
    role_lower = target_role.lower()
    role_defaults = {
        "ai": ["Python", "Machine Learning", "LLMs", "RAG", "LangChain", "PyTorch", "Vector Databases", "FastAPI"],
        "ml": ["Python", "Scikit-Learn", "TensorFlow", "PyTorch", "Feature Engineering", "Model Evaluation", "Pandas"],
        "data": ["Python", "SQL", "Pandas", "NumPy", "Data Visualization", "ETL Pipelines", "PostgreSQL"],
        "backend": ["Python", "FastAPI", "Node.js", "REST APIs", "PostgreSQL", "Docker", "Redis", "Git"],
        "frontend": ["React", "TypeScript", "JavaScript", "HTML5", "CSS3", "Tailwind CSS", "REST APIs", "Responsive UI"],
        "full stack": ["React", "Node.js", "Python", "FastAPI", "PostgreSQL", "TypeScript", "Docker", "Git"],
        "cloud": ["AWS", "Docker", "Kubernetes", "CI/CD", "Terraform", "Linux", "Monitoring"],
    }
    keywords: List[str] = []
    for k, vals in role_defaults.items():
        if k in role_lower:
            keywords.extend(vals)
    if not keywords:
        keywords = ["Python", "SQL", "Git", "REST APIs", "System Design", "Problem Solving", "Unit Testing"]

    if job_description:
        tech_vocab = [
            "Python", "FastAPI", "Django", "Flask", "React", "TypeScript", "JavaScript", "Node.js",
            "PostgreSQL", "SQL", "MongoDB", "Redis", "Docker", "Kubernetes", "AWS", "GCP", "Azure",
            "PyTorch", "TensorFlow", "Scikit-Learn", "Pandas", "NumPy", "Streamlit", "LangChain",
            "RAG", "LLMs", "Machine Learning", "Artificial Intelligence", "Git", "CI/CD", "REST API",
            "GraphQL", "Microservices", "Linux", "Java", "C++"
        ]
        jd_lower = job_description.lower()
        for term in tech_vocab:
            if term.lower() in jd_lower and term not in keywords:
                keywords.insert(0, term)

    return list(dict.fromkeys(keywords))[:12]


@router.get("/cv-data", summary="Get merged user CV data from profile and latest resume")
def get_cv_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _collect_user_cv_context(db, current_user)


@router.post("/tailor", summary="Tailor resume summary, ATS keywords, and STAR bullets for a specific role")
def tailor_resume_for_role(
    payload: TailorResumeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ctx = _collect_user_cv_context(db, current_user)
    target_role = " ".join(payload.target_role.split())
    jd = (payload.job_description or "").strip()

    skills = ctx["technical_skills"]
    projects = ctx["projects"]
    experience = ctx["experience"]
    edu_text = ", ".join(
        f"{e.get('degree', '')} at {e.get('institution', '')}".strip()
        for e in ctx["education"][:2]
        if isinstance(e, dict)
    )

    system_prompt = (
        "You are an expert ATS Resume Optimization Strategist. "
        "Tailor the candidate's ACTUAL profile and resume data for the target role. "
        "STRICT RULES:\n"
        "1. Use ONLY the candidate's real skills, degree, projects, and experience provided below.\n"
        "2. Do NOT copy generic filler or invent employers/degrees.\n"
        "3. Tailor the summary, ATS keywords, and STAR-format bullets specifically to the Target Role and Job Description.\n"
        "4. Return strictly valid JSON matching:\n"
        '{"tailored_summary": "3-4 sentence paragraph", "ats_keywords": ["kw1", ...], "impact_bullets": ["bullet1", "bullet2", "bullet3", "bullet4"]}'
    )

    user_prompt = (
        f"CANDIDATE NAME: {ctx['full_name']}\n"
        f"EDUCATION: {edu_text or ctx.get('degree') or 'Computer Science Student'}\n"
        f"CURRENT BIO: {ctx.get('summary') or ''}\n"
        f"VERIFIED SKILLS: {', '.join(skills)}\n"
        f"PROJECTS: {json.dumps(projects[:4])}\n"
        f"EXPERIENCE: {json.dumps(experience[:4])}\n\n"
        f"TARGET ROLE: {target_role}\n"
        f"JOB DESCRIPTION / KEYWORDS: {jd or 'Standard industry expectations for ' + target_role}\n"
    )

    llm_out = _call_groq_api(
        [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        temperature=0.25,
        json_mode=True,
    )

    if llm_out:
        try:
            parsed = json.loads(_clean_json_response(llm_out))
            summary = parsed.get("tailored_summary") or ""
            kws = [str(k).strip() for k in (parsed.get("ats_keywords") or []) if str(k).strip()]
            bullets = [str(b).strip() for b in (parsed.get("impact_bullets") or []) if str(b).strip()]
            if summary and bullets:
                return {
                    "target_role": target_role,
                    "tailored_summary": summary,
                    "ats_keywords": kws[:14],
                    "impact_bullets": bullets[:5],
                    "resume_filename": ctx["resume_filename"],
                    "candidate_name": ctx["full_name"],
                }
        except Exception:
            pass

    # Grounded dynamic deterministic fallback using user's actual skills/projects/education
    top_skills = skills[:6] if skills else ["Python", "SQL", "Problem Solving"]
    jd_kws = _extract_jd_keywords(jd, target_role)
    merged_kws = list(dict.fromkeys(skills[:8] + jd_kws))[:12]

    deg_phrase = ctx.get("degree") or "Computer Science"
    univ_phrase = f" at {ctx['university']}" if ctx.get("university") else ""
    summary = (
        f"{deg_phrase} candidate{univ_phrase} targeting a {target_role} position, "
        f"bringing hands-on proficiency in {', '.join(top_skills[:4])}. "
        f"Experienced in building and deploying real-world software solutions"
        + (f" including {projects[0].get('title', 'technical projects')}" if projects else "")
        + f", with strong focus on writing clean, scalable, production-ready code for {target_role} workflows."
    )

    bullets: List[str] = []
    for p in projects[:3]:
        if isinstance(p, dict) and p.get("title"):
            p_tech = ", ".join(p.get("technologies") or top_skills[:3])
            p_desc = (p.get("description") or "implemented end-to-end solution").rstrip(".")
            bullets.append(
                f"Engineered {p['title']} leveraging {p_tech}; {p_desc}, aligning directly with {target_role} architecture standards."
            )
    for e in experience[:2]:
        if isinstance(e, dict) and (e.get("role") or e.get("company")):
            e_desc = (e.get("description") or "delivered reliable production modules").rstrip(".")
            bullets.append(
                f"Contributed as {e.get('role', 'Engineer')} at {e.get('company', 'organization')}; {e_desc}."
            )
    if len(bullets) < 3:
        bullets.append(
            f"Applied {', '.join(top_skills[:4])} to build modular applications tailored for {target_role} requirements, ensuring clean API contracts and reliable data persistence."
        )
    if len(bullets) < 4:
        bullets.append(
            f"Collaborated across technical workflows utilizing {', '.join(merged_kws[:4])}, documenting test cases and optimizing query/runtime performance."
        )

    return {
        "target_role": target_role,
        "tailored_summary": summary,
        "ats_keywords": merged_kws,
        "impact_bullets": bullets[:5],
        "resume_filename": ctx["resume_filename"],
        "candidate_name": ctx["full_name"],
    }


@router.post("/cover-letter", summary="Generate custom role & company cover letter grounded in user's profile and resume")
def generate_custom_cover_letter(
    payload: CustomCoverLetterRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ctx = _collect_user_cv_context(db, current_user)
    company = payload.company_name.strip()
    role = " ".join(payload.target_role.split())
    tone = payload.letter_tone or "Professional & Polished"
    jd = (payload.job_description or "").strip()

    system_prompt = (
        "You are an expert Career Writer. Write a tailored, authentic cover letter using ONLY the candidate's "
        "actual skills, degree, projects, and experience provided. NEVER invent degrees, jobs, or metrics. "
        f"Match the requested tone: {tone}. "
        'Return strictly valid JSON: {"cover_letter": "full cover letter text"}'
    )
    user_prompt = (
        f"CANDIDATE:\nName: {ctx['full_name']}\nEmail: {ctx['email']}\nPhone: {ctx['phone']}\n"
        f"University: {ctx['university']}\nDegree: {ctx['degree']}\n"
        f"Technical Skills: {', '.join(ctx['technical_skills'])}\n"
        f"Summary: {ctx['summary']}\n"
        f"Projects: {json.dumps(ctx['projects'][:3])}\n"
        f"Experience: {json.dumps(ctx['experience'][:2])}\n\n"
        f"TARGET APPLICATION:\nCompany: {company}\nRole: {role}\nContext/JD: {jd}"
    )

    llm_out = _call_groq_api(
        [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        temperature=0.3,
        json_mode=True,
    )
    if llm_out:
        try:
            data = json.loads(_clean_json_response(llm_out))
            letter = data.get("cover_letter", "").strip()
            if len(letter) > 100:
                return {"cover_letter": letter, "company_name": company, "target_role": role}
        except Exception:
            pass

    contact_parts = [p for p in [ctx["email"], ctx["phone"], ctx["location"]] if p]
    header = f"{ctx['full_name']}\n{' | '.join(contact_parts)}\n"
    skills_txt = ", ".join(ctx["technical_skills"][:7]) or "software engineering"
    edu_phrase = (
        f"As a {ctx['degree']} student at {ctx['university']}, "
        if ctx["degree"] and ctx["university"]
        else f"As a technology candidate specializing in {skills_txt}, "
    )
    proj_sentence = ""
    if ctx["projects"]:
        p0 = ctx["projects"][0]
        if isinstance(p0, dict) and p0.get("title"):
            proj_sentence = f'Specifically, in my project "{p0["title"]}", I applied {skills_txt} to solve practical engineering problems. '

    letter = (
        f"{header}\n"
        f"Dear Hiring Team at {company},\n\n"
        f"{edu_phrase}I am excited to apply for the {role} position at {company}. "
        f"With hands-on experience in {skills_txt}, I am eager to contribute directly to your engineering initiatives.\n\n"
        f"{proj_sentence}"
        f"My academic and technical background aligns closely with the demands of the {role} role"
        + (f", particularly regarding {jd[:140]}" if jd else "")
        + ". I bring strong analytical discipline, clean implementation habits, and enthusiasm for building impactful solutions.\n\n"
        f"Thank you for your time and consideration. I look forward to the opportunity to discuss how my skills can add value to {company}.\n\n"
        f"Sincerely,\n{ctx['full_name']}"
    )
    return {"cover_letter": letter, "company_name": company, "target_role": role}


def _esc(val: Any) -> str:
    """Escape XML special characters for ReportLab Paragraph markup."""
    s = str(val or "")
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


@router.post("/export-pdf", summary="Export Full CV, Tailored Resume, or Cover Letter as a formatted PDF")
def export_pdf(
    payload: ExportPdfRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ctx = _collect_user_cv_context(db, current_user)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"{ctx['full_name']} - {payload.mode.upper()}",
    )

    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "CVName", parent=styles["Heading1"], fontSize=18, leading=22,
        textColor=colors.HexColor("#1e1b4b"), spaceAfter=4, fontName="Helvetica-Bold"
    )
    sub_style = ParagraphStyle(
        "CVSub", parent=styles["Normal"], fontSize=9.5, leading=13,
        textColor=colors.HexColor("#475569"), spaceAfter=8
    )
    section_style = ParagraphStyle(
        "CVSection", parent=styles["Heading2"], fontSize=11, leading=14,
        textColor=colors.HexColor("#4338ca"), spaceBefore=10, spaceAfter=4, fontName="Helvetica-Bold"
    )
    body_style = ParagraphStyle(
        "CVBody", parent=styles["Normal"], fontSize=9.5, leading=13.5,
        textColor=colors.HexColor("#1e293b"), spaceAfter=4
    )
    bold_style = ParagraphStyle(
        "CVBold", parent=styles["Normal"], fontSize=9.8, leading=13.5,
        textColor=colors.HexColor("#0f172a"), fontName="Helvetica-Bold", spaceAfter=2
    )

    story: List[Any] = []

    if payload.mode == "cover_letter" and payload.cover_letter_text:
        story.append(Paragraph(_esc(ctx["full_name"]), name_style))
        contact = "  |  ".join([p for p in [ctx["email"], ctx["phone"], ctx["location"]] if p])
        if contact:
            story.append(Paragraph(_esc(contact), sub_style))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1")))
        story.append(Spacer(1, 12))
        for para in payload.cover_letter_text.split("\n\n"):
            if para.strip():
                story.append(Paragraph(_esc(para.strip()).replace("\n", "<br/>"), body_style))
                story.append(Spacer(1, 6))
        filename = f"{ctx['full_name'].replace(' ', '_')}_Cover_Letter.pdf"
    else:
        # Full CV or Tailored Resume PDF
        story.append(Paragraph(_esc(ctx["full_name"]), name_style))
        role_display = payload.target_role or ctx.get("target_role") or ""
        if role_display:
            story.append(Paragraph(f"<b>Target Role:</b> {_esc(role_display)}", body_style))
        contact = "  |  ".join(
            [p for p in [ctx["email"], ctx["phone"], ctx["location"], ctx["linkedin_url"], ctx["github_url"]] if p]
        )
        if contact:
            story.append(Paragraph(_esc(contact), sub_style))
        story.append(HRFlowable(width="100%", thickness=1.2, color=colors.HexColor("#4338ca")))

        # Summary
        summary_text = payload.tailored_summary if (payload.mode == "tailored" and payload.tailored_summary) else ctx.get("summary")
        if summary_text:
            story.append(Paragraph("PROFESSIONAL SUMMARY", section_style))
            story.append(Paragraph(_esc(summary_text), body_style))

        # Skills
        skills_list = payload.ats_keywords if (payload.mode == "tailored" and payload.ats_keywords) else ctx["technical_skills"]
        if skills_list or ctx["soft_skills"]:
            story.append(Paragraph("TECHNICAL & CORE COMPETENCIES", section_style))
            if skills_list:
                story.append(Paragraph(f"<b>Technical Skills:</b> {_esc(', '.join(skills_list))}", body_style))
            if ctx["soft_skills"]:
                story.append(Paragraph(f"<b>Soft Skills:</b> {_esc(', '.join(ctx['soft_skills']))}", body_style))

        # Tailored Impact Highlights (if tailored mode)
        if payload.mode == "tailored" and payload.impact_bullets:
            story.append(Paragraph("ROLE-ALIGNED IMPACT HIGHLIGHTS", section_style))
            for b in payload.impact_bullets:
                story.append(Paragraph(f"• {_esc(b)}", body_style))

        # Education
        if ctx["education"]:
            story.append(Paragraph("EDUCATION", section_style))
            for edu in ctx["education"]:
                if isinstance(edu, dict):
                    deg = edu.get("degree") or "Degree"
                    inst = edu.get("institution") or edu.get("university") or ""
                    yr = edu.get("graduation_year") or ""
                    gpa = f" | GPA: {edu['gpa']}" if edu.get("gpa") else ""
                    story.append(Paragraph(_esc(deg), bold_style))
                    line = f"{inst}  {f'({yr})' if yr else ''}{gpa}".strip()
                    if line:
                        story.append(Paragraph(_esc(line), sub_style))

        # Experience & Internships
        if ctx["experience"]:
            story.append(Paragraph("EXPERIENCE & INTERNSHIPS", section_style))
            for exp in ctx["experience"]:
                if isinstance(exp, dict):
                    title_line = f"{exp.get('role', 'Role')} — {exp.get('company', '')}".strip(" —")
                    if exp.get("duration"):
                        title_line += f" ({exp['duration']})"
                    story.append(Paragraph(_esc(title_line), bold_style))
                    if exp.get("description"):
                        story.append(Paragraph(f"• {_esc(exp['description'])}", body_style))

        # Projects
        if ctx["projects"]:
            story.append(Paragraph("PROJECTS", section_style))
            for proj in ctx["projects"]:
                if isinstance(proj, dict):
                    p_title = proj.get("title") or "Project"
                    p_tech = ", ".join(proj.get("technologies") or [])
                    header_line = f"{p_title}" + (f" ({p_tech})" if p_tech else "")
                    story.append(Paragraph(_esc(header_line), bold_style))
                    if proj.get("description"):
                        story.append(Paragraph(f"• {_esc(proj['description'])}", body_style))

        # Certifications & Achievements
        if ctx["certifications"]:
            story.append(Paragraph("CERTIFICATIONS", section_style))
            for c in ctx["certifications"]:
                story.append(Paragraph(f"• {_esc(c)}", body_style))

        if ctx["achievements"]:
            story.append(Paragraph("ACHIEVEMENTS", section_style))
            for a in ctx["achievements"]:
                story.append(Paragraph(f"• {_esc(a)}", body_style))

        safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", ctx["full_name"]).strip("_") or "Candidate"
        suffix = "Tailored_Resume" if payload.mode == "tailored" else "Full_CV"
        filename = f"{safe_name}_{suffix}.pdf"

    doc.build(story)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
