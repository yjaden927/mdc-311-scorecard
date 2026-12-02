-- clean_requests: one row per ticket, 2019-2023, with proper types.
-- Rebuilt from raw_requests every time the pipeline runs.
--
-- What changes from raw_requests:
--   * Only data_year 2019-2023.
--   * One row per ticket_id. If a ticket shows up more than once, keep the row
--     with the latest last-update time. (In the 2019-2023 load there are no
--     repeats, but the check stays in case a future load has some.)
--   * goal_days becomes a number (it's text in raw_requests because 2019 sends a number
--     and 2020-2023 send text).
--   * Dates get readable names. created_date / closed_date / created_month are in
--     Miami time, because that's how the county cuts days and years.
--   * days_to_close = close date minus create date in whole calendar days (Miami time).
--     Many close times are stamped at midnight (date only), so counting hours would
--     make a same-day close look like it happened before the ticket was opened.
--     This matches the county's own actual_completed_days on every row that has both.
--   * is_open: see the status mapping below.
--   * bad_close_date: the close date is on an earlier calendar day than the create
--     date. A date-only stamp can't cause that, so it's most likely a typo.
--     These rows stay in the table but are left out of duration KPIs.
--   * issue_description is dropped (empty in every year).
--   * created_year_month is dropped (not zero-padded, e.g. 20231); created_month replaces it.
--
-- ticket_status mapping (counts from the 2019-2023 load):
--   closed:     CLOSED (1,589,782), CANCEL (41,546), DUP (14,834), LIEN (1,985)
--   still open: LOCKED (22,386), WIP (1,548), OPEN (1,176), PENDNG (3)
-- The four "still open" statuses never have a close date. Every CLOSED, CANCEL and
-- LIEN row has one. 556 DUP rows don't (counted in 003_quality_checks.sql).

DROP TABLE IF EXISTS clean_requests;

CREATE TABLE clean_requests AS
WITH latest AS (
    -- DISTINCT ON keeps the first row per ticket_id in the ORDER BY order,
    -- so the most recently updated copy wins.
    SELECT DISTINCT ON (ticket_id) *
    FROM raw_requests
    WHERE data_year BETWEEN 2019 AND 2023
    ORDER BY ticket_id, ticket__last_update_date_time DESC NULLS LAST, data_year DESC, objectid DESC
),
typed AS (
    SELECT
        ticket_id,
        data_year,
        objectid,
        issue_type,
        case_owner,
        case_owner_description,
        street_address,
        city,
        state,
        zip_code::integer::text                                     AS zip_code,
        neighborhood_district,
        location_city,
        latitude,
        longitude,
        sr_xcoordinate,
        sr_ycoordinate,
        method_received,
        sr_priority,
        ticket_status,
        ticket_status IN ('LOCKED', 'WIP', 'OPEN', 'PENDNG')        AS is_open,
        ticket_created_date_time                                    AS created_at,
        ticket__last_update_date_time                               AS last_updated_at,
        ticket_closed_date_time                                     AS closed_at,
        (ticket_created_date_time AT TIME ZONE 'America/New_York')::date AS created_date,
        (ticket_closed_date_time  AT TIME ZONE 'America/New_York')::date AS closed_date,
        goal_days::numeric                                          AS goal_days,
        actual_completed_days::numeric                              AS actual_completed_days
    FROM latest
)
SELECT
    *,
    date_trunc('month', created_date)::date                         AS created_month,
    closed_date - created_date                                      AS days_to_close,
    (closed_at AT TIME ZONE 'America/New_York')::time = '00:00'     AS close_is_date_only,
    coalesce(closed_date < created_date, false)                     AS bad_close_date
FROM typed;

ALTER TABLE clean_requests ADD PRIMARY KEY (ticket_id);
CREATE INDEX clean_requests_created_month_idx ON clean_requests (created_month);
