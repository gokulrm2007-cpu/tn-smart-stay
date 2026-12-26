# -*- coding: utf-8 -*-
r"""
Automated MySQL 8+ Database Setup & Verification Helper for TN Smart Stay
-------------------------------------------------------------------------
Usage (Windows PowerShell):
    1. Configure DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD in .env
    2. Set USE_SQLITE_FALLBACK=0 in .env
    3. Run: .\.venv\Scripts\python.exe scripts\setup_mysql.py

This script:
    - Connects to your MySQL 8+ server using PyMySQL
    - Creates the database (utf8mb4) if it does not already exist
    - Applies schema.sql statement-by-statement
    - Runs seed_data.py to insert all 38 districts, 166 areas, and 456 sample PGs
    - Prints a verification summary of all tables and row counts
"""

import os
import sys
import pymysql
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _connect(db_name=None):
    host = os.environ.get("DB_HOST", "127.0.0.1")
    port = int(os.environ.get("DB_PORT", "3306"))
    user = os.environ.get("DB_USER", "root")
    password = os.environ.get("DB_PASSWORD", "")
    return pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=db_name,
        charset="utf8mb4",
        autocommit=True,
        connect_timeout=8,
    )


def main():
    db_name = os.environ.get("DB_NAME", "tn_smart_stay")
    use_sqlite = os.environ.get("USE_SQLITE_FALLBACK", "0").strip().lower() in ("1", "true", "yes")
    if use_sqlite:
        print("NOTE: USE_SQLITE_FALLBACK=1 is set in .env.")
        print("Set USE_SQLITE_FALLBACK=0 in .env after installing MySQL 8+, then re-run this script.")
        return

    print(f"Connecting to MySQL at {os.environ.get('DB_HOST', '127.0.0.1')}:{os.environ.get('DB_PORT', '3306')}...")
    try:
        conn = _connect(db_name=None)
    except Exception as exc:
        print(f"ERROR: Could not connect to MySQL Server: {exc}")
        print("\nChecklist:")
        print("  1. Install MySQL Server 8.0+ (or XAMPP MySQL).")
        print("  2. Ensure the MySQL service is running in Windows Services (services.msc).")
        print("  3. Confirm DB_HOST, DB_PORT, DB_USER, and DB_PASSWORD in your .env file.")
        sys.exit(1)

    with conn.cursor() as cur:
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        )
        print(f"Database `{db_name}` ready.")
    conn.close()

    # Execute schema.sql statements cleanly
    schema_path = os.path.join(BASE_DIR, "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        raw_sql = f.read()

    # Strip single-line SQL comments
    cleaned_lines = [line for line in raw_sql.splitlines() if not line.strip().startswith("--")]
    statements = [s.strip() for s in "\n".join(cleaned_lines).split(";") if s.strip()]

    conn = _connect(db_name=db_name)
    with conn.cursor() as cur:
        for stmt in statements:
            upper = stmt.upper()
            if upper.startswith("CREATE DATABASE") or upper.startswith("USE "):
                continue
            cur.execute(stmt)
        print(f"Applied schema.sql ({len(statements)} statements checked).")

    # Seed initial data (38 districts + 456 sample PGs)
    print("\nRunning seed_data.py...")
    from seed_data import seed_all
    seed_all()

    # Verification summary
    print("\nMySQL Table Row Summary:")
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES;")
        tables = [row[0] for row in cur.fetchall()]
        for tbl in tables:
            cur.execute(f"SELECT COUNT(*) FROM `{tbl}`;")
            cnt = cur.fetchone()[0]
            print(f"  - {tbl:<26} {cnt} rows")
    conn.close()
    print("\nSUCCESS: MySQL database setup & verification complete!")


if __name__ == "__main__":
    main()
