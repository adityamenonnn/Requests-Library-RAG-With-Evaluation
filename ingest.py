"""
ingest.py — Chunk, embed, and store the corpus in ChromaDB.

Pipeline:
  corpus/*.md  →  chunks (sliding window)  →  embeddings (sentence-transformers)
                                            →  ChromaDB (persisted to disk)

Run once before using rag.py or evaluate.py. Re-running is safe (idempotent).
"""

import os
import glob
from pathlib import Path

from sentence_transformers import SentenceTransformer
import chromadb

os.environ["ANONYMIZED_TELEMETRY"] = "False"

# ---------------------------------------------------------------------------
# Configurable constants
# ---------------------------------------------------------------------------

CHUNK_SIZE = 400
# Why 400 words?  Small enough that a chunk stays on one topic; large enough
# that it contains a complete thought with context.  The tradeoff:
#   - Smaller chunks (e.g. 200w) → more precise retrieval, but a chunk may
#     lack the surrounding context needed to answer a question fully.
#   - Larger chunks (e.g. 800w) → more context, but the embedding vector
#     averages over more topics, diluting the relevance signal.

CHUNK_OVERLAP = 50
# Why 50 words?  If a key sentence falls at the boundary between two chunks,
# overlap ensures it appears in both, so neither chunk loses that information.
# Too much overlap wastes storage and creates near-duplicate chunks.

CORPUS_DIR = "corpus"
CHROMA_DIR = "chroma_db"
COLLECTION_NAME = "requests_docs"
EMBED_MODEL = "all-MiniLM-L6-v2"
# Why all-MiniLM-L6-v2?  It's fast (runs on CPU in seconds), small (80 MB),
# and produces 384-dimensional vectors that perform well on semantic similarity
# tasks.  The alternative would be a larger model like all-mpnet-base-v2
# (768-dim, better quality) but that's slower and overkill for a ~30-chunk corpus.


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------

def chunk_text(text: str, chunk_size: int, overlap: int) -> list[dict]:
    """
    Split *text* into overlapping word-based windows.

    Returns a list of dicts, each with:
        text        — the chunk string
        start_char  — character offset where this chunk begins in the source text
        end_char    — character offset where this chunk ends

    Why word-based rather than character-based?
    Words are the natural unit of meaning.  A 400-character window might cut
    a word in half; a 400-word window always cuts at a word boundary.
    """
    words = text.split()
    # Edge case: text shorter than one chunk → return it as-is
    if len(words) <= chunk_size:
        return [{"text": text, "start_char": 0, "end_char": len(text)}]

    step = chunk_size - overlap  # how far we advance the window each iteration
    chunks = []

    for start_word in range(0, len(words), step):
        end_word = start_word + chunk_size
        chunk_words = words[start_word:end_word]
        chunk_str = " ".join(chunk_words)

        # Find char offsets in the original text.
        # We search for the first word of this chunk starting from the position
        # where the previous chunk started, to avoid false matches.
        search_from = chunks[-1]["start_char"] if chunks else 0
        # Find first word to locate the chunk's start position
        first_word = chunk_words[0]
        start_char = text.find(first_word, search_from)
        end_char = start_char + len(chunk_str)

        chunks.append({
            "text": chunk_str,
            "start_char": start_char,
            "end_char": min(end_char, len(text)),
        })

        # Stop if the window has passed the end of the text
        if end_word >= len(words):
            break

    return chunks


# ---------------------------------------------------------------------------
# Embedding + storage
# ---------------------------------------------------------------------------

def ingest() -> None:
    """
    Load every .md file from CORPUS_DIR, chunk it, embed the chunks with
    sentence-transformers, and upsert them into a local ChromaDB collection.

    Idempotent: re-running overwrites existing entries with identical data.
    """
    # --- 1. Load the embedding model ---
    # SentenceTransformer downloads the model weights the first time (~80 MB),
    # then caches them locally.  Subsequent runs load from cache instantly.
    print(f"Loading embedding model '{EMBED_MODEL}'...")
    model = SentenceTransformer(EMBED_MODEL)
    # model.encode(list_of_strings) returns a numpy array of shape
    # (n_strings, embedding_dim).  Each row is a vector of 384 floats.
    # "Embedding" = turning text into a fixed-size numeric vector such that
    # semantically similar texts produce vectors that are close together
    # (measured by cosine similarity — the angle between two vectors).

    # --- 2. Connect to (or create) the ChromaDB collection ---
    # PersistentClient saves everything to disk at CHROMA_DIR.
    # get_or_create_collection returns an existing collection or creates a new one.
    print(f"Connecting to ChromaDB at '{CHROMA_DIR}'...")
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        # cosine similarity is standard for sentence embeddings:
        # it measures the angle between vectors, ignoring their magnitude.
        # This is better than Euclidean distance for text because vector length
        # is affected by sentence length, not just meaning.
        metadata={"hnsw:space": "cosine"},
    )

    # --- 3. Process each corpus file ---
    md_files = sorted(glob.glob(os.path.join(CORPUS_DIR, "*.md")))
    if not md_files:
        print(f"No .md files found in '{CORPUS_DIR}'. Did you run the corpus step?")
        return

    total_chunks = 0

    for filepath in md_files:
        filename = Path(filepath).name
        print(f"\nProcessing: {filename}")

        text = Path(filepath).read_text(encoding="utf-8")
        chunks = chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP)
        print(f"  → {len(chunks)} chunk(s)")

        # Build the four parallel lists ChromaDB expects:
        ids        = []  # unique string ID per chunk — used for idempotent upsert
        documents  = []  # the raw chunk text (stored as-is for retrieval)
        embeddings = []  # the numeric vectors (what ChromaDB actually searches)
        metadatas  = []  # arbitrary dict stored alongside each chunk

        # Embed all chunks from this file in one batch.
        # Batching is faster than calling encode() once per chunk because the
        # model can process multiple texts in parallel on the GPU (or CPU).
        chunk_texts = [c["text"] for c in chunks]
        print(f"  Embedding {len(chunk_texts)} chunk(s)...", end=" ", flush=True)
        vectors = model.encode(chunk_texts, show_progress_bar=False)
        # vectors is a numpy array of shape (n_chunks, 384)
        print("done.")

        for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
            chunk_id = f"{Path(filepath).stem}_chunk_{i}"
            ids.append(chunk_id)
            documents.append(chunk["text"])
            embeddings.append(vector.tolist())  # ChromaDB wants plain Python lists
            metadatas.append({
                "source":      filename,
                "chunk_index": i,
                "start_char":  chunk["start_char"],
                "end_char":    chunk["end_char"],
            })

        # upsert = insert + overwrite if ID already exists → idempotent
        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        total_chunks += len(chunks)

    print(f"\nDone. {total_chunks} chunks stored in collection '{COLLECTION_NAME}'.")
    print(f"ChromaDB persisted at: {os.path.abspath(CHROMA_DIR)}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    ingest()
