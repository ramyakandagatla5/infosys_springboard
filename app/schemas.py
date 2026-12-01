from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ==========================================
# AUTHENTICATION & USER SCHEMAS
# ==========================================

class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120, description="User's full name")
    username: Optional[str] = Field(None, min_length=3, max_length=80, description="Unique username")
    email: EmailStr = Field(..., description="Valid unique email address")
    password: str = Field(..., min_length=6, max_length=128, description="Password with minimum 6 characters")
    confirm_password: Optional[str] = Field(None, description="Password confirmation")


class UserLoginRequest(BaseModel):
    email: Optional[str] = Field(None, description="Registered email or username")
    identifier: Optional[str] = Field(None, description="Registered username or email")
    password: str


class UserResponse(BaseModel):
    id: int
    full_name: str
    username: Optional[str] = None
    email: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int = 30
    user: Optional[UserResponse] = None


class TokenData(BaseModel):
    user_id: Optional[int] = None
    email: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str
    reset_token: Optional[str] = Field(
        None, description="Reset token provided for test/client usage in development"
    )


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., description="Valid password reset token")
    new_password: str = Field(..., min_length=6, max_length=128, description="New secure password")


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=128)


class MessageResponse(BaseModel):
    message: str


# ==========================================
# USER PROFILE SCHEMAS
# ==========================================

