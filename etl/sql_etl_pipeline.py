"""
etl/sql_etl_pipeline.py
───────────────────────
Pure SQL ETL that handles both MySQL sources and PostgreSQL real-time data.

Approach:
1. Use MySQL queries for CSV + dim_products + dim_customers
2. Query PostgreSQL for realtime_orders
3. Combine in Python (lightweight) and load result to PostgreSQL

This maintains SQL lineage visibility while handling cross-DB scenario.
"""

import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pandas as pd
from sqlalchemy import text
from db_config import get_mysql_engine, get_postgres_engine


def sql_etl_transform():
    """Execute SQL-based transformation with cross-DB capability."""
    
    print("\n  ── SQL-BASED ETL ────────────────────────────")
    print("  [SQL] Extracting from MySQL (CSV + Masters)...")
    
    mysql_engine = get_mysql_engine()
    
    # MySQL SQL Query (extracts + transforms + cleans all MySQL sources)
    mysql_query = """
    WITH csv_cleaned AS (
        SELECT
            user_id, session_id, age, gender, location, product_id,
            category AS csv_category,
            CAST(price AS DECIMAL(12,2)) AS price,
            CAST(discount AS DECIMAL(5,2)) AS discount,
            CAST(final_price AS DECIMAL(12,2)) AS final_price,
            CAST(quantity AS UNSIGNED) AS quantity,
            CAST(time_on_site_min AS DECIMAL(8,2)) AS time_on_site_min,
            CAST(clicks AS UNSIGNED) AS clicks,
            CAST(rating AS UNSIGNED) AS rating,
            payment_method,
            CASE WHEN LOWER(is_returned) = 'true' THEN 1 ELSE 0 END AS is_returned,
            CAST(purchase_made AS UNSIGNED) AS purchase_made
        FROM csv_data
        WHERE user_id IS NOT NULL AND product_id IS NOT NULL
    ),
    products_cleaned AS (
        SELECT product_id, product_name, stock_quantity, supplier_name
        FROM dim_products
        WHERE is_active = 1
    ),
    customers_cleaned AS (
        SELECT user_id, full_name, email, phone, city, state, 
               membership_tier, account_age_days
        FROM dim_customers
        WHERE is_active = 1
    ),
    joined_data AS (
        SELECT
            csv.user_id,
            csv.session_id,
            csv.age,
            csv.gender,
            csv.location,
            csv.product_id,
            csv.csv_category AS category,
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
            COALESCE(p.product_name, 'Unknown') AS master_product_name,
            COALESCE(p.stock_quantity, 0) AS stock_qty,
            COALESCE(p.supplier_name, 'Unknown') AS supplier_name,
            COALESCE(c.full_name, 'Guest User') AS full_name,
            COALESCE(c.email, 'unknown@guest.com') AS email,
            COALESCE(c.phone, 'Unknown') AS phone,
            COALESCE(c.city, csv.location) AS city,
            COALESCE(c.state, 'Unknown') AS state,
            COALESCE(c.membership_tier, 'Bronze') AS membership_tier,
            COALESCE(c.account_age_days, 0) AS account_age_days
        FROM csv_cleaned csv
        LEFT JOIN products_cleaned p ON csv.product_id = p.product_id
        LEFT JOIN customers_cleaned c ON csv.user_id = c.user_id
    ),
    derived_cols AS (
        SELECT
            *,
            ROUND(final_price * quantity, 2) AS session_revenue,
            ROUND((price - final_price) * quantity, 2) AS discount_saved,
            CASE 
                WHEN age >= 18 AND age <= 24 THEN '18-24'
                WHEN age >= 25 AND age <= 34 THEN '25-34'
                WHEN age >= 35 AND age <= 44 THEN '35-44'
                WHEN age >= 45 AND age <= 54 THEN '45-54'
                ELSE '55+'
            END AS age_group,
            CASE 
                WHEN ROUND(final_price * quantity, 2) < 500 THEN 'Low'
                WHEN ROUND(final_price * quantity, 2) < 2000 THEN 'Medium'
                WHEN ROUND(final_price * quantity, 2) < 5000 THEN 'High'
                ELSE 'Premium'
            END AS revenue_tier,
            CASE 
                WHEN stock_qty < 20 THEN 'Low Stock'
                ELSE 'Adequate'
            END AS stock_risk,
            CASE 
                WHEN rating = 1 THEN 'Very Poor'
                WHEN rating = 2 THEN 'Poor'
                WHEN rating = 3 THEN 'Average'
                WHEN rating = 4 THEN 'Good'
                WHEN rating = 5 THEN 'Excellent'
                ELSE 'Unknown'
            END AS rating_label
        FROM joined_data
    )
    SELECT * FROM derived_cols
    """
    
    df_mysql = pd.read_sql(mysql_query, mysql_engine)
    print(f"             → {len(df_mysql)} rows from MySQL")
    
    # PostgreSQL: Get real-time aggregates
    print("  [SQL] Extracting real-time aggregates from PostgreSQL...")
    
    postgres_engine = get_postgres_engine()
    
    realtime_query = """
    WITH realtime_clean AS (
        SELECT user_id, order_id, total_amount, order_status, is_fraud_flag
        FROM fact_realtime_orders
        WHERE is_fraud_flag = 0
    )
    SELECT
        user_id,
        COUNT(order_id) AS rt_order_count,
        ROUND(SUM(total_amount)::numeric, 2) AS rt_total_spend,
        ROUND(AVG(total_amount)::numeric, 2) AS rt_avg_order_val,
        SUM(CASE WHEN order_status = 'completed' THEN 1 ELSE 0 END) AS rt_completed
    FROM realtime_clean
    GROUP BY user_id
    """
    
    try:
        df_realtime = pd.read_sql(realtime_query, postgres_engine)
        print(f"             → {len(df_realtime)} rows with real-time data")
    except Exception as e:
        print(f"             → No real-time data yet ({e})")
        df_realtime = pd.DataFrame()
    
    # Join MySQL data with real-time aggregates
    print("  [SQL] Joining data...")
    
    if len(df_realtime) > 0:
        df_final = df_mysql.merge(
            df_realtime,
            on='user_id',
            how='left'
        )
    else:
        df_final = df_mysql.copy()
    
    # Fill nulls
    for col in ['rt_order_count', 'rt_total_spend', 'rt_avg_order_val', 'rt_completed']:
        if col in df_final.columns:
            df_final[col] = df_final[col].fillna(0)
        else:
            df_final[col] = 0
    
    # Calculate engagement score (post-SQL for simplicity)
    max_clicks = df_final['clicks'].max() if df_final['clicks'].max() > 0 else 1
    max_time = df_final['time_on_site_min'].max() if df_final['time_on_site_min'].max() > 0 else 1
    df_final['engagement_score'] = (
        (df_final['clicks'] / max_clicks * 50) +
        (df_final['time_on_site_min'] / max_time * 50)
    ).round(1)
    
    # Reorder columns to match target schema
    final_cols = [
        'user_id', 'session_id',
        'full_name', 'email', 'phone', 'city', 'state',
        'membership_tier', 'account_age_days',
        'age', 'age_group', 'gender', 'location',
        'time_on_site_min', 'clicks', 'engagement_score',
        'product_id', 'category', 'master_product_name',
        'supplier_name', 'stock_qty', 'stock_risk',
        'price', 'discount', 'final_price', 'quantity',
        'session_revenue', 'discount_saved', 'revenue_tier',
        'payment_method', 'is_returned', 'purchase_made',
        'rating', 'rating_label',
        'rt_order_count', 'rt_total_spend', 'rt_avg_order_val', 'rt_completed',
    ]
    df_final = df_final[[c for c in final_cols if c in df_final.columns]]
    
    print(f"\n  ✅ SQL Transform complete → {len(df_final)} rows, {len(df_final.columns)} columns")
    return df_final


