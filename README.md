# Ecommerce ETL Pipeline

## Sources → PostgreSQL

```
Source 1: Ecommerce_Dataset.csv   (session + behaviour data)
Source 2: MySQL dim_products      (product master)
Source 3: MySQL dim_customers     (customer master)
Source 4: Python real-time gen    (live order events)
                 ↓
         Python ETL Script
         (extract → transform → load)
                 ↓
  PostgreSQL: fact_ecommerce_sessions
```

---

## One-Time Setup

### Step 1 — Install Python libraries
```bash
pip install pandas sqlalchemy pymysql psycopg2-binary faker python-dotenv openpyxl
```

### Step 2 — Create databases
**MySQL Workbench:**
```sql
CREATE DATABASE ecommerce_source;
```
**pgAdmin / psql:**
```sql
CREATE DATABASE ecommerce_dwh;
```

### Step 3 — Add your credentials
Edit `.env` file with your actual MySQL and PostgreSQL passwords.

### Step 4 — Copy your CSV
Place `Ecommerce_Dataset.csv` inside the `data/` folder.

### Step 5 — Run MySQL setup (ONCE)
```bash
python source_mysql/setup_mysql.py
```
Then verify in MySQL Workbench:
- `ecommerce_source.dim_products` — 100 rows
- `ecommerce_source.dim_customers` — ~950 rows

---

## Running the Pipeline

```bash
python main.py
```

The pipeline will:
1. Extract from all 4 sources
2. Clean, join, and enrich the data
3. Load into PostgreSQL `fact_ecommerce_sessions`
4. Wait 30 seconds, then repeat (5 runs total by default)

---

## Verifying Results

Open **pgAdmin** → connect to `ecommerce_dwh` → open Query Tool → paste and run queries from `verify_output.sql`

---

## Folder Structure

```
etl_pipeline/
├── data/
│   └── Ecommerce_Dataset.csv       ← your CSV file here
├── source_mysql/
│   └── setup_mysql.py              ← run once to populate MySQL
├── etl/
│   ├── extract.py                  ← pulls from all sources
│   ├── transform.py                ← cleans and joins data
│   └── load.py                     ← writes to PostgreSQL
├── realtime/
│   └── data_generator.py           ← generates live order events
├── main.py                         ← run this to start pipeline
├── db_config.py                    ← DB connection setup
├── verify_output.sql               ← run in pgAdmin to check results
├── .env                            ← your credentials (never commit)
└── .gitignore
```