class ProfileBase(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    date_of_birth: Optional[str] = None
    education: Optional[str] = None
    university: Optional[str] = None
    graduation_year: Optional[int] = None
    technical_skills: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    career_interests: List[str] = Field(default_factory=list)
    preferred_role: Optional[str] = None
    preferred_location: Optional[str] = None
    bio: Optional[str] = None
    college_name: Optional[str] = None
    degree: Optional[str] = None
    branch: Optional[str] = None
    cgpa: Optional[Any] = None
    preferred_work_mode: Optional[str] = None
    target_job_role: Optional[str] = None


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    date_of_birth: Optional[str] = None
    education: Optional[str] = None
    university: Optional[str] = None
    graduation_year: Optional[int] = None
    technical_skills: Optional[List[str]] = None
    soft_skills: Optional[List[str]] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    career_interests: Optional[List[str]] = None
    preferred_role: Optional[str] = None
    preferred_location: Optional[str] = None
    bio: Optional[str] = None
    college_name: Optional[str] = None
    degree: Optional[str] = None
    branch: Optional[str] = None
    cgpa: Optional[Any] = None
    preferred_work_mode: Optional[str] = None
    target_job_role: Optional[str] = None


class ProfileResponse(ProfileBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# RESUME PARSING & ATS REVIEW SCHEMAS
# ==========================================

class ResumeDataSchema(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None
    professional_summary: Optional[str] = None
    technical_skills: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    education: List[Dict[str, Any]] = Field(default_factory=list)
    work_experience: List[Dict[str, Any]] = Field(default_factory=list)
    projects: List[Dict[str, Any]] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    internships: List[Dict[str, Any]] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    other_information: List[str] = Field(default_factory=list)


class ResumeUpdateSchema(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    professional_summary: Optional[str] = None
    skills: Optional[List[str]] = None
    technical_skills: Optional[List[str]] = None
    soft_skills: Optional[List[str]] = None
    languages: Optional[List[str]] = None
    education: Optional[List[Dict[str, Any]]] = None
    experience: Optional[List[Dict[str, Any]]] = None
    projects: Optional[List[Dict[str, Any]]] = None
    certifications: Optional[List[str]] = None
    internships: Optional[List[Dict[str, Any]]] = None
    achievements: Optional[List[str]] = None


class ResumeReviewResponse(BaseModel):
    id: int
    resume_id: int
    ats_score: float
    summary: Optional[str] = None
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    formatting_tips: List[str] = Field(default_factory=list)
    keyword_suggestions: List[str] = Field(default_factory=list)
    reviewed_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResumeResponse(BaseModel):
    id: int
    user_id: int
    filename: str
    file_path: str
    file_type: str
    extracted_text: Optional[str] = None
    extracted_data: Optional[Dict[str, Any]] = None
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# INTERNSHIP SCHEMAS
# ==========================================

class InternshipBase(BaseModel):
    company_name: str
    role: str
    description: Optional[str] = None
    required_skills: List[str] = Field(default_factory=list)
    location: Optional[str] = None
    work_mode: Optional[str] = "Remote"
    duration: Optional[str] = None
    stipend: Optional[str] = None
    eligibility: Optional[str] = None
    application_url: Optional[str] = None
    deadline: Optional[str] = None
    preferred_skills: List[str] = Field(default_factory=list)
    education_requirements: Optional[str] = None
    experience_requirements: Optional[str] = None
    responsibilities: Optional[str] = None
    application_deadline: Optional[str] = None
    is_sample_data: bool = False
    is_active: bool = True


class InternshipCreate(InternshipBase):
    pass


class InternshipResponse(InternshipBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InternshipRecommendationResponse(BaseModel):
    internship: InternshipResponse
    match_score: float
    matching_skills: List[str]
    missing_skills: List[str]
    recommendation: str
    suggested_skills_to_learn: List[str]
    skills_compatibility: Optional[float] = None
    domain_fit: Optional[float] = None
    rag_similarity: Optional[float] = None


# ==========================================
# APPLICATION TRACKER SCHEMAS
# ==========================================

class ApplicationCreate(BaseModel):
    internship_id: int
    status: str = Field("applied", description="Status: saved, applied, interviewing, offered, rejected")
    notes: Optional[str] = None


class ApplicationUpdate(BaseModel):
    status: Optional[str] = Field(None, description="Updated status: saved, applied, interviewing, offered, rejected")
    notes: Optional[str] = None


class ApplicationResponse(BaseModel):
    id: int
    user_id: int
    internship_id: int
    status: str
    notes: Optional[str] = None
    applied_at: datetime
    updated_at: datetime
    internship: Optional[InternshipResponse] = None

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# AI LEARNING ROADMAP SCHEMAS
# ==========================================

class RoadmapGenerateRequest(BaseModel):
    target_role: str = Field(..., description="Target job title (e.g. Backend Developer)")
    skills_to_learn: Optional[List[str]] = Field(
        None, description="Specific skills to cover. If omitted, uses gaps from user's latest resume & internships."
    )


class LearningResourceResponse(BaseModel):
    id: int
    roadmap_id: int
    title: str
    skill: str
    provider: Optional[str] = None
    url: Optional[str] = None
    resource_type: str
    estimated_hours: Optional[float] = None
    is_completed: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LearningRoadmapResponse(BaseModel):
    id: int
    user_id: int
    title: str
    target_role: str
    description: Optional[str] = None
    missing_skills_covered: List[str]
    created_at: datetime
    resources: List[LearningResourceResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# INTERVIEW PREPARATION SCHEMAS
# ==========================================

class InterviewGenerateRequest(BaseModel):
    job_role: str = Field(..., description="Target role, e.g. 'Backend Developer'")
    difficulty: str = Field(
        "Medium", description="Interview difficulty level: Easy, Medium, or Hard"
    )
    question_count: int = Field(5, ge=1, le=10, description="Number of questions to generate")
    candidate_skills: Optional[List[str]] = Field(
        None, description="Candidate's known skills from resume for context-aware question generation"
    )


class InterviewQuestionItem(BaseModel):
    id: int
    question: str
    type: str = "technical"
    category: Optional[str] = None


class InterviewSessionResponse(BaseModel):
    id: int
    user_id: int
    job_role: str
    difficulty: str
    questions: List[Dict[str, Any]]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InterviewAnswerRequest(BaseModel):
    question: str = Field(..., description="The interview question being answered")
    answer: str = Field(..., min_length=3, description="Candidate's detailed answer")


class InterviewFeedbackItem(BaseModel):
    score: float
    strengths: List[str]
    improvement_suggestions: List[str]
    detailed_critique: str


class InterviewAnswerResponse(BaseModel):
    id: int
    session_id: int
    question: str
    answer: str
    score: float
    ai_feedback: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InterviewFeedbackSummary(BaseModel):
    session_id: int
    job_role: str
    difficulty: str
    average_score: float
    total_questions: int
    answered_questions: int
    detailed_feedback: List[InterviewAnswerResponse]


# ==========================================
# COVER LETTER SCHEMAS
# ==========================================

class CoverLetterGenerateRequest(BaseModel):
    internship_id: int = Field(..., description="Target internship ID")
    resume_id: Optional[int] = Field(None, description="Specific resume ID to base the letter on (defaults to latest)")


class CoverLetterUpdate(BaseModel):
    content: str = Field(..., min_length=20, description="Updated cover letter content")


class CoverLetterResponse(BaseModel):
    id: int
    user_id: int
    internship_id: int
    content: str
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# SKILL GAP ANALYSIS SCHEMAS
# ==========================================

class SkillGapAnalyzeRequest(BaseModel):
    internship_id: Optional[int] = Field(None, description="Specific internship ID to analyze against")
    target_role: Optional[str] = Field(None, description="Target role name (e.g. 'Backend Developer')")


class SkillGapItem(BaseModel):
    skill_name: str
    importance: str
    learning_recommendation: str
    suggested_projects: List[str] = Field(default_factory=list)
    practice_topics: List[str] = Field(default_factory=list)
    priority: str = "Medium"


class SkillGapAnalysisResponse(BaseModel):
    target_role: str
    existing_skills: List[str]
    missing_skills: List[str]
    partially_matching_skills: List[str]
    skill_gap_details: List[SkillGapItem]
    learning_roadmap_summary: str
    overall_readiness_percentage: float
    secondary_skills: List[str] = Field(default_factory=list)
    resume_filename: Optional[str] = None
    total_candidate_skills: int = 0


# ==========================================
# AI CHATBOT SCHEMAS
# ==========================================

class ChatSessionCreateRequest(BaseModel):
    title: Optional[str] = Field("New Conversation", max_length=150, description="Optional title for the chat session")


class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=3000, description="Message to the AI career assistant")
    session_id: Optional[int] = Field(None, description="Existing session ID. A new session is started if omitted.")


class ContextDocItem(BaseModel):
    id: Optional[str] = None
    similarity: Optional[float] = None
    title: Optional[str] = None
    section: Optional[str] = None
    snippet: Optional[str] = None


class ChatMessageResponse(BaseModel):
    session_id: int
    user_message: str
    assistant_response: str
    context_used: bool = False
    context_docs: Optional[List[Dict[str, Any]]] = None


class ChatSessionResponse(BaseModel):
    id: int
    user_id: int
    title: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatHistoryMessage(BaseModel):
    id: int
    role: str
    content: str
    context_docs: Optional[List[Dict[str, Any]]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatHistoryResponse(BaseModel):
    session_id: int
    title: str
    messages: List[ChatHistoryMessage]


class KnowledgeReindexResponse(BaseModel):
    status: str
    backend: str
    chunk_count: int
    document_path: str


class KnowledgeInfoResponse(BaseModel):
    status: str
    backend: str
    chunk_count: int
    document_path: str
    sample_sections: List[str]