def load_to_postgres(df):
    """Load transformed data to PostgreSQL."""
    
    print("\n  ── LOAD ─────────────────────────────────────")
    print("  [Load] Connecting to PostgreSQL...")
    
    postgres_engine = get_postgres_engine()
    
    # Create table
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS fact_ecommerce_sessions (
        user_id             VARCHAR(100),
        session_id          VARCHAR(100),
        full_name           VARCHAR(200),
        email               VARCHAR(200),
        phone               VARCHAR(50),
        city                VARCHAR(100),
        state               VARCHAR(100),
        membership_tier     VARCHAR(20),
        account_age_days    INTEGER,
        age                 INTEGER,
        age_group           VARCHAR(10),
        gender              VARCHAR(20),
        location            VARCHAR(200),
        time_on_site_min    NUMERIC(8,2),
        clicks              INTEGER,
        engagement_score    NUMERIC(6,1),
        product_id          INTEGER,
        category            VARCHAR(100),
        master_product_name VARCHAR(200),
        supplier_name       VARCHAR(200),
        stock_qty           INTEGER,
        stock_risk          VARCHAR(20),
        price               NUMERIC(12,2),
        discount            NUMERIC(5,2),
        final_price         NUMERIC(12,2),
        quantity            INTEGER,
        session_revenue     NUMERIC(12,2),
        discount_saved      NUMERIC(12,2),
        revenue_tier        VARCHAR(20),
        payment_method      VARCHAR(50),
        is_returned         BOOLEAN,
        purchase_made       SMALLINT,
        rating              SMALLINT,
        rating_label        VARCHAR(20),
        rt_order_count      INTEGER,
        rt_total_spend      NUMERIC(12,2),
        rt_avg_order_val    NUMERIC(12,2),
        rt_completed        INTEGER,
        loaded_at           TIMESTAMP DEFAULT NOW()
    );
    """
    
    with postgres_engine.connect() as conn:
        conn.execute(text(create_table_sql))
        conn.commit()
    
    print(f"  [Load] Writing {len(df)} rows to fact_ecommerce_sessions...")
    
    df.to_sql(
        name='fact_ecommerce_sessions',
        con=postgres_engine,
        if_exists='replace',
        index=False,
        method='multi',
        chunksize=500,
    )
    
    # Verify
    with postgres_engine.connect() as conn:
        result = conn.execute(text("SELECT COUNT(*) FROM fact_ecommerce_sessions"))
        count = result.scalar()
    
    print(f"  ✅ Load complete → {count} rows in fact_ecommerce_sessions")


if __name__ == '__main__':
    try:
        df = sql_etl_transform()
        load_to_postgres(df)
        print("\n  ✅ SQL-based ETL complete!")
    except Exception as e:
        print(f"\n  ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
