from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from db import count_snapshots, get_all_products, get_latest_prices, get_previous_price, get_price_history, init_db
from scraper import run_scrape, simulate_price_change

st.set_page_config(page_title="Price Monitor Dashboard", page_icon="📈", layout="wide")

# --- Palette (validated categorical + status colors, dark surface) ---
SURFACE = "#1a1a19"
INK_PRIMARY = "#ffffff"
INK_SECONDARY = "#c3c2b7"
INK_MUTED = "#898781"
GRIDLINE = "#2c2c2a"
CATEGORICAL = ["#3987e5", "#199e70", "#c98500", "#008300", "#9085e9", "#e66767", "#d55181", "#d95926"]
SEQUENTIAL_BLUE = "#3987e5"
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
        display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem;
    }}
    .hero h1 {{ color: white !important; font-size: 1.9rem; margin: 0 0 0.35rem 0; }}
    .hero p {{ color: rgba(255,255,255,0.9) !important; margin: 0; font-size: 0.98rem; }}
    .hero .updated {{ color: rgba(255,255,255,0.85) !important; font-size: 0.85rem; text-align: right; }}
    .card {{ background: #1a2236; border: 1px solid #2a3550; border-radius: 14px; padding: 1.5rem; margin-bottom: 1rem; }}
    div[data-testid="stMetric"] {{ background: #1a2236; border: 1px solid #2a3550; border-radius: 12px; padding: 0.8rem 1rem; }}
    div.stButton button {{
        background: linear-gradient(135deg, #0f766e 0%, #0891b2 100%);
        color: white; border: none; border-radius: 8px; font-weight: 600;
    }}
    button[data-baseweb="tab"] {{ font-weight: 600; }}
    div[data-testid="stDataFrame"] {{ border: 1px solid #2a3550; border-radius: 10px; }}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

init_db()
latest = get_latest_prices()

with st.sidebar:
    st.markdown("### 📈 About this dashboard")
    st.markdown(
        "Scrapes product listings on a schedule, stores every price snapshot in SQLite, "
        "and flags price drops/increases over time."
    )
    st.markdown("---")
    if st.button("🔄 Run Scraper Now", use_container_width=True):
        with st.spinner("Scraping latest prices..."):
            scraped = run_scrape()
        st.success(f"Scraped {len(scraped)} products")
        st.rerun()

    if latest:
        if st.button("🧪 Simulate Price Change (Demo)", use_container_width=True):
            with st.spinner("Simulating a price shift..."):
                simulate_price_change()
            st.success("Applied a simulated +/-10% price shift")
            st.rerun()
        st.caption(
            "⚠️ Demo-only: perturbs the latest known prices by a random amount so the "
            "alert system and trend chart have real movement to show, since the live "
            "site's catalogue never actually changes. Does not touch real scraped data."
        )
    st.markdown("---")

    st.markdown("**Filters**")
    if latest:
        _df_all = pd.DataFrame(latest, columns=["url", "title", "price", "in_stock", "rating", "scraped_at"])
        price_min, price_max = float(_df_all["price"].min()), float(_df_all["price"].max())
        price_range = st.slider(
            "Price range (£)", min_value=price_min, max_value=price_max, value=(price_min, price_max)
        )
        stock_filter = st.radio("Stock status", ["All", "In stock", "Out of stock"], index=0)
        min_rating = st.slider("Minimum rating", 0, 5, 0)
    else:
        price_range, stock_filter, min_rating = None, "All", 0

    st.markdown("---")
    st.markdown("**Tech stack**")
    st.markdown("- Python · requests + BeautifulSoup\n- SQLite (price history)\n- Streamlit + Plotly")
    st.markdown("---")
    st.caption("Built by Yasir A. · [GitHub repo](https://github.com/Yasir-Aziz000/price-monitor-dashboard)")

last_scraped = latest[0][5][:16].replace("T", " ") + " UTC" if latest else "never"
st.markdown(
    f"""
    <div class="hero">
        <div>
            <h1>📈 Price Monitor Dashboard</h1>
            <p>Scheduled scraping + historical price tracking with automatic price-drop detection.</p>
        </div>
        <div class="updated">Last scraped<br><b>{last_scraped}</b></div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not latest:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("#### No data yet")
    st.write("Click **Run Scraper Now** in the sidebar to fetch the first snapshot.")
    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

df = pd.DataFrame(latest, columns=["url", "title", "price", "in_stock", "rating", "scraped_at"])
df["previous_price"] = df["url"].apply(get_previous_price)
df["change"] = df["price"] - df["previous_price"]

mask = (df["price"] >= price_range[0]) & (df["price"] <= price_range[1]) & (df["rating"] >= min_rating)
if stock_filter == "In stock":
    mask &= df["in_stock"] == 1
elif stock_filter == "Out of stock":
    mask &= df["in_stock"] == 0
fdf = df[mask].copy()

drops = (fdf["change"] < 0).sum()
increases = (fdf["change"] > 0).sum()
out_of_stock = (fdf["in_stock"] == 0).sum()
avg_price = fdf["price"].mean() if len(fdf) else 0.0

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Products (filtered)", f"{len(fdf)} / {len(df)}")
c2.metric("Avg price", f"£{avg_price:.2f}")
c3.metric("Price drops", int(drops))
c4.metric("Price increases", int(increases))
c5.metric("Out of stock", int(out_of_stock))

tab_overview, tab_trends, tab_all = st.tabs(["📊 Overview", "📈 Price Trends", "📋 All Products"])


def format_change(row):
    if pd.isna(row["previous_price"]):
        return "—"
    if row["change"] < 0:
        return f"🟢 -£{abs(row['change']):.2f}"
    if row["change"] > 0:
        return f"🔴 +£{row['change']:.2f}"
    return "⚪ no change"


with tab_overview:
    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("#### Rating distribution")
        rating_counts = fdf["rating"].value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
        fig_rating = go.Figure(
            go.Bar(x=[f"{r}★" for r in rating_counts.index], y=rating_counts.values, marker_color=SEQUENTIAL_BLUE)
        )
        fig_rating.update_layout(
            plot_bgcolor=SURFACE, paper_bgcolor=SURFACE, font=dict(color=INK_SECONDARY),
            xaxis=dict(gridcolor=GRIDLINE, color=INK_MUTED),
            yaxis=dict(gridcolor=GRIDLINE, color=INK_MUTED, title="Products"),
            margin=dict(l=10, r=10, t=10, b=10), height=300, showlegend=False,
        )
        st.plotly_chart(fig_rating, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col_b:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("#### Price distribution")
        fig_price = go.Figure(go.Histogram(x=fdf["price"], marker_color=SEQUENTIAL_BLUE, nbinsx=12))
        fig_price.update_layout(
            plot_bgcolor=SURFACE, paper_bgcolor=SURFACE, font=dict(color=INK_SECONDARY),
            xaxis=dict(gridcolor=GRIDLINE, color=INK_MUTED, title="Price (£)"),
            yaxis=dict(gridcolor=GRIDLINE, color=INK_MUTED, title="Products"),
            margin=dict(l=10, r=10, t=10, b=10), height=300, showlegend=False,
        )
        st.plotly_chart(fig_price, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("#### Top movers")
    movers = fdf.dropna(subset=["change"])
    top_drops = movers[movers["change"] < 0].sort_values("change").head(5)
    top_increases = movers[movers["change"] > 0].sort_values("change", ascending=False).head(5)

    mc1, mc2 = st.columns(2)
    with mc1:
        st.markdown("🟢 **Biggest price drops**")
        if top_drops.empty:
            st.caption("None yet — run the scraper again after a real price change.")
        else:
            for _, row in top_drops.iterrows():
                st.markdown(f"- {row['title'][:40]} — **-£{abs(row['change']):.2f}**")
    with mc2:
        st.markdown("🔴 **Biggest price increases**")
        if top_increases.empty:
            st.caption("None yet — run the scraper again after a real price change.")
        else:
            for _, row in top_increases.iterrows():
                st.markdown(f"- {row['title'][:40]} — **+£{row['change']:.2f}**")
    st.markdown("</div>", unsafe_allow_html=True)

with tab_trends:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("#### Price history")

    labels = fdf["title"].tolist()
    urls = fdf["url"].tolist()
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
                    x=timestamps, y=prices, mode="lines+markers", name=title[:30],
                    line=dict(color=color, width=2), marker=dict(size=8),
                )
            )

        if not fig.data:
            st.info("Each selected product only has one snapshot so far — run the scraper again later to build up history.")
        else:
            fig.update_layout(
                plot_bgcolor=SURFACE, paper_bgcolor=SURFACE, font=dict(color=INK_SECONDARY),
                xaxis=dict(gridcolor=GRIDLINE, color=INK_MUTED),
                yaxis=dict(gridcolor=GRIDLINE, color=INK_MUTED, title="Price (£)"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                margin=dict(l=10, r=10, t=10, b=10), height=420,
            )
            st.plotly_chart(fig, use_container_width=True)
            st.caption(
                "Demo data note: books.toscrape.com is a static site built for scraping practice, "
                "so prices don't naturally change between runs — the chart will show flat lines until "
                "you point the scraper at a live e-commerce site with a real price feed (see README)."
            )
    st.markdown("</div>", unsafe_allow_html=True)

with tab_all:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("#### All tracked products")

    display_df = fdf.copy()
    display_df["change_display"] = display_df.apply(format_change, axis=1)
    display_df["price_display"] = display_df["price"].apply(lambda p: f"£{p:.2f}")
    display_df["stock"] = display_df["in_stock"].apply(lambda s: "In stock" if s else "Out of stock")
    table = display_df[["title", "price_display", "change_display", "stock", "rating", "scraped_at"]].rename(
        columns={
            "title": "Title", "price_display": "Price", "change_display": "Change",
            "stock": "Stock", "rating": "Rating", "scraped_at": "Last scraped",
        }
    )
    st.dataframe(table, use_container_width=True, hide_index=True)
    st.caption(f"{count_snapshots()} scrape run(s) recorded so far · {len(fdf)} of {len(df)} products match current filters.")

    st.download_button(
        "⬇️ Export filtered results as CSV",
        data=display_df.drop(columns=["url"]).to_csv(index=False),
        file_name="price_monitor_export.csv",
        mime="text/csv",
    )
    st.markdown("</div>", unsafe_allow_html=True)
