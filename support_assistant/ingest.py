"""
ingest.py

Loads the 8 policy documents from docs/, chunks them (one chunk per document -
they're each a single short paragraph, so a per-document chunk is the simplest
choice that still makes sense here), embeds each chunk locally with
sentence-transformers/all-MiniLM-L6-v2, and stores the result in a persistent
ChromaDB collection on disk.

Run this once before starting the API:
    python ingest.py

Re-running it just rebuilds the collection from scratch, so it's safe to run
again any time the docs/ folder changes.
"""

import glob
import os

import chromadb
from sentence_transformers import SentenceTransformer

DOCS_DIR = "docs"
CHROMA_DIR = "chroma_store"
COLLECTION_NAME = "zepto_policies"
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def load_documents():
    """Reads every docs/doc_*.txt file and returns [(doc_id, text), ...]."""
    paths = sorted(glob.glob(os.path.join(DOCS_DIR, "doc_*.txt")))
    documents = []
    for path in paths:
        doc_id = os.path.splitext(os.path.basename(path))[0]  # e.g. "doc_01"
        with open(path, "r", encoding="utf-8") as f:
            text = f.read().strip()
        documents.append((doc_id, text))
    return documents


def build_chunks(documents):
    """One chunk per document. Each doc here is a single short paragraph
    (~60-90 words), so splitting further wouldn't gain anything and would
    just fragment topics that are already self-contained."""
    return [{"chunk_id": doc_id, "text": text, "source": f"{doc_id}.txt"} for doc_id, text in documents]


def main():
    documents = load_documents()
    print(f"Loaded {len(documents)} documents from {DOCS_DIR}/")

    chunks = build_chunks(documents)
    print(f"Built {len(chunks)} chunks (1 per document)")

    print(f"Loading embedding model: {EMBEDDING_MODEL_NAME}")
    model = SentenceTransformer(EMBEDDING_MODEL_NAME)

    texts = [c["text"] for c in chunks]
    embeddings = model.encode(texts, normalize_embeddings=True).tolist()

    client = chromadb.PersistentClient(path=CHROMA_DIR)

    # start clean each time this script runs
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass  # collection didn't exist yet, that's fine

    collection = client.create_collection(name=COLLECTION_NAME, metadata={"hnsw:space": "cosine"})

    collection.add(
        ids=[c["chunk_id"] for c in chunks],
        embeddings=embeddings,
        documents=texts,
        metadatas=[{"source": c["source"]} for c in chunks],
    )

    print(f"Stored {collection.count()} chunks in ChromaDB collection '{COLLECTION_NAME}' at ./{CHROMA_DIR}")


if __name__ == "__main__":
    main()
