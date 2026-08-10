"""
compare_pandas.py

Reads a couple of the SQL queries back into pandas via pd.read_sql,
then separately reproduces the top-3-per-category join result using
pd.merge + groupby on the two tables pulled into memory - no SQL
involved in that step. Prints both side by side so it's obvious they
match.

Usage:
    python compare_pandas.py
"""

import sqlite3
import pandas as pd

DB_FILE = "books.db"


def main():
    conn = sqlite3.connect(DB_FILE)

    # --- 1. pd.read_sql for a plain query (distinct categories) ---
    categories_sql = pd.read_sql("SELECT DISTINCT category_name FROM categories ORDER BY category_name;", conn)
    print("Query 2 (distinct categories) via pd.read_sql:")
    print(categories_sql, "\n")

    # --- 2. pd.read_sql for the join query (top 3 per category, via window function) ---
    join_sql = pd.read_sql(
        """
        SELECT category_name, title, rating, price_inr FROM (
            SELECT c.category_name, b.title, b.rating, b.price_inr,
                   ROW_NUMBER() OVER (PARTITION BY c.category_name ORDER BY b.rating DESC, b.price_inr ASC) AS rnk
            FROM books b JOIN categories c ON b.category_id = c.category_id
        )
        WHERE rnk <= 3
        ORDER BY category_name, rnk;
        """,
        conn,
    )
    print("Query 5 (top 3 per category) via pd.read_sql:")
    print(join_sql, "\n")

    # --- 3. Same result, but done with pandas merge + groupby on in-memory tables ---
    books_df = pd.read_sql("SELECT * FROM books;", conn)
    categories_df = pd.read_sql("SELECT * FROM categories;", conn)

    merged = books_df.merge(categories_df, on="category_id", how="inner")
    merged = merged.sort_values(["category_name", "rating", "price_inr"], ascending=[True, False, True])
    merged_top3 = merged.groupby("category_name", group_keys=False).head(3)
    merged_top3 = merged_top3[["category_name", "title", "rating", "price_inr"]].reset_index(drop=True)

    print("Same result reproduced with pd.merge + groupby (no SQL):")
    print(merged_top3, "\n")

    # sanity check that both paths agree on the same set of titles
    same_titles = set(join_sql["title"]) == set(merged_top3["title"])
    print(f"pd.read_sql and pd.merge produced the same titles: {same_titles}")

    conn.close()


if __name__ == "__main__":
    main()
