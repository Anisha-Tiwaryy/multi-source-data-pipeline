"""
visualize.py
Generates and saves all charts as PNG files to screenshots/
Run after pipeline.py has been executed.
"""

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

# ── PATHS ────────────────────────────────────────────────────────────────────
BASE    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC    = os.path.join(BASE, "data", "processed")
SHOTS   = os.path.join(BASE, "screenshots")
os.makedirs(SHOTS, exist_ok=True)

# ── STYLE ────────────────────────────────────────────────────────────────────
plt.rcParams.update({
    "figure.facecolor":  "#f5f7fa",
    "axes.facecolor":    "#ffffff",
    "axes.spines.top":   False,
    "axes.spines.right": False,
    "axes.labelsize":    11,
    "axes.titlesize":    14,
    "axes.titleweight":  "bold",
    "font.family":       "DejaVu Sans",
    "axes.grid":         True,
    "grid.alpha":        0.3,
    "grid.linestyle":    "--",
})
PALETTE = ["#1a3c6e", "#3498db", "#2ecc71", "#e74c3c", "#f39c12", "#9b59b6"]

# ── LOAD DATA ────────────────────────────────────────────────────────────────
df = pd.read_csv(os.path.join(PROC, "merged_clean.csv"), parse_dates=["date"])
conn = sqlite3.connect(os.path.join(PROC, "analytics.db"))

monthly   = pd.read_sql("SELECT * FROM sales_master", conn)  # raw for pivot
cat_perf  = pd.read_csv(os.path.join(PROC, "category_performance.csv"))
region    = pd.read_csv(os.path.join(PROC, "region_kpis.csv"))
channel   = pd.read_csv(os.path.join(PROC, "channel_analysis.csv"))
loyalty   = pd.read_csv(os.path.join(PROC, "loyalty_segment_revenue.csv"))
conn.close()

def save(name):
    path = os.path.join(SHOTS, f"{name}.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Saved: {name}.png")

print("Generating charts...")

# ── CHART 1: Monthly Revenue Trend ──────────────────────────────────────────
fig, ax = plt.subplots(figsize=(12, 5))
monthly_grp = df.groupby(["year","month"])["revenue"].sum().reset_index()
monthly_grp["period"] = monthly_grp["year"].astype(str) + "-" + monthly_grp["month"].astype(str).str.zfill(2)
monthly_grp = monthly_grp.sort_values(["year","month"])
ax.fill_between(range(len(monthly_grp)), monthly_grp["revenue"], alpha=0.15, color=PALETTE[1])
ax.plot(range(len(monthly_grp)), monthly_grp["revenue"], marker="o", color=PALETTE[0], lw=2.5, markersize=6)
ax.set_xticks(range(len(monthly_grp)))
ax.set_xticklabels(monthly_grp["period"], rotation=45, ha="right", fontsize=9)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x/1e6:.1f}M"))
ax.set_title("Monthly Revenue Trend (Jan 2023 – Jun 2024)")
ax.set_xlabel("Month")
ax.set_ylabel("Total Revenue")
fig.patch.set_facecolor("#f5f7fa")
plt.tight_layout()
save("01_monthly_revenue_trend")

# ── CHART 2: Category Revenue Bar Chart ─────────────────────────────────────
fig, ax = plt.subplots(figsize=(10, 5))
bars = ax.barh(cat_perf["category"], cat_perf["total_revenue"] / 1e6, color=PALETTE[:len(cat_perf)])
ax.bar_label(bars, labels=[f"₹{v:.1f}M" for v in cat_perf["total_revenue"]/1e6], padding=5, fontsize=10)
ax.set_title("Revenue by Product Category")
ax.set_xlabel("Total Revenue (₹ Millions)")
ax.invert_yaxis()
fig.patch.set_facecolor("#f5f7fa")
plt.tight_layout()
save("02_category_revenue")

# ── CHART 3: Channel Revenue Pie + Bar side-by-side ─────────────────────────
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
fig.patch.set_facecolor("#f5f7fa")

wedges, texts, autotexts = ax1.pie(
    channel["total_revenue"],
    labels=channel["channel"],
    autopct="%1.1f%%",
    colors=PALETTE[:3],
    startangle=140,
    pctdistance=0.75,
)
for t in autotexts:
    t.set_fontsize(10); t.set_color("white"); t.set_weight("bold")
ax1.set_title("Revenue Share by Channel")

ax2.bar(channel["channel"], channel["avg_order_value"], color=PALETTE[:3])
ax2.set_title("Avg Order Value by Channel")
ax2.set_ylabel("Avg Order Value (₹)")
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:,.0f}"))
plt.tight_layout()
save("03_channel_analysis")

