"""
Load CSV data into MySQL for SQL-based ETL.
"""
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pandas as pd
from db_config import get_mysql_engine

CSV_PATH = pathlib.Path(__file__).parent.parent / 'data' / 'Ecommerce_Dataset.csv'

print("Loading CSV into MySQL...")
df = pd.read_csv(CSV_PATH)
print(f"  Loaded {len(df)} rows from CSV")

# Normalize column names
df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
print(f"  Columns: {list(df.columns)}")

# Load to MySQL
engine = get_mysql_engine()
df.to_sql('csv_data', engine, if_exists='replace', index=False)
print(f"  ✅ CSV loaded into ecommerce_source.csv_data")

# Verify
result = pd.read_sql("SELECT COUNT(*) as cnt FROM csv_data", engine)
print(f"  Verified: {result['cnt'][0]} rows in csv_data")
