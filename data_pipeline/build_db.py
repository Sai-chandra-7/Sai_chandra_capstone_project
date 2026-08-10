"""
build_db.py

Creates a fresh SQLite database with a normalized two-table schema
(categories + books), converts price_gbp to price_inr using the
project's fixed baseline rate, and loads the cleaned data in.

Fixed conversion rate (project baseline, not live): 1 GBP = 105.50 INR

Running this script always rebuilds books.db from scratch, so it's
safe to re-run any time after clean.py has produced clean_books.csv.

Usage:
    python build_db.py
"""

import os
import sqlite3
import pandas as pd

CLEAN_FILE = "data/clean_books.csv"
DB_FILE = "books.db"

GBP_TO_INR = 105.50  # fixed project-defined baseline, see README

SCHEMA = """
CREATE TABLE categories (
    category_id INTEGER PRIMARY KEY,
    category_name TEXT UNIQUE
);

CREATE TABLE books (
    book_id INTEGER PRIMARY KEY,
    title TEXT,
    price_gbp REAL,
    price_inr REAL,
    rating INTEGER,
    in_stock INTEGER,
    category_id INTEGER REFERENCES categories(category_id)
);
"""


def main():
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)

    df = pd.read_csv(CLEAN_FILE)
    df["price_inr"] = (df["price_gbp"] * GBP_TO_INR).round(2)

    conn = sqlite3.connect(DB_FILE)
    conn.executescript(SCHEMA)

    categories = sorted(df["category"].unique())
    cat_rows = [(i + 1, name) for i, name in enumerate(categories)]
    conn.executemany("INSERT INTO categories (category_id, category_name) VALUES (?, ?)", cat_rows)
    cat_to_id = {name: i + 1 for i, name in enumerate(categories)}

    book_rows = [
        (
            row.title,
            row.price_gbp,
            row.price_inr,
            row.rating,
            int(row.in_stock),
            cat_to_id[row.category],
        )
        for row in df.itertuples()
    ]
    conn.executemany(
        """INSERT INTO books (title, price_gbp, price_inr, rating, in_stock, category_id)
           VALUES (?, ?, ?, ?, ?, ?)""",
        book_rows,
    )

    conn.commit()

    n_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    n_cats = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    print(f"Built {DB_FILE}: {n_books} books across {n_cats} categories")

    conn.close()


if __name__ == "__main__":
    main()
