# Multi-Source Data Pipeline & Automated Business Reporting

Live Dashboard: https://multi-source-data-pipeline-niawtzyqodrsanqvq8o4b7.streamlit.app/

---

## What This Project Does

This project simulates a real-world business data environment where sales records, product information, and customer data live in three completely different formats — a CSV file, a JSON catalog, and a SQLite database. The pipeline pulls all three together, cleans and standardizes the data, runs SQL-driven KPI analysis, and delivers everything through an interactive dashboard and an auto-generated HTML report.

The goal was to build something that reflects what data workflows actually look like in organizations — messy inputs, multiple sources, and stakeholders who need clean, readable outputs without touching the raw data themselves.

---

## Data Sources

The project works with three source files that are generated locally by running `src/generate_data.py`:

- `sales_transactions.csv` — 5,000 order-level records with intentional dirty data (nulls, duplicates, missing dates)
- `product_catalog.json` — 60 products with categories, cost prices, and supplier info
- `customers.db` — 800 customer records stored in SQLite with demographics and loyalty tiers

---

## Pipeline Walkthrough

**Ingestion** — Each source is loaded using the appropriate method: `pd.read_csv`, `json.load`, and `pd.read_sql` via sqlite3.

**Cleaning** — Duplicates are removed, null rows in critical columns are dropped, dates are parsed and validated, missing quantity values are filled with the column median, and negative revenue values are clipped. Every step is logged with row counts.

**Merging** — The cleaned datasets are joined on `product_id` and `customer_id` to produce a single unified table of 4,799 rows across 29 columns. Profit and profit margin are calculated as derived fields.

**SQL Analysis** — The merged dataset is loaded into a SQLite database and six KPI queries are run against it covering monthly revenue trends, category performance, channel analysis, regional breakdowns, top customers by lifetime value, and a loyalty tier revenue matrix. All queries are saved as standalone `.sql` files.

**Reporting** — An HTML business report is auto-generated per pipeline run with executive KPI cards and the key tables. Timestamped logs capture every run in `pipeline_run.log`.

---

## Dashboard Features

The Streamlit dashboard at the link above lets you filter data by year, category, region, channel, and revenue range, and everything updates in real time. It shows a monthly revenue trend chart, category and region breakdowns, channel performance, loyalty tier analysis, profit margin distribution, and a return rate chart. There are also three download buttons at the bottom to export filtered data, category summaries, and region summaries as CSVs.

---

## SQL Queries

All six queries are saved in `sql/analysis.sql` and can be run directly against `data/processed/analytics.db` using any SQL client or DB Browser for SQLite.

---

## How to Run Locally

```bash
git clone https://github.com/Anisha-Tiwaryy/multi-source-data-pipeline.git
cd multi-source-data-pipeline
pip install -r requirements.txt
python src/generate_data.py
python src/pipeline.py
python src/visualize.py
streamlit run dashboard/app.py
```

---

## Tech Stack

Python, Pandas, NumPy, SQLite, Matplotlib, Seaborn, Streamlit

---

## Visualizations

![KPI Overview](screenshots/08_kpi_dashboard_overview.png)
![Monthly Revenue Trend](screenshots/01_monthly_revenue_trend.png)
![Category Revenue](screenshots/02_category_revenue.png)
![Channel Analysis](screenshots/03_channel_analysis.png)
![Region Heatmap](screenshots/04_region_heatmap.png)
![Loyalty Segment Revenue](screenshots/05_loyalty_segment_revenue.png)
![Return Rate by Category](screenshots/07_return_rate_by_category.png)

---

## Project Structure

```
multi-source-data-pipeline/
├── data/
│   ├── raw/                    # Source files (CSV, JSON, SQLite)
│   └── processed/              # Cleaned dataset, SQL outputs, analytics DB
├── src/
│   ├── generate_data.py        # Generates synthetic source data
│   ├── pipeline.py             # Main ETL pipeline
│   └── visualize.py            # Saves charts to screenshots/
├── sql/
│   └── analysis.sql            # All 6 KPI queries
├── dashboard/
│   └── app.py                  # Streamlit dashboard
├── reports/                    # Auto-generated HTML reports
├── screenshots/                # Chart PNGs
├── requirements.txt
├── pipeline_run.log
└── README.md
```

---

## About

Built by Anisha Tiwary — final year Electronics and Computer Science Engineering student at KIIT University.

LinkedIn: https://www.linkedin.com/in/anisha-tiwaryyy  
GitHub: https://github.com/Anisha-Tiwaryy
