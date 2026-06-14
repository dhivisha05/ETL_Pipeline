-- ─────────────────────────────────────────────────────────────────
-- verify_output.sql
-- Run these queries in pgAdmin after the ETL pipeline completes
-- Database: ecommerce_dwh
-- Table: fact_ecommerce_sessions
-- ─────────────────────────────────────────────────────────────────


-- 1. Total rows loaded
SELECT COUNT(*) AS total_rows
FROM fact_ecommerce_sessions;


-- 2. Revenue by category
SELECT
    category,
    COUNT(*)                          AS session_count,
    SUM(session_revenue)              AS total_revenue,
    ROUND(AVG(session_revenue), 2)    AS avg_revenue,
    SUM(CASE WHEN purchase_made = 1 THEN 1 ELSE 0 END) AS purchases
FROM fact_ecommerce_sessions
GROUP BY category
ORDER BY total_revenue DESC;


-- 3. Top membership tiers by spend
SELECT
    membership_tier,
    COUNT(DISTINCT user_id)        AS unique_users,
    SUM(session_revenue)           AS total_spend,
    ROUND(AVG(session_revenue), 2) AS avg_spend
FROM fact_ecommerce_sessions
GROUP BY membership_tier
ORDER BY total_spend DESC;


-- 4. Payment method breakdown
SELECT
    payment_method,
    COUNT(*)                    AS transactions,
    SUM(session_revenue)        AS total_revenue,
    SUM(is_returned::int)       AS returns
FROM fact_ecommerce_sessions
GROUP BY payment_method
ORDER BY transactions DESC;


-- 5. Age group behaviour
SELECT
    age_group,
    COUNT(*)                         AS sessions,
    ROUND(AVG(engagement_score), 1)  AS avg_engagement,
    ROUND(AVG(clicks), 1)            AS avg_clicks,
    ROUND(AVG(time_on_site_min), 1)  AS avg_time_min,
    SUM(CASE WHEN purchase_made = 1 THEN 1 ELSE 0 END) AS purchases
FROM fact_ecommerce_sessions
GROUP BY age_group
ORDER BY age_group;


-- 6. Revenue tier distribution
SELECT
    revenue_tier,
    COUNT(*) AS sessions,
    SUM(session_revenue) AS revenue
FROM fact_ecommerce_sessions
GROUP BY revenue_tier
ORDER BY revenue DESC;


-- 7. Products with low stock that were purchased
SELECT
    product_id,
    master_product_name,
    category,
    supplier_name,
    stock_qty,
    COUNT(*) AS times_purchased
FROM fact_ecommerce_sessions
WHERE stock_risk = 'Low Stock'
  AND purchase_made = 1
GROUP BY product_id, master_product_name, category, supplier_name, stock_qty
ORDER BY times_purchased DESC
LIMIT 20;


-- 8. Real-time order stats per user (top spenders)
SELECT
    user_id,
    full_name,
    membership_tier,
    rt_order_count,
    rt_total_spend,
    rt_avg_order_val
FROM fact_ecommerce_sessions
WHERE rt_order_count > 0
ORDER BY rt_total_spend DESC
LIMIT 20;


-- 9. Gender vs rating breakdown
SELECT
    gender,
    rating_label,
    COUNT(*) AS count
FROM fact_ecommerce_sessions
GROUP BY gender, rating_label
ORDER BY gender, rating_label;


-- 10. Pipeline load timestamp check
SELECT
    DATE(loaded_at)   AS load_date,
    loaded_at::time   AS load_time,
    COUNT(*)          AS rows_loaded
FROM fact_ecommerce_sessions
GROUP BY DATE(loaded_at), loaded_at
ORDER BY loaded_at DESC
LIMIT 10;
