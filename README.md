# Ask Paul Graham — RAG App

Answers questions based on Paul Graham's essays using RAG.
The model answers from retrieved material rather than its own knowledge.

---

## Stack

Frontend: Next.js 14, Tailwind CSS
Backend: FastAPI, Python 3.14
Embeddings: OpenAI `text-embedding-3-small` (1536d)
Vector DB: Supabase pgvector, HNSW index
Generation: Anthropic Claude `claude-sonnet-4-5`

---

## Architecture

**Ingestion (one-time)**
```
paulgraham.com -> scrape -> chunk (800 tokens, 100 overlap) -> embed -> upsert Supabase
```

**Query (on every request)**
```
question -> embed -> cosine similarity search -> top 5 chunks -> prompt -> Claude -> answer
```

---

## Key Decisions

**HNSW over IVFFlat**. No need to predefine how data is clustered. Scales naturally as the dataset grows.

**800-token chunks, 100-token overlap**. Retains meaning within a chunk. Overlap prevents context loss at boundaries.

**Two models**. OpenAI's `text-embedding-3-small` for embeddings: strong benchmark performance, low cost per token. Claude for reasoning: follows constrained instructions reliably.

---

## What's Next

- Streaming via SSE
- Full corpus ingestion (~230 essays, currently 37)
- Multi-turn conversation history
- Similarity score threshold to filter low-confidence retrievals