import os
import time
import requests
import tiktoken
from bs4 import BeautifulSoup
from openai import OpenAI
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()

openai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY"))

EMBED_MODEL = "text-embedding-3-small"
CHUNK_SIZE = 800      # tokens per chunk
CHUNK_OVERLAP = 100   # tokens overlap between chunks
BASE_URL = "http://www.paulgraham.com"


# ── 1. Scrape all essay URLs ──────────────────────────────────────────────────

def get_essay_urls():
    resp = requests.get(f"{BASE_URL}/articles.html", timeout=10)
    soup = BeautifulSoup(resp.text, "html.parser")
    urls = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.endswith(".html") and "/" not in href:
            urls.append(f"{BASE_URL}/{href}")
    print(f"Found {len(urls)} essays")
    return urls


# ── 2. Fetch and clean one essay ─────────────────────────────────────────────

def fetch_essay(url):
    resp = requests.get(url, timeout=10)
    soup = BeautifulSoup(resp.text, "html.parser")
    # PG essays are in a plain <table> with font tags — grab all visible text
    text = soup.get_text(separator=" ", strip=True)
    title = soup.find("title")
    title = title.text.strip() if title else url.split("/")[-1]
    return title, text


# ── 3. Chunk text by token count ─────────────────────────────────────────────

def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    enc = tiktoken.get_encoding("cl100k_base")
    tokens = enc.encode(text)
    chunks = []
    start = 0
    while start < len(tokens):
        end = start + chunk_size
        chunk_tokens = tokens[start:end]
        chunks.append(enc.decode(chunk_tokens))
        start += chunk_size - overlap
    return chunks


# ── 4. Embed a batch of chunks ───────────────────────────────────────────────

def embed_chunks(chunks):
    response = openai.embeddings.create(
        model=EMBED_MODEL,
        input=chunks,
    )
    return [item.embedding for item in response.data]


# ── 5. Upsert chunks into Supabase ───────────────────────────────────────────

def upsert_chunks(chunks, embeddings, metadata):
    rows = [
        {
            "content": chunk,
            "embedding": embedding,
            "metadata": metadata,
        }
        for chunk, embedding in zip(chunks, embeddings)
    ]
    supabase.table("documents").insert(rows).execute()


# ── 6. Main ingestion loop ───────────────────────────────────────────────────

def ingest():
    urls = get_essay_urls()

    for i, url in enumerate(urls):
        try:
            title, text = fetch_essay(url)
            chunks = chunk_text(text)

            # Embed in batches of 20 to stay within API limits
            all_embeddings = []
            for j in range(0, len(chunks), 20):
                batch = chunks[j:j + 20]
                all_embeddings.extend(embed_chunks(batch))
                time.sleep(0.1)  # small delay to avoid rate limits

            metadata = {"title": title, "url": url}
            upsert_chunks(chunks, all_embeddings, metadata)

            print(f"[{i+1}/{len(urls)}] Ingested: {title} ({len(chunks)} chunks)")

        except Exception as e:
            print(f"[{i+1}/{len(urls)}] FAILED: {url} — {e}")
            continue

        time.sleep(0.2)  # polite delay between essays

    print("Ingestion complete.")


if __name__ == "__main__":
    ingest()