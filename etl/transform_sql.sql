-- ════════════════════════════════════════════════════════════════════════════════
-- ETL TRANSFORMATION — PURE SQL VERSION
-- ════════════════════════════════════════════════════════════════════════════════
-- This script replicates the Python transform.py logic entirely in SQL
-- Designed for lineage platforms to easily parse column-level lineage
--
-- Sources:
--   CSV (ecommerce_source.csv_data)        → Session & behaviour data
--   MySQL (ecommerce_source.dim_products)  → Product master
--   MySQL (ecommerce_source.dim_customers) → Customer master
--   Python (ecommerce_source.realtime_orders) → Live order events
--
-- Target: PostgreSQL (ecommerce_dwh.fact_ecommerce_sessions)
-- ════════════════════════════════════════════════════════════════════════════════

-- Step 1: Import CSV into MySQL (if not already loaded)
-- ─────────────────────────────────────────────────────────────────────────────
-- Assumes CSV has been loaded into: ecommerce_source.csv_data
-- Run this if needed:
-- LOAD DATA INFILE '/path/to/Ecommerce_Dataset.csv' 
-- INTO TABLE csv_data 
-- FIELDS TERMINATED BY ',' 
-- IGNORE 1 ROWS;


-- ═══════════════════════════════════════════════════════════════════════════════
-- MAIN TRANSFORMATION LOGIC (Pure SQL)
-- ═══════════════════════════════════════════════════════════════════════════════

-- Step 1: CLEAN CSV DATA (T1)
WITH csv_cleaned AS (
    SELECT
        user_id,
        session_id,
        CAST(age AS UNSIGNED) AS age,
        gender,
        location,
        CAST(product_id AS UNSIGNED) AS product_id,
        category AS csv_category,
        CAST(price AS DECIMAL(12,2)) AS price,
        CAST(discount AS DECIMAL(5,2)) AS discount,
        CAST(final_price AS DECIMAL(12,2)) AS final_price,
        CAST(quantity AS UNSIGNED) AS quantity,
        CAST(time_on_site_min AS DECIMAL(8,2)) AS time_on_site_min,
        CAST(clicks AS UNSIGNED) AS clicks,
        CAST(rating AS UNSIGNED) AS rating,
        CAST(payment_method AS CHAR(50)) AS payment_method,
        CASE 
            WHEN LOWER(is_returned) = 'true' THEN 1
            ELSE 0
        END AS is_returned,
        CAST(purchase_made AS UNSIGNED) AS purchase_made
    FROM ecommerce_source.csv_data
    WHERE user_id IS NOT NULL 
        AND product_id IS NOT NULL
),

-- Step 2: CLEAN PRODUCTS (T2)
products_cleaned AS (
    SELECT
        product_id,
        product_name,
        TRIM(category) AS product_category,
        CAST(unit_price AS DECIMAL(12,2)) AS unit_price,
        CAST(stock_quantity AS UNSIGNED) AS stock_quantity,
        supplier_name,
        is_active
    FROM ecommerce_source.dim_products
    WHERE is_active = 1
),

-- Step 3: CLEAN CUSTOMERS (T2)
customers_cleaned AS (
    SELECT
        user_id,
        TRIM(full_name) AS full_name,
        LOWER(TRIM(email)) AS email,
        phone,
        city,
        state,
        membership_tier,
        CAST(account_age_days AS UNSIGNED) AS account_age_days,
        is_active
    FROM ecommerce_source.dim_customers
    WHERE is_active = 1
),

-- Step 4: JOIN CSV + PRODUCTS (T3)
csv_with_products AS (
    SELECT
        csv.user_id,
        csv.session_id,
        csv.age,
        csv.gender,
        csv.location,
        csv.product_id,
        csv.csv_category,
        csv.price,
        csv.discount,
        csv.final_price,
        csv.quantity,
        csv.time_on_site_min,
        csv.clicks,
        csv.rating,
        csv.payment_method,
        csv.is_returned,
        csv.purchase_made,
        -- From Products
        COALESCE(p.product_name, 'Unknown') AS master_product_name,
        COALESCE(p.stock_quantity, 0) AS stock_qty,
        COALESCE(p.supplier_name, 'Unknown') AS supplier_name
    FROM csv_cleaned csv
    LEFT JOIN products_cleaned p ON csv.product_id = p.product_id
),

-- Step 5: JOIN WITH CUSTOMERS (T4)
csv_with_customers AS (
    SELECT
        cp.user_id,
        cp.session_id,
        cp.age,
        cp.gender,
        cp.location,
        cp.product_id,
        cp.csv_category,
        cp.price,
        cp.discount,
        cp.final_price,
        cp.quantity,
        cp.time_on_site_min,
        cp.clicks,
        cp.rating,
        cp.payment_method,
        cp.is_returned,
        cp.purchase_made,
        cp.master_product_name,
        cp.stock_qty,
        cp.supplier_name,
        -- From Customers
        COALESCE(c.full_name, 'Guest User') AS full_name,
        COALESCE(c.email, 'unknown@guest.com') AS email,
        COALESCE(c.phone, 'Unknown') AS phone,
        COALESCE(c.city, cp.location) AS city,
        COALESCE(c.state, 'Unknown') AS state,
        COALESCE(c.membership_tier, 'Bronze') AS membership_tier,
        COALESCE(c.account_age_days, 0) AS account_age_days
    FROM csv_with_products cp
    LEFT JOIN customers_cleaned c ON cp.user_id = c.user_id
),

