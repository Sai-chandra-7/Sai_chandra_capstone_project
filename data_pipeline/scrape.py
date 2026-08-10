"""
scrape.py

Scrapes book listings from books.toscrape.com across a handful of
categories and dumps the raw fields straight to CSV. No cleaning
happens here on purpose - this file's only job is "go get the data".

Usage:
    python scrape.py
"""

import csv
import time
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"

# Pick a few categories to scrape. You can add/remove categories here -
# the assignment only needs 3+, this uses 5 so the dataset is a bit richer.
CATEGORIES = {
    "Travel": "catalogue/category/books/travel_2/index.html",
    "Mystery": "catalogue/category/books/mystery_3/index.html",
    "Historical Fiction": "catalogue/category/books/historical-fiction_4/index.html",
    "Classics": "catalogue/category/books/classics_6/index.html",
    "Fiction": "catalogue/category/books/fiction_10/index.html",
}

OUTPUT_FILE = "data/raw_books.csv"

# star-rating is stored as a class name on the <p> tag, e.g. class="star-rating Three"
RATING_WORDS = ["Zero", "One", "Two", "Three", "Four", "Five"]


def get_soup(url):
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    # Use resp.content (raw bytes), not resp.text - requests sometimes guesses
    # the wrong encoding from headers alone, which mangles curly apostrophes
    # etc. (e.g. "Noah's" -> "Noahâs"). Letting BeautifulSoup read the bytes
    # directly means it picks up the page's own <meta charset> instead.
    return BeautifulSoup(resp.content, "html.parser")


def scrape_category(category_name, start_path):
    """Scrapes every paginated page of one category and returns a list of book dicts."""
    books = []
    url = BASE_URL + start_path

    while url:
        print(f"  fetching {url}")
        soup = get_soup(url)

        for pod in soup.select("article.product_pod"):
            title = pod.h3.a["title"]
            price_text = pod.select_one("p.price_color").text
            rating_class = pod.select_one("p.star-rating")["class"]  # e.g. ['star-rating', 'Three']
            star_word = rating_class[1] if len(rating_class) > 1 else ""
            availability = pod.select_one("p.instock.availability").text.strip()

            books.append({
                "title": title,
                "price": price_text,
                "star_rating": star_word,
                "availability": availability,
                "category": category_name,
            })

        # find the "next" link for pagination, if it exists
        next_link = soup.select_one("li.next a")
        if next_link:
            # next href is relative to the current page's folder
            url = url.rsplit("/", 1)[0] + "/" + next_link["href"]
        else:
            url = None

        time.sleep(0.3)  # be polite, this is a practice site but no need to hammer it

    return books


def main():
    all_books = []
    for name, path in CATEGORIES.items():
        print(f"Scraping category: {name}")
        all_books.extend(scrape_category(name, path))

    print(f"\nTotal books scraped: {len(all_books)}")

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "price", "star_rating", "availability", "category"])
        writer.writeheader()
        writer.writerows(all_books)

    print(f"Saved raw data to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
