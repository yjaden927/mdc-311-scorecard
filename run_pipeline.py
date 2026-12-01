"""Run the whole pipeline: create tables, load years from the API, check counts.

Usage:
    python run_pipeline.py --years 2023
    python run_pipeline.py --years 2019 2020 2021 2022 2023
"""

import argparse
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from loader import fetch, load

SQL_DIR = Path(__file__).parent / "sql"


def run_sql_files(conn):
    for path in sorted(SQL_DIR.glob("*.sql")):
        print(f"Running {path.name}")
        conn.execute(path.read_text())
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Load Miami-Dade 311 data into Postgres.")
    parser.add_argument("--years", type=int, nargs="+", required=True,
                        help="Years to load, e.g. --years 2022 2023")
    args = parser.parse_args()

    load_dotenv()
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        run_sql_files(conn)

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


if __name__ == "__main__":
    main()
