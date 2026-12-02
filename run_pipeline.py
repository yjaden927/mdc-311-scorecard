"""Run the whole pipeline: create tables, load years from the API, check counts,
then build the clean table and quality checks.

Usage:
    python run_pipeline.py --years 2023
    python run_pipeline.py --years 2019 2020 2021 2022 2023
    python run_pipeline.py            # skip loading, just rebuild from raw_requests
"""

import argparse
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from loader import fetch, load

SQL_DIR = Path(__file__).parent / "sql"

# 001 creates raw_requests, so it has to run before loading.
# Everything after it reads raw_requests, so it runs after loading.
SETUP_FILES = ["001_raw_schema.sql"]


def run_sql_files(conn, paths):
    for path in paths:
        print(f"Running {path.name}")
        conn.execute(path.read_text())
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Load Miami-Dade 311 data into Postgres.")
    parser.add_argument("--years", type=int, nargs="+", default=[],
                        help="Years to load, e.g. --years 2022 2023. Leave out to skip loading.")
    args = parser.parse_args()

    load_dotenv()
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        all_files = sorted(SQL_DIR.glob("*.sql"))
        run_sql_files(conn, [p for p in all_files if p.name in SETUP_FILES])

        for year in args.years:
            api_count = fetch.get_count(year)
            inserted = load.load_year(conn, year, fetch.fetch_year(year))
            db_count = conn.execute(
                "SELECT count(*) FROM raw_requests WHERE data_year = %s", (year,)
            ).fetchone()[0]

            status = "OK" if api_count == db_count == inserted else "MISMATCH"
            print(f"{year}: API = {api_count:,}  inserted = {inserted:,}  "
                  f"in Postgres = {db_count:,}  -> {status}")
            if status == "MISMATCH":
                raise SystemExit(f"Row counts don't match for {year}. Stopping.")

        run_sql_files(conn, [p for p in all_files if p.name not in SETUP_FILES])
        print_quality_results(conn)


def print_quality_results(conn):
    rows = conn.execute("""
        SELECT check_name, data_year, flagged_rows, out_of, pct
        FROM quality_results ORDER BY check_order, data_year
    """).fetchall()
    print("\nData quality checks:")
    for name, year, flagged, out_of, pct in rows:
        label = f"{name} ({year})" if year else name
        print(f"  {label:<62} {flagged:>9,} / {out_of:>9,}  {pct:>6}%")


if __name__ == "__main__":
    main()
