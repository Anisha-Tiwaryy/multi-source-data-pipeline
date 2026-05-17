"""
dashboard/app.py
Multi-Source Data Pipeline — Interactive Streamlit Dashboard
Run: streamlit run dashboard/app.py
"""

import streamlit as st
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import sqlite3
import os
import warnings
warnings.filterwarnings("ignore")

# ── PAGE CONFIG ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Business Intelligence Dashboard",
    page_icon="📊",
    layout="wide",
)

# ── STYLE ─────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #f5f7fa; }
    .block-container { padding-top: 1.5rem; }
    .metric-card {
        background: white;
        border-radius: 10px;
        padding: 16px 20px;
        border-top: 4px solid #3498db;
        box-shadow: 0 2px 8px rgba(0,0,0,0.07);
        text-align: center;
    }
    .metric-label { font-size: 12px; color: #666; margin-bottom: 4px; }
    .metric-value { font-size: 24px; font-weight: 700; color: #1a3c6e; }
    h1, h2, h3 { color: #1a3c6e !important; }
</style>
""", unsafe_allow_html=True)

# ── PATHS ─────────────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(BASE, "data", "processed")

PALETTE = ["#1a3c6e", "#3498db", "#2ecc71", "#e74c3c", "#f39c12", "#9b59b6"]


# ── LOAD DATA ─────────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv(os.path.join(PROC, "merged_clean.csv"), parse_dates=["date"])
    return df

df = load_data()

# ── SIDEBAR FILTERS ───────────────────────────────────────────────────────────
st.sidebar.image(
    "https://img.icons8.com/color/96/combo-chart.png", width=60
)
st.sidebar.title("🔍 Filters")

years      = sorted(df["year"].dropna().unique().astype(int).tolist())
sel_years  = st.sidebar.multiselect("Year", years, default=years)

categories = sorted(df["category"].dropna().unique().tolist())
sel_cats   = st.sidebar.multiselect("Category", categories, default=categories)

regions    = sorted(df["region"].dropna().unique().tolist())
sel_regions = st.sidebar.multiselect("Region", regions, default=regions)

channels   = sorted(df["channel"].dropna().unique().tolist())
sel_channels = st.sidebar.multiselect("Channel", channels, default=channels)

rev_min, rev_max = float(df["revenue"].min()), float(df["revenue"].max())
rev_range = st.sidebar.slider("Revenue Range (₹)", rev_min, rev_max, (rev_min, rev_max))

# Filter
mask = (
    df["year"].isin(sel_years) &
    df["category"].isin(sel_cats) &
    df["region"].isin(sel_regions) &
    df["channel"].isin(sel_channels) &
    df["revenue"].between(*rev_range)
)
filtered = df[mask]

# ── HEADER ────────────────────────────────────────────────────────────────────
st.title("📊 Multi-Source Business Intelligence Dashboard")
st.caption(f"Showing **{len(filtered):,}** of {len(df):,} transactions | Data from 3 sources: CSV · JSON · SQLite")
st.divider()

# ── KPI CARDS ─────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5, k6 = st.columns(6)
for col, label, value in [
    (k1, "Total Revenue",     f"₹{filtered['revenue'].sum()/1e6:.2f}M"),
    (k2, "Total Orders",      f"{len(filtered):,}"),
    (k3, "Avg Order Value",   f"₹{filtered['revenue'].mean():,.0f}"),
    (k4, "Unique Customers",  f"{filtered['customer_id'].nunique():,}"),
    (k5, "Avg Profit Margin", f"{filtered['profit_margin'].mean():.1f}%"),
    (k6, "Return Rate",       f"{filtered['return_flag'].mean()*100:.1f}%"),
]:
    with col:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── CHART HELPERS ─────────────────────────────────────────────────────────────
plt.rcParams.update({
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.3, "grid.linestyle": "--",
    "figure.facecolor": "#f5f7fa", "axes.facecolor": "#ffffff",
})

def fig_to_st(fig):
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

# ── ROW 1: Revenue Trend + Category Bar ───────────────────────────────────────
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📈 Monthly Revenue Trend")
    monthly_grp = (
        filtered.groupby(["year","month"])["revenue"]
        .sum().reset_index().sort_values(["year","month"])
    )
    monthly_grp["period"] = (
        monthly_grp["year"].astype(str) + "-" +
        monthly_grp["month"].astype(str).str.zfill(2)
    )
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.fill_between(range(len(monthly_grp)), monthly_grp["revenue"], alpha=0.15, color=PALETTE[1])
    ax.plot(range(len(monthly_grp)), monthly_grp["revenue"], marker="o", color=PALETTE[0], lw=2.5, ms=6)
    ax.set_xticks(range(len(monthly_grp)))
    ax.set_xticklabels(monthly_grp["period"], rotation=45, ha="right", fontsize=8)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x/1e6:.1f}M"))
    ax.set_xlabel("Month"); ax.set_ylabel("Revenue")
    fig.tight_layout()
    fig_to_st(fig)

with col2:
    st.subheader("🗂️ Category Revenue")
    cat_rev = filtered.groupby("category")["revenue"].sum().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(5, 4))
    bars = ax.barh(cat_rev.index, cat_rev.values / 1e6, color=PALETTE[:len(cat_rev)])
    ax.bar_label(bars, labels=[f"₹{v:.1f}M" for v in cat_rev.values/1e6], padding=4, fontsize=8)
    ax.set_xlabel("Revenue (₹M)")
    fig.tight_layout()
    fig_to_st(fig)

# ── ROW 2: Channel + Region ───────────────────────────────────────────────────
col3, col4 = st.columns(2)

with col3:
    st.subheader("📡 Channel Performance")
    ch_data = filtered.groupby("channel").agg(
        total_revenue=("revenue","sum"),
        order_count=("transaction_id","count"),
        avg_order=("revenue","mean")
    ).reset_index()
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(ch_data["channel"], ch_data["total_revenue"]/1e6, color=PALETTE[:3])
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:.1f}M"))
    ax.set_ylabel("Revenue (₹M)"); ax.set_xlabel("Channel")
    for i, row in ch_data.iterrows():
        ax.text(i, row["total_revenue"]/1e6 + 0.02, f"{row['order_count']:,} orders",
                ha="center", fontsize=8, color="#444")
    fig.tight_layout()
    fig_to_st(fig)

with col4:
    st.subheader("🗺️ Region KPIs")
    reg_data = filtered.groupby("region").agg(
        total_revenue=("revenue","sum"),
        unique_customers=("customer_id","nunique"),
        avg_order=("revenue","mean"),
        returns=("return_flag","sum")
    ).reset_index().sort_values("total_revenue", ascending=False)
    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar(reg_data["region"], reg_data["total_revenue"]/1e6,
                  color=PALETTE[:len(reg_data)])
    ax.bar_label(bars, labels=[f"₹{v:.1f}M" for v in reg_data["total_revenue"]/1e6],
                 padding=4, fontsize=8)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:.1f}M"))
    ax.set_ylabel("Revenue (₹M)"); ax.set_xlabel("Region")
    fig.tight_layout()
    fig_to_st(fig)

# ── ROW 3: Loyalty Tier + Profit Margin ─────────────────────────────────────
col5, col6 = st.columns(2)

with col5:
    st.subheader("🏆 Revenue by Loyalty Tier")
    loy_data = filtered.groupby("loyalty_tier")["revenue"].sum().reindex(
        ["Bronze","Silver","Gold","Platinum"]
    ).fillna(0)
    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar(loy_data.index, loy_data.values/1e6, color=["#cd7f32","#aaa9ad","#ffd700","#e5e4e2"])
    ax.bar_label(bars, labels=[f"₹{v:.1f}M" for v in loy_data.values/1e6], padding=4, fontsize=9)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:.1f}M"))
    ax.set_ylabel("Revenue (₹M)"); ax.set_xlabel("Loyalty Tier")
    fig.tight_layout()
    fig_to_st(fig)

with col6:
    st.subheader("💹 Profit Margin by Category")
    fig, ax = plt.subplots(figsize=(6, 4))
    cats = filtered["category"].dropna().unique()
    for i, cat in enumerate(cats):
        subset = filtered[filtered["category"]==cat]["profit_margin"].dropna()
        ax.hist(subset, bins=20, alpha=0.55, label=cat, color=PALETTE[i % len(PALETTE)])
    ax.set_xlabel("Profit Margin (%)"); ax.set_ylabel("Frequency")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig_to_st(fig)

st.divider()

# ── RAW DATA + EXPORT ─────────────────────────────────────────────────────────
st.subheader("📋 Filtered Data Explorer")
cols_show = ["transaction_id","date","customer_id","full_name","category",
             "channel","region","revenue","profit_margin","loyalty_tier","return_flag"]
st.dataframe(
    filtered[cols_show].sort_values("date", ascending=False).head(200),
    use_container_width=True,
    height=300,
)

col_dl1, col_dl2, col_dl3 = st.columns(3)
with col_dl1:
    csv = filtered.to_csv(index=False).encode()
    st.download_button("⬇️ Download Filtered Data (CSV)", csv, "filtered_data.csv", "text/csv")

with col_dl2:
    cat_summary = filtered.groupby("category").agg(
        Revenue=("revenue","sum"), Orders=("transaction_id","count"),
        AvgMargin=("profit_margin","mean")
    ).round(2).reset_index()
    st.download_button("⬇️ Category Summary (CSV)",
                       cat_summary.to_csv(index=False).encode(),
                       "category_summary.csv","text/csv")

with col_dl3:
    region_summary = filtered.groupby("region").agg(
        Revenue=("revenue","sum"), Customers=("customer_id","nunique"),
        Returns=("return_flag","sum")
    ).reset_index()
    st.download_button("⬇️ Region Summary (CSV)",
                       region_summary.to_csv(index=False).encode(),
                       "region_summary.csv","text/csv")

st.caption("Built with Python · Pandas · SQLite · Matplotlib · Seaborn · Streamlit | Anisha Tiwary")
