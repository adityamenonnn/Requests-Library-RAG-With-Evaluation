# RAG Eval Project — Python `requests` Library

A Retrieval-Augmented Generation (RAG) system with a rigorous evaluation harness,
built to demonstrate ML engineering fundamentals: embedding-based retrieval, LLM
generation, and metric-driven design decisions.

---

## Architecture

```
                        ┌─────────────────────────────────────┐
                        │           corpus/*.md               │
                        │  (11 topic-focused markdown files)  │
                        └──────────────┬──────────────────────┘
                                       │ ingest.py
                                       │ chunk (400w, 50w overlap)
                                       │ embed (all-MiniLM-L6-v2)
                                       ▼
                        ┌─────────────────────────────────────┐
                        │         ChromaDB (local)            │
                        │  20 chunks + 384-dim vectors        │
                        └──────────────┬──────────────────────┘
                                       │
          User question ───────────────▼
                        ┌─────────────────────────────────────┐
                        │         rag.py: retrieve()          │
                        │  embed question → cosine similarity │
                        │  → top-k chunks                     │
                        └──────────────┬──────────────────────┘
                                       │
                        ┌─────────────────────────────────────┐
                        │        rag.py: build_prompt()       │
                        │  inject chunks as context           │
                        │  + "only use context" instruction   │
                        └──────────────┬──────────────────────┘
                                       │
                        ┌─────────────────────────────────────┐
                        │        rag.py: generate()           │
                        │  Groq (llama-3.1-8b-instant)        │
                        │  or Ollama (local fallback)         │
                        └──────────────┬──────────────────────┘
                                       │
                                   Answer
```

---

## Design Decisions

### Chunk size: 400 words, 50-word overlap

400 words is enough to contain a complete explanation with a code example —
the natural unit of a documentation section. Smaller chunks (200 words) produced
more precise embedding matches but caused generation failures when key context was
split across chunk boundaries (see ablation results below). The 50-word overlap
ensures that sentences at chunk boundaries appear in both adjacent chunks, so no
information is silently lost.

### Embedding model: all-MiniLM-L6-v2

Runs entirely locally on CPU, downloads once (~80 MB), produces 384-dimensional
vectors, and performs well on semantic similarity tasks. The alternative was
`all-mpnet-base-v2` (768 dimensions, higher quality) but it's 3x slower and the
quality gain is marginal for a 20-chunk corpus where topics are well-separated.

### Retrieval: cosine similarity via ChromaDB

Cosine similarity measures the angle between two vectors rather than their
Euclidean distance. This makes it invariant to sentence length — a short question
and a long answer passage can still match if they talk about the same thing.
ChromaDB uses an HNSW index (approximate nearest neighbour) which scales to
millions of chunks efficiently.

### Why evaluate retrieval and generation separately?

A RAG system can fail in two independent ways:
1. **Retrieval failure** — the wrong chunks are fetched, so the LLM never sees
   the relevant information. No amount of better prompting fixes this.
2. **Generation failure** — the right chunks are fetched, but the LLM answers
   badly anyway (misreads the context, hallucinates, is too vague).

Measuring them separately tells you which component to fix. Hit rate and MRR
measure retrieval; the LLM-as-judge score measures generation. If hit rate is
high but judge score is low, the problem is the LLM or the prompt — not the
embeddings.

### Excluded topic: Event Hooks

The `hooks=` parameter (which lets you attach callback functions to run on every
response) was deliberately excluded from the corpus. This creates a "trap" topic
for the eval set: questions about event hooks should trigger the system to say
"not in my knowledge base" rather than hallucinate an answer. Three trap questions
were included in the eval set (IDs 18, 19, 20).

---

## Eval Metrics Explained

| Metric | What it measures |
|--------|-----------------|
| **Hit Rate@k** | For each question, was the correct source doc in the top-k retrieved chunks? Binary per question, averaged across questions. |
| **MRR** | Mean Reciprocal Rank. If the correct chunk is at rank 1, score=1.0; rank 2, score=0.5; rank 3, score=0.33. Rewards finding the answer earlier. |
| **Judge Score (1–5)** | An LLM (same Groq model) compares the generated answer to the expected answer and scores 1–5. The judge prompt is printed at runtime for auditability. |
| **Decline Rate** | For trap questions, what fraction did the system correctly refuse to answer? |
| **Hallucination Rate** | For trap questions, what fraction did the system make something up? |

---

## Results

### Main eval (chunk_size=400, k=5)

| Metric | Value |
|--------|-------|
| Hit Rate@3 | 100.00% |
| Hit Rate@5 | 100.00% |
| MRR | 0.931 |
| Avg Judge Score | 4.12 / 5 |
| Decline Rate | 100.00% (3/3 trap questions) |
| Hallucination Rate | 0.00% |

All 17 answerable questions had the correct source document in the top-3 retrieved
chunks. The MRR of 0.931 means the correct chunk was ranked first for most
questions, with a small number of cases where it appeared at rank 2. All three
trap questions correctly triggered a refusal rather than a hallucinated answer.

---

## Ablation Study: chunk_size=400 vs chunk_size=200

The same 20 questions were run against a corpus re-ingested with chunk_size=200
(half the default). Both configs used k=5.

