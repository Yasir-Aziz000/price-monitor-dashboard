import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "price_monitor.db"


def get_connection():
    DB_PATH.parent.mkdir(exist_ok=True)
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS price_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_url TEXT NOT NULL,
            title TEXT NOT NULL,
            price REAL NOT NULL,
            in_stock INTEGER NOT NULL,
            rating INTEGER,
            scraped_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def insert_snapshot(rows):
    conn = get_connection()
    conn.executemany(
        "INSERT INTO price_snapshots (product_url, title, price, in_stock, rating, scraped_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    conn.close()


def get_latest_prices():
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT s.product_url, s.title, s.price, s.in_stock, s.rating, s.scraped_at
        FROM price_snapshots s
        INNER JOIN (
            SELECT product_url, MAX(scraped_at) AS max_time
            FROM price_snapshots
            GROUP BY product_url
        ) latest
        ON s.product_url = latest.product_url AND s.scraped_at = latest.max_time
        ORDER BY s.title
        """
    ).fetchall()
    conn.close()
    return rows


def get_previous_price(product_url):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT price FROM price_snapshots
        WHERE product_url = ?
        ORDER BY scraped_at DESC
        LIMIT 2
        """,
        (product_url,),
    ).fetchall()
    conn.close()
    if len(rows) < 2:
        return None
    return rows[1][0]


def get_price_history(product_url):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT scraped_at, price FROM price_snapshots
        WHERE product_url = ?
        ORDER BY scraped_at ASC
        """,
        (product_url,),
    ).fetchall()
    conn.close()
    return rows


def get_all_products():
    conn = get_connection()
    rows = conn.execute(
        "SELECT DISTINCT product_url, title FROM price_snapshots ORDER BY title"
    ).fetchall()
    conn.close()
    return rows


def count_snapshots():
    conn = get_connection()
    count = conn.execute("SELECT COUNT(DISTINCT scraped_at) FROM price_snapshots").fetchone()[0]
    conn.close()
    return count