# ── CHART 4: Region KPI Heatmap ──────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(8, 4))
region_pivot = region[["region","total_revenue","unique_customers","avg_order_value","total_returns"]].set_index("region")
region_norm  = (region_pivot - region_pivot.min()) / (region_pivot.max() - region_pivot.min())
sns.heatmap(region_norm, annot=region_pivot, fmt=".0f", cmap="Blues", linewidths=0.5,
            ax=ax, cbar=False, annot_kws={"size": 10})
ax.set_title("Region-wise KPI Heatmap (normalized color, actual values)")
fig.patch.set_facecolor("#f5f7fa")
plt.tight_layout()
save("04_region_heatmap")

# ── CHART 5: Loyalty Tier Revenue Stack ─────────────────────────────────────
fig, ax = plt.subplots(figsize=(10, 5))
loyalty_pivot = loyalty.pivot(index="loyalty_tier", columns="segment", values="total_revenue").fillna(0)
loyalty_pivot = loyalty_pivot.loc[["Bronze","Silver","Gold","Platinum"]]
loyalty_pivot.plot(kind="bar", ax=ax, color=PALETTE[:3], width=0.7)
ax.set_title("Revenue by Loyalty Tier & Customer Segment")
ax.set_xlabel("Loyalty Tier")
ax.set_ylabel("Total Revenue (₹)")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x/1e6:.1f}M"))
ax.legend(title="Segment", bbox_to_anchor=(1, 1))
ax.set_xticklabels(loyalty_pivot.index, rotation=0)
fig.patch.set_facecolor("#f5f7fa")
plt.tight_layout()
save("05_loyalty_segment_revenue")

# ── CHART 6: Profit Margin Distribution by Category ─────────────────────────
fig, ax = plt.subplots(figsize=(10, 5))
for i, cat in enumerate(df["category"].dropna().unique()):
    subset = df[df["category"] == cat]["profit_margin"].dropna()
    ax.hist(subset, bins=25, alpha=0.55, label=cat, color=PALETTE[i % len(PALETTE)])
ax.set_title("Profit Margin Distribution by Category")
ax.set_xlabel("Profit Margin (%)")
ax.set_ylabel("Frequency")
ax.legend(title="Category", fontsize=9)
fig.patch.set_facecolor("#f5f7fa")
plt.tight_layout()
save("06_profit_margin_distribution")

# ── CHART 7: Return Rate by Category ────────────────────────────────────────
fig, ax = plt.subplots(figsize=(9, 4))
ret_rate = df.groupby("category")["return_flag"].mean().sort_values(ascending=False) * 100
bars = ax.bar(ret_rate.index, ret_rate.values, color=PALETTE[:len(ret_rate)])
ax.bar_label(bars, labels=[f"{v:.1f}%" for v in ret_rate.values], padding=4, fontsize=10)
ax.set_title("Return Rate by Product Category")
ax.set_ylabel("Return Rate (%)")
ax.set_ylim(0, ret_rate.max() * 1.3)
fig.patch.set_facecolor("#f5f7fa")
plt.tight_layout()
save("07_return_rate_by_category")

# ── CHART 8: KPI Dashboard Overview ─────────────────────────────────────────
fig, axes = plt.subplots(2, 4, figsize=(16, 6))
fig.patch.set_facecolor("#1a3c6e")
fig.suptitle("Business KPI Overview Dashboard", color="white", fontsize=16, fontweight="bold", y=1.01)

kpis = [
    ("Total Revenue", f"₹{df['revenue'].sum()/1e6:.1f}M", "#3498db"),
    ("Total Orders",  f"{len(df):,}", "#2ecc71"),
    ("Avg Order Value", f"₹{df['revenue'].mean():,.0f}", "#e74c3c"),
    ("Unique Customers", f"{df['customer_id'].nunique():,}", "#f39c12"),
    ("Avg Profit Margin", f"{df['profit_margin'].mean():.1f}%", "#9b59b6"),
    ("Return Rate", f"{df['return_flag'].mean()*100:.1f}%", "#1abc9c"),
    ("Top Category", df.groupby('category')['revenue'].sum().idxmax(), "#e67e22"),
    ("Top Region", df.groupby('region')['revenue'].sum().idxmax(), "#34495e"),
]

for ax, (label, val, color) in zip(axes.flat, kpis):
    ax.set_facecolor(color)
    ax.text(0.5, 0.55, val, ha="center", va="center", fontsize=20, fontweight="bold", color="white",
            transform=ax.transAxes)
    ax.text(0.5, 0.2, label, ha="center", va="center", fontsize=10, color="white", alpha=0.85,
            transform=ax.transAxes)
    ax.axis("off")

plt.tight_layout()
save("08_kpi_dashboard_overview")

print(f"\nAll 8 charts saved to screenshots/")
