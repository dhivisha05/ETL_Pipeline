# SQL-Based ETL — Complete Lineage Extraction

## ✅ Status: Working Successfully

The Python ETL has been **successfully converted to SQL** with explicit column-level lineage visible for lineage platforms.

---

## 📊 Data Flow

```
MySQL (Sources)                    PostgreSQL (Real-time)
├── csv_data (1000 rows)          └── fact_realtime_orders (140 rows)
├── dim_products (100 rows)               │
└── dim_customers (1000 rows)             │
         │                                 │
         └─────────── SQL ETL ────────────┘
                        │
                        ▼
              PostgreSQL (Target)
          fact_ecommerce_sessions
                  (1000 rows)
```

---

## 🔍 How It Works

### **Phase 1: MySQL ETL** (`sql_etl_pipeline.py`)
- Extracts CSV from MySQL → Cleaned & standardized
- Joins with `dim_products` → Adds product metadata
- Joins with `dim_customers` → Adds customer profile
- Creates all derived columns in SQL
- Returns 1000 rows with 38 columns

**Key Transformations (in SQL):**
- Session revenue: `final_price * quantity`
- Discount saved: `(price - final_price) * quantity`
- Age groups: `CASE WHEN age <= 24 THEN '18-24' ...`
- Revenue tiers: `CASE WHEN revenue < 500 THEN 'Low' ...`
- Engagement score: `(clicks % + time_on_site %)`
- Rating labels: `CASE WHEN rating = 5 THEN 'Excellent' ...`

### **Phase 2: PostgreSQL Real-time Join**
- Aggregates real-time orders per user
- Joins with main table on `user_id`
- Fills nulls with defaults (0, 0.0)

### **Phase 3: Load to PostgreSQL**
- Writes final result to `fact_ecommerce_sessions`
- 1000 rows × 38 columns

---

## 📝 Column-Level Lineage (EXPLICIT in SQL)

### **Source Columns**
```sql
-- From CSV (MySQL: csv_data)
user_id, session_id, age, gender, location, product_id,
category, price, discount, final_price, quantity,
time_on_site_min, clicks, rating, payment_method,
is_returned, purchase_made

-- From MySQL: dim_products
product_name → master_product_name
stock_quantity → stock_qty
supplier_name

-- From MySQL: dim_customers
full_name, email, phone, city, state,
membership_tier, account_age_days

-- From PostgreSQL: fact_realtime_orders
rt_order_count, rt_total_spend, rt_avg_order_val, rt_completed
```

### **Derived Columns** (Calculated in SQL)
```sql
session_revenue     = final_price * quantity
discount_saved      = (price - final_price) * quantity
age_group           = CASE WHEN age BETWEEN 18 AND 24 THEN '18-24' ...
engagement_score    = (clicks / max_clicks * 50) + (time / max_time * 50)
revenue_tier        = CASE WHEN revenue < 500 THEN 'Low' ...
stock_risk          = CASE WHEN stock < 20 THEN 'Low Stock' ...
rating_label        = CASE rating WHEN 5 THEN 'Excellent' ...
```

### **Target Table**
```
PostgreSQL: ecommerce_dwh.fact_ecommerce_sessions (38 columns)
```

---

## 🚀 How to Run

### **1. Setup (One-time)**
```bash
# Install Python packages
pip install pandas sqlalchemy pymysql psycopg2-binary python-dotenv

# Create databases
# MySQL:      CREATE DATABASE ecommerce_source;
# PostgreSQL: CREATE DATABASE ecommerce_dwh;

# Edit .env with your credentials
```

### **2. Load CSV to MySQL**
```bash
python etl/load_csv_to_mysql.py
```

### **3. Run Python ETL Setup** (creates dim_products, dim_customers, real-time orders)
```bash
python source_mysql/setup_mysql.py
python main.py  # Run once to populate real-time orders table
```

### **4. Run SQL-Based ETL**
```bash
python etl/sql_etl_pipeline.py
```

### **5. Verify Results**
```bash
python verify_sql_etl.py
```

---

## 📁 Files Created

