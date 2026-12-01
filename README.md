# Miami-Dade 311 Service Ops Scorecard

A monthly scorecard for Miami-Dade County 311 service requests, 2019–2023.

## Business question

Which request types and departments miss their service-level goals most often, how big is the backlog, and what one operational change would cut overdue requests the most?

## Data

Miami-Dade County 311 service requests, one dataset per year, from the county's open data portal (gis-mdc.opendata.arcgis.com).

### Load check

For each year I compared the API's count (`returnCountOnly=true`) with the rows that landed in `raw_requests`. Checked on Dec 1, 2026.

| Year | ArcGIS service | API count | Rows in Postgres | Match |
|---|---|---:|---:|---|
| 2019 | `data_311_2019` | 318,329 | 318,329 | yes |
| 2020 | `data_311_2020` | 335,538 | 335,538 | yes |
| 2021 | `data_311_2021` | 341,706 | 341,706 | yes |
| 2022 | `data_311_2022` | 333,836 | 333,836 | yes |
| 2023 | `data_311_2023` | 343,851 | 343,851 | yes |
| **Total** | | | **1,673,260** | |

Things I found while loading:
- `goal_days` is a number in the 2019 data but text in 2020–2023, so I store all years as text (like `"180.0"`) and convert later.
- Dates come back as UTC. Each year starts at midnight Miami time, so monthly numbers use `America/New_York`.

Limits I know about:
- The data stops in mid-2024 because the county moved 311 to a new system in August 2024, so I only use the full years 2019–2023.
- The county labels these datasets "beta."
- They mostly leave out requests handled by other cities (City of Miami, Coral Gables, etc.).

## Setup

You need Docker and Python 3.12+.

```bash
# 1. Start Postgres
docker compose up -d

# 2. Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Database connection
cp .env.example .env

# 4. Load data and build tables (one year, or several)
python run_pipeline.py --years 2023
```

## Project layout

- `loader/`: pulls data from the ArcGIS API and loads it into Postgres
- `sql/`: numbered SQL files, run in order by `run_pipeline.py`
- `tests/`: pytest tests
- `notebooks/`, `exports/`, `excel/`, `docs/`: analysis and deliverables (coming later)

## Next steps

- Repeat-request rate (same issue at the same address within N days)
