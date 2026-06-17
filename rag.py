"""
rag.py — Retrieval-Augmented Generation core.

Given a question:
  1. Embed the question with the same model used in ingest.py
  2. Query ChromaDB for the top-k most similar chunks (cosine similarity)
  3. Build a prompt that includes those chunks as context
  4. Send the prompt to an LLM (Groq if API key is set, else Ollama)
  5. Return the answer + the retrieved chunks (for inspection / eval)

Why keep retrieval and generation separate functions?
  The eval harness needs to evaluate them independently:
  - Retrieval quality: did we fetch the right chunks?
  - Generation quality: given the right chunks, did the LLM answer correctly?
  Mixing them into one function would make it impossible to tell which step failed.
"""

import os
from dataclasses import dataclass
os.environ["ANONYMIZED_TELEMETRY"] = "False"

from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
import chromadb

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

CHROMA_DIR = "chroma_db"
COLLECTION_NAME = "requests_docs"
EMBED_MODEL = "all-MiniLM-L6-v2"

TOP_K = 5
# Why 5?  Gives the LLM enough context to answer multi-chunk questions while
# keeping the prompt short.  Alternative: k=3 is more precise but may miss
# relevant context; k=10 risks burying the answer in noise.

# LLM backend — "groq" if GROQ_API_KEY is set in .env, else "ollama"
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

LLM_BACKEND = "groq" if GROQ_API_KEY else "ollama"

# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------

@dataclass
class RetrievedChunk:
    """A single chunk returned by the vector search."""
    text: str
    source: str        # filename, e.g. "06_advanced_sessions.md"
    chunk_index: int
    distance: float    # cosine distance (lower = more similar)


@dataclass
class RAGResult:
    """Everything produced by a single RAG query — useful for eval."""
    question: str
    retrieved_chunks: list[RetrievedChunk]
    prompt: str        # the full prompt sent to the LLM (auditable)
    answer: str        # the LLM's response


# ---------------------------------------------------------------------------
# Module-level singletons (loaded once, reused across calls)
# ---------------------------------------------------------------------------

_model: SentenceTransformer | None = None
_collection = None


def _get_model() -> SentenceTransformer:
    """Load the embedding model once and cache it."""
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBED_MODEL)
    return _model


def _get_collection():
    """Connect to ChromaDB once and cache the collection handle."""
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=CHROMA_DIR)
        _collection = client.get_collection(name=COLLECTION_NAME)
    return _collection


# ---------------------------------------------------------------------------
# Step 1: Retrieval
# ---------------------------------------------------------------------------

def retrieve(question: str, k: int = TOP_K) -> list[RetrievedChunk]:
    """
    Embed *question* and return the top-k most similar chunks from ChromaDB.

    How it works:
      - The question is embedded into a 384-dim vector (same space as the chunks)
      - ChromaDB computes the cosine distance between the question vector and
        every stored chunk vector using an HNSW index (approximate nearest
        neighbour search — fast even at millions of chunks)
      - The k closest chunks are returned, sorted by distance ascending

    Cosine distance ranges from 0 (identical direction) to 2 (opposite).
    In practice, good matches are < 0.3; poor matches are > 0.7.
    """
    model = _get_model()
    collection = _get_collection()

    # Embed the question - same call as in ingest.py
    query_vector = model.encode(question).tolist()

    results = collection.query(
        query_embeddings=[query_vector],
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )

    # collection.query returns parallel lists wrapped in an extra list
    chunks = []
    for text, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        chunks.append(RetrievedChunk(
            text=text,
            source=meta["source"],
            chunk_index=meta["chunk_index"],
            distance=dist,
        ))

    return chunks


# ---------------------------------------------------------------------------
# Step 2: Prompt construction
# ---------------------------------------------------------------------------

def build_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    """
    Assemble the retrieved chunks into a prompt for the LLM.

    Design decisions:
    - Context comes BEFORE the question — LLMs tend to attend better to
      instructions that follow the information they're meant to use.
    - "ONLY use the context" instruction is critical: without it, the LLM
      might HALLucinate
    - The explicit "not in my knowledge base" instruction is what makes trap
      questions work — it gives the model a graceful exit rather than forcing
      it to confabulate.
    """
    context_blocks = []
    for i, chunk in enumerate(chunks):
        context_blocks.append(
            f"[Source {i+1}: {chunk.source}]\n{chunk.text}"
        )
    context = "\n\n---\n\n".join(context_blocks)

    prompt = f"""You are a helpful assistant that answers questions about the Python requests library.

Answer the question using ONLY the context provided below. Do not use any outside knowledge.
If the answer is not present in the context, respond with exactly:
"This information is not in my knowledge base."

CONTEXT:
{context}

QUESTION: {question}

ANSWER:"""

    return prompt


# ---------------------------------------------------------------------------
# Step 3: Generation
# ---------------------------------------------------------------------------

def generate(prompt: str) -> str:
    """
    Send *prompt* to the configured LLM backend and return the response text.

    Uses Groq if GROQ_API_KEY is set (faster, free tier), else Ollama (local).
    The model is the same in both cases: llama3.1:8b — so results are
    comparable when switching backends.
    """
    if LLM_BACKEND == "groq":
        return _generate_groq(prompt)
    else:
        return _generate_ollama(prompt)


def _generate_groq(prompt: str) -> str:
    """Call the Groq API (free tier). Retries on rate limit with backoff."""
    import time
    from groq import Groq, RateLimitError
    client = Groq(api_key=GROQ_API_KEY)

    for attempt in range(5):
        try:
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
            )
            return response.choices[0].message.content.strip()
        except RateLimitError:
            wait = 15 * (attempt + 1)  # 15s, 30s, 45s ...
            print(f"\n  [rate limit] waiting {wait}s before retry...", flush=True)
            time.sleep(wait)

    raise RuntimeError("Groq rate limit: max retries exceeded")


def _generate_ollama(prompt: str) -> str:
    """Call a locally running Ollama model."""
    import ollama
    response = ollama.chat(
        model=OLLAMA_MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0.1},
    )
    return response["message"]["content"].strip()


# ---------------------------------------------------------------------------
# Main entry point: run the full RAG pipeline
# ---------------------------------------------------------------------------

def ask(question: str, k: int = TOP_K) -> RAGResult:
    """
    Run the full RAG pipeline for *question* and return a RAGResult.

    This is the function called by main.py (interactive) and evaluate.py (eval).
    Keeping it as a single composable function means both callers get identical
    behaviour — no risk of eval measuring something different from production.
    """
    chunks = retrieve(question, k=k)
    prompt = build_prompt(question, chunks)
    answer = generate(prompt)
    return RAGResult(
        question=question,
        retrieved_chunks=chunks,
        prompt=prompt,
        answer=answer,
    )
