"""
etl/extract.py
───────────────
EXTRACT layer — pulls raw data from all 3 sources:
  Source 1 → CSV  (session & behaviour data from your Excel/CSV file)
  Source 2 → MySQL dim_products (product master)
  Source 3 → MySQL dim_customers (customer master)
  Source 4 → Real-time generator (live order events)
"""

import pathlib
import pandas as pd
from db_config import get_mysql_engine

# Resolve CSV path relative to project root
CSV_PATH = pathlib.Path(__file__).parent.parent / 'data' / 'Ecommerce_Dataset.csv'


# ─── SOURCE 1: CSV ───────────────────────────────────────────────────────────

def extract_csv() -> pd.DataFrame:
    """
    Reads Ecommerce_Dataset.csv.
    Columns: user_id, session_id, age, gender, location, product_id,
             category, price, discount, final_price, quantity,
             payment_method, is_returned, rating, time_on_site_min,
             clicks, purchase_made
    """
    print("  [Source 1] Reading CSV file...")
    df = pd.read_csv(CSV_PATH)
    df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
    print(f"             → {len(df)} rows loaded from CSV")
    return df


# ─── SOURCE 2 & 3: MySQL ─────────────────────────────────────────────────────

def extract_mysql_products() -> pd.DataFrame:
    """Reads dim_products from MySQL."""
    print("  [Source 2] Reading dim_products from MySQL...")
    engine = get_mysql_engine()
    df = pd.read_sql("SELECT * FROM dim_products", engine)
    print(f"             → {len(df)} product records loaded")
    return df


def extract_mysql_customers() -> pd.DataFrame:
    """Reads dim_customers from MySQL."""
    print("  [Source 3] Reading dim_customers from MySQL...")
    engine = get_mysql_engine()
    df = pd.read_sql("SELECT * FROM dim_customers", engine)
    print(f"             → {len(df)} customer records loaded")
    return df


# ─── SOURCE 4: Real-time generator ───────────────────────────────────────────

def extract_realtime(user_ids: list, product_ids: list, n: int = 15) -> pd.DataFrame:
    """Generates n live order events."""
    import sys, os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from realtime.data_generator import generate_live_orders

    print(f"  [Source 4] Generating {n} real-time order events...")
    df = generate_live_orders(user_ids, product_ids, n)
    print(f"             → {len(df)} live orders generated")
    return df
