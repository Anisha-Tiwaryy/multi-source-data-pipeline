"""
pipeline.py
End-to-end Multi-Source Data Pipeline
  1. Ingest from CSV, JSON, and SQLite
  2. Clean and standardize each source
  3. Merge into a unified analytical dataset
  4. Load into SQLite for SQL-driven analysis
  5. Generate automated KPI summary report (HTML + CSV)
  6. Log every pipeline run with row counts and errors
"""

import pandas as pd
import numpy as np
import json
import sqlite3
import os
import logging
from datetime import datetime

# ── PATHS ────────────────────────────────────────────────────────────────────
BASE    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW     = os.path.join(BASE, "data", "raw")
PROC    = os.path.join(BASE, "data", "processed")
REPORTS = os.path.join(BASE, "reports")
SQL_DIR = os.path.join(BASE, "sql")
os.makedirs(PROC, exist_ok=True)
os.makedirs(REPORTS, exist_ok=True)

# ── LOGGING ──────────────────────────────────────────────────────────────────
log_file = os.path.join(BASE, "pipeline_run.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("pipeline")

RUN_START = datetime.now()
log.info("=" * 60)
log.info(f"Pipeline run started at {RUN_START.strftime('%Y-%m-%d %H:%M:%S')}")
log.info("=" * 60)


# ── STEP 1: INGEST ───────────────────────────────────────────────────────────
def ingest_csv(path):
    log.info(f"[INGEST] CSV: {path}")
    df = pd.read_csv(path)
    log.info(f"  Loaded {len(df)} rows, {df.shape[1]} columns")
    return df

def ingest_json(path):
    log.info(f"[INGEST] JSON: {path}")
    with open(path) as f:
        data = json.load(f)
    df = pd.DataFrame(data)
    log.info(f"  Loaded {len(df)} records")
    return df

def ingest_sqlite(db_path, table):
    log.info(f"[INGEST] SQLite: {db_path} → table '{table}'")
    conn = sqlite3.connect(db_path)
    df = pd.read_sql(f"SELECT * FROM {table}", conn)
    conn.close()
    log.info(f"  Loaded {len(df)} rows")
    return df


# ── STEP 2: CLEAN ────────────────────────────────────────────────────────────
def clean_transactions(df):
    log.info("[CLEAN] Cleaning sales_transactions ...")
    original_len = len(df)

    # Remove exact duplicates
    df = df.drop_duplicates()
    dupes_removed = original_len - len(df)
    log.info(f"  Duplicates removed: {dupes_removed}")

    # Drop rows with missing critical fields
    critical = ["transaction_id", "customer_id", "product_id", "date", "revenue"]
    before = len(df)
    df = df.dropna(subset=critical)
    df = df[df["date"].str.strip() != ""]
    nulls_removed = before - len(df)
    log.info(f"  Null/empty rows removed: {nulls_removed}")

    # Parse and validate dates
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    invalid_dates = df["date"].isna().sum()
    if invalid_dates > 0:
        log.warning(f"  Invalid dates found and dropped: {invalid_dates}")
    df = df.dropna(subset=["date"])

    # Fill missing quantity with median
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    median_qty = df["quantity"].median()
    filled = df["quantity"].isna().sum()
    df["quantity"] = df["quantity"].fillna(median_qty).astype(int)
    log.info(f"  Quantity NaNs filled with median ({median_qty}): {filled}")

    # Derived columns
    df["year"]  = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["month_name"] = df["date"].dt.strftime("%b")
    df["quarter"] = df["date"].dt.quarter.map({1:"Q1",2:"Q2",3:"Q3",4:"Q4"})

    # Clip negative revenue
    negatives = (df["revenue"] < 0).sum()
    df["revenue"] = df["revenue"].clip(lower=0)
    if negatives:
        log.warning(f"  Negative revenue rows clipped: {negatives}")

    log.info(f"  Final transaction rows: {len(df)}")
    return df

def clean_products(df):
    log.info("[CLEAN] Cleaning product_catalog ...")
    df = df.drop_duplicates(subset=["product_id"])
    df["product_name"] = df["product_name"].str.strip().str.title()
    df["category"]     = df["category"].str.strip().str.title()
    log.info(f"  Final product rows: {len(df)}")
    return df

def clean_customers(df):
    log.info("[CLEAN] Cleaning customers ...")
    df = df.drop_duplicates(subset=["customer_id"])
    df["full_name"] = df["full_name"].str.strip().str.title()
    df["join_date"] = pd.to_datetime(df["join_date"], errors="coerce")
    log.info(f"  Final customer rows: {len(df)}")
    return df


# ── STEP 3: MERGE ────────────────────────────────────────────────────────────
def merge_sources(txn, products, customers):
    log.info("[MERGE] Merging all sources ...")
    df = txn.merge(
        products[["product_id","product_name","category","sub_category","supplier","cost_price"]],
        on="product_id", how="left"
    )
    df = df.merge(
        customers[["customer_id","full_name","age","gender","city","segment","loyalty_tier"]],
        on="customer_id", how="left"
    )
    # Profit margin
    df["profit"]        = (df["revenue"] - df["quantity"] * df["cost_price"]).round(2)
    df["profit_margin"] = ((df["profit"] / df["revenue"].replace(0, np.nan)) * 100).round(2)
    log.info(f"  Merged dataset shape: {df.shape}")
    return df


# ── STEP 4: LOAD INTO SQLITE FOR SQL ANALYSIS ────────────────────────────────
def load_to_sqlite(df, db_name="analytics.db"):
    db_path = os.path.join(PROC, db_name)
    log.info(f"[LOAD] Writing to SQLite: {db_path}")
    conn = sqlite3.connect(db_path)
    df.to_sql("sales_master", conn, if_exists="replace", index=False)
    conn.close()
    log.info(f"  Written {len(df)} rows to 'sales_master' table")
    return db_path


# ── STEP 5: SQL ANALYSIS ─────────────────────────────────────────────────────
def run_sql_analysis(db_path):
    log.info("[SQL] Running KPI queries ...")
    conn = sqlite3.connect(db_path)

    queries = {
        "monthly_revenue": """
            SELECT year, month, month_name,
                   ROUND(SUM(revenue), 2)      AS total_revenue,
                   COUNT(transaction_id)        AS txn_count,
                   ROUND(AVG(revenue), 2)       AS avg_order_value
            FROM sales_master
            GROUP BY year, month, month_name
            ORDER BY year, month
        """,
        "category_performance": """
            SELECT category,
                   ROUND(SUM(revenue), 2)       AS total_revenue,
                   COUNT(transaction_id)        AS total_orders,
                   ROUND(AVG(profit_margin), 2) AS avg_profit_margin,
                   SUM(quantity)                AS units_sold
            FROM sales_master
            GROUP BY category
            ORDER BY total_revenue DESC
        """,
        "channel_analysis": """
            SELECT channel,
                   ROUND(SUM(revenue), 2)       AS total_revenue,
                   COUNT(transaction_id)        AS order_count,
                   ROUND(AVG(revenue), 2)       AS avg_order_value,
                   ROUND(SUM(revenue)*100.0 / (SELECT SUM(revenue) FROM sales_master), 2) AS revenue_share_pct
            FROM sales_master
            GROUP BY channel
            ORDER BY total_revenue DESC
        """,
        "region_kpis": """
            SELECT region,
                   ROUND(SUM(revenue), 2)       AS total_revenue,
                   COUNT(DISTINCT customer_id)  AS unique_customers,
                   ROUND(AVG(revenue), 2)       AS avg_order_value,
                   SUM(return_flag)             AS total_returns
            FROM sales_master
            GROUP BY region
            ORDER BY total_revenue DESC
        """,
        "top_customers": """
            SELECT customer_id, full_name, segment, loyalty_tier,
                   COUNT(transaction_id)        AS total_orders,
                   ROUND(SUM(revenue), 2)       AS lifetime_value
            FROM sales_master
            GROUP BY customer_id, full_name, segment, loyalty_tier
            ORDER BY lifetime_value DESC
            LIMIT 20
        """,
        "loyalty_segment_revenue": """
            SELECT loyalty_tier, segment,
                   COUNT(DISTINCT customer_id)  AS customers,
                   ROUND(SUM(revenue), 2)       AS total_revenue,
                   ROUND(AVG(revenue), 2)       AS avg_order_value
            FROM sales_master
            GROUP BY loyalty_tier, segment
            ORDER BY total_revenue DESC
        """,
    }

    results = {}
    for name, query in queries.items():
        df = pd.read_sql(query, conn)
        results[name] = df
        log.info(f"  Query '{name}': {len(df)} rows returned")

    conn.close()
    return results


# ── STEP 6: SAVE SQL QUERIES FILE ────────────────────────────────────────────
def save_sql_file():
    sql_content = """-- ============================================================
-- Multi-Source Data Pipeline: SQL Analysis Queries
-- Database: analytics.db | Table: sales_master
-- ============================================================

-- 1. Monthly Revenue Trend
SELECT year, month, month_name,
       ROUND(SUM(revenue), 2)      AS total_revenue,
       COUNT(transaction_id)        AS txn_count,
       ROUND(AVG(revenue), 2)       AS avg_order_value
FROM sales_master
GROUP BY year, month, month_name
ORDER BY year, month;

-- 2. Category Performance (Revenue, Margin, Volume)
SELECT category,
       ROUND(SUM(revenue), 2)       AS total_revenue,
       COUNT(transaction_id)        AS total_orders,
       ROUND(AVG(profit_margin), 2) AS avg_profit_margin,
       SUM(quantity)                AS units_sold
FROM sales_master
GROUP BY category
ORDER BY total_revenue DESC;

-- 3. Channel Revenue Analysis
SELECT channel,
       ROUND(SUM(revenue), 2)       AS total_revenue,
       COUNT(transaction_id)        AS order_count,
       ROUND(AVG(revenue), 2)       AS avg_order_value,
       ROUND(SUM(revenue)*100.0 / (SELECT SUM(revenue) FROM sales_master), 2) AS revenue_share_pct
FROM sales_master
GROUP BY channel
ORDER BY total_revenue DESC;

-- 4. Region-wise KPIs
SELECT region,
       ROUND(SUM(revenue), 2)       AS total_revenue,
       COUNT(DISTINCT customer_id)  AS unique_customers,
       ROUND(AVG(revenue), 2)       AS avg_order_value,
       SUM(return_flag)             AS total_returns
FROM sales_master
GROUP BY region
ORDER BY total_revenue DESC;

-- 5. Top 20 Customers by Lifetime Value
SELECT customer_id, full_name, segment, loyalty_tier,
       COUNT(transaction_id)        AS total_orders,
       ROUND(SUM(revenue), 2)       AS lifetime_value
FROM sales_master
GROUP BY customer_id, full_name, segment, loyalty_tier
ORDER BY lifetime_value DESC
LIMIT 20;

-- 6. Loyalty Tier x Segment Revenue Matrix
SELECT loyalty_tier, segment,
       COUNT(DISTINCT customer_id)  AS customers,
       ROUND(SUM(revenue), 2)       AS total_revenue,
       ROUND(AVG(revenue), 2)       AS avg_order_value
FROM sales_master
GROUP BY loyalty_tier, segment
ORDER BY total_revenue DESC;
"""
    sql_path = os.path.join(SQL_DIR, "analysis.sql")
    os.makedirs(SQL_DIR, exist_ok=True)
    with open(sql_path, "w") as f:
        f.write(sql_content)
    log.info(f"[SQL] Queries saved: {sql_path}")


# ── STEP 7: AUTOMATED HTML REPORT ────────────────────────────────────────────
def generate_html_report(df_master, sql_results):
    log.info("[REPORT] Generating HTML KPI report ...")
    run_date    = datetime.now().strftime("%B %d, %Y")
    total_rev   = round(df_master["revenue"].sum(), 2)
    total_orders= len(df_master)
    avg_order   = round(df_master["revenue"].mean(), 2)
    total_cust  = df_master["customer_id"].nunique()
    return_rate = round(df_master["return_flag"].mean() * 100, 2)
    avg_margin  = round(df_master["profit_margin"].mean(), 2)

    cat_table = sql_results["category_performance"].to_html(index=False, border=0, classes="kpi-table")
    reg_table = sql_results["region_kpis"].to_html(index=False, border=0, classes="kpi-table")
    ch_table  = sql_results["channel_analysis"].to_html(index=False, border=0, classes="kpi-table")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Business KPI Report — {run_date}</title>
  <style>
    body {{ font-family: 'Segoe UI', sans-serif; background:#f5f7fa; margin:0; padding:20px; color:#333; }}
    h1   {{ color:#1a3c6e; border-bottom:3px solid #3498db; padding-bottom:10px; }}
    h2   {{ color:#2c3e50; margin-top:30px; }}
    .kpi-grid {{ display:flex; gap:20px; flex-wrap:wrap; margin:20px 0; }}
    .kpi-card {{ background:#fff; border-radius:8px; padding:20px 30px; box-shadow:0 2px 8px rgba(0,0,0,0.08);
                 min-width:150px; text-align:center; border-top:4px solid #3498db; }}
    .kpi-card .value {{ font-size:28px; font-weight:700; color:#1a3c6e; }}
    .kpi-card .label {{ font-size:13px; color:#666; margin-top:5px; }}
    .kpi-table {{ width:100%; border-collapse:collapse; background:#fff; border-radius:8px;
                  box-shadow:0 2px 8px rgba(0,0,0,0.06); }}
    .kpi-table th {{ background:#1a3c6e; color:#fff; padding:10px 14px; text-align:left; }}
    .kpi-table td {{ padding:9px 14px; border-bottom:1px solid #eee; font-size:14px; }}
    .kpi-table tr:hover {{ background:#f0f7ff; }}
    .footer {{ text-align:center; color:#aaa; font-size:12px; margin-top:40px; }}
  </style>
</head>
<body>
<h1>📊 Automated Business KPI Report</h1>
<p style="color:#666;">Generated: {run_date} | Pipeline run: {RUN_START.strftime('%H:%M:%S')}</p>

<h2>Executive Summary</h2>
<div class="kpi-grid">
  <div class="kpi-card"><div class="value">₹{total_rev:,.0f}</div><div class="label">Total Revenue</div></div>
  <div class="kpi-card"><div class="value">{total_orders:,}</div><div class="label">Total Orders</div></div>
  <div class="kpi-card"><div class="value">₹{avg_order:,.0f}</div><div class="label">Avg Order Value</div></div>
  <div class="kpi-card"><div class="value">{total_cust:,}</div><div class="label">Unique Customers</div></div>
  <div class="kpi-card"><div class="value">{return_rate}%</div><div class="label">Return Rate</div></div>
  <div class="kpi-card"><div class="value">{avg_margin}%</div><div class="label">Avg Profit Margin</div></div>
</div>

<h2>Category Performance</h2>
{cat_table}

<h2>Revenue by Region</h2>
{reg_table}

<h2>Channel Analysis</h2>
{ch_table}

<div class="footer">Auto-generated by Multi-Source Data Pipeline | For internal use only</div>
</body>
</html>"""

    report_path = os.path.join(REPORTS, f"kpi_report_{datetime.now().strftime('%Y%m%d_%H%M')}.html")
    with open(report_path, "w") as f:
        f.write(html)
    log.info(f"[REPORT] HTML report saved: {report_path}")
    return report_path


# ── MAIN ─────────────────────────────────────────────────────────────────────
def run_pipeline():
    try:
        # INGEST
        df_txn  = ingest_csv(os.path.join(RAW, "sales_transactions.csv"))
        df_prod = ingest_json(os.path.join(RAW, "product_catalog.json"))
        df_cust = ingest_sqlite(os.path.join(RAW, "customers.db"), "customers")

        # CLEAN
        df_txn  = clean_transactions(df_txn)
        df_prod = clean_products(df_prod)
        df_cust = clean_customers(df_cust)

        # MERGE
        df_master = merge_sources(df_txn, df_prod, df_cust)

        # SAVE PROCESSED
        out_csv = os.path.join(PROC, "merged_clean.csv")
        df_master.to_csv(out_csv, index=False)
        log.info(f"[SAVE] Processed CSV: {out_csv}")

        # LOAD TO SQLITE
        db_path = load_to_sqlite(df_master)

        # SQL ANALYSIS
        save_sql_file()
        sql_results = run_sql_analysis(db_path)

        # EXPORT SQL RESULTS
        for name, df in sql_results.items():
            path = os.path.join(PROC, f"{name}.csv")
            df.to_csv(path, index=False)
        log.info("[EXPORT] All SQL result CSVs saved to data/processed/")

        # HTML REPORT
        generate_html_report(df_master, sql_results)

        elapsed = (datetime.now() - RUN_START).seconds
        log.info(f"\nPipeline completed in {elapsed}s | Final rows: {len(df_master)}")
        return df_master, sql_results

    except Exception as e:
        log.error(f"PIPELINE FAILED: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    df_master, sql_results = run_pipeline()
