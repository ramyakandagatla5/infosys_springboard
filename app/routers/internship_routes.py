import json
import os
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Resume
from app.services.internship_matcher import match_internships
from app.services.match_explainer import explain_match
from app.services.vector_store import (
    add_internships_to_vector_db,
    delete_and_rebuild_collection,
    get_collection_count,
    initialize_vector_db,
)

router = APIRouter(prefix="/internships", tags=["RAG Internship Matching (Assignment 2)"])

DATA_FILE_PATH = os.path.join(os.getcwd(), "data", "internships.json")


def load_dataset_from_disk() -> List[Dict[str, Any]]:
    """Loads synthetic internship dataset from data/internships.json."""
    if not os.path.exists(DATA_FILE_PATH):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Internship dataset not found at data/internships.json."
        )
    with open(DATA_FILE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class MatchRequest(BaseModel):
    candidate_data: Dict[str, Any] = Field(..., description="Structured candidate resume JSON from Resume Parser")
    top_k: int = Field(5, ge=1, le=20, description="Number of top matching internships to retrieve")


class ExplainRequest(BaseModel):
    candidate_data: Dict[str, Any] = Field(..., description="Extracted candidate resume JSON")
    internship_data: Dict[str, Any] = Field(..., description="Target internship details")


@router.post(
    "/load",
    summary="Load synthetic internship dataset into ChromaDB vector database"
)
def load_internships_to_vector_db():
    """
    Reads 30+ synthetic internship records from data/internships.json,
    computes 384-dimensional dense embeddings, and indexes them in ChromaDB.
    """
    records = load_dataset_from_disk()
    count = add_internships_to_vector_db(records)
    total_in_db = get_collection_count()
    return {
        "status": "success",
        "message": f"Successfully loaded and indexed {count} synthetic internship listings.",
        "collection_count": total_in_db,
        "vector_space": "cosine"
    }


@router.get(
    "/",
    summary="List all synthetic internships from the dataset"
)
def list_synthetic_internships():
    """Returns all synthetic internship records available in the dataset."""
    records = load_dataset_from_disk()
    for idx, r in enumerate(records):
        r["id"] = idx + 1
    return {
        "total_count": len(records),
        "internships": records
    }


@router.get(
    "/vector-status",
    summary="Get ChromaDB vector collection count and indexing health"
)
def get_vector_store_status():
    """Returns the current document count in the ChromaDB vector database."""
    count = get_collection_count()
    return {
        "status": "online" if count > 0 else "empty",
        "collection_name": "internship_collection",
        "total_indexed_internships": count,
        "embedding_dimensions": 384,
        "distance_metric": "cosine"
    }


@router.post(
    "/match",
    summary="Semantic RAG matching of candidate resume JSON against vector database"
)
def match_candidate_internships(payload: MatchRequest):
    """
    Accepts structured candidate JSON, converts it into a rich narrative,
    generates a dense vector embedding, searches the vector database,
    and returns top matching internships ranked by similarity score.
    """
    # Auto-load dataset if vector DB is currently empty
    if get_collection_count() == 0:
        records = load_dataset_from_disk()
        add_internships_to_vector_db(records)

    result = match_internships(payload.candidate_data, top_k=payload.top_k)
    return result


@router.post(
    "/match/{resume_id}",
    summary="Match internships directly from a saved resume ID (Connects Assignments 1 & 2)"
)
def match_by_saved_resume_id(
    resume_id: int,
    top_k: int = 5,
    db: Session = Depends(get_db)
):
    """
    End-to-end integration endpoint:
    1. Retrieves saved resume JSON from PostgreSQL database using resume_id.
    2. Passes extracted candidate data directly to RAG Semantic Matcher.
    3. Searches ChromaDB vector database and returns top matching internships.
    """
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume with ID {resume_id} not found in database."
        )

    if not resume.extracted_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The specified resume has no structured extracted data."
        )

    # Ensure vector DB is populated
    if get_collection_count() == 0:
        records = load_dataset_from_disk()
        add_internships_to_vector_db(records)

    matches = match_internships(resume.extracted_data, top_k=top_k)
    return {
        "resume_id": resume.id,
        "filename": resume.filename,
        "candidate_name": matches.get("candidate_name"),
        "total_matches": matches.get("total_matches"),
        "matches": matches.get("matches")
    }


@router.post(
    "/explain",
    summary="Generate Groq LLM match explanation for a candidate & internship pair"
)
def explain_candidate_match(payload: ExplainRequest):
    """
    Analyzes why a candidate matches a specific internship.
    Highlights matching skills, missing prerequisite skills, and actionable advice.
    """
    explanation = explain_match(payload.candidate_data, payload.internship_data)
    return explanation

