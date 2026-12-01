import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.database import create_tables
from app.routers import (
    applications,
    auth,
    chatbot,
    cover_letter,
    internship_routes,
    internships,
    interviews,
    profiles,
    resume_builder,
    resume_routes,
    resumes,
    roadmaps,
    skills,
    users,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure uploads, outputs, and vector_db folders exist
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("outputs", exist_ok=True)
    os.makedirs("vector_db", exist_ok=True)
    # Ensure all database tables exist
    create_tables()
    yield


app = FastAPI(
    title="AI Career Companion Agent API",
    description=(
        "Production-style backend for AI-powered career companion agent providing "
        "JWT authentication, user profile management, PDF/DOCX resume extraction via Groq LLM, "
        "intelligent internship skill matching & ranking, and AI mock interview simulations."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    openapi_tags=[
        {
            "name": "Authentication",
            "description": "User registration, JWT login, logout with denylist, and password resets.",
        },
        {
            "name": "Users",
            "description": "Account management and user profile deletion.",
        },
        {
            "name": "User Profiles",
            "description": "Candidate skills, education, links, and career preferences.",
        },
        {
            "name": "Resumes & AI Parsing",
            "description": "Upload PDF/DOCX resumes, extract structured fields, and analyze via Groq LLM.",
        },
        {
            "name": "Internships & Matching",
            "description": "Internship listings, skill gap analysis, and AI-ranked recommendations.",
        },
        {
            "name": "AI Interview Preparation",
            "description": "Generate dynamic interview questions, submit answers, and receive scoring & feedback.",
        },
        {
            "name": "Internship Applications Tracker",
            "description": "Track application status from saved → applied → interviewing → offered/rejected.",
        },
        {
            "name": "Resume Parser (Assignment 1)",
            "description": "Upload PDF resumes, extract structured JSON with Regex + Groq LLM, and parse raw text.",
        },
        {
            "name": "RAG Internship Matching (Assignment 2)",
            "description": "Semantic RAG matching using dense embeddings, ChromaDB vector store, and Groq LLM explanations.",
        },
        {
            "name": "Cover Letter Generation",
            "description": "AI-powered personalized cover letter generation for specific internships.",
        },
        {
            "name": "Skill Gap Analysis",
            "description": "Analyze technical and soft skill gaps against target roles and generate roadmaps.",
        },
        {
            "name": "AI Career Companion Chatbot",
            "description": "RAG-based conversational AI assistant with product knowledge and conversational memory.",
        },
    ]
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(profiles.router)
app.include_router(resumes.router)
app.include_router(internships.router)
app.include_router(interviews.router)
app.include_router(applications.router)
app.include_router(roadmaps.router)
app.include_router(resume_routes.router)
app.include_router(internship_routes.router)
app.include_router(cover_letter.router)
app.include_router(resume_builder.router)
app.include_router(skills.router)
app.include_router(chatbot.router)


# Mount frontend assets and static files
if os.path.exists(os.path.join("frontend", "dist", "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join("frontend", "dist", "assets")), name="assets")
elif os.path.exists(os.path.join("static", "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join("static", "assets")), name="assets")

if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", tags=["Web Application"])
def serve_website(request: Request):
    """
    Main web application UI. Returns interactive React SPA website for browser requests
    and JSON status for API programmatic consumers.
    """
    accept = request.headers.get("accept", "")
    dist_index = os.path.join("frontend", "dist", "index.html")
    static_index = os.path.join("static", "index.html")

    if os.path.exists(dist_index):
        return FileResponse(dist_index, media_type="text/html")
    elif os.path.exists(static_index):
        return FileResponse(static_index, media_type="text/html")

    return {
        "status": "online",
        "service": "AI Career Companion Agent Backend",
        "version": "2.0.0",
        "website": "/",
        "documentation": "/docs"
    }


@app.get("/app", tags=["Web Application"])
def serve_app():
    """Direct route for web UI."""
    dist_index = os.path.join("frontend", "dist", "index.html")
    if os.path.exists(dist_index):
        return FileResponse(dist_index, media_type="text/html")
    static_index = os.path.join("static", "index.html")
    if os.path.exists(static_index):
        return FileResponse(static_index, media_type="text/html")
    return {"message": "Web UI index.html not found"}


@app.get("/api/status", tags=["Health & Status"])
def api_status():
    """Application status and documentation link."""
    return {
        "status": "online",
        "service": "AI Career Companion Agent Backend",
        "version": "2.0.0",
        "documentation": "/docs"
    }


@app.get("/health", tags=["Health & Status"])
def health_check():
    """Health check endpoint for service monitoring."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
