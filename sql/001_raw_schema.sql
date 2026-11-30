-- Raw 311 requests, one row per record from the ArcGIS API.
-- Values are kept as close to the API as possible. Cleaning happens in later SQL files.
--
-- Notes from checking the 2023 layer metadata:
--   * goal_days comes back as TEXT (e.g. '8.0', '0.125'), so it stays text here.
--   * zip_code comes back as a number (double), so it is stored as numeric.
--   * created_year_month is an integer like 20231 (Jan) or 202311 (Nov), not zero-padded.
--   * Dates come back as epoch milliseconds in UTC. The loader converts them to timestamptz.
--   * issue_description is in the API but not in the original field list; it is kept.
--   * objectid is the ArcGIS row id. It is only unique within one year's dataset.
--
-- No unique constraint on ticket_id on purpose: duplicates are counted in 003_quality_checks.sql.

CREATE TABLE IF NOT EXISTS raw_requests (
    data_year                      integer      NOT NULL,
    objectid                       integer      NOT NULL,
    ticket_id                      text,
    issue_type                     text,
    issue_description              text,
    case_owner                     text,
    case_owner_description         text,
    street_address                 text,
    city                           text,
    state                          text,
    zip_code                       numeric,
    neighborhood_district          text,
    created_year_month             integer,
    ticket_created_date_time       timestamptz,
    ticket__last_update_date_time  timestamptz,
    ticket_closed_date_time        timestamptz,
    ticket_status                  text,
    location_city                  text,
    sr_xcoordinate                 double precision,
    sr_ycoordinate                 double precision,
    latitude                       double precision,
    longitude                      double precision,
    method_received                text,
    sr_priority                    text,
    goal_days                      text,
    actual_completed_days          double precision,
    ticket_year                    integer,
    loaded_at                      timestamptz  NOT NULL DEFAULT now(),
    PRIMARY KEY (data_year, objectid)
);

CREATE INDEX IF NOT EXISTS raw_requests_ticket_id_idx ON raw_requests (ticket_id);