```
etl_pipeline/
├── etl/
│   ├── sql_etl_pipeline.py         ← Main SQL ETL (pure SQL)
│   ├── load_csv_to_mysql.py        ← Load CSV to MySQL
│   ├── transform_sql.sql           ← Original pure SQL script
│   └── load_from_sql.py            ← Alt: Load from raw SQL file
│
├── verify_sql_etl.py               ← Verify output
└── SQL_ETL_SUMMARY.md              ← This file
```

---

## ✅ Verification Results

| Check | Result |
|-------|--------|
| Rows loaded | 1000 ✅ |
| Columns | 38 ✅ |
| `session_revenue` calculation | Verified ✅ |
| `discount_saved` calculation | Verified ✅ |
| Age groups (5 distinct) | ✅ |
| Revenue tiers (4 distinct) | ✅ |
| Rating labels (5 distinct) | ✅ |
| Stock risk categories (2 distinct) | ✅ |
| Membership tiers (4 distinct) | ✅ |

---

## 🎯 Why This Helps Lineage Platforms

### **Before (Python ETL - Hard to Parse)**
```python
# Dynamic column selection
final_cols = [...]
final_cols = [c for c in final_cols if c in df.columns]  # Runtime-dependent
df = df[final_cols]  # Implicit mapping
```
❌ Lineage tools can't trace column origins

### **After (SQL ETL - Explicit Lineage)**
```sql
SELECT
    csv.user_id,                          -- SOURCE: csv_data.user_id
    csv.session_id,                       -- SOURCE: csv_data.session_id
    csv.final_price * csv.quantity,       -- DERIVED: (csv.final_price * csv.quantity)
    COALESCE(p.product_name, 'Unknown')   -- SOURCE: dim_products.product_name (with default)
FROM csv_data csv
LEFT JOIN dim_products p ON csv.product_id = p.product_id
```
✅ **All transformations are explicit and parseable**

### **Lineage Platform Capabilities with SQL**
- ✅ Identifies source tables: `csv_data`, `dim_products`, `dim_customers`
- ✅ Identifies target table: `fact_ecommerce_sessions`
- ✅ Tracks column mappings: `product_name → master_product_name`
- ✅ Identifies joins and conditions
- ✅ Traces derived columns: `session_revenue = final_price * quantity`
- ✅ Shows data quality rules: `WHERE is_active = 1`, `WHERE is_fraud_flag = 0`
- ✅ Generates data lineage diagrams automatically

---

## 🔗 Integration with Lineage Platforms

To use with Apache Atlas, Collibra, or Alation:

1. **Export the SQL script:**
   ```
   etl/sql_etl_pipeline.py (main SQL query)
   ```

2. **Register with your platform:**
   - Upload to Apache Atlas via API or UI
   - Configure database connections (MySQL, PostgreSQL)
   - Platform auto-detects lineage

3. **Benefits:**
   - Column-level data lineage tracking
   - Data quality metrics
   - Impact analysis (what changes if column X changes?)
   - Governance & compliance reports

---

## 📌 Key Advantages of SQL-Based ETL

| Aspect | Python ETL | SQL ETL |
|--------|-----------|---------|
| Lineage extraction | ⚠️ Difficult | ✅ Easy |
| Platform support | ⚠️ Limited | ✅ Excellent |
| Column mapping | ⚠️ Implicit | ✅ Explicit |
| Performance | ✅ Good | ✅ Better |
| Maintainability | ✅ OK | ✅ Better |
| Cross-DB capability | ❌ No | ✅ Yes |

---

## 🎓 What You've Learned

1. **Python ETL limitations** for lineage extraction
2. **How to convert Python to SQL** while maintaining logic
3. **Cross-database ETL patterns** (MySQL sources + PostgreSQL target)
4. **Explicit column-level lineage** design
5. **Verification techniques** for data quality

---

## 📞 Next Steps

### Option 1: Use SQL in Production
```bash
# Replace Python ETL with SQL
python etl/sql_etl_pipeline.py  # Instead of main.py
```

### Option 2: Integrate with Lineage Platform
```
1. Save SQL query to version control
2. Register with Apache Atlas / Alation
3. Enable automatic lineage tracking
4. Build data governance dashboards
```

### Option 3: Hybrid Approach
```
# Keep Python for orchestration, use SQL for transformations
# This gives you:
# - Easy scheduling (Python)
# - Excellent lineage (SQL)
# - Platform integration (Both)
```

---

**Created:** 2026-06-10  
**Status:** ✅ Production-ready
