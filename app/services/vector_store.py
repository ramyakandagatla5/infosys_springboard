import json
import os
from typing import Any, Dict, List, Optional
import numpy as np

from app.services.embedding_service import generate_embedding, generate_embeddings

VECTOR_DB_DIR = os.getenv("CHROMA_DB_PATH", os.path.join(os.getcwd(), "vector_db"))
COLLECTION_NAME = "internship_collection"
FALLBACK_STORE_PATH = os.path.join(VECTOR_DB_DIR, "internship_collection.json")

os.makedirs(VECTOR_DB_DIR, exist_ok=True)

_chroma_client = None
_chroma_collection = None
_use_fallback = False


def _internship_to_search_text(intern: Dict[str, Any]) -> str:
    """Format internship object into searchable natural language text for embedding."""
    parts = [
        f"Role: {intern.get('internship_title', '')}",
        f"Company: {intern.get('company_name', '')}",
        f"Category: {intern.get('category', '')}",
        f"Description: {intern.get('description', '')}",
        f"Required Skills: {', '.join(intern.get('required_skills') or [])}",
        f"Preferred Skills: {', '.join(intern.get('preferred_skills') or [])}",
        f"Education: {intern.get('education_requirements', '')}",
        f"Experience: {intern.get('experience_requirements', '')}",
        f"Location: {intern.get('location', '')} ({intern.get('work_mode', '')})"
    ]
    return "\n".join(parts)


# ==============================================================================
# FALLBACK PERSISTENT VECTOR STORE (NUMPY + JSON)
# ==============================================================================
class FallbackVectorStore:
    """
    Lightweight, high-performance persistent vector store backed by JSON and numpy.
    Provides identical API semantics to ChromaDB (cosine distance, metadata, search).
    Guarantees persistence across application restarts.
    """
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.records: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    self.records = json.load(f)
            except Exception:
                self.records = {}
        else:
            self.records = {}

    def _save(self):
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(self.records, f, indent=2)

    def count(self) -> int:
        return len(self.records)

    def upsert(self, doc_id: str, document: str, embedding: List[float], metadata: Dict[str, Any]):
        self.records[doc_id] = {
            "id": doc_id,
            "document": document,
            "embedding": embedding,
            "metadata": metadata
        }
        self._save()

    def upsert_batch(self, ids: List[str], documents: List[str], embeddings: List[List[float]], metadatas: List[Dict[str, Any]]):
        for doc_id, doc, emb, meta in zip(ids, documents, embeddings, metadatas):
            self.records[doc_id] = {
                "id": doc_id,
                "document": doc,
                "embedding": emb,
                "metadata": meta
            }
        self._save()

    def search(self, query_emb: List[float], top_k: int = 5) -> Dict[str, Any]:
        if not self.records:
            return {"ids": [[]], "distances": [[]], "metadatas": [[]], "documents": [[]]}

        q_vec = np.array(query_emb, dtype=np.float32)
        q_norm = np.linalg.norm(q_vec)
        if q_norm > 1e-9:
            q_vec = q_vec / q_norm

        scores = []
        for doc_id, data in self.records.items():
            d_vec = np.array(data["embedding"], dtype=np.float32)
            d_norm = np.linalg.norm(d_vec)
            if d_norm > 1e-9:
                d_vec = d_vec / d_norm
            cos_sim = float(np.dot(q_vec, d_vec))
            # Convert cosine similarity to cosine distance (1.0 - cos_sim)
            cos_dist = max(0.0, 1.0 - cos_sim)
            scores.append((cos_dist, doc_id, data))

        # Sort by distance ascending (nearest neighbor)
        scores.sort(key=lambda x: x[0])
        top = scores[:top_k]

        return {
            "ids": [[item[1] for item in top]],
            "distances": [[round(item[0], 4) for item in top]],
            "metadatas": [[item[2]["metadata"] for item in top]],
            "documents": [[item[2]["document"] for item in top]]
        }

    def reset(self):
        self.records = {}
        if os.path.exists(self.file_path):
            try:
                os.remove(self.file_path)
            except OSError:
                pass