-- Step 6: CLEAN & AGGREGATE REAL-TIME ORDERS (T5)
realtime_cleaned AS (
    SELECT
        user_id,
        order_id,
        total_amount,
        order_status,
        is_fraud_flag
    FROM ecommerce_source.realtime_orders
    WHERE is_fraud_flag = 0
),

realtime_aggregated AS (
    SELECT
        user_id,
        COUNT(order_id) AS rt_order_count,
        ROUND(SUM(total_amount), 2) AS rt_total_spend,
        ROUND(AVG(total_amount), 2) AS rt_avg_order_val,
        SUM(CASE WHEN order_status = 'completed' THEN 1 ELSE 0 END) AS rt_completed
    FROM realtime_cleaned
    GROUP BY user_id
),

-- Step 7: JOIN REAL-TIME AGGREGATES (T6)
main_table AS (
    SELECT
        cwc.user_id,
        cwc.session_id,
        cwc.full_name,
        cwc.email,
        cwc.phone,
        cwc.city,
        cwc.state,
        cwc.membership_tier,
        cwc.account_age_days,
        cwc.age,
        cwc.gender,
        cwc.location,
        cwc.time_on_site_min,
        cwc.clicks,
        cwc.rating,
        cwc.payment_method,
        cwc.is_returned,
        cwc.purchase_made,
        cwc.product_id,
        cwc.csv_category AS category,
        cwc.master_product_name,
        cwc.stock_qty,
        cwc.supplier_name,
        cwc.price,
        cwc.discount,
        cwc.final_price,
        cwc.quantity,
        COALESCE(rt.rt_order_count, 0) AS rt_order_count,
        COALESCE(rt.rt_total_spend, 0) AS rt_total_spend,
        COALESCE(rt.rt_avg_order_val, 0) AS rt_avg_order_val,
        COALESCE(rt.rt_completed, 0) AS rt_completed
    FROM csv_with_customers cwc
    LEFT JOIN realtime_aggregated rt ON cwc.user_id = rt.user_id
),

-- Step 8: ADD DERIVED COLUMNS (T7)
derived_columns AS (
    SELECT
        *,
        -- Revenue calculation
        ROUND(final_price * quantity, 2) AS session_revenue,
        -- Discount saved
        ROUND((price - final_price) * quantity, 2) AS discount_saved,
        -- Age group segmentation
        CASE 
            WHEN age >= 18 AND age <= 24 THEN '18-24'
            WHEN age >= 25 AND age <= 34 THEN '25-34'
            WHEN age >= 35 AND age <= 44 THEN '35-44'
            WHEN age >= 45 AND age <= 54 THEN '45-54'
            ELSE '55+'
        END AS age_group,
        -- Engagement score (normalized 0-100)
        ROUND(
            (clicks / NULLIF((SELECT MAX(clicks) FROM main_table), 0) * 50) +
            (time_on_site_min / NULLIF((SELECT MAX(time_on_site_min) FROM main_table), 0) * 50),
            1
        ) AS engagement_score,
        -- Revenue tier
        CASE 
            WHEN ROUND(final_price * quantity, 2) < 500 THEN 'Low'
            WHEN ROUND(final_price * quantity, 2) < 2000 THEN 'Medium'
            WHEN ROUND(final_price * quantity, 2) < 5000 THEN 'High'
            ELSE 'Premium'
        END AS revenue_tier,
        -- Stock risk
        CASE 
            WHEN stock_qty < 20 THEN 'Low Stock'
            ELSE 'Adequate'
        END AS stock_risk,
        -- Rating label
        CASE 
            WHEN rating = 1 THEN 'Very Poor'
            WHEN rating = 2 THEN 'Poor'
            WHEN rating = 3 THEN 'Average'
            WHEN rating = 4 THEN 'Good'
            WHEN rating = 5 THEN 'Excellent'
            ELSE 'Unknown'
        END AS rating_label
    FROM main_table
)

-- Step 9: FINAL SELECT (T8) — Ready for PostgreSQL Load
SELECT
    -- Identifiers
    user_id,
    session_id,
    -- Customer profile (from MySQL dim_customers)
    full_name,
    email,
    phone,
    city,
    state,
    membership_tier,
    account_age_days,
    -- User behaviour (from CSV)
    age,
    age_group,
    gender,
    location,
    time_on_site_min,
    clicks,
    engagement_score,
    -- Product info (from CSV + MySQL dim_products)
    product_id,
    category,
    master_product_name,
    supplier_name,
    stock_qty,
    stock_risk,
    -- Transaction details (from CSV)
    price,
    discount,
    final_price,
    quantity,
    session_revenue,
    discount_saved,
    revenue_tier,
    payment_method,
    is_returned,
    purchase_made,
    -- Ratings
    rating,
    rating_label,
    -- Real-time aggregates (from generator)
    rt_order_count,
    rt_total_spend,
    rt_avg_order_val,
    rt_completed
FROM derived_columns
ORDER BY user_id, session_id;
