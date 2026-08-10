# Module 1 — Data Pipeline (`/data_pipeline`)

Scrapes book data from [books.toscrape.com](https://books.toscrape.com) (a public scraping-practice
site), cleans it, converts price to INR using a fixed baseline rate, loads it into a normalized
SQLite database, and runs SQL queries against it — with a pandas cross-check at the end.

## Install

```bash
pip install -r requirements.txt
```

## Run everything

```bash
python run_all.py
```

This runs, in order: `scrape.py` -> `clean.py` -> `build_db.py` -> `queries.py` -> `compare_pandas.py`.
Each script can also be run on its own once the previous step's output file exists.

## What each script does

| Script | Input | Output |
|---|---|---|
| `scrape.py` | live site | `data/raw_books.csv` |
| `clean.py` | `data/raw_books.csv` | `data/clean_books.csv` |
| `build_db.py` | `data/clean_books.csv` | `books.db` |
| `queries.py` | `books.db` | prints + `query_results.txt` |
| `compare_pandas.py` | `books.db` | prints side-by-side comparison |

## Categories scraped

`scrape.py` scrapes 5 categories (Travel, Mystery, Historical Fiction, Classics, Fiction) across
all their paginated listing pages, which comfortably clears the "≥ 60 books across ≥ 3 categories"
requirement. Categories are configurable at the top of the script.

## Currency conversion

`price_inr` is computed from `price_gbp` using a **fixed, project-defined baseline rate**:

**1 GBP = 105.50 INR**

This is not a live or historical market rate — it's an artificial constant specified by the
assignment, applied the same way to every row with no date reference and no external API call.
The optional stretch goal (looking up a real keyless FX rate for extra practice) was not
implemented in the graded path, since the assignment states the fixed-rate column is the only
thing that's graded.

## Encoding note

`scrape.py` reads each page as raw bytes (`resp.content`) rather than `resp.text`, and lets
BeautifulSoup detect the encoding from the page's own `<meta charset>` tag. Relying on `requests`'
encoding guess produced mojibake on titles with curly apostrophes (e.g. "Noah's" rendering as
"Noahâs") on an earlier run.

## Parsing / cleaning decisions

- `price` (e.g. `"£51.77"`) → stripped of the currency symbol and cast to `float` as `price_gbp`.
- `star_rating` (e.g. `"Three"`) → mapped through a word→int dict to give `rating` (1–5).
- `availability` (e.g. `"In stock (19 available)"`) → `in_stock` is `True` if the text contains
  "in stock" (case-insensitive), `False` otherwise.
- **Rows that fail to parse**: rather than dropping them (which loses real books) or crashing the
  pipeline, `price_gbp` and `rating` are median-imputed for any row where parsing fails, and the
  script prints how many rows were affected and what value they were filled with. This was chosen
  over dropping because a handful of malformed rows shouldn't shrink the dataset, and median is
  more robust to outlier prices than mean.

## Database schema

Two tables, normalized, linked by a foreign key:

```sql
categories(category_id INTEGER PRIMARY KEY, category_name TEXT UNIQUE)
books(book_id INTEGER PRIMARY KEY, title TEXT, price_gbp REAL, price_inr REAL,
      rating INTEGER, in_stock INTEGER, category_id INTEGER REFERENCES categories(category_id))
```

`build_db.py` drops and rebuilds `books.db` from scratch every time it's run, so the database
file itself doesn't need to be hand-edited or version-controlled carefully — just re-run the
pipeline.

## SQL queries (`queries.py`)

Five queries, logged with their SQL text and output to `query_results.txt`:

1. `WHERE ... BETWEEN` — books in a price band
2. `SELECT DISTINCT` — list of categories present
3. `ORDER BY ... LIMIT` — cheapest 10 books overall
4. `WHERE ... IN` + `JOIN` — in-stock books from two named categories
5. `JOIN` + window function (`ROW_NUMBER() OVER PARTITION BY`) — top 3 highest-rated books
   **within each category**. An earlier version of this query used a plain
   `ORDER BY category_name, rating DESC LIMIT 10`, which looked reasonable but was wrong: it only
   returned rows from whichever category sorted first alphabetically, since `LIMIT` doesn't reset
   per group. The window-function version partitions the ranking by category so every category
   is represented.

## pandas cross-check (`compare_pandas.py`)

Two of the query results above are read back with `pd.read_sql(...)`. Separately, the top-3-per-
category join result (#5) is reproduced with `pd.merge()` + `groupby()` on the `books` and
`categories` tables pulled into memory as DataFrames — no SQL involved in that reproduction. The
script prints both outputs and confirms the two approaches return the same set of titles.

## A note on this repository's git history

Per the assignment's acceptance criteria, this module was developed on a branch named
`data_pipeline`, committed to at least twice, then merged back into `main`.
