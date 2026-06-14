"""
source_mysql/setup_mysql.py
────────────────────────────
Run this ONCE to create and populate two MySQL source tables:
  1. dim_products  — product master data (product_id, name, category, price, stock, supplier)
  2. dim_customers — customer master data (user_id, name, email, phone, city, membership_tier)

These product_ids (1000–1099) and user_ids match the CSV file exactly.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import random
import pandas as pd
from faker import Faker
from db_config import get_mysql_engine

fake = Faker()
engine = get_mysql_engine()

# ─────────────────────────────────────────────
# SOURCE 2 — dim_products
# product_id range 1000–1099 matches the CSV
# ─────────────────────────────────────────────
CATEGORIES = {
    'Clothing':    ['T-Shirt', 'Jeans', 'Jacket', 'Dress', 'Kurta', 'Saree', 'Shorts', 'Blazer'],
    'Electronics': ['Smartphone', 'Laptop', 'Earbuds', 'Smartwatch', 'Tablet', 'Camera', 'Speaker', 'Charger'],
    'Books':       ['Fiction Novel', 'Self-Help', 'Biography', 'Science', 'History', 'Cookbook', 'Comics', 'Travel'],
    'Home Decor':  ['Wall Art', 'Lamp', 'Cushion', 'Curtains', 'Vase', 'Rug', 'Clock', 'Photo Frame'],
    'Beauty':      ['Face Cream', 'Lipstick', 'Shampoo', 'Perfume', 'Sunscreen', 'Serum', 'Nail Polish', 'Mascara'],
}

SUPPLIERS = {
    'Clothing':    ['FashionHub Ltd', 'TrendWear Co', 'StyleCraft India'],
    'Electronics': ['TechSource Pvt Ltd', 'GadgetWorld', 'DigiSupply Co'],
    'Books':       ['PageTurner Publishers', 'BookBridge', 'InkWell Supply'],
    'Home Decor':  ['HomeStyle Traders', 'DecorNest', 'LivingSpace Co'],
    'Beauty':      ['GlowUp Cosmetics', 'PureBeauty Dist.', 'NaturalGlow India'],
}

# Assign categories deterministically by product_id so they match CSV categories
PRODUCT_ID_TO_CATEGORY = {}
all_product_ids = list(range(1000, 1100))
cat_list = list(CATEGORIES.keys())
for pid in all_product_ids:
    PRODUCT_ID_TO_CATEGORY[pid] = cat_list[pid % len(cat_list)]

products = []
for pid in all_product_ids:
    cat = PRODUCT_ID_TO_CATEGORY[pid]
    name = random.choice(CATEGORIES[cat])
    supplier = random.choice(SUPPLIERS[cat])
    products.append({
        'product_id':     pid,
        'product_name':   name,
        'category':       cat,
        'unit_price':     round(random.uniform(100, 10000), 2),
        'stock_quantity': random.randint(0, 500),
        'supplier_name':  supplier,
        'is_active':      random.choices([1, 0], weights=[90, 10])[0],
    })

df_products = pd.DataFrame(products)
df_products.to_sql('dim_products', engine, if_exists='replace', index=False)
print(f"✅ dim_products created — {len(df_products)} rows")

# ─────────────────────────────────────────────
# SOURCE 3 — dim_customers
# user_ids match UUIDs in CSV by generating 950 unique users
# (pipeline will join on user_id from CSV)
# ─────────────────────────────────────────────

# Read the CSV to get actual user_ids so the join works perfectly
import pathlib
csv_path = pathlib.Path(__file__).parent.parent / 'data' / 'Ecommerce_Dataset.csv'
df_csv = pd.read_csv(csv_path)
unique_users = df_csv['user_id'].unique()

CITIES = ['Chennai', 'Mumbai', 'Delhi', 'Bangalore', 'Hyderabad',
          'Kolkata', 'Pune', 'Ahmedabad', 'Jaipur', 'Surat']
MEMBERSHIP = ['Bronze', 'Silver', 'Gold', 'Platinum']

customers = []
for uid in unique_users:
    customers.append({
        'user_id':          uid,
        'full_name':        fake.name(),
        'email':            fake.email(),
        'phone':            fake.phone_number()[:15],
        'city':             random.choice(CITIES),
        'state':            fake.state(),
        'membership_tier':  random.choices(MEMBERSHIP, weights=[40, 30, 20, 10])[0],
        'account_age_days': random.randint(30, 1825),
        'is_active':        random.choices([1, 0], weights=[92, 8])[0],
    })

df_customers = pd.DataFrame(customers)
df_customers.to_sql('dim_customers', engine, if_exists='replace', index=False)
print(f"✅ dim_customers created — {len(df_customers)} rows")

print("\n🎉 MySQL setup complete. Both source tables are ready.")
print("   Open MySQL Workbench → ecommerce_source → verify dim_products and dim_customers.")
