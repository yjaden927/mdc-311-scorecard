"""Insert fetched 311 records into the raw_requests table."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

# The county cuts each year at midnight Miami time, so monthly numbers use this.
MIAMI = ZoneInfo("America/New_York")

# Field names exactly as the ArcGIS API returns them (checked on the 2023 layer).
API_FIELDS = [
    "ObjectId", "ticket_id", "issue_type", "issue_description", "case_owner",
    "case_owner_description", "street_address", "city", "state", "zip_code",
    "neighborhood_district", "created_year_month", "ticket_created_date_time",
    "ticket__last_update_date_time", "ticket_closed_date_time", "ticket_status",
    "location_city", "sr_xcoordinate", "sr_ycoordinate", "latitude", "longitude",
    "method_received", "sr_priority", "goal_days", "actual_completed_days",
    "ticket_year",
]

DATE_FIELDS = {
    "ticket_created_date_time",
    "ticket__last_update_date_time",
    "ticket_closed_date_time",
}

# Postgres columns, in the same order as the values in to_row().
COLUMNS = ["data_year"] + [name.lower() for name in API_FIELDS]


def epoch_ms_to_timestamp(value):
    """The API sends dates as milliseconds since 1970 in UTC."""
    if value is None:
        return None
    return datetime.fromtimestamp(value / 1000, tz=timezone.utc)


def normalize_goal_days(value):
    """goal_days is a number in 2019 (180) but text in 2020-2023 ("180.0").

    Store every year the same way, as text like "180.0".
    """
    if value is None or isinstance(value, str):
        return value
    return str(float(value))


def to_row(attrs, data_year):
    unexpected = set(attrs) - set(API_FIELDS)
    if unexpected:
        # Field names may differ by year. Stop instead of silently dropping data.
        raise ValueError(f"{data_year}: unexpected fields from API: {sorted(unexpected)}")

    values = []
    for name in API_FIELDS:
        value = attrs.get(name)
        if name in DATE_FIELDS:
            value = epoch_ms_to_timestamp(value)
        elif name == "goal_days":
            value = normalize_goal_days(value)
        values.append(value)
    return [data_year] + values


def load_year(conn, year, pages):
    """Replace one year's rows in raw_requests. Returns the number of rows inserted.

    Runs in one transaction: if any page fails, nothing for that year is saved.
    """
    rows_inserted = 0
    with conn.transaction():
        conn.execute("DELETE FROM raw_requests WHERE data_year = %s", (year,))
        with conn.cursor() as cur:
            with cur.copy(f"COPY raw_requests ({', '.join(COLUMNS)}) FROM STDIN") as copy:
                for page in pages:
                    for attrs in page:
                        copy.write_row(to_row(attrs, year))
                        rows_inserted += 1
    return rows_inserted
