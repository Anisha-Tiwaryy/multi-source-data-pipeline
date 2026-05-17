-- ============================================================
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
