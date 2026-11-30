# Miami-Dade 311 Service Ops Scorecard

A monthly scorecard for Miami-Dade County 311 service requests, 2019–2023.

## Business question

Which request types and departments miss their service-level goals most often, how big is the backlog, and what one operational change would cut overdue requests the most?

## Data

Miami-Dade County 311 service requests, one dataset per year, from the county's open data portal (gis-mdc.opendata.arcgis.com).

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
