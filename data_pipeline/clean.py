"""
clean.py

Takes the raw scraped CSV and turns the messy text fields into proper
types:
    price (string, "£51.77")        -> price_gbp (float)
    star_rating ("Three")           -> rating (int, 1-5)
    availability ("In stock (19...")-> in_stock (bool)

If a row's price or rating can't be parsed, we don't just crash or
silently drop it - numeric fields get median-imputed and we say so in
the terminal, so the pipeline keeps running on messy real-world data.

Usage:
    python clean.py
"""

import pandas as pd

RAW_FILE = "data/raw_books.csv"
CLEAN_FILE = "data/clean_books.csv"

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def parse_price(value):
    """'£51.77' -> 51.77. Returns None if it can't be parsed."""
    try:
        cleaned = str(value).replace("£", "").replace("Â", "").strip()
        return float(cleaned)
    except (ValueError, TypeError):
        return None


def parse_rating(value):
    """'Three' -> 3. Returns None for anything unrecognised."""
    return RATING_MAP.get(str(value).strip(), None)


def parse_availability(value):
    """'In stock (19 available)' -> True, 'Out of stock' -> False."""
    return "in stock" in str(value).lower()


def main():
    df = pd.read_csv(RAW_FILE)
    print(f"Loaded {len(df)} raw rows")

    df["price_gbp"] = df["price"].apply(parse_price)
    df["rating"] = df["star_rating"].apply(parse_rating)
    df["in_stock"] = df["availability"].apply(parse_availability)

    # Handle rows that failed to parse (median imputation for numeric fields).
    # We state the choice here rather than hiding it: dropping rows loses real
    # books, so median imputation keeps the row count intact and only nudges
    # the value toward the middle of the distribution.
    for col in ["price_gbp", "rating"]:
        n_missing = df[col].isna().sum()
        if n_missing:
            median_val = df[col].median()
            print(f"  {n_missing} rows had an unparseable '{col}' -> filled with median ({median_val})")
            df[col] = df[col].fillna(median_val)

    df["rating"] = df["rating"].astype(int)
    df["title"] = df["title"].str.strip()
    df["category"] = df["category"].str.strip()

    clean_df = df[["title", "price_gbp", "rating", "in_stock", "category"]]
    clean_df.to_csv(CLEAN_FILE, index=False)

    print(f"Saved {len(clean_df)} cleaned rows to {CLEAN_FILE}")


if __name__ == "__main__":
    main()
