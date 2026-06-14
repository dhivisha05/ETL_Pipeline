"""
etl/load.py
────────────
LOAD layer — creates the PostgreSQL schema and loads the
transformed DataFrame into the final table.

Table: ecommerce_dwh.fact_ecommerce_sessions
"""

from sqlalchemy import text
from db_config import get_postgres_engine

# ─── PostgreSQL DDL ───────────────────────────────────────────────────────────

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS fact_ecommerce_sessions (

    -- Identifiers
    user_id             VARCHAR(100),
    session_id          VARCHAR(100),

    -- Customer profile (from MySQL dim_customers)
    full_name           VARCHAR(200),
    email               VARCHAR(200),
    phone               VARCHAR(50),
    city                VARCHAR(100),
    state               VARCHAR(100),
    membership_tier     VARCHAR(20),
    account_age_days    INTEGER,

    -- User behaviour (from CSV)
    age                 INTEGER,
    age_group           VARCHAR(10),
    gender              VARCHAR(20),
    location            VARCHAR(200),
    time_on_site_min    NUMERIC(8,2),
    clicks              INTEGER,
    engagement_score    NUMERIC(6,1),

    -- Product info (from CSV + MySQL dim_products)
    product_id          INTEGER,
    category            VARCHAR(100),
    master_product_name VARCHAR(200),
    supplier_name       VARCHAR(200),
    stock_qty           INTEGER,
    stock_risk          VARCHAR(20),

    -- Transaction details (from CSV)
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

    -- Ratings
    rating              SMALLINT,
    rating_label        VARCHAR(20),

    -- Real-time order aggregates (from Python generator)
    rt_order_count      INTEGER,
    rt_total_spend      NUMERIC(12,2),
    rt_avg_order_val    NUMERIC(12,2),
    rt_completed        INTEGER,

    -- Pipeline metadata
    loaded_at           TIMESTAMP DEFAULT NOW()
);
"""


def load_to_postgres(df, mode: str = 'replace'):
    """
    Loads the transformed DataFrame into PostgreSQL.

    mode='replace'  → drops and recreates table each run (good for testing)
    mode='append'   → adds rows incrementally (for production loop runs)
    """
    print("\n  ── LOAD ─────────────────────────────────────")
    print(f"  [Load] Connecting to PostgreSQL...")

    engine = get_postgres_engine()

    # Ensure table schema exists
    with engine.connect() as conn:
        conn.execute(text(CREATE_TABLE_SQL))
        conn.commit()

    print(f"  [Load] Writing {len(df)} rows to fact_ecommerce_sessions (mode={mode})...")

    df.to_sql(
        name        = 'fact_ecommerce_sessions',
        con         = engine,
        if_exists   = mode,
        index       = False,
        method      = 'multi',
        chunksize   = 500,
    )

    # Verify row count in DB
    with engine.connect() as conn:
        result = conn.execute(text("SELECT COUNT(*) FROM fact_ecommerce_sessions"))
        count  = result.scalar()

    print(f"  ✅ Load complete → {count} total rows now in fact_ecommerce_sessions")
