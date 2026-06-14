"""
etl/transform.py
─────────────────
TRANSFORM layer — cleans, joins, and enriches all 4 sources into
one final DataFrame ready for PostgreSQL.

Steps:
  T1. Clean CSV data
  T2. Clean MySQL product & customer data
  T3. Join CSV + products (enrich session data with product master)
  T4. Join + customers (add customer profile to each session)
  T5. Aggregate real-time orders per user
  T6. Join aggregated order stats into main table
  T7. Add derived/calculated columns
  T8. Final column selection and ordering
"""

import pandas as pd
import numpy as np


def transform(
    df_csv: pd.DataFrame,
    df_products: pd.DataFrame,
    df_customers: pd.DataFrame,
    df_realtime: pd.DataFrame,
) -> pd.DataFrame:

    print("\n  ── TRANSFORM ────────────────────────────────")

    # ── T1: Clean CSV ─────────────────────────────────────────────────────────
    print("  [T1] Cleaning CSV data...")

    df = df_csv.copy()

    # Drop rows missing critical keys
    df.dropna(subset=['user_id', 'product_id'], inplace=True)

    # Standardise types
    df['product_id']        = df['product_id'].astype(int)
    df['age']               = pd.to_numeric(df['age'], errors='coerce').fillna(0).astype(int)
    df['price']             = pd.to_numeric(df['price'], errors='coerce').fillna(0.0)
    df['discount']          = pd.to_numeric(df['discount'], errors='coerce').fillna(0.0)
    df['final_price']       = pd.to_numeric(df['final_price'], errors='coerce').fillna(0.0)
    df['quantity']          = pd.to_numeric(df['quantity'], errors='coerce').fillna(1).astype(int)
    df['time_on_site_min']  = pd.to_numeric(df['time_on_site_min'], errors='coerce').fillna(0.0)
    df['clicks']            = pd.to_numeric(df['clicks'], errors='coerce').fillna(0).astype(int)
    df['rating']            = pd.to_numeric(df['rating'], errors='coerce').fillna(0).astype(int)

    # Normalise boolean columns
    df['is_returned']   = df['is_returned'].astype(str).str.lower().map({'true': True, 'false': False}).fillna(False)
    df['purchase_made'] = pd.to_numeric(df['purchase_made'], errors='coerce').fillna(0).astype(int)

    # Standardise text columns
    df['gender']         = df['gender'].str.strip().str.title().fillna('Unknown')
    df['location']       = df['location'].str.strip().fillna('Unknown')
    df['category']       = df['category'].str.strip().str.title().fillna('Unknown')
    df['payment_method'] = df['payment_method'].str.strip().fillna('Unknown')

    # Keep only rows where a purchase was actually made (optional — comment out to keep all)
    # df = df[df['purchase_made'] == 1]

    print(f"             → {len(df)} rows after CSV cleaning")

    # ── T2: Clean Products & Customers ────────────────────────────────────────
    print("  [T2] Cleaning MySQL source tables...")

    df_products = df_products.copy()
    df_products['product_id']   = df_products['product_id'].astype(int)
    df_products['product_name'] = df_products['product_name'].str.strip()
    df_products['category']     = df_products['category'].str.strip().str.title()
    df_products['unit_price']   = pd.to_numeric(df_products['unit_price'], errors='coerce').fillna(0.0)
    df_products['stock_quantity'] = pd.to_numeric(df_products['stock_quantity'], errors='coerce').fillna(0).astype(int)
    df_products = df_products[df_products['is_active'] == 1]   # only active products

    df_customers = df_customers.copy()
    df_customers['email']    = df_customers['email'].str.lower().str.strip()
    df_customers['full_name'] = df_customers['full_name'].str.strip().fillna('Unknown')
    df_customers = df_customers[df_customers['is_active'] == 1]

    # ── T3: Join CSV + Products ───────────────────────────────────────────────
    print("  [T3] Joining CSV sessions with product master...")

    # Rename product columns to avoid collisions (CSV already has 'category', 'price')
    df_prod_slim = df_products[[
        'product_id', 'product_name', 'stock_quantity', 'supplier_name'
    ]].rename(columns={
        'product_name': 'master_product_name',
        'stock_quantity': 'stock_qty',
    })

    df = df.merge(df_prod_slim, on='product_id', how='left')
    print(f"             → {len(df)} rows after product join")

    # ── T4: Join + Customers ──────────────────────────────────────────────────
    print("  [T4] Joining with customer master...")

    df_cust_slim = df_customers[[
        'user_id', 'full_name', 'email', 'phone', 'city',
        'state', 'membership_tier', 'account_age_days'
    ]]

    df = df.merge(df_cust_slim, on='user_id', how='left')

    # Fill customers not found in MySQL dim (they might be guests)
    df['full_name']        = df['full_name'].fillna('Guest User')
    df['email']            = df['email'].fillna('unknown@guest.com')
    df['city']             = df['city'].fillna(df['location'])
    df['membership_tier']  = df['membership_tier'].fillna('Bronze')
    df['account_age_days'] = df['account_age_days'].fillna(0).astype(int)

    print(f"             → {len(df)} rows after customer join")

    # ── T5: Aggregate Real-time Orders per user ───────────────────────────────
    print("  [T5] Aggregating real-time order events...")

    # Remove fraudulent orders before aggregation
    df_rt_clean = df_realtime[df_realtime['is_fraud_flag'] == 0].copy()

    df_rt_agg = (
        df_rt_clean
        .groupby('user_id')
        .agg(
            rt_order_count   = ('order_id',     'count'),
            rt_total_spend   = ('total_amount', 'sum'),
            rt_avg_order_val = ('total_amount', 'mean'),
            rt_completed     = ('order_status', lambda x: (x == 'completed').sum()),
        )
        .reset_index()
    )
    df_rt_agg['rt_total_spend']   = df_rt_agg['rt_total_spend'].round(2)
    df_rt_agg['rt_avg_order_val'] = df_rt_agg['rt_avg_order_val'].round(2)

    # ── T6: Join Aggregated Real-time Data ────────────────────────────────────
    print("  [T6] Joining real-time aggregates...")

    df = df.merge(df_rt_agg, on='user_id', how='left')
    df['rt_order_count']   = df['rt_order_count'].fillna(0).astype(int)
    df['rt_total_spend']   = df['rt_total_spend'].fillna(0.0)
    df['rt_avg_order_val'] = df['rt_avg_order_val'].fillna(0.0)
    df['rt_completed']     = df['rt_completed'].fillna(0).astype(int)

    # ── T7: Derived / Calculated Columns ─────────────────────────────────────
    print("  [T7] Adding derived columns...")

    # Revenue = final_price * quantity (actual revenue from this session)
    df['session_revenue'] = (df['final_price'] * df['quantity']).round(2)

    # Discount saved amount
    df['discount_saved'] = ((df['price'] - df['final_price']) * df['quantity']).round(2)

    # Age group segmentation
    df['age_group'] = pd.cut(
        df['age'],
        bins=[0, 24, 34, 44, 54, 100],
        labels=['18-24', '25-34', '35-44', '45-54', '55+']
    ).astype(str)

    # Engagement score (clicks + time_on_site normalised 0-100)
    max_clicks = df['clicks'].max() if df['clicks'].max() > 0 else 1
    max_time   = df['time_on_site_min'].max() if df['time_on_site_min'].max() > 0 else 1
    df['engagement_score'] = (
        (df['clicks'] / max_clicks * 50) +
        (df['time_on_site_min'] / max_time * 50)
    ).round(1)

    # Revenue tier
    df['revenue_tier'] = pd.cut(
        df['session_revenue'],
        bins=[0, 500, 2000, 5000, float('inf')],
        labels=['Low', 'Medium', 'High', 'Premium']
    ).astype(str)

    # Stock risk flag — low stock on purchased product
    df['stock_risk'] = df['stock_qty'].apply(
        lambda x: 'Low Stock' if pd.notna(x) and x < 20 else 'Adequate'
    )

    # Rating label
    df['rating_label'] = df['rating'].map({
        1: 'Very Poor', 2: 'Poor', 3: 'Average', 4: 'Good', 5: 'Excellent'
    }).fillna('Unknown')

    # ── T8: Final column selection ────────────────────────────────────────────
    print("  [T8] Selecting final columns...")

    final_cols = [
        # Identifiers
        'user_id', 'session_id',
        # Customer profile (from MySQL dim_customers)
        'full_name', 'email', 'phone', 'city', 'state',
        'membership_tier', 'account_age_days',
        # User behaviour (from CSV)
        'age', 'age_group', 'gender', 'location',
        'time_on_site_min', 'clicks', 'engagement_score',
        # Product info (from CSV + MySQL dim_products)
        'product_id', 'category', 'master_product_name',
        'supplier_name', 'stock_qty', 'stock_risk',
        # Transaction details (from CSV)
        'price', 'discount', 'final_price', 'quantity',
        'session_revenue', 'discount_saved', 'revenue_tier',
        'payment_method', 'is_returned', 'purchase_made',
        # Ratings
        'rating', 'rating_label',
        # Real-time aggregates (from generator)
        'rt_order_count', 'rt_total_spend',
        'rt_avg_order_val', 'rt_completed',
    ]

    # Only keep columns that exist (safe guard)
    final_cols = [c for c in final_cols if c in df.columns]
    df = df[final_cols].reset_index(drop=True)

    print(f"\n  ✅ Transform complete → {len(df)} rows, {len(df.columns)} columns ready for load")
    return df
