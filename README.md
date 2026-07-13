# Price Monitor Dashboard

A scheduled scraper that tracks product prices over time, stores every snapshot in SQLite, and surfaces price drops/increases on a live dashboard — instead of a one-off scrape that throws the history away.

## Problem it solves

A single scrape only tells you *today's* price. Tracking whether a price actually moved — and by how much — requires storing every run and comparing against history. This project builds that pipeline end to end: scrape → store → detect change → visualize, with a "run it now" button and a proper trend chart, not just a CSV dump.

## How it works

![Dashboard screenshot](screenshots/dashboard.png)

1. **`scraper.py`** fetches a product listing page, extracts title, price, stock status, and rating for each item with `requests` + `BeautifulSoup`.
2. **`db.py`** stores every scrape as a timestamped row in SQLite (`price_snapshots` table) — nothing is overwritten, so full history accumulates run over run.
3. **`app.py`** (Streamlit) shows:
   - Stat tiles: products tracked, price drops, price increases, out-of-stock count
   - A live table of latest prices with a change indicator (🟢 drop / 🔴 increase / ⚪ unchanged) computed by comparing each product's latest snapshot to its previous one
   - A multi-product price-history line chart (Plotly) so you can compare trends across items
   - A **"Run Scraper Now"** button that triggers a fresh scrape without leaving the dashboard

## Tech stack

- **Python** — `requests`, `BeautifulSoup`
- **SQLite** — durable price history, no external database needed
- **Streamlit + Plotly** — dashboard and charts

## Setup

1. `pip install -r requirements.txt`
2. Run:
   ```
   streamlit run app.py
   ```
3. Click **Run Scraper Now** in the sidebar to fetch the first snapshot
4. Click it again later (minutes, hours, or days apart) to build up price history — the more runs, the more meaningful the trend chart becomes

For real scheduled/unattended tracking, run `python scraper.py` on a cron job (Linux/Mac) or Windows Task Scheduler instead of clicking the button manually.

## Important note on the demo data source

This demo scrapes **books.toscrape.com**, a site explicitly built for scraping practice ("We love being scraped!") — chosen deliberately so the project needs no API key, no billing account, and can't run into the rate-limit/ToS problems a real e-commerce site would raise for a portfolio demo.

The tradeoff: its catalogue is static, so prices genuinely don't change between runs, and the price-history chart will show flat lines until you point `scraper.py` at a real site with an actual moving price feed. **The pipeline (store → compare → alert → chart) is fully real and production-ready** — only the demo data source is static. Swapping `BASE_URL`/`CATALOGUE_PAGE` and the CSS selectors in `scraper.py` for a real target is the only change needed to track genuine price movements.

## Possible extensions

- Point at a real e-commerce category page and adjust the CSS selectors in `scrape_catalogue_page()`
- Add email/Slack alerts when a tracked product's price drops below a threshold
- Add a "track this product" form instead of a fixed catalogue page
- Deploy `scraper.py` as a scheduled cloud function (e.g. GitHub Actions cron) instead of manual/local runs

## About

Built by [Yasir A.](https://www.upwork.com) as a portfolio project demonstrating web scraping, persistent historical data storage, change detection, and dashboard visualization.