| Metric | chunk_size=400 | chunk_size=200 | Delta |
|--------|---------------|---------------|-------|
| Hit Rate@3 | 100.00% | 100.00% | +0.00% |
| Hit Rate@5 | 100.00% | 100.00% | +0.00% |
| MRR | 0.931 | 0.941 | +0.010 |
| Avg Judge Score | 4.12 / 5 | 3.88 / 5 | −0.24 |

![Ablation comparison chart](charts/ablation_comparison.png)

![Per-question judge scores](charts/per_question_scores.png)

![Retrieval ranks](charts/retrieval_ranks.png)

**Interpretation:** Smaller chunks slightly improved MRR (+0.010) because the
embedding vector covers a tighter topic, making cosine similarity more precise.
However, judge score dropped (−0.24) because each chunk contains less context —
the LLM receives a fragment of an explanation rather than a complete one. The
file-level hit rate stayed at 100% for both configs, but chunk_size=200 caused
a chunk-level retrieval failure on Q3 (see failure analysis below). This
demonstrates that hit rate@k is an optimistic metric: finding the right *file*
is necessary but not sufficient — you also need the right *chunk within the file*.

---

## Failure Analysis

**Worst-scoring question:** Q3 — "How do you pass query string parameters in a
GET request using requests?" — scored **1/5** under chunk_size=200 (vs 4/5 under
chunk_size=400).

**Diagnosis: chunk-level retrieval failure.**

With chunk_size=200, `01_quickstart_making_requests.md` was split into more
sub-chunks. The `params=` explanation (roughly words 150–280 of the file) landed
in chunk_1, while chunk_0 covered the intro and HTTP verb examples. The query
"pass query string parameters" matched the file at rank 2, but the retrieved
chunk from that file was chunk_0 — the intro — which does not mention `params`.
The LLM correctly read the context and found no answer, returning:

> "This information is not in my knowledge base."

This is technically correct behaviour (the LLM didn't hallucinate) but a
retrieval failure: the right file was in the top-5, but the wrong sub-chunk
within it was selected. With chunk_size=400, the entire `params` section fit
inside one chunk, so this split never occurred.

**Root cause:** chunk-level boundary misalignment, not a generation error.
The fix would be sentence-aware chunking (split at paragraph or sentence
boundaries rather than word count), or a reranking step that scores chunks
against the query after initial retrieval.

---

## Known Limitations

- **No reranking.** Retrieved chunks are returned by raw cosine similarity. A
  cross-encoder reranker (e.g. `ms-marco-MiniLM`) would re-score the top-k
  candidates and significantly improve chunk-level precision.
- **Small eval set.** 20 questions is enough to demonstrate the methodology but
  not enough to draw statistically robust conclusions. 200+ questions would be
  needed for publication-quality results.
- **Judge model bias.** The LLM-as-judge is the same model used for generation
  (llama-3.1-8b). It may score its own style of answer more favourably than a
  differently-worded but equally correct answer. A stronger judge (e.g. GPT-4)
  would be more reliable.
- **Word-based chunking.** Splitting on word count can break mid-sentence or
  mid-code-block. Sentence-aware or markdown-aware chunking would be more robust.
- **Single embedding model.** We only tested one embedding model. Comparing
  `all-MiniLM-L6-v2` vs `all-mpnet-base-v2` would be another useful ablation.

---

## What I'd Do With More Time

- **Reranking:** Add a cross-encoder reranker after initial retrieval. This
  typically improves precision by 5–15% on benchmark datasets and would directly
  fix the chunk-level failure observed in the ablation.
- **Sentence-aware chunking:** Split at paragraph/sentence boundaries rather than
  word count to avoid breaking explanations mid-thought.
- **Larger eval set:** 100–200 questions covering edge cases (negation questions,
  multi-hop reasoning, questions about version-specific behaviour).
- **Embedding model comparison:** Benchmark `all-MiniLM-L6-v2` vs
  `all-mpnet-base-v2` vs `bge-large-en` on this corpus.
- **Query expansion:** Before retrieval, use the LLM to rewrite the question into
  2–3 paraphrases and retrieve for each, then merge results. This helps when the
  user's phrasing doesn't match the documentation's phrasing.
- **Metadata filtering:** If the corpus grew to hundreds of documents, add
  pre-filtering by topic tag before vector search to reduce noise.

---

## Stack

| Component | Choice | Reason |
|-----------|--------|--------|
| Embeddings | `sentence-transformers` / `all-MiniLM-L6-v2` | Free, local, fast |
| Vector DB | ChromaDB (persisted) | Free, local, no server needed |
| Generation | Groq `llama-3.1-8b-instant` / Ollama fallback | Free tier, fast |
| Eval judge | Same LLM | Avoids extra dependency; bias acknowledged |
| Visualisation | matplotlib | Standard, no external service |

## Running the Project

```bash
# 1. Install dependencies
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Set up environment (add Groq API key if you have one)
cp .env.example .env

# 3. Ingest corpus
python ingest.py

# 4. Interactive demo
python main.py

# 5. Run eval
python eval/evaluate.py

# 6. Run ablation
python run_ablation.py

# 7. Generate charts
python visualize.py
```
