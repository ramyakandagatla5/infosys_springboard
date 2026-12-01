import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from app.services.ai_service import _call_groq_api, invoke_langchain_rag_chain
from app.services.embedding_service import generate_embedding, generate_embeddings

VECTOR_DB_DIR = os.getenv("CHROMA_DB_PATH", os.path.join(os.getcwd(), "vector_db"))
COLLECTION_NAME = "product_knowledge_collection"
FALLBACK_STORE_PATH = os.path.join(VECTOR_DB_DIR, "product_knowledge_collection.json")
DOC_PATH = os.path.join(os.getcwd(), "documentation", "PRODUCT_KNOWLEDGE_DOCUMENT.md")

os.makedirs(VECTOR_DB_DIR, exist_ok=True)

# ChromaDB handles
_chroma_client = None
_chroma_collection = None
_use_fallback = False


def _stem_token(w: str) -> str:
    w = w.lower().strip()
    if w.endswith('ies'):
        return w[:-3] + 'y'
    if w.endswith('s') and not w.endswith('ss'):
        return w[:-1]
    return w


def _compute_lexical_similarity(query: str, doc_text: str, title: str) -> float:
    """
    Computes stemmed lexical keyword overlap between query and document text + title.
    Part of the Hybrid Search & Reranking architecture.
    """
    stop_words = {
        'what', 'when', 'where', 'which', 'who', 'whom', 'this', 'that', 'with', 'from',
        'have', 'been', 'are', 'the', 'main', 'used', 'its', 'for', 'and', 'can', 'you',
        'tell', 'explain', 'give', 'does', 'work', 'about'
    }
    raw_q = re.findall(r'\w+', query.lower())
    q_words = [_stem_token(w) for w in raw_q if len(w) > 2 and w not in stop_words]
    if not q_words:
        return 0.0

    raw_doc = re.findall(r'\w+', f"{title} {doc_text}".lower())
    doc_words = set(_stem_token(w) for w in raw_doc)

    matches = 0
    for qw in q_words:
        if qw in doc_words:
            matches += 1
        elif len(qw) >= 5 and any(dw.startswith(qw[:5]) for dw in doc_words):
            matches += 1

    return min(1.0, matches / len(q_words))


class ProductKnowledgeVectorStore:
    """
    Persistent Vector Store for the Product Knowledge Base with Hybrid Search.
    Supports ChromaDB if installed/running, and automatically falls back to
    a persistent JSON + NumPy store with identical cosine search semantics.
    """
    def __init__(self, file_path: str = FALLBACK_STORE_PATH):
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

    def upsert_batch(
        self,
        ids: List[str],
        documents: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]]
    ):
        for doc_id, doc, emb, meta in zip(ids, documents, embeddings, metadatas):
            self.records[doc_id] = {
                "id": doc_id,
                "document": doc,
                "embedding": emb,
                "metadata": meta
            }
        self._save()

    def search(self, query: str, query_emb: List[float], top_k: int = 4) -> List[Dict[str, Any]]:
        if not self.records:
            return []

        q_vec = np.array(query_emb, dtype=np.float32)
        q_norm = np.linalg.norm(q_vec)
        if q_norm > 1e-9:
            q_vec = q_vec / q_norm

        scored = []
        for doc_id, data in self.records.items():
            d_vec = np.array(data["embedding"], dtype=np.float32)
            d_norm = np.linalg.norm(d_vec)
            if d_norm > 1e-9:
                d_vec = d_vec / d_norm

            dense_sim = float(np.dot(q_vec, d_vec))
            title = data.get("metadata", {}).get("title", "")
            lex_sim = _compute_lexical_similarity(query, data["document"], title)

            # Hybrid Search Reranking formula: 55% dense vector + 45% lexical keyword
            hybrid_score = round(0.55 * dense_sim + 0.45 * lex_sim, 4)

            scored.append({
                "id": doc_id,
                "similarity": hybrid_score,
                "dense_score": round(dense_sim, 4),
                "lexical_score": round(lex_sim, 4),
                "document": data["document"],
                "metadata": data.get("metadata", {})
            })

        scored.sort(key=lambda x: x["similarity"], reverse=True)
        return scored[:top_k]


# Global fallback instance
_persistent_store = ProductKnowledgeVectorStore()


