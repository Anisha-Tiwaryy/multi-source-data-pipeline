"""
generate_data.py
Generates synthetic multi-source datasets:
  - sales_transactions.csv  (Source 1)
  - product_catalog.json    (Source 2)
  - customers.db            (Source 3 — SQLite)
Run this ONCE before running pipeline.py
"""

import pandas as pd
import numpy as np
import json
import sqlite3
import os
import random
from datetime import datetime, timedelta

random.seed(42)
np.random.seed(42)

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW, exist_ok=True)

# ── CONFIG ──────────────────────────────────────────────────────────────────
N_TRANSACTIONS = 5000
N_CUSTOMERS    = 800
N_PRODUCTS     = 60

CATEGORIES = ["Electronics", "Clothing", "Home & Kitchen", "Sports", "Books", "Toys"]
REGIONS    = ["North", "South", "East", "West", "Central"]
CHANNELS   = ["Online", "In-Store", "Mobile App"]
PAYMENT    = ["Credit Card", "UPI", "Net Banking", "Cash", "Debit Card"]

# ── SOURCE 1 — sales_transactions.csv ───────────────────────────────────────
print("Generating sales_transactions.csv ...")

customer_ids = [f"CUST{str(i).zfill(4)}" for i in range(1, N_CUSTOMERS + 1)]
product_ids  = [f"PROD{str(i).zfill(3)}" for i in range(1, N_PRODUCTS + 1)]

start_date = datetime(2023, 1, 1)
end_date   = datetime(2024, 6, 30)
date_range = (end_date - start_date).days

rows = []
for i in range(N_TRANSACTIONS):
    txn_date = start_date + timedelta(days=random.randint(0, date_range))
    qty      = random.randint(1, 10)
    price    = round(random.uniform(50, 5000), 2)
    discount = round(random.choice([0, 0, 0, 5, 10, 15, 20]) / 100, 2)
    revenue  = round(qty * price * (1 - discount), 2)
    # Inject ~4% dirty data
    rows.append({
        "transaction_id": f"TXN{str(i+1).zfill(5)}",
        "customer_id":    random.choice(customer_ids),
        "product_id":     random.choice(product_ids),
        "date":           txn_date.strftime("%Y-%m-%d") if random.random() > 0.02 else "",
        "quantity":       qty if random.random() > 0.02 else None,
        "unit_price":     price,
        "discount_pct":   discount,
        "revenue":        revenue if random.random() > 0.02 else None,
        "channel":        random.choice(CHANNELS),
        "payment_method": random.choice(PAYMENT),
        "region":         random.choice(REGIONS),
        "return_flag":    random.choice([0, 0, 0, 0, 1]),
    })

df_txn = pd.DataFrame(rows)
# Duplicate ~2% rows
dupes = df_txn.sample(int(N_TRANSACTIONS * 0.02), random_state=1)
df_txn = pd.concat([df_txn, dupes], ignore_index=True)
df_txn.to_csv(os.path.join(RAW, "sales_transactions.csv"), index=False)
print(f"  -> {len(df_txn)} rows written")

# ── SOURCE 2 — product_catalog.json ─────────────────────────────────────────
print("Generating product_catalog.json ...")

category_map = {}
for pid in product_ids:
    cat = random.choice(CATEGORIES)
    category_map[pid] = cat

products = []
for pid in product_ids:
    cat = category_map[pid]
    products.append({
        "product_id":   pid,
        "product_name": f"{cat} Item {pid[-3:]}",
        "category":     cat,
        "sub_category": random.choice(["Premium", "Standard", "Budget"]),
        "supplier":     f"Supplier_{random.randint(1,15)}",
        "cost_price":   round(random.uniform(20, 3000), 2),
        "launch_year":  random.choice([2020, 2021, 2022, 2023, 2024]),
        "in_stock":     random.choice([True, True, True, False]),
    })

with open(os.path.join(RAW, "product_catalog.json"), "w") as f:
    json.dump(products, f, indent=2)
print(f"  -> {len(products)} products written")

# ── SOURCE 3 — customers.db (SQLite) ────────────────────────────────────────
print("Generating customers.db ...")

db_path = os.path.join(RAW, "customers.db")
conn = sqlite3.connect(db_path)
cur  = conn.cursor()

cur.execute("DROP TABLE IF EXISTS customers")
cur.execute("""
    CREATE TABLE customers (
        customer_id   TEXT PRIMARY KEY,
        full_name     TEXT,
        age           INTEGER,
        gender        TEXT,
        city          TEXT,
        region        TEXT,
        segment       TEXT,
        loyalty_tier  TEXT,
        join_date     TEXT,
        email         TEXT
    )
""")

cities_by_region = {
    "North": ["Delhi", "Chandigarh", "Amritsar", "Lucknow"],
    "South": ["Chennai", "Bangalore", "Hyderabad", "Kochi"],
    "East":  ["Kolkata", "Bhubaneswar", "Guwahati", "Patna"],
    "West":  ["Mumbai", "Pune", "Ahmedabad", "Surat"],
    "Central": ["Nagpur", "Bhopal", "Indore", "Raipur"],
}
first_names = ["Aarav","Priya","Rohit","Sneha","Vikram","Ananya","Karan","Pooja","Amit","Riya","Arjun","Nisha"]
last_names  = ["Sharma","Verma","Singh","Patel","Kumar","Gupta","Joshi","Mehta","Das","Reddy"]
segments    = ["Consumer", "Corporate", "SME"]
loyalty     = ["Bronze", "Silver", "Gold", "Platinum"]

customer_records = []
for cid in customer_ids:
    region = random.choice(REGIONS)
    city   = random.choice(cities_by_region[region])
    jdate  = (start_date - timedelta(days=random.randint(0, 1500))).strftime("%Y-%m-%d")
    fname  = random.choice(first_names)
    lname  = random.choice(last_names)
    customer_records.append((
        cid,
        f"{fname} {lname}",
        random.randint(18, 65),
        random.choice(["Male", "Female"]),
        city,
        region,
        random.choice(segments),
        random.choice(loyalty),
        jdate,
        f"{fname.lower()}.{lname.lower()}@example.com",
    ))

cur.executemany("INSERT INTO customers VALUES (?,?,?,?,?,?,?,?,?,?)", customer_records)
conn.commit()
conn.close()
print(f"  -> {len(customer_records)} customers written to SQLite")

print("\nAll source data generated successfully!")
print(f"  data/raw/sales_transactions.csv   — {len(df_txn)} rows")
print(f"  data/raw/product_catalog.json     — {len(products)} products")
print(f"  data/raw/customers.db             — {len(customer_records)} customers")
