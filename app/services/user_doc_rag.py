import json
import os
import re
from typing import Any, Dict, List, Optional
import numpy as np

from app.services.embedding_service import generate_embedding, generate_embeddings

VECTOR_DB_DIR = os.getenv("CHROMA_DB_PATH", os.path.join(os.getcwd(), "vector_db"))
os.makedirs(VECTOR_DB_DIR, exist_ok=True)


def _user_store_path(user_id: int) -> str:
    return os.path.join(VECTOR_DB_DIR, f"user_docs_{user_id}.json")


def _chunk_text(text: str, filename: str, max_chars: int = 750) -> List[Dict[str, Any]]:
    """
    Split extracted CV/document text into semantic LangChain Document chunks
    using RecursiveCharacterTextSplitter (with clean deterministic fallback).
    """
    raw = (text or "").strip()
    if not raw:
        return []

    chunks: List[Dict[str, Any]] = []
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=max_chars,
            chunk_overlap=120,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        lc_docs = splitter.create_documents(
            [raw],
            metadatas=[{"filename": filename, "source_type": "user_cv"}],
        )
        for idx, doc in enumerate(lc_docs):
            chunks.append({
                "id": f"doc_{filename}_{idx:03d}",
                "title": f"Uploaded CV / Document: {filename}",
                "section": f"Section Chunk {idx + 1}",
                "content": doc.page_content.strip(),
            })
    except Exception:
        lines = [ln.rstrip() for ln in raw.splitlines()]
        cur_lines: List[str] = []
        cur_len = 0
        idx = 0

        for ln in lines:
            stripped = ln.strip()
            if not stripped:
                if cur_len > max_chars * 0.65 and cur_lines:
                    chunks.append({
                        "id": f"doc_{filename}_{idx:03d}",
                        "title": f"Uploaded CV / Document: {filename}",
                        "section": "Document Section",
                        "content": "\n".join(cur_lines).strip(),
                    })
                    idx += 1
                    cur_lines = []
                    cur_len = 0
                continue

            if cur_len + len(stripped) > max_chars and cur_lines:
                chunks.append({
                    "id": f"doc_{filename}_{idx:03d}",
                    "title": f"Uploaded CV / Document: {filename}",
                    "section": "Document Section",
                    "content": "\n".join(cur_lines).strip(),
                })
                idx += 1
                cur_lines = cur_lines[-2:] + [stripped]
                cur_len = sum(len(x) for x in cur_lines)
            else:
                cur_lines.append(stripped)
                cur_len += len(stripped) + 1

        if cur_lines:
            chunks.append({
                "id": f"doc_{filename}_{idx:03d}",
                "title": f"Uploaded CV / Document: {filename}",
                "section": "Document Section",
                "content": "\n".join(cur_lines).strip(),
            })

    # Always include a full compact header summary chunk if document was split into multiple chunks
    if len(chunks) > 1:
        chunks.insert(0, {
            "id": f"doc_{filename}_overview",
            "title": f"Uploaded CV / Document Overview: {filename}",
            "section": "Full Document Overview",
            "content": raw[:1400].strip(),
        })

    return chunks


def _lexical_overlap(query: str, doc_text: str) -> float:
    stop = {"what", "when", "where", "which", "this", "that", "with", "from", "have", "about", "tell", "your", "please"}
    q_words = [w for w in re.findall(r"\w+", query.lower()) if len(w) > 2 and w not in stop]
    if not q_words:
        return 0.5
    d_lower = doc_text.lower()
    hits = sum(1 for w in q_words if w in d_lower)
    return min(1.0, hits / len(q_words))


def index_user_document(
    user_id: int,
    filename: str,
    raw_text: str,
    parsed_json: Optional[Dict[str, Any]] = None,
    replace_existing: bool = True,
) -> int:
    """Chunk, embed, and persist a user's CV or uploaded document in an isolated per-user RAG store."""
    if not raw_text or not raw_text.strip():
        return 0

    chunks = _chunk_text(raw_text, filename)
    if parsed_json:
        summary_lines = [f"Structured Extraction for {filename}:"]
        if parsed_json.get("full_name"):
            summary_lines.append(f"Name: {parsed_json['full_name']}")
        skills = parsed_json.get("technical_skills") or parsed_json.get("skills") or []
        if skills:
            summary_lines.append(f"Technical Skills: {', '.join(str(s) for s in skills)}")
        if parsed_json.get("soft_skills"):
            summary_lines.append(f"Soft Skills: {', '.join(str(s) for s in parsed_json['soft_skills'])}")
        if parsed_json.get("education"):
            summary_lines.append(f"Education: {json.dumps(parsed_json['education'])}")
        if parsed_json.get("projects"):
            summary_lines.append(f"Projects: {json.dumps(parsed_json['projects'][:4])}")
        if parsed_json.get("work_experience") or parsed_json.get("experience"):
            exp = parsed_json.get("work_experience") or parsed_json.get("experience")
            summary_lines.append(f"Experience: {json.dumps(exp[:4])}")
        if parsed_json.get("certifications"):
            summary_lines.append(f"Certifications: {', '.join(str(c) for c in parsed_json['certifications'])}")
        chunks.insert(0, {
            "id": f"doc_{filename}_structured",
            "title": f"Structured CV Summary: {filename}",
            "section": "Parsed CV Data",
            "content": "\n".join(summary_lines),
        })

    texts = [c["content"] for c in chunks]
    embeddings = generate_embeddings(texts)

    store: Dict[str, Any] = {} if replace_existing else _load_user_store(user_id)
    for c, emb in zip(chunks, embeddings):
        store[c["id"]] = {
            "id": c["id"],
            "document": c["content"],
            "embedding": emb,
            "metadata": {
                "title": c["title"],
                "section": c["section"],
                "filename": filename,
                "source_type": "user_cv",
            },
        }

    path = _user_store_path(user_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(store, f, indent=2)

    return len(chunks)


def _load_user_store(user_id: int) -> Dict[str, Any]:
    path = _user_store_path(user_id)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def has_user_documents(user_id: int) -> bool:
    return len(_load_user_store(user_id)) > 0


def retrieve_user_document_context(
    user_id: int,
    query: str,
    top_k: int = 4,
) -> List[Dict[str, Any]]:
    """Retrieve the most relevant chunks from a user's uploaded CV / documents."""
    store = _load_user_store(user_id)
    if not store:
        return []

    q_vec = np.array(generate_embedding(query), dtype=np.float32)
    q_norm = np.linalg.norm(q_vec)
    if q_norm > 1e-9:
        q_vec = q_vec / q_norm

    scored: List[Dict[str, Any]] = []
    for doc_id, data in store.items():
        d_vec = np.array(data["embedding"], dtype=np.float32)
        d_norm = np.linalg.norm(d_vec)
        dense_sim = float(np.dot(q_vec, d_vec / d_norm)) if d_norm > 1e-9 else 0.0
        lex_sim = _lexical_overlap(query, data["document"])
        # Boost structured overview slightly so full CV questions always see skills/education/projects
        struct_bonus = 0.12 if doc_id.endswith("_structured") or doc_id.endswith("_overview") else 0.0
        score = round(0.55 * dense_sim + 0.45 * lex_sim + struct_bonus, 4)
        scored.append({
            "id": doc_id,
            "similarity": score,
            "document": data["document"],
            "metadata": data.get("metadata", {}),
        })

    scored.sort(key=lambda x: x["similarity"], reverse=True)
    return scored[:top_k]
