import random
import re
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

from db import get_latest_prices, init_db, insert_snapshot

BASE_URL = "http://books.toscrape.com/"
CATALOGUE_PAGE = BASE_URL + "catalogue/page-1.html"

RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def scrape_catalogue_page(url: str = CATALOGUE_PAGE):
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    now = datetime.now(timezone.utc).isoformat()
    products = []

    for card in soup.select("article.product_pod"):
        link = card.select_one("h3 a")
        title = link["title"]
        product_url = BASE_URL + "catalogue/" + link["href"].replace("../../../", "")

        price_text = card.select_one("p.price_color").text
        price = float(re.sub(r"[^\d.]", "", price_text))

        in_stock = 1 if "In stock" in card.select_one("p.instock.availability").text else 0

        rating_classes = card.select_one("p.star-rating")["class"]
        rating_word = next((c for c in rating_classes if c != "star-rating"), None)
        rating = RATING_WORDS.get(rating_word, 0)

        products.append((product_url, title, price, in_stock, rating, now))

    return products


def run_scrape():
    init_db()
    products = scrape_catalogue_page()
    insert_snapshot(products)
    return products


def simulate_price_change():
    """DEMO ONLY — not a real scrape. Takes the latest known prices and applies a
    random +/-10% shift so the alert system and trend chart have something to show
    without waiting on books.toscrape.com's static catalogue to change on its own.
    """
    init_db()
    latest = get_latest_prices()
    now = datetime.now(timezone.utc).isoformat()
    rows = []
    for product_url, title, price, in_stock, rating, _ in latest:
        new_price = round(price * random.uniform(0.9, 1.1), 2)
        rows.append((product_url, title, new_price, in_stock, rating, now))
    insert_snapshot(rows)
    return rows


if __name__ == "__main__":
    results = run_scrape()
    timestamp = results[0][5] if results else "n/a"
    print(f"Scraped {len(results)} products at {timestamp}")
