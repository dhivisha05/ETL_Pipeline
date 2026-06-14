"""
main.py
────────
Pipeline orchestrator — runs the full ETL loop.

Flow each run:
  EXTRACT  → CSV + MySQL products + MySQL customers + real-time orders
  TRANSFORM → clean, join all 4 sources, add derived columns
  LOAD      → write final table to PostgreSQL

Set INTERVAL_SECONDS and MAX_RUNS to control loop behaviour.
"""

import sys
import time
from datetime import datetime

# ── Add project root to path ──────────────────────────────────────────────────
sys.path.insert(0, '.')

from etl.extract   import extract_csv, extract_mysql_products, extract_mysql_customers, extract_realtime
from etl.transform import transform
from etl.load      import load_to_postgres
from etl.load_realtime import save_realtime_orders


# ── Configuration ─────────────────────────────────────────────────────────────
INTERVAL_SECONDS  = 30    # seconds between pipeline runs
MAX_RUNS          = 2     # set to None for infinite loop
REALTIME_EVENTS   = 20    # live orders to generate per run


def run_pipeline(run_number: int):
    start = datetime.now()
    print(f"\n{'═'*58}")
    print(f"  🚀  ETL PIPELINE  |  Run #{run_number}  |  {start.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'═'*58}")

    # ── EXTRACT ───────────────────────────────────────────────────────────────
    print("\n  ── EXTRACT ──────────────────────────────────")

    df_csv       = extract_csv()
    df_products  = extract_mysql_products()
    df_customers = extract_mysql_customers()

    # Pass actual user_ids and product_ids so real-time data joins correctly
    user_ids     = df_csv['user_id'].unique().tolist()
    product_ids  = df_products['product_id'].unique().tolist()
    df_realtime  = extract_realtime(user_ids, product_ids, n=REALTIME_EVENTS)
    save_realtime_orders(df_realtime, run)

    # ── TRANSFORM ─────────────────────────────────────────────────────────────
    df_final = transform(df_csv, df_products, df_customers, df_realtime)

    # ── LOAD ──────────────────────────────────────────────────────────────────
    # Run 1 → 'replace' (fresh table)
    # Run 2+ → 'append' (incremental rows)
    mode = 'replace' if run_number == 1 else 'append'
    load_to_postgres(df_final, mode=mode)

    elapsed = (datetime.now() - start).total_seconds()
    print(f"\n  ⏱  Run #{run_number} finished in {elapsed:.1f}s")


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("  ETL Pipeline starting...")
    print(f"  Max runs : {MAX_RUNS if MAX_RUNS else 'infinite'}")
    print(f"  Interval : {INTERVAL_SECONDS}s between runs")
    print(f"  Real-time: {REALTIME_EVENTS} order events per run")

    run = 1
    while True:
        try:
            run_pipeline(run)
        except Exception as e:
            print(f"\n  ❌  Error on run #{run}: {e}")
            import traceback
            traceback.print_exc()

        if MAX_RUNS and run >= MAX_RUNS:
            print(f"\n  🏁  Reached {MAX_RUNS} runs. Pipeline complete.")
            break

        print(f"\n  ⏳  Next run in {INTERVAL_SECONDS}s...  (Ctrl+C to stop)")
        time.sleep(INTERVAL_SECONDS)
        run += 1
