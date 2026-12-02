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

### Data quality

`sql/002_clean_requests.sql` builds `clean_requests` (one row per ticket, proper types), and `sql/003_quality_checks.sql` counts every problem into `quality_results`. No rows get deleted. Problem rows are flagged or left out of the specific KPI they would break. Percentages are out of all 1,673,260 rows unless noted.

| Check | Rows | % | How I handle it |
|---|---:|---:|---|
| Duplicate ticket_id | 0 | 0.00% | None found. The clean table still keeps the latest-updated row if a repeat ever shows up. |
| Closed status but no close date | 556 | 0.03% | All are `DUP` tickets. They count as closed but have no days_to_close, so they're left out of duration KPIs. |
| Close before create, same day, close stamped at midnight | 34,863 | 2.08% | Not a real problem: the close only has a date, no time. Counting in calendar days makes these 0 days. |
| Close before create, same day, other close time | 730 | 0.04% | Also 0 calendar days, so I keep them. |
| Close before create, 1 calendar day earlier | 354 | 0.02% | Flagged `bad_close_date` (likely a typo) and left out of duration KPIs. |
| Close before create, 2+ calendar days earlier | 374 | 0.02% | Flagged `bad_close_date` and left out of duration KPIs. |
| actual_completed_days disagrees with the date math | 0 | 0.00% | The county's field is whole calendar days in Miami time, same as my days_to_close. |
| Has a close date but no actual_completed_days | 1,881 | 0.11% | I use my own days_to_close, so these still work. |
| Missing goal_days | 2,020 | 0.12% | Left out of the on-time rate. |
| Missing priority | 1,766 | 0.11% | Will show as "unknown" when I slice by priority. |
| Missing channel (method_received) | 1,766 | 0.11% | Will show as "unknown" in the channel mix. |

Closing statuses: `CLOSED`, `CANCEL`, `DUP` and `LIEN` count as closed. `LOCKED`, `WIP`, `OPEN` and `PENDNG` count as still open (`is_open`); those never have a close date.

**Date-only close stamps changed a lot over time.** This is the share of close times stamped at exactly midnight, out of rows with a close date:

| Year | Midnight close stamps | % |
|---|---:|---:|
| 2019 | 182,294 / 316,257 | 57.64% |
| 2020 | 205,627 / 332,125 | 61.91% |
| 2021 | 131,951 / 338,039 | 39.03% |
| 2022 | 18,518 / 328,030 | 5.65% |
| 2023 | 17,704 / 333,140 | 5.31% |

That's about 58% of 2019 closes down to about 5% in 2023, so I count days-to-close in whole calendar days. Even so, comparisons across years need care, because the way closes were recorded changed.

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

# Rebuild the clean table and quality checks without downloading again
python run_pipeline.py
```

## Project layout

- `loader/`: pulls data from the ArcGIS API and loads it into Postgres
- `sql/`: numbered SQL files, run in order by `run_pipeline.py`
- `tests/`: pytest tests
- `notebooks/`, `exports/`, `excel/`, `docs/`: analysis and deliverables (coming later)

## Next steps

- Repeat-request rate (same issue at the same address within N days)