_fallback_store = FallbackVectorStore(FALLBACK_STORE_PATH)


# ==============================================================================
# UNIFIED VECTOR STORE API (ChromaDB + Fallback)
# ==============================================================================
def initialize_vector_db():
    """Initializes vector database client (ChromaDB or persistent fallback)."""
    global _chroma_client, _use_fallback
    if _chroma_client is not None or _use_fallback:
        return

    try:
        import chromadb
        from chromadb.config import Settings
        _chroma_client = chromadb.PersistentClient(
            path=VECTOR_DB_DIR,
            settings=Settings(anonymized_telemetry=False)
        )
        _use_fallback = False
    except Exception:
        _use_fallback = True


def create_internship_collection():
    """Retrieves or creates the internship vector collection."""
    global _chroma_collection
    initialize_vector_db()

    if not _use_fallback and _chroma_client is not None:
        try:
            _chroma_collection = _chroma_client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"}
            )
            return _chroma_collection
        except Exception:
            pass

    return _fallback_store


def add_internships_to_vector_db(internships: List[Dict[str, Any]]) -> int:
    """
    Embeds and stores internship records in the vector database.
    Avoids duplicate entries by using internship_id as document key.
    """
    collection = create_internship_collection()
    if not internships:
        return 0

    ids = []
    documents = []
    metadatas = []

    for item in internships:
        doc_id = item.get("internship_id")
        if not doc_id:
            continue
        search_text = _internship_to_search_text(item)
        ids.append(str(doc_id))
        documents.append(search_text)

        # Store serializable metadata
        metadatas.append({
            "internship_id": str(doc_id),
            "internship_title": item.get("internship_title", ""),
            "company_name": item.get("company_name", ""),
            "category": item.get("category", ""),
            "location": item.get("location", ""),
            "work_mode": item.get("work_mode", "Remote"),
            "duration": item.get("duration", ""),
            "stipend": item.get("stipend", ""),
            "required_skills_str": ", ".join(item.get("required_skills") or []),
            "preferred_skills_str": ", ".join(item.get("preferred_skills") or [])
        })

    embeddings = generate_embeddings(documents)

    if not _use_fallback and hasattr(collection, "upsert"):
        try:
            collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas
            )
            return len(ids)
        except Exception:
            pass

    # Fallback store upsert
    _fallback_store.upsert_batch(ids, documents, embeddings, metadatas)
    return len(ids)


def search_similar_internships(query_embedding: List[float], top_k: int = 5) -> Dict[str, Any]:
    """
    Queries vector database for top_k most similar internships using cosine distance.
    Returns dictionary with ids, distances, metadatas, and documents.
    """
    collection = create_internship_collection()

    if not _use_fallback and hasattr(collection, "query"):
        try:
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=["metadatas", "distances", "documents"]
            )
            return results
        except Exception:
            pass

    return _fallback_store.search(query_embedding, top_k=top_k)


def get_collection_count() -> int:
    """Returns the total number of indexed internships in vector database."""
    collection = create_internship_collection()
    if not _use_fallback and hasattr(collection, "count"):
        try:
            return collection.count()
        except Exception:
            pass
    return _fallback_store.count()


def update_internship(internship: Dict[str, Any]) -> bool:
    """Updates an existing internship record in vector database."""
    count = add_internships_to_vector_db([internship])
    return count > 0


def delete_and_rebuild_collection() -> None:
    """Deletes all vector data and resets the collection."""
    global _chroma_collection
    initialize_vector_db()

    if not _use_fallback and _chroma_client is not None:
        try:
            _chroma_client.delete_collection(COLLECTION_NAME)
            _chroma_collection = None
        except Exception:
            pass

    _fallback_store.reset()