def _get_chroma_collection():
    """Attempt to initialize or retrieve ChromaDB collection."""
    global _chroma_client, _chroma_collection, _use_fallback
    if _use_fallback:
        return None

    if _chroma_collection is not None:
        return _chroma_collection

    try:
        import chromadb
        from chromadb.config import Settings
        _chroma_client = chromadb.PersistentClient(
            path=VECTOR_DB_DIR,
            settings=Settings(anonymized_telemetry=False)
        )
        _chroma_collection = _chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        return _chroma_collection
    except Exception as exc:
        print(f"[RAG NOTICE] ChromaDB collection initialization failed ({exc}). Using persistent JSON+NumPy store.")
        _use_fallback = True
        return None


# ==============================================================================
# DOCUMENT EXTRACTION & CHUNKING
# ==============================================================================

def extract_and_chunk_knowledge_document(doc_path: str = DOC_PATH) -> List[Dict[str, Any]]:
    """
    Extracts text from the Product Knowledge Document and generates semantic chunks
    with rich metadata based on markdown section headers and logical paragraphs.
    Filters out spurious short chunks and separators.
    """
    if not os.path.exists(doc_path):
        raise FileNotFoundError(f"Product knowledge document not found at {doc_path}")

    with open(doc_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Split into sections by H2 headers (## Section)
    sections = re.split(r'\n(?=##\s+)', content)
    chunks = []
    chunk_index = 0

    for sec in sections:
        sec = sec.strip()
        if not sec or not sec.startswith("## "):
            continue

        lines = sec.split('\n')
        header_line = lines[0].strip()
        section_title = header_line.lstrip('#').strip()
        body = "\n".join(lines[1:]).strip()
        # Clean trailing markdown horizontal rules
        body = re.sub(r'\n---\s*$', '', body).strip()

        if not body or len(body) < 40:
            continue

        # Check for sub-sections (### SubSection)
        if "### " in body:
            subsections = re.split(r'\n(?=###\s+)', body)
            for sub in subsections:
                sub = sub.strip()
                if not sub or not sub.startswith("### "):
                    continue
                sub_lines = sub.split('\n')
                sub_title = sub_lines[0].lstrip('#').strip()
                sub_body = "\n".join(sub_lines[1:]).strip()
                sub_body = re.sub(r'\n---\s*$', '', sub_body).strip()

                if not sub_body or len(sub_body) < 40:
                    continue

                full_sub_text = f"Section: {section_title} > {sub_title}\n\n{sub_body}"
                if len(sub_body) > 1200:
                    paragraphs = [p.strip() for p in sub_body.split('\n\n') if p.strip()]
                    cur_chunk = []
                    cur_len = 0
                    for p in paragraphs:
                        if cur_len + len(p) > 900 and cur_chunk:
                            chunk_text = f"Section: {section_title} > {sub_title}\n\n" + "\n\n".join(cur_chunk)
                            chunks.append({
                                "id": f"chunk_{chunk_index:03d}",
                                "section": section_title,
                                "subsection": sub_title,
                                "title": f"{section_title} - {sub_title}",
                                "content": chunk_text
                            })
                            chunk_index += 1
                            cur_chunk = [p]
                            cur_len = len(p)
                        else:
                            cur_chunk.append(p)
                            cur_len += len(p)
                    if cur_chunk:
                        chunk_text = f"Section: {section_title} > {sub_title}\n\n" + "\n\n".join(cur_chunk)
                        chunks.append({
                            "id": f"chunk_{chunk_index:03d}",
                            "section": section_title,
                            "subsection": sub_title,
                            "title": f"{section_title} - {sub_title}",
                            "content": chunk_text
                        })
                        chunk_index += 1
                else:
                    chunks.append({
                        "id": f"chunk_{chunk_index:03d}",
                        "section": section_title,
                        "subsection": sub_title,
                        "title": f"{section_title} - {sub_title}",
                        "content": full_sub_text
                    })
                    chunk_index += 1
        else:
            # Handle standard H2 section
            if len(body) > 1200:
                paragraphs = [p.strip() for p in body.split('\n\n') if p.strip()]
                cur_chunk = []
                cur_len = 0
                for p in paragraphs:
                    if cur_len + len(p) > 900 and cur_chunk:
                        chunk_text = f"Section: {section_title}\n\n" + "\n\n".join(cur_chunk)
                        chunks.append({
                            "id": f"chunk_{chunk_index:03d}",
                            "section": section_title,
                            "subsection": "",
                            "title": section_title,
                            "content": chunk_text
                        })
                        chunk_index += 1
                        cur_chunk = [p]
                        cur_len = len(p)
                    else:
                        cur_chunk.append(p)
                        cur_len += len(p)
                if cur_chunk:
                    chunk_text = f"Section: {section_title}\n\n" + "\n\n".join(cur_chunk)
                    chunks.append({
                        "id": f"chunk_{chunk_index:03d}",
                        "section": section_title,
                        "subsection": "",
                        "title": section_title,
                        "content": chunk_text
                    })
                    chunk_index += 1
            else:
                chunks.append({
                    "id": f"chunk_{chunk_index:03d}",
                    "section": section_title,
                    "subsection": "",
                    "title": section_title,
                    "content": f"Section: {section_title}\n\n{body}"
                })
                chunk_index += 1

    return chunks


def index_product_knowledge(doc_path: str = DOC_PATH, force_reload: bool = False) -> Dict[str, Any]:
    """
    Reads, chunks, embeds, and stores the Product Knowledge Document into vector storage.
    """
    global _persistent_store
    chroma_coll = _get_chroma_collection()

    # Check if already indexed
    if not force_reload:
        if chroma_coll is not None and chroma_coll.count() > 0:
            return {
                "status": "already_indexed",
                "backend": "ChromaDB",
                "chunk_count": chroma_coll.count()
            }
        elif _persistent_store.count() > 0:
            return {
                "status": "already_indexed",
                "backend": "PersistentStore",
                "chunk_count": _persistent_store.count()
            }

    chunks = extract_and_chunk_knowledge_document(doc_path)
    if not chunks:
        raise ValueError("No chunks extracted from product knowledge document.")

    ids = [c["id"] for c in chunks]
    texts = [c["content"] for c in chunks]
    metadatas = [
        {"section": c["section"], "subsection": c["subsection"], "title": c["title"]}
        for c in chunks
    ]

    # Generate 384-dimensional dense vectors
    embeddings = generate_embeddings(texts)

    # Store in persistent fallback store
    _persistent_store.upsert_batch(ids, texts, embeddings, metadatas)

    # Store in ChromaDB if available
    backend = "PersistentStore"
    if chroma_coll is not None:
        try:
            # Clear previous entries if reindexing
            if force_reload:
                try:
                    all_ids = chroma_coll.get()["ids"]
                    if all_ids:
                        chroma_coll.delete(ids=all_ids)
                except Exception:
                    pass
            chroma_coll.upsert(
                ids=ids,
                documents=texts,
                embeddings=embeddings,
                metadatas=metadatas
            )
            backend = "ChromaDB"
        except Exception as exc:
            print(f"[RAG NOTICE] ChromaDB upsert failed ({exc}), falling back to PersistentStore.")
            backend = "PersistentStore"

    return {
        "status": "success",
        "backend": backend,
        "chunk_count": len(chunks),
        "document_path": doc_path
    }


def retrieve_product_context(
    query: str,
    top_k: int = 3,
    similarity_threshold: float = 0.15
) -> List[Dict[str, Any]]:
    """
    Hybrid Search Retrieval: Combines dense vector cosine similarity with
    lexical keyword matching and reranking as specified in Hybrid_Search_Reranking.
    """
    global _persistent_store
    # Ensure vector store is initialized
    if _persistent_store.count() == 0:
        index_product_knowledge()

    query_emb = generate_embedding(query)
    chroma_coll = _get_chroma_collection()

    results = []
    if chroma_coll is not None and chroma_coll.count() > 0:
        try:
            res = chroma_coll.query(
                query_embeddings=[query_emb],
                n_results=top_k * 2, # fetch candidates for reranking
                include=["documents", "metadatas", "distances"]
            )
            docs = res.get("documents", [[]])[0]
            metas = res.get("metadatas", [[]])[0]
            dists = res.get("distances", [[]])[0]

            for d, m, dist in zip(docs, metas, dists):
                dense_sim = max(0.0, min(1.0, 1.0 - dist))
                title = m.get("title", "") if m else ""
                lex_sim = _compute_lexical_similarity(query, d, title)
                hybrid_score = round(0.55 * dense_sim + 0.45 * lex_sim, 4)

                if hybrid_score >= similarity_threshold:
                    results.append({
                        "similarity": hybrid_score,
                        "dense_score": round(dense_sim, 4),
                        "lexical_score": round(lex_sim, 4),
                        "document": d,
                        "metadata": m
                    })
            if results:
                results.sort(key=lambda x: x["similarity"], reverse=True)
                return results[:top_k]
        except Exception as exc:
            print(f"[RAG NOTICE] ChromaDB query failed ({exc}), falling back to PersistentStore.")

    # Fallback to persistent store with hybrid search
    raw_results = _persistent_store.search(query=query, query_emb=query_emb, top_k=top_k)
    for r in raw_results:
        if r["similarity"] >= similarity_threshold:
            results.append(r)

    return results


def generate_product_assistant_reply(
    user_message: str,
    conversation_history: List[Dict[str, str]],
    user_full_name: Optional[str] = None,
    user_doc_chunks: Optional[List[Dict[str, Any]]] = None,
    user_cv_summary: Optional[str] = None,
) -> Tuple[str, bool, List[Dict[str, Any]]]:
    """
    Full RAG generation pipeline with dialogue memory, candidate CV RAG grounding,
    and product knowledge grounding.
    """
    # Query rewriting / enrichment for contextual follow-up questions
    search_query = user_message
    substantive_keywords = [
        "technolog", "architect", "stack", "frontend", "backend", "database",
        "parser", "interview", "cover", "match", "skill", "resume", "cv", "project", "role"
    ]
    has_substantive = any(k in user_message.lower() for k in substantive_keywords)

    if conversation_history and not has_substantive:
        last_user_msg = next(
            (m["content"] for m in reversed(conversation_history) if m.get("role") == "user"),
            None
        )
        pronoun_triggers = ["it", "them", "these", "those", "that", "this", "why", "how", "what formats", "why did"]
        if last_user_msg and (
            len(user_message.split()) <= 6
            or any(p in user_message.lower() for p in pronoun_triggers)
        ):
            search_query = f"{user_message} {last_user_msg[:100]}"

    product_chunks = retrieve_product_context(search_query, top_k=3, similarity_threshold=0.18)
    doc_chunks = user_doc_chunks or []

    # Prioritize user's uploaded CV / document chunks alongside product knowledge
    all_chunks: List[Dict[str, Any]] = []
    seen_ids = set()
    for ch in doc_chunks + product_chunks:
        cid = ch.get("id") or ch.get("metadata", {}).get("title", "")
        if cid not in seen_ids:
            seen_ids.add(cid)
            all_chunks.append(ch)

    context_used = len(all_chunks) > 0

    cv_context_block = ""
    if user_cv_summary or doc_chunks:
        cv_parts = []
        if user_cv_summary:
            cv_parts.append(f"### [Candidate Profile & Resume Snapshot]\n{user_cv_summary}")
        for idx, chunk in enumerate(doc_chunks, 1):
            title = chunk.get("metadata", {}).get("title", f"CV Chunk {idx}")
            cv_parts.append(f"### [CV / Document Source {idx}: {title}]\n{chunk['document']}")
        cv_context_block = "\n\n---\n\n".join(cv_parts)

    if product_chunks:
        context_parts = []
        for idx, chunk in enumerate(product_chunks, 1):
            title = chunk.get("metadata", {}).get("title", f"Document Chunk {idx}")
            context_parts.append(f"### [Platform Source {idx}: {title}]\n{chunk['document']}")
        context_block = "\n\n---\n\n".join(context_parts)
    else:
        context_block = "No specific product knowledge chunks matched this query."

    user_greeting = f"The user's name is {user_full_name}. " if user_full_name else ""

    system_prompt = (
        "You are the AI Career Companion Assistant, a sharp, accurate, empathetic AI career mentor "
        "and platform expert.\n"
        f"{user_greeting}"
        "You help users with TWO areas:\n"
        "A) Analyzing their uploaded CV / Resume / Profile to provide accurate, actionable career solutions: "
        "tailored role recommendations, CV/resume improvements, skill gaps, project framing, cover letter guidance, "
        "and targeted interview prep.\n"
        "B) Explaining features and architecture of the AI Career Companion platform.\n\n"
        "STRICT GROUNDING & ACCURACY RULES:\n"
        "1. PRIORITIZE CANDIDATE CV DATA: Whenever the user asks about their CV, resume, skills, projects, experience, "
        "career advice, interview prep, or uploaded document, ground your answer STRICTLY in the CANDIDATE CV & UPLOADED DOCUMENT CONTEXT below. "
        "Quote their real skills, projects, degree, and target role directly. Give concrete, customized solutions — NEVER give generic or unrelated product descriptions.\n"
        "2. PLATFORM QUESTIONS: When the user asks about how Career Companion modules or algorithms work, rely on the VERIFIED PRODUCT KNOWLEDGE BASE CONTEXT.\n"
        "3. NO HALLUCINATION: Do NOT invent candidate experiences, degrees, skills, or unannounced platform capabilities.\n"
        "4. OFF-TOPIC: If the user asks about completely unrelated non-career subjects (such as flight bookings, weather, or cooking), "
        "state clearly that this topic is outside the Career Companion knowledge base and uploaded CV scope.\n"
        "5. FORMAT: Keep answers clear, well-structured, concise, and immediately useful with bullet points and bold highlights.\n\n"
    )

    if cv_context_block:
        system_prompt += f"CANDIDATE CV & UPLOADED DOCUMENT CONTEXT:\n{cv_context_block}\n\n"

    system_prompt += f"VERIFIED PRODUCT KNOWLEDGE BASE CONTEXT:\n{context_block}"

    messages = [{"role": "system", "content": system_prompt}]

    # Append up to 10 recent conversation turns for memory
    for msg in conversation_history[-10:]:
        role = msg.get("role")
        content = msg.get("content")
        if role in ["user", "assistant"] and content:
            messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": user_message})

    # Primary RAG chain via LangChain LCEL (ChatPromptTemplate | ChatGroq | StrOutputParser)
    lc_output = invoke_langchain_rag_chain(
        system_prompt=system_prompt,
        conversation_history=conversation_history,
        user_message=user_message,
        temperature=0.25,
    )
    if lc_output and len(lc_output.strip()) > 10:
        return lc_output.strip(), context_used, all_chunks[:5]

    # Fallback Groq API direct invocation in natural text mode (json_mode=False)
    llm_output = _call_groq_api(messages, temperature=0.25, json_mode=False)
    if llm_output and len(llm_output.strip()) > 10:
        return llm_output.strip(), context_used, all_chunks[:5]

    # Grounded fallback when Groq LLM is unreachable or rate-limited
    if doc_chunks or user_cv_summary:
        lead = doc_chunks[0]["document"] if doc_chunks else user_cv_summary
        return (
            f"Based on your uploaded CV/document:\n\n{lead}\n\n"
            f"Ask me specific questions such as improving bullet points, matching roles, or mock interview questions based on these skills.",
            True,
            all_chunks[:5],
        )

    if product_chunks:
        lead_chunk = product_chunks[0]
        title = lead_chunk.get("metadata", {}).get("title", "Product Knowledge")
        fallback_reply = (
            f"Here is what our verified product knowledge documentation says regarding **{title}**:\n\n"
            f"{lead_chunk['document']}\n\n"
            f"You can explore this directly in your AI Career Companion dashboard using the sidebar navigation."
        )
        return fallback_reply, True, product_chunks

    default_welcome = (
        "I am your AI Career Companion Assistant. That topic is not currently available in our platform documentation or knowledge base.\n\n"
        "Welcome to the AI Career Companion! I can assist your career prep with:\n"
        "• **Profile & Resumes:** Managing your academic identity and resume files\n"
        "• **Resume Parser:** Extracting structured JSON data using Hybrid Regex + Groq LLM (supports PDF and DOCX formats up to 10MB)\n"
        "• **Job Matching:** RAG-based semantic matching using 384-d embeddings\n"
        "• **Skill Gap Analysis:** Diagnosing missing competencies and generating learning roadmaps\n"
        "• **Resume & CV Builder:** Customizing role-specific resumes, cover letters, and downloadable PDFs\n"
        "• **AI Mock Interviews:** Practicing role-specific questions with instant 0-10 scoring\n\n"
        "How can I assist your career prep today?"
    )
    return default_welcome, False, []
