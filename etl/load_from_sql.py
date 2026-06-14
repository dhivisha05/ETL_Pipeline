"""
etl/load_from_sql.py
────────────────────
Execute the SQL transformation and load results to PostgreSQL.

This script:
1. Reads the SQL transformation from transform_sql.sql
2. Executes it against MySQL
3. Loads results into PostgreSQL fact_ecommerce_sessions

This approach provides excellent lineage visibility for platforms like:
- Apache Atlas
- Collibra
- Alation
"""

import sys
import pathlib
import pandas as pd
from sqlalchemy import text
from db_config import get_mysql_engine, get_postgres_engine

# Get SQL file path
SQL_FILE = pathlib.Path(__file__).parent / 'transform_sql.sql'


def load_from_sql_transform():
    """Execute SQL transformation and load to PostgreSQL."""
    
    print("\n  ── TRANSFORM (SQL) ──────────────────────────")
    
    # Read SQL file
    with open(SQL_FILE, 'r', encoding='utf-8') as f:
        sql_query = f.read()
    
    print("  [SQL] Reading transformation query...")
    
    # Execute query against MySQL
    print("  [SQL] Executing transformation on MySQL...")
    mysql_engine = get_mysql_engine()
    
    try:
        df = pd.read_sql(sql_query, mysql_engine)
        print(f"             → {len(df)} rows transformed")
    except Exception as e:
        print(f"  ❌ SQL execution failed: {e}")
        raise
    
    # Load to PostgreSQL
    print("\n  ── LOAD ─────────────────────────────────────")
    print("  [Load] Connecting to PostgreSQL...")
    
    postgres_engine = get_postgres_engine()
    
    # Create table (if doesn't exist)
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
    
    # Load data
    print(f"  [Load] Writing {len(df)} rows to fact_ecommerce_sessions...")
    
    df.to_sql(
        name='fact_ecommerce_sessions',
        con=postgres_engine,
        if_exists='replace',  # Replace table
        index=False,
        method='multi',
        chunksize=500,
    )
    
    # Verify
    with postgres_engine.connect() as conn:
        result = conn.execute(text("SELECT COUNT(*) FROM fact_ecommerce_sessions"))
        count = result.scalar()
    
    print(f"  ✅ Load complete → {count} rows in fact_ecommerce_sessions")
    return df


if __name__ == '__main__':
    try:
        df = load_from_sql_transform()
        print("\n  ✅ SQL-based ETL complete!")
        print(f"     Rows: {len(df)}")
        print(f"     Columns: {len(df.columns)}")
    except Exception as e:
        print(f"\n  ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
