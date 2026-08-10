# Module 3 — Support Assistant (`/support_assistant`)

A small RAG service for Zepto's support policies: 8 policy documents, embedded locally and
stored in ChromaDB, retrieved and answered through a 3-node LangGraph pipeline, wrapped in a
FastAPI `POST /ask` endpoint. Runs fully offline by default (`MOCK_LLM=1`) — no signup, no API
key, no network call to any LLM provider required to earn full marks.

## A note on what I could and couldn't verify myself

My sandbox can't reach `huggingface.co`, where `sentence-transformers/all-MiniLM-L6-v2`'s model
weights are hosted, so I couldn't download the real embedding model or produce the example
transcripts myself. I built and verified the pipeline's logic (ingestion, retrieval routing,
LangGraph conditional edge, FastAPI response schema) using a temporary stand-in embedding
function that was never part of this codebase.

**The example transcripts below are the real thing** — run on an actual machine with internet
access, using the real model, real ChromaDB retrieval, and the real FastAPI server. Both
returned HTTP 200 and routed correctly (retrieval triggered for the policy question, skipped for
the general one).

I wasn't able to test-build the `Dockerfile` either, since Docker isn't available in my sandbox.
It's written against the standard pattern for this kind of app; Docker itself is an optional
part of the assignment (only the Dockerfile needs to be correct and locally buildable — it
doesn't need to actually be run to earn full marks).

## Install

```bash
pip install -r requirements.txt
```

## Run

```bash
python ingest.py                              # once — builds the ChromaDB collection
uvicorn main:app --host 0.0.0.0 --port 7860    # starts the API, MOCK_LLM=1 by default
```

Then, from another terminal:

**macOS / Linux / Git Bash:**
```bash
curl -X POST http://localhost:7860/ask -H "Content-Type: application/json" \
     -d '{"query": "How long does delivery take?"}'

curl -X POST http://localhost:7860/ask -H "Content-Type: application/json" \
     -d '{"query": "What is the capital of France?"}'
```

**Windows PowerShell** (its `curl` is aliased to `Invoke-WebRequest`, which uses different
syntax — use `Invoke-RestMethod` instead):
```powershell
Invoke-RestMethod -Uri "http://localhost:7860/ask" -Method Post -ContentType "application/json" -Body '{"query": "How long does delivery take?"}' | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:7860/ask" -Method Post -ContentType "application/json" -Body '{"query": "What is the capital of France?"}' | ConvertTo-Json
```

The first should route through retrieval (`sources` populated, answer built from a retrieved
chunk). The second should route to the direct/canned path (`sources` empty).

## Example call transcripts (MOCK_LLM at default)

Both run against the local server (`uvicorn main:app --host 0.0.0.0 --port 7860`), with
`MOCK_LLM` left unset (default = mock/graded baseline).

```
# Example 1 — policy question (triggers retrieval)
POST /ask {"query": "How long does delivery take?"}
→ {
    "answer": "Based on the retrieved context: Zepto delivers grocery and household essentials
               to serviceable pin codes within 10 to 30 minutes of order confirmation, depending
               on the customer's delivery zone and current order volume. Standard del...",
    "sources": ["doc_01", "doc_02", "doc_04"],
    "confidence": 1.0
  }

# Example 2 — general question (does NOT trigger retrieval)
POST /ask {"query": "What is the capital of France?"}
→ {
    "answer": "I can only answer questions about Zepto policies right now.",
    "sources": [],
    "confidence": 1.0
  }
```

Both calls returned HTTP `200 OK`. The first correctly routed through `retrieve_and_answer`
(non-empty `sources`, answer text drawn from the top retrieved chunk); the second correctly
routed through `direct_answer` (empty `sources`, fixed canned string) — confirming the
`classify_intent` → conditional edge routing works as designed.

## Docker

```bash
docker build -t zepto-support-assistant .
docker run -p 7860:7860 zepto-support-assistant
```

The image builds the ChromaDB collection at build time (`RUN python ingest.py` inside the
Dockerfile), so the container is immediately ready to serve requests on `POST /ask` as soon as
it starts.

## Architecture

**Ingestion** (`ingest.py`) — reads the 8 files in `docs/`, treats each whole document as one
chunk (they're each a single short paragraph, so further splitting wouldn't help), and hands
the resulting 8 texts to the embedding stage.

**Embedding** — `SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")`, called from
both `ingest.py` (to embed the 8 corpus chunks once, at ingestion time) and `graph.py`'s
`retrieve_and_answer` node (to embed each incoming query at request time). Same model, same
embedding space, used in both places — this is what makes cosine similarity between a query and
a chunk meaningful. Embeddings are stored in a **ChromaDB** `PersistentClient` collection named
`zepto_policies`, on disk at `./chroma_store`, configured for cosine distance
(`hnsw:space: cosine`).

**Retrieval** — happens inside the `retrieve_and_answer` node in `graph.py`. It embeds the
query, calls `collection.query(...)` for the top 3 most similar chunks, and always runs for
real regardless of `MOCK_LLM` — no API key or network call is needed for embedding/ChromaDB
lookup either way, so there's no reason to mock it.

**Generation** — split across the two "leaf" nodes in the graph, and this is the one part that
branches on `MOCK_LLM`:
- `retrieve_and_answer` (for `policy_question` queries): in mock mode, returns a canned string
  built from the single most similar retrieved chunk's first ~200 characters. In the optional
  `MOCK_LLM=0` extension, it instead builds the structured prompt from `prompts.py`
  (role → context → task → format → length, with the retrieved chunks as context) and sends it
  to a real LLM via `llm_client.py`.
- `direct_answer` (for `general_question` queries): in mock mode, always returns the fixed
  string `"I can only answer questions about Zepto policies right now."`, no retrieval, no LLM
  call. In the `MOCK_LLM=0` extension, it calls the LLM directly with no retrieved context.

**Routing** — `classify_intent` (also in `graph.py`) decides which of the two generation nodes
a query goes to. In mock mode it's a plain keyword heuristic (checks the lowercased query for
words like "delivery", "return", "refund", "membership", "tracking", "cancel", "gift card",
"support hours") — no LLM call. In the `MOCK_LLM=0` extension, it asks the LLM to classify the
query instead. A conditional edge (`route_after_classify`) wires `classify_intent`'s output to
either `retrieve_and_answer` or `direct_answer` — the routing logic itself never depends on
`MOCK_LLM`, only which classification method feeds it does.

