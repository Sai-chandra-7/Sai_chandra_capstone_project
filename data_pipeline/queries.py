"""
queries.py

Runs a handful of SQL queries against books.db and prints/logs both
the query text and its output. Between them these queries cover:
SELECT/WHERE, ORDER BY, LIMIT, DISTINCT, and IN/BETWEEN - plus a JOIN
across the two tables (query 5).

Usage:
    python queries.py
"""

import sqlite3

DB_FILE = "books.db"
LOG_FILE = "query_results.txt"

QUERIES = {
    "1. Books priced between 20 and 30 (BETWEEN + WHERE)": """
        SELECT title, price_inr
        FROM books
        WHERE price_inr BETWEEN 2100 AND 3200
        ORDER BY price_inr;
    """,
    "2. Distinct categories in the dataset (DISTINCT)": """
        SELECT DISTINCT category_name
        FROM categories
        ORDER BY category_name;
    """,
    "3. Cheapest 10 books overall (ORDER BY + LIMIT)": """
        SELECT title, price_inr
        FROM books
        ORDER BY price_inr ASC
        LIMIT 10;
    """,
    "4. Books in Travel or Classics that are in stock (IN + WHERE)": """
        SELECT b.title, c.category_name, b.in_stock
        FROM books b
        JOIN categories c ON b.category_id = c.category_id
        WHERE c.category_name IN ('Travel', 'Classics') AND b.in_stock = 1;
    """,
    "5. Top 3 highest-rated books in EACH category (JOIN + window function)": """
        SELECT category_name, title, rating, price_inr
        FROM (
            SELECT
                c.category_name,
                b.title,
                b.rating,
                b.price_inr,
                ROW_NUMBER() OVER (
                    PARTITION BY c.category_name
                    ORDER BY b.rating DESC, b.price_inr ASC
                ) AS rank_in_category
            FROM books b
            JOIN categories c ON b.category_id = c.category_id
        )
        WHERE rank_in_category <= 3
        ORDER BY category_name, rank_in_category;
    """,
}


def main():
    conn = sqlite3.connect(DB_FILE)

    with open(LOG_FILE, "w", encoding="utf-8") as log:
        for label, sql in QUERIES.items():
            print(f"\n{label}")
            print(sql.strip())
            log.write(f"{label}\n{sql.strip()}\n\n")

            rows = conn.execute(sql).fetchall()
            cols = [d[0] for d in conn.execute(sql).description]
            log.write(" | ".join(cols) + "\n")

            for row in rows:
                line = " | ".join(str(v) for v in row)
                print(line)
                log.write(line + "\n")

            log.write("\n" + ("-" * 60) + "\n\n")

    conn.close()
    print(f"\nAll query output logged to {LOG_FILE}")


if __name__ == "__main__":
    main()
