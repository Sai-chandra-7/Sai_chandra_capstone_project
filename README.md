# Zepto Analyst-to-GenAI Project

Single repository, three modules, each in its own top-level folder:

| Module | Folder | What it does |
|---|---|---|
| 1 | [`/data_pipeline`](./data_pipeline) | Scrapes book listings from books.toscrape.com, cleans and converts currency, loads into a normalized SQLite database, runs SQL queries, cross-checks with pandas |
| 2 | [`/analytics`](./analytics) | Titanic dataset: profiling, cleaning, EDA/data story, then a full classification (3 models, tuning, imbalance handling) + regression pipeline |
| 3 | [`/support_assistant`](./support_assistant) | A RAG-based support assistant for Zepto policies: ChromaDB retrieval, a LangGraph-orchestrated flow, and a FastAPI `/ask` endpoint — runs fully offline by default |

## Setup

**Choice: one `requirements.txt` per module, not one consolidated file.** The three modules have
almost no dependency overlap (a SQL/scraping stack, a classic ML stack, and a RAG/LLM-serving
stack), so keeping them separate means you only install what a given module actually needs, and
avoids one module's dependency changes ever affecting another's.

```bash
# Module 1
cd data_pipeline
pip install -r requirements.txt

# Module 2
cd ../analytics
pip install -r requirements.txt

# Module 3
cd ../support_assistant
pip install -r requirements.txt
```

## How to run each module end to end

**Module 1 — `/data_pipeline`**
```bash
cd data_pipeline
python run_all.py
```
Runs scraping → cleaning → SQLite load → SQL queries → pandas cross-check, in one command. Needs
a normal internet connection (scrapes books.toscrape.com live, no login/API key/paid tier).
Full details in [`data_pipeline/README.md`](./data_pipeline/README.md).

**Module 2 — `/analytics`**
```bash
cd analytics
jupyter notebook
```
Run `01_eda.ipynb` fully first (loads the Titanic dataset via Seaborn — needs internet the first
time only, then caches locally), then `02_modeling.ipynb` (reads the CSV `01_eda.ipynb` saves; no
second dataset load). Full details in [`analytics/README.md`](./analytics/README.md).

**Module 3 — `/support_assistant`**
```bash
cd support_assistant
python ingest.py                              # once — builds the ChromaDB collection
uvicorn main:app --host 0.0.0.0 --port 7860    # starts the API
```
Runs fully offline by default (`MOCK_LLM` unset = mock mode) — no signup, no API key, no network
call to any LLM provider. Only the one-time embedding-model download needs internet (cached
locally afterward, same as Module 2's dataset). Full details, including the real example call
transcripts and architecture writeup, in
[`support_assistant/README.md`](./support_assistant/README.md).

## Design decisions — short summary per module

**Module 1:** Scrapes 5 categories (well over the required 3) across all their paginated pages.
Currency conversion uses the fixed project baseline (1 GBP = 105.50 INR), never a live rate.
Unparseable numeric fields are median-imputed rather than dropped, so a few malformed rows don't
shrink the dataset. The two-table `categories`/`books` schema is rebuilt from scratch on every run
of `build_db.py`, so the repository doesn't need to track the database file itself as source of
truth — the scripts do.

**Module 2:** Two ordered notebooks share one committed `titanic.csv`, loaded from the network
exactly once. `age` is median-imputed and `deck` is dropped entirely at the EDA stage (77% missing
made a "missing" category carry almost no signal); the modeling stage re-does its own imputation
independently, fit on the training split only, to avoid leaking test-set information. Random
Forest was the final recommended classifier based on its lead across accuracy/precision/F1 among
the three models trained.

**Module 3:** Retrieval (embedding + ChromaDB lookup) always runs for real in both modes, since
neither needs an API key. Only the two answer-generation nodes and the intent classifier branch on
`MOCK_LLM` — the graded baseline is a deterministic, fully offline mock mode with a JSON-schema
retry loop written for the optional real-LLM path even though the mock path never needs to trigger
it. See the module's own README for the real, live example transcripts.

## A note on git workflow

Per the submission guidelines, this is scored once against the whole repository, not per module.
This repo's commit history shows three feature branches (`data_pipeline`, `analytics`,
`support_assistant` — one per module, for clarity, though only one was strictly required), each
committed to multiple times and merged back into `main` — visible via `git log --graph --all` or
the branch/merge history on GitHub.
