"""Download one year of Miami-Dade 311 requests from the ArcGIS REST API."""

import json
import time
from pathlib import Path

import requests

RAW_DIR = Path(__file__).parent.parent / "data" / "raw"

BASE_URL = "https://services.arcgis.com/8Pc9XBTAsYuxx9Ny/arcgis/rest/services"

# Each year is its own ArcGIS service. Only years checked with a
# returnCountOnly query go in here. Add the others after checking them.
SERVICE_NAMES = {
    2019: "data_311_2019",  # verified: count = 318,329
    2020: "data_311_2020",  # verified: count = 335,538
    2021: "data_311_2021",  # verified: count = 341,706
    2022: "data_311_2022",  # verified: count = 333,836
    2023: "data_311_2023",  # verified: count = 343,851
}

# Waits are 1, 2, 4, 8, 16, 32, 60s, so a run can survive about 2 minutes
# of network trouble. (5 retries / 15s was not enough: a DNS blip killed a run.)
MAX_RETRIES = 8
MAX_WAIT_SECONDS = 60


def layer_url(year):
    if year not in SERVICE_NAMES:
        raise ValueError(
            f"No verified service URL for {year}. Check it with a returnCountOnly "
            f"query and add it to SERVICE_NAMES in loader/fetch.py first."
        )
    return f"{BASE_URL}/{SERVICE_NAMES[year]}/FeatureServer/0"


def get_json(url, params):
    """GET a URL and return JSON, retrying with backoff (1s, 2s, 4s, ...)."""
    params = {**params, "f": "json"}
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.get(url, params=params, timeout=60)
            resp.raise_for_status()
            body = resp.json()
            # ArcGIS can return HTTP 200 with an error inside the body.
            if "error" in body:
                raise RuntimeError(f"ArcGIS error: {body['error']}")
            return body
        except (requests.RequestException, RuntimeError, ValueError) as err:
            if attempt == MAX_RETRIES - 1:
                raise
            wait = min(2 ** attempt, MAX_WAIT_SECONDS)
            print(f"  request failed ({err}); retrying in {wait}s")
            time.sleep(wait)


def get_count(year):
    body = get_json(f"{layer_url(year)}/query", {"where": "1=1", "returnCountOnly": "true"})
    return body["count"]


def get_max_record_count(year):
    return get_json(layer_url(year), {})["maxRecordCount"]


def fetch_year(year):
    """Yield pages of records (lists of attribute dicts) for one year."""
    total = get_count(year)
    page_size = get_max_record_count(year)
    print(f"{year}: API count = {total:,}, page size = {page_size}")

    # Each page is saved to data/raw/<year>/ so a failed run can pick up
    # where it left off instead of downloading everything again.
    year_dir = Path(RAW_DIR) / str(year)
    year_dir.mkdir(parents=True, exist_ok=True)

    offset = 0
    while offset < total:
        page_file = year_dir / f"offset_{offset:07d}_size_{page_size}.json"
        if page_file.exists():
            page = json.loads(page_file.read_text())
        else:
            body = get_json(f"{layer_url(year)}/query", {
                "where": "1=1",
                "outFields": "*",
                "orderByFields": "ObjectId",   # stable order so pages don't overlap
                "resultOffset": offset,
                "resultRecordCount": page_size,
            })
            page = [feature["attributes"] for feature in body["features"]]
            page_file.write_text(json.dumps(page))
        if not page:
            break
        yield page
        offset += len(page)
        if offset % 50_000 < len(page):
            print(f"  fetched {offset:,} / {total:,}")
