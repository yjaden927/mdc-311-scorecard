"""Tests for turning API records into database rows (loader/load.py)."""

import json
from datetime import datetime, timezone
from pathlib import Path

from loader import load

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "sample_page.json").read_text())


def col(row, name):
    return row[load.COLUMNS.index(name)]


# --- epoch-ms date conversion ---

def test_epoch_ms_start_of_1970():
    assert load.epoch_ms_to_timestamp(0) == datetime(1970, 1, 1, tzinfo=timezone.utc)


def test_epoch_ms_keeps_milliseconds():
    ts = load.epoch_ms_to_timestamp(1546332888155)
    assert ts == datetime(2019, 1, 1, 8, 54, 48, 155000, tzinfo=timezone.utc)


def test_epoch_ms_new_year_utc_is_still_old_year_in_miami():
    # 2023-01-01 03:00 UTC is 2022-12-31 22:00 in Miami (UTC-5 in winter).
    ts = load.epoch_ms_to_timestamp(1672542000000)
    assert ts.year == 2023
    assert ts.astimezone(load.MIAMI).year == 2022


# --- nulls ---

def test_null_dates_stay_null():
    assert load.epoch_ms_to_timestamp(None) is None


def test_open_ticket_has_null_close_date():
    open_ticket = FIXTURE["2023"][2]
    assert open_ticket["ticket_closed_date_time"] is None
    row = load.to_row(open_ticket, 2023)
    assert col(row, "ticket_closed_date_time") is None
    assert col(row, "ticket_created_date_time") is not None


def test_null_goal_days_stays_null():
    record = dict(FIXTURE["2023"][0], goal_days=None)
    assert col(load.to_row(record, 2023), "goal_days") is None


def test_missing_field_becomes_null():
    record = dict(FIXTURE["2023"][0])
    del record["issue_description"]
    assert col(load.to_row(record, 2023), "issue_description") is None


# --- goal_days: number in 2019, text in 2020-2023 ---

def test_goal_days_number_is_stored_like_the_text_years():
    assert load.normalize_goal_days(180) == "180.0"
    assert load.normalize_goal_days(0.125) == "0.125"
    assert load.normalize_goal_days("8.0") == "8.0"
    assert load.normalize_goal_days(None) is None


# --- small fixture page ---

def test_fixture_page_parses_every_row():
    for year in ("2019", "2023"):
        rows = [load.to_row(r, int(year)) for r in FIXTURE[year]]
        assert len(rows) == len(FIXTURE[year])
        for row in rows:
            assert len(row) == len(load.COLUMNS)
            assert col(row, "data_year") == int(year)
            assert isinstance(col(row, "ticket_created_date_time"), datetime)
            assert isinstance(col(row, "goal_days"), str)


def test_fixture_values_come_through_unchanged():
    row = load.to_row(FIXTURE["2023"][0], 2023)
    assert col(row, "ticket_id") == "23-10000374"
    assert col(row, "objectid") == 1
    assert col(row, "goal_days") == "8.0"
    assert col(row, "ticket_closed_date_time") == datetime(
        2023, 1, 13, 21, 25, 43, tzinfo=timezone.utc)


def test_2019_and_2023_goal_days_look_the_same():
    g2019 = col(load.to_row(FIXTURE["2019"][0], 2019), "goal_days")
    g2023 = col(load.to_row(FIXTURE["2023"][1], 2023), "goal_days")
    assert g2019 == g2023 == "180.0"
