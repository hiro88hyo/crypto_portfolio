import os
import sys
import argparse
import psycopg2
from dotenv import load_dotenv

# Load env from .env file explicitly if needed, or rely on auto-load if in same dir
load_dotenv()

def run_sql_file(cursor, file_path):
    print(f"Executing {file_path}...")
    with open(file_path, 'r', encoding='utf-8') as f:
        sql = f.read()
        cursor.execute(sql)

def init_db():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    schema_path = os.path.join(base_dir, 'db', 'schema.sql')
    data_path = os.path.join(base_dir, 'db', 'data.sql')

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("Error: DATABASE_URL not set in .env")
        sys.exit(1)

    try:
        conn = psycopg2.connect(database_url)
        conn.autocommit = False # Use transaction
        cur = conn.cursor()

        print("Connected to database.")
        
        # 1. Execute Schema
        run_sql_file(cur, schema_path)
        
        # 2. Execute Data
        run_sql_file(cur, data_path)

        conn.commit()
        print("Database initialization complete.")

    except Exception as e:
        print(f"Error during initialization: {e}")
        if 'conn' in locals() and conn:
            conn.rollback()
            print("Rolled back changes.")
        sys.exit(1)
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize Database (Schema & Data)")
    parser.parse_args()
    
    init_db()
