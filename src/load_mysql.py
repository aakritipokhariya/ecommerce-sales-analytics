"""Step 3 (optional, needs MySQL): create the database and load the cleaned tables.

Usage:
    python -m src.load_mysql                 # create schema + load data
    python -m src.load_mysql --run-queries   # ...and print every query in sql/02_kpi_analysis.sql

The password is read from the MYSQL_PASSWORD environment variable, or asked for.
It is never written to a file.
"""
import argparse
import getpass
import os
import re

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from src.config import MYSQL_DB, MYSQL_HOST, MYSQL_PORT, MYSQL_USER, PROCESSED_DIR, SQL_DIR

LOAD_ORDER = ["customers", "products", "regional_managers", "orders", "order_items", "returns"]
DATE_COLS = {"orders": ["order_date", "ship_date"]}


def split_statements(sql: str) -> list[str]:
    """Split a .sql file into statements: drop comment lines, split on ';' at end of line."""
    body = "\n".join(line for line in sql.splitlines() if not line.strip().startswith("--"))
    return [s.strip() for s in re.split(r";\s*\n", body + "\n") if s.strip()]


def split_queries(sql: str) -> list[tuple[str, str]]:
    """Return (title, statement) pairs for each '-- Qn. title' block."""
    parts = re.split(r"^-- (Q\d+\..*)$", sql, flags=re.M)
    return [(parts[i].strip(), split_statements(parts[i + 1])[0]) for i in range(1, len(parts), 2)]


def get_engine(database: str | None = None):
    password = os.environ.get("MYSQL_PASSWORD")
    if password is None:
        password = getpass.getpass(f"MySQL password for {MYSQL_USER}@{MYSQL_HOST}: ")
    url = URL.create("mysql+pymysql", username=MYSQL_USER, password=password,
                     host=MYSQL_HOST, port=MYSQL_PORT, database=database)
    return create_engine(url)


def create_schema(engine) -> None:
    sql = (SQL_DIR / "01_schema.sql").read_text(encoding="utf-8")
    with engine.begin() as conn:
        for stmt in split_statements(sql):
            conn.execute(text(stmt))
    print(f"[mysql] created database '{MYSQL_DB}' and tables")


def load_tables(engine) -> None:
    for name in LOAD_ORDER:
        df = pd.read_csv(PROCESSED_DIR / f"{name}.csv", parse_dates=DATE_COLS.get(name, False),
                         dtype={"postal_code": str})
        df.to_sql(name, engine, if_exists="append", index=False, chunksize=2000)
        print(f"[mysql] loaded {name:18s} {len(df):>6,} rows")


def run_queries(engine) -> None:
    sql = (SQL_DIR / "02_kpi_analysis.sql").read_text(encoding="utf-8")
    with engine.connect() as conn:
        for title, stmt in split_queries(sql):
            df = pd.read_sql(text(stmt), conn)
            print(f"\n=== {title} ===")
            print(df.to_string(index=False, max_rows=30))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run-queries", action="store_true", help="print the results of 02_kpi_analysis.sql")
    args = parser.parse_args()

    create_schema(get_engine())
    engine = get_engine(MYSQL_DB)
    load_tables(engine)
    if args.run_queries:
        run_queries(engine)


if __name__ == "__main__":
    main()
