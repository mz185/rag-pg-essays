import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
from anthropic import Anthropic
from supabase import create_client

load_dotenv()

openai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
anthropic = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY"))

EMBED_MODEL = "text-embedding-3-small"
CLAUDE_MODEL = "claude-sonnet-4-5"
MATCH_COUNT = 5

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://*.vercel.app",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str


# ── 1. Embed the user question ────────────────────────────────────────────────

def embed_question(question: str) -> list[float]:
    response = openai.embeddings.create(
        model=EMBED_MODEL,
        input=question,
    )
    return response.data[0].embedding


# ── 2. Retrieve relevant chunks from Supabase ─────────────────────────────────

def retrieve_chunks(embedding: list[float]) -> list[dict]:
    result = supabase.rpc(
        "match_documents",
        {
            "query_embedding": embedding,
            "match_count": MATCH_COUNT,
            "filter": {},
        },
    ).execute()
    return result.data


# ── 3. Build prompt from retrieved chunks ─────────────────────────────────────

def build_prompt(question: str, chunks: list[dict]) -> str:
    context = "\n\n---\n\n".join(
        f"Source: {c['metadata'].get('title', 'Unknown')}\n{c['content']}"
        for c in chunks
    )
    return f"""You are an assistant that answers questions based on Paul Graham's essays.
Use only the context provided below to answer the question.
If the answer is not in the context, say so honestly.

Context:
{context}

Question: {question}"""


# ── 4. Call Claude (non-streaming) ───────────────────────────────────────────

def call_claude(prompt: str) -> str:
    response = anthropic.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


# ── 5. /query endpoint ────────────────────────────────────────────────────────

@app.post("/query")
async def query(request: QueryRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    try:
        embedding = embed_question(request.question)
        chunks = retrieve_chunks(embedding)

        if not chunks:
            raise HTTPException(status_code=404, detail="No relevant context found")

        prompt = build_prompt(request.question, chunks)
        answer = call_claude(prompt)
        sources = list({c["metadata"].get("title", "Unknown") for c in chunks})
        return {"answer": answer, "sources": sources}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── 6. /health endpoint ───────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok"}