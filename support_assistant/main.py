"""
main.py

FastAPI app exposing the support assistant as a single POST /ask endpoint.
The embedding model and ChromaDB collection are loaded once at startup, and
the compiled LangGraph app is built once too - not per-request.

Run locally:
    python ingest.py          # once, to populate ChromaDB
    uvicorn main:app --host 0.0.0.0 --port 7860
"""

import chromadb
from fastapi import FastAPI, HTTPException
from sentence_transformers import SentenceTransformer

from graph import build_graph
from schemas import AskRequest, AskResponse

CHROMA_DIR = "chroma_store"
COLLECTION_NAME = "zepto_policies"
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

app = FastAPI(title="Zepto Support Assistant")

# loaded once at import time, shared across all requests
_embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
_chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)

try:
    _collection = _chroma_client.get_collection(COLLECTION_NAME)
except Exception:
    raise RuntimeError(
        f"ChromaDB collection '{COLLECTION_NAME}' not found at ./{CHROMA_DIR}. "
        "Run `python ingest.py` first to build it."
    )

_graph_app = build_graph(_embedding_model, _collection)


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=400, detail="query must not be empty")

    result = _graph_app.invoke({"query": request.query})

    return AskResponse(
        answer=result["answer"],
        sources=result["sources"],
        confidence=result["confidence"],
    )


@app.get("/")
def root():
    return {"status": "ok", "service": "Zepto Support Assistant", "endpoint": "POST /ask"}