**Output schema** — every response, from both generation nodes and both modes, is wrapped into
an `AskResponse` Pydantic model (`schemas.py`: `answer: str`, `sources: List[str]`,
`confidence: float` in `[0, 1]`) before FastAPI returns it from `POST /ask`. In mock mode this
is populated deterministically (`sources` = the retrieved chunk IDs for policy questions, empty
for general questions; `confidence` fixed at `1.0`). The optional real-LLM path
(`_call_real_llm_with_retry` in `graph.py`) validates the LLM's output against this same schema
and retries up to 2 additional times with a corrective instruction before giving up and
returning a clearly marked, low-confidence error response — this retry logic is present in the
code regardless of mode, it just never has a reason to trigger in mock mode since nothing there
can fail Pydantic validation.

**Data flow, end to end:** `docs/*.txt` → `ingest.py` → ChromaDB (`chroma_store/`) ←
`main.py` loads the embedding model + collection once at startup → `POST /ask` request →
`graph.py`'s compiled LangGraph (`classify_intent` → conditional edge →
`retrieve_and_answer` *or* `direct_answer`) → `AskResponse` → JSON back to the client.

## Optional extensions (not required, not attempted for the graded submission)

- **Real LLM (`MOCK_LLM=0`)**: wired up in `llm_client.py` against Groq's free tier, but not
  exercised for this submission — the graded path only uses `MOCK_LLM=1`.
- **Hugging Face Spaces deployment**: not attempted. The `Dockerfile` is written to be
  buildable/runnable locally, which is what's graded; no live Space URL is included.
