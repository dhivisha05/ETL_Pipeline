"""
db_config.py
────────────
Reads credentials from .env and returns
SQLAlchemy engine objects for MySQL and PostgreSQL.
"""
 
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from urllib.parse import quote_plus
 
load_dotenv()  # loads variables from .env into environment
 
 
def get_mysql_engine():
    user     = os.getenv("MYSQL_USER")
    password = quote_plus(os.getenv("MYSQL_PASSWORD"))  # encodes @ and special chars safely
    host     = os.getenv("MYSQL_HOST")
    port     = os.getenv("MYSQL_PORT")
    db       = os.getenv("MYSQL_DB")
    return create_engine(f"mysql+pymysql://{user}:{password}@{host}:{port}/{db}")
 
 
def get_postgres_engine():
    user     = os.getenv("POSTGRES_USER")
    password = quote_plus(os.getenv("POSTGRES_PASSWORD"))  # encodes @ and special chars safely
    host     = os.getenv("POSTGRES_HOST")
    port     = os.getenv("POSTGRES_PORT")
    db       = os.getenv("POSTGRES_DB")
    return create_engine(f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}")
 