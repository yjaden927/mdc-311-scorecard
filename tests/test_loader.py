from datetime import datetime, timezone

import pytest

from loader import fetch, load


def test_epoch_ms_to_timestamp_is_utc():
    # 1672549250603 ms is the first 2023 request: 05:00:50 UTC = midnight in Miami.
    ts = load.epoch_ms_to_timestamp(1672549250603)
    assert ts == datetime(2023, 1, 1, 5, 0, 50, 603000, tzinfo=timezone.utc)


def test_epoch_ms_to_timestamp_keeps_none():
    assert load.epoch_ms_to_timestamp(None) is None


def make_attrs(**overrides):
    attrs = {name: None for name in load.API_FIELDS}
    attrs.update(ObjectId=1, ticket_id="23-1", goal_days="8.0",
                 ticket_created_date_time=1672549250603)
    attrs.update(overrides)
    return attrs


def test_to_row_adds_data_year_and_converts_dates():
    row = load.to_row(make_attrs(), data_year=2023)
    assert row[0] == 2023                      # data_year
    assert row[1] == 1                         # objectid
    created = row[load.COLUMNS.index("ticket_created_date_time")]
    assert created.year == 2023 and created.tzinfo is not None
    assert row[load.COLUMNS.index("goal_days")] == "8.0"   # stays text


def test_to_row_stops_on_unexpected_fields():
    attrs = make_attrs(surprise_field="x")
    with pytest.raises(ValueError, match="surprise_field"):
        load.to_row(attrs, data_year=2023)


def test_fetch_year_pages_until_count(monkeypatch, tmp_path):
    total = 25
    calls = []

    def fake_get_json(url, params):
        if url.endswith("FeatureServer/0"):
            return {"maxRecordCount": 10}
        if params.get("returnCountOnly") == "true":
            return {"count": total}
        calls.append((params["resultOffset"], params["resultRecordCount"]))
        start, size = params["resultOffset"], params["resultRecordCount"]
        ids = range(start + 1, min(start + size, total) + 1)
        return {"features": [{"attributes": {"ObjectId": i}} for i in ids]}

    monkeypatch.setattr(fetch, "get_json", fake_get_json)
    monkeypatch.setattr(fetch, "RAW_DIR", tmp_path)
    pages = list(fetch.fetch_year(2023))

    assert calls == [(0, 10), (10, 10), (20, 10)]
    assert sum(len(p) for p in pages) == total


def test_fetch_year_reuses_saved_pages(monkeypatch, tmp_path):
    total = 25
    page_calls = []

    def fake_get_json(url, params):
        if url.endswith("FeatureServer/0"):
            return {"maxRecordCount": 10}
        if params.get("returnCountOnly") == "true":
            return {"count": total}
        page_calls.append(params["resultOffset"])
        start, size = params["resultOffset"], params["resultRecordCount"]
        ids = range(start + 1, min(start + size, total) + 1)
        return {"features": [{"attributes": {"ObjectId": i}} for i in ids]}

    monkeypatch.setattr(fetch, "get_json", fake_get_json)
    monkeypatch.setattr(fetch, "RAW_DIR", tmp_path)

    first = list(fetch.fetch_year(2023))
    assert page_calls == [0, 10, 20]

    page_calls.clear()
    second = list(fetch.fetch_year(2023))
    assert page_calls == []          # every page came from disk
    assert second == first


def test_get_json_retries_then_succeeds(monkeypatch):
    attempts = {"n": 0}

    class FakeResponse:
        def __init__(self, body):
            self.body = body

        def raise_for_status(self):
            pass

        def json(self):
            return self.body

    def fake_get(url, params, timeout):
        attempts["n"] += 1
        if attempts["n"] < 3:
            # ArcGIS often returns HTTP 200 with an error body
            return FakeResponse({"error": {"code": 500, "message": "busy"}})
        return FakeResponse({"count": 5})

    monkeypatch.setattr(fetch.requests, "get", fake_get)
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None)

    assert fetch.get_json("http://x", {}) == {"count": 5}
    assert attempts["n"] == 3
