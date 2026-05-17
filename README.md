# 📦 Multi-Source Data Pipeline & Automated Business Reporting

> End-to-end ETL pipeline that ingests data from **3 heterogeneous sources** (CSV, JSON, SQLite), cleans and merges them into a unified analytical dataset, runs **6 SQL KPI queries**, generates automated HTML reports, and serves an interactive **Streamlit BI dashboard** with real-time filtering and export.

---

## 🖼️ Dashboard Preview

![KPI Overview](screenshots/08_kpi_dashboard_overview.png)

---

## 📌 Problem Statement

Modern businesses generate data across multiple systems — transactional databases, product catalogs (often JSON APIs), and customer CRMs. Manually stitching these together is error-prone and time-consuming. This project simulates a real-world multi-source data environment and automates the entire pipeline from raw ingestion to executive reporting.

---

## 🗂️ Data Sources

| Source | Format | Records | Description |
|--------|--------|---------|-------------|
| `sales_transactions.csv` | CSV | 5,000 | Order-level sales transactions with dirty data (nulls, dupes) |
| `product_catalog.json` | JSON | 60 | Product metadata, categories, cost prices |
| `customers.db` | SQLite | 800 | Customer demographics, loyalty tier, region |

All data generated synthetically via `src/generate_data.py` — no external downloads required.

---

## 🏗️ Architecture

```
data/raw/
  ├── sales_transactions.csv   ← Source 1
  ├── product_catalog.json     ← Source 2
  └── customers.db             ← Source 3

        ↓  src/pipeline.py (ETL)

data/processed/
  ├── merged_clean.csv         ← Unified analytical dataset (4,799 rows × 29 cols)
  ├── analytics.db             ← SQLite for SQL queries
  ├── monthly_revenue.csv      ←
  ├── category_performance.csv |  SQL query outputs
  ├── channel_analysis.csv     |
  ├── region_kpis.csv          |
  ├── top_customers.csv        |
  └── loyalty_segment_revenue.csv ↓

reports/
  └── kpi_report_YYYYMMDD_HHMM.html   ← Auto-generated HTML report

screenshots/
  └── *.png                    ← 8 visualization charts

dashboard/app.py               ← Streamlit BI dashboard
pipeline_run.log               ← Run logs (timestamped)
```

---

## ⚙️ Pipeline Steps

### 1. Multi-Source Ingestion
```python
df_txn  = ingest_csv("data/raw/sales_transactions.csv")
df_prod = ingest_json("data/raw/product_catalog.json")
df_cust = ingest_sqlite("data/raw/customers.db", "customers")
```

### 2. Cleaning & Standardization
- **Transactions**: remove 100 duplicates, 201 null rows, parse dates, clip negative revenue, fill missing quantity with median
- **Products**: deduplicate, title-case normalization
- **Customers**: deduplicate, parse join dates

### 3. Merge & Feature Engineering
- Left-join transactions → products → customers on `product_id` and `customer_id`
- Derive: `profit`, `profit_margin`, `year`, `month`, `quarter`

### 4. SQL-Driven KPI Analysis
Six production-grade queries run on the merged dataset:

| Query | Purpose |
|-------|---------|
| `monthly_revenue` | Revenue trend by month/year |
| `category_performance` | Revenue, margin, volume by category |
| `channel_analysis` | Revenue share, AOV by channel |
| `region_kpis` | Revenue, customers, returns by region |
| `top_customers` | Top 20 by lifetime value |
| `loyalty_segment_revenue` | Revenue matrix: loyalty tier × segment |

### 5. Automated HTML Report
Auto-generated per pipeline run with executive KPI cards, category/region/channel tables.

### 6. Logging
Every run writes timestamped logs to `pipeline_run.log`:
```
2024-xx-xx | INFO | Duplicates removed: 100
2024-xx-xx | INFO | Null rows removed: 201
2024-xx-xx | INFO | Merged dataset shape: (4799, 29)
2024-xx-xx | INFO | Pipeline completed in 1s | Final rows: 4799
```

---

## 📊 Key Business Insights

- **Top category by revenue**: Electronics leads, followed by Home & Kitchen
- **Best-performing channel**: Online channel generates the highest revenue share
- **Highest return rate**: Toys category shows the highest return rates
- **Platinum customers**: Drive disproportionately higher average order values
- **Peak months**: Revenue peaks in Q3 across both years

---

## 📈 Visualizations

| Chart | Description |
|-------|-------------|
| ![](screenshots/01_monthly_revenue_trend.png) Monthly Revenue Trend | 18-month revenue trend with area fill |
| ![](screenshots/02_category_revenue.png) Category Revenue | Horizontal bar chart, all categories |
| ![](screenshots/03_channel_analysis.png) Channel Analysis | Pie (revenue share) + bar (AOV) |
| ![](screenshots/04_region_heatmap.png) Region Heatmap | KPI heatmap across 5 regions |
| ![](screenshots/05_loyalty_segment_revenue.png) Loyalty × Segment | Grouped bar: loyalty tier vs segment |
| ![](screenshots/06_profit_margin_distribution.png) Profit Margin | Overlapping histogram by category |
| ![](screenshots/07_return_rate_by_category.png) Return Rate | Bar chart by category |
| ![](screenshots/08_kpi_dashboard_overview.png) KPI Overview | 8-card executive summary grid |

---

## 🚀 How to Run

### 1. Clone & Install
```bash
git clone https://github.com/Anisha-Tiwaryy/multi-source-data-pipeline.git
cd multi-source-data-pipeline
pip install -r requirements.txt
```

### 2. Generate Data
```bash
python src/generate_data.py
```

### 3. Run Pipeline
```bash
python src/pipeline.py
```

### 4. Generate Charts
```bash
python src/visualize.py
```

### 5. Launch Dashboard
```bash
streamlit run dashboard/app.py
```

---

## 🛠️ Tech Stack

| Layer | Tools |
|-------|-------|
| Language | Python 3.10+ |
| Data Manipulation | Pandas, NumPy |
| Database | SQLite (via `sqlite3`) |
| Data Formats | CSV, JSON, SQLite |
| Visualization | Matplotlib, Seaborn |
| Dashboard | Streamlit |
| Reporting | HTML (auto-generated) |
| Logging | Python `logging` module |
| Version Control | Git, GitHub |

---

## 📁 Project Structure

```
multi-source-data-pipeline/
├── data/
│   ├── raw/               # Source files (CSV, JSON, SQLite)
│   └── processed/         # Cleaned, merged, SQL outputs
├── src/
│   ├── generate_data.py   # Synthetic data generator
│   ├── pipeline.py        # Main ETL pipeline
│   └── visualize.py       # Chart generation
├── sql/
│   └── analysis.sql       # All 6 KPI queries
├── dashboard/
│   └── app.py             # Streamlit BI dashboard
├── reports/               # Auto-generated HTML reports
├── screenshots/           # Chart PNGs (for README)
├── requirements.txt
├── pipeline_run.log
└── README.md
```

---

## 👩‍💻 Author

**Anisha Tiwary**  
B.Tech Electronics & Computer Science | KIIT University, 2026  
[LinkedIn](https://www.linkedin.com/in/anisha-tiwaryyy) · [GitHub](https://github.com/Anisha-Tiwaryy)
