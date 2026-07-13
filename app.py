from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from db import count_snapshots, get_all_products, get_latest_prices, get_previous_price, get_price_history, init_db
from scraper import run_scrape

st.set_page_config(page_title="Price Monitor Dashboard", page_icon="📈", layout="wide")

# --- Palette (validated categorical + status colors, dark surface) ---
SURFACE = "#1a1a19"
INK_PRIMARY = "#ffffff"
INK_SECONDARY = "#c3c2b7"
INK_MUTED = "#898781"
GRIDLINE = "#2c2c2a"
CATEGORICAL = ["#3987e5", "#199e70", "#c98500", "#008300", "#9085e9", "#e66767", "#d55181", "#d95926"]
GOOD = "#0ca30c"
CRITICAL = "#d03b3b"

CUSTOM_CSS = f"""
<style>
    .stApp {{ background: linear-gradient(180deg, #0f172a 0%, #111827 100%); }}
    section[data-testid="stSidebar"] {{ background: #0b1120; border-right: 1px solid #1f2937; }}
    h1, h2, h3, h4, p, span, label {{ color: {INK_PRIMARY} !important; }}
    .hero {{
        padding: 1.75rem 2rem; border-radius: 16px; margin-bottom: 1.5rem;
        background: linear-gradient(135deg, #0f766e 0%, #0891b2 100%);
        box-shadow: 0 10px 30px rgba(8, 145, 178, 0.25);
    }}
    .hero h1 {{ color: white !important; font-size: 1.9rem; margin: 0 0 0.35rem 0; }}
    .hero p {{ color: rgba(255,255,255,0.9) !important; margin: 0; font-size: 0.98rem; }}
    .card {{ background: #1a2236; border: 1px solid #2a3550; border-radius: 14px; padding: 1.5rem; margin-bottom: 1rem; }}
    div[data-testid="stMetric"] {{ background: #1a2236; border: 1px solid #2a3550; border-radius: 12px; padding: 0.8rem 1rem; }}
    div.stButton button {{
        background: linear-gradient(135deg, #0f766e 0%, #0891b2 100%);
        color: white; border: none; border-radius: 8px; font-weight: 600;
    }}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### 📈 About this dashboard")
    st.markdown(
        "Scrapes product listings on a schedule, stores every price snapshot in SQLite, "
        "and flags price drops/increases over time."
    )
    st.markdown("---")
    st.markdown("**Tech stack**")
    st.markdown("- Python · requests + BeautifulSoup\n- SQLite (price history)\n- Streamlit + Plotly")
    st.markdown("---")
    if st.button("🔄 Run Scraper Now", use_container_width=True):
        with st.spinner("Scraping latest prices..."):
            scraped = run_scrape()
        st.success(f"Scraped {len(scraped)} products")
        st.rerun()
    st.markdown("---")
    st.caption("Built by Yasir A. · [GitHub repo](https://github.com/Yasir-Aziz000/price-monitor-dashboard)")

st.markdown(
    """
    <div class="hero">
        <h1>📈 Price Monitor Dashboard</h1>
        <p>Scheduled scraping + historical price tracking with automatic price-drop detection.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

init_db()
latest = get_latest_prices()

if not latest:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("#### No data yet")
    st.write("Click **Run Scraper Now** in the sidebar to fetch the first snapshot.")
    st.markdown("</div>", unsafe_allow_html=True)
else:
    df = pd.DataFrame(latest, columns=["url", "title", "price", "in_stock", "rating", "scraped_at"])
    df["previous_price"] = df["url"].apply(get_previous_price)
    df["change"] = df["price"] - df["previous_price"]

    drops = (df["change"] < 0).sum()
    increases = (df["change"] > 0).sum()
    out_of_stock = (df["in_stock"] == 0).sum()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Products tracked", len(df))
    c2.metric("Price drops", int(drops))
    c3.metric("Price increases", int(increases))
    c4.metric("Out of stock", int(out_of_stock))

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("#### Latest prices")

    def format_change(row):
        if pd.isna(row["previous_price"]):
            return "—"
        if row["change"] < 0:
            return f"🟢 -£{abs(row['change']):.2f}"
        if row["change"] > 0:
            return f"🔴 +£{row['change']:.2f}"
        return "⚪ no change"

    display_df = df.copy()
    display_df["change_display"] = display_df.apply(format_change, axis=1)
    display_df["price"] = display_df["price"].apply(lambda p: f"£{p:.2f}")
    display_df["stock"] = display_df["in_stock"].apply(lambda s: "In stock" if s else "Out of stock")
    st.dataframe(
        display_df[["title", "price", "change_display", "stock", "rating", "scraped_at"]].rename(
            columns={
                "title": "Title",
                "price": "Price",
                "change_display": "Change",
                "stock": "Stock",
                "rating": "Rating",
                "scraped_at": "Last scraped",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.caption(f"{count_snapshots()} scrape run(s) recorded so far.")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("#### Price history")

    products = get_all_products()
    labels = [title for _, title in products]
    urls = [url for url, _ in products]
    default_selection = labels[:3] if len(labels) >= 3 else labels
    selected = st.multiselect("Compare products", options=labels, default=default_selection)

    if selected:
        fig = go.Figure()
        for i, title in enumerate(selected):
            url = urls[labels.index(title)]
            history = get_price_history(url)
            if len(history) < 2:
                continue
            timestamps = [datetime.fromisoformat(t) for t, _ in history]
            prices = [p for _, p in history]
            color = CATEGORICAL[i % len(CATEGORICAL)]
            fig.add_trace(
                go.Scatter(
                    x=timestamps,
                    y=prices,
                    mode="lines+markers",
                    name=title[:30],
                    line=dict(color=color, width=2),
                    marker=dict(size=8),
                )
            )

        if not fig.data:
            st.info("Each selected product only has one snapshot so far — run the scraper again later to build up history.")
        else:
            fig.update_layout(
                plot_bgcolor=SURFACE,
                paper_bgcolor=SURFACE,
                font=dict(color=INK_SECONDARY),
                xaxis=dict(gridcolor=GRIDLINE, color=INK_MUTED),
                yaxis=dict(gridcolor=GRIDLINE, color=INK_MUTED, title="Price (£)"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                margin=dict(l=10, r=10, t=10, b=10),
                height=400,
            )
            st.plotly_chart(fig, use_container_width=True)
            st.caption(
                "Demo data note: books.toscrape.com is a static site built for scraping practice, "
                "so prices don't naturally change between runs — the chart will show flat lines until "
                "you point the scraper at a live e-commerce site with a real price feed (see README)."
            )
    st.markdown("</div>", unsafe_allow_html=True)
