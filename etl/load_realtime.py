# etl/load_realtime.py
# Saves raw real-time orders to PostgreSQL as a separate table.
# This runs independently — does not touch fact_ecommerce_sessions at all.

from sqlalchemy import text
from db_config import get_postgres_engine

CREATE_REALTIME_TABLE = """
CREATE TABLE IF NOT EXISTS fact_realtime_orders (
    order_id          VARCHAR(100),
    user_id           VARCHAR(100),
    product_id        INTEGER,
    quantity          INTEGER,
    unit_price        NUMERIC(12,2),
    discount          NUMERIC(5,2),
    total_amount      NUMERIC(12,2),
    payment_method    VARCHAR(50),
    order_status      VARCHAR(20),
    device_type       VARCHAR(20),
    is_fraud_flag     SMALLINT,
    created_at        TIMESTAMP,
    pipeline_run      INTEGER,
    saved_at          TIMESTAMP DEFAULT NOW()
);
"""

def save_realtime_orders(df_realtime, run_number: int):
    print(f"  [RT]   Saving {len(df_realtime)} raw orders to fact_realtime_orders...")

    engine = get_postgres_engine()

    with engine.connect() as conn:
        conn.execute(text(CREATE_REALTIME_TABLE))
        conn.commit()

    df_save = df_realtime.copy()
    df_save['pipeline_run'] = run_number

    df_save.to_sql(
        name      = 'fact_realtime_orders',
        con       = engine,
        if_exists = 'append',
        index     = False,
        method    = 'multi',
    )

    with engine.connect() as conn:
        total = conn.execute(text("SELECT COUNT(*) FROM fact_realtime_orders")).scalar()

    fraud = int(df_realtime['is_fraud_flag'].sum())
    print(f"         -> {total} total orders in DB ({fraud} fraud flagged this batch)")