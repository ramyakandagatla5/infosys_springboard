# RAG Flow Diagram – Product Assistant Chatbot

## 1. Complete End-to-End RAG Lifecycle

The Retrieval-Augmented Generation (RAG) architecture implements the complete workflow required by the internship assignment and the coordinator's study materials (`RAG_A_to_Z.pptx`, `Memory-in-RAG.pptx`, `Hybrid_Search_Reranking.pptx`):

```mermaid
flowchart TD
    subgraph OfflinePhase ["1. Offline Indexing Pipeline"]
        A["Product Knowledge Document<br/>(PRODUCT_KNOWLEDGE_DOCUMENT.md)"] --> B["Document Extractor<br/>(Markdown / PDF / DOCX)"]
        B --> C["Text Normalization & Cleaning"]
        C --> D["Semantic Chunking Engine<br/>(H2/H3 Section Partitioning + Metadata)"]
        D --> E["Dense Embedding Generator<br/>(sentence-transformers/all-MiniLM-L6-v2)"]
        E --> F["Vector Database Storage<br/>(ChromaDB: product_knowledge_collection)"]
        D -->|Text & Metadata| F
    end

    subgraph OnlinePhase ["2. Online Query & Context Retrieval Pipeline"]
        U["User Query via Frontend Chat UI"] --> G["Contextual Pronoun & Query Rewriter"]
        H["PostgreSQL Chat History<br/>(Last 10 Dialogue Turns)"] --> G
        G --> I["Rewritten Dense Query"]
        I --> J["Dense Embedding Generator (384-d)"]
        
        J --> K["Cosine Vector Search"]
        F --> K
        K --> L["Top Candidates (Dense Cosine Similarity)"]
        
        U --> M["Stemmed Lexical Tokenizer"]
        F --> N["Document Lexical Index"]
        M --> O["Keyword BM25 / Overlap Matching"]
        N --> O
        O --> P["Top Candidates (Lexical Keyword Score)"]
        
        L --> Q["Hybrid Search Reranker<br/>Score = 0.55 * Dense + 0.45 * Lexical"]
        P --> Q
        Q --> R["Top-K Verified Context Chunks<br/>(Similarity Threshold >= 0.18)"]
    end

    subgraph GenerationPhase ["3. Grounded Synthesis & Memory Persistence"]
        R --> S["Prompt Assembler"]
        H --> S
        U --> S
        SYS["Strict System Instructions<br/>- Answer ONLY from context<br/>- Prevent hallucinations<br/>- Cite sources"] --> S
        
        S --> T["Groq LPU Inference Engine<br/>(llama-3.3-70b-versatile, temp=0.25)"]
        T --> V["Grounded Assistant Response"]
        
        V --> W["PostgreSQL Database Persistence"]
        U --> W
        R -->|Citations & Snippets| W
        W --> X[("chat_messages Record<br/>role='assistant', context_docs=[...]")]
        V --> Y["Display Response in React UI with Citation Badges"]
    end
```

---

## 2. Step-by-Step Pipeline Walkthrough

### Step 1: Text Extraction & Normalization
- The source knowledge base (`PRODUCT_KNOWLEDGE_DOCUMENT.md`) is ingested.
- Text normalization removes formatting artifacts and normalizes line breaks.

### Step 2: Semantic Chunking & Metadata Tagging
- Text is partitioned logically by H2 (`## `) and H3 (`### `) headers.
- Long sections exceeding 1,200 characters are partitioned into overlapping sub-chunks (900 chars max) preserving sentence boundaries.
- Rich metadata is tagged to each chunk:
  - `chunk_id`: e.g. `chunk_014`
  - `section`: e.g. `6. Features and Functionalities`
  - `subsection`: e.g. `Module 5: Job Matching`
  - `title`: e.g. `6. Features and Functionalities - Module 5: Job Matching`
  - `content`: Complete searchable text passage.

### Step 3: Dense Vector Embeddings
- Every text chunk is converted into a 384-dimensional dense vector using `sentence-transformers/all-MiniLM-L6-v2`.
- Vectors are L2 unit-normalized, ensuring that dot product calculations are mathematically equivalent to cosine similarity.

### Step 4: Contextual Query Rewriting (Dialogue Memory)
- If a user asks a follow-up question using pronouns (e.g., *"Why did we choose them?"* or *"What formats does it accept?"*), the query rewriter inspects recent conversation turns stored in PostgreSQL to enrich the search query before vector retrieval.

### Step 5: Hybrid Search & Reranking
- **Dense Vector Search:** Measures conceptual similarity across continuous semantic space.
- **Lexical Overlap Matching:** Measures exact keyword and stemmed token overlap.
- **Reranking Equation:**
  $$\text{Hybrid Score} = 0.55 \times \text{Dense Similarity} + 0.45 \times \text{Lexical Similarity}$$
- Chunks scoring above `0.18` are assembled as verified grounding context.

### Step 6: Grounded Synthesis via Groq LPU
- Groq's high-speed inference engine generates responses in < 500ms using `llama-3.3-70b-versatile`.
- The system prompt strictly prohibits hallucinations and instructs the model to declare when information is unavailable.

### Step 7: PostgreSQL Persistence & Source Attribution
- The assistant reply and user query are saved in `chat_messages` under the current `session_id`.
- The exact source citations (chunk title, similarity score, preview snippet) are stored in `chat_messages.context_docs` for auditability and UI rendering.

