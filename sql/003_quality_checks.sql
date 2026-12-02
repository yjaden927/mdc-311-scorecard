-- quality_results: one row per data-quality check, rebuilt every pipeline run.
-- Nothing is deleted here. Each check counts the rows it finds and shows them
-- as a % of the rows it looked at (out_of / out_of_means say what that base is).
-- data_year is NULL for checks that cover all of 2019-2023.

DROP TABLE IF EXISTS quality_results;

CREATE TABLE quality_results (
    check_order   integer,
    check_name    text,
    data_year     integer,
    flagged_rows  bigint,
    out_of        bigint,
    out_of_means  text,
    pct           numeric
);

INSERT INTO quality_results (check_order, check_name, data_year, flagged_rows, out_of, out_of_means)

-- 1. Duplicate ticket_id: extra copies that clean_requests drops (it keeps the latest update).
SELECT 1, 'Duplicate ticket_id (extra copies)', NULL::integer,
       count(*) - count(DISTINCT ticket_id), count(*), 'raw rows 2019-2023'
FROM raw_requests
WHERE data_year BETWEEN 2019 AND 2023

UNION ALL
-- 2. Status says closed, but there's no close date.
SELECT 2, 'Closed status with no close date', NULL,
       count(*) FILTER (WHERE NOT is_open AND closed_at IS NULL), count(*), 'all rows'
FROM clean_requests

UNION ALL
-- 3a-3d. Close time earlier than create time, split by how far off it is.
SELECT 3, 'Close before create: same day, close stamped at midnight', NULL,
       count(*) FILTER (WHERE closed_at < created_at AND days_to_close = 0 AND close_is_date_only),
       count(*), 'all rows'
FROM clean_requests

UNION ALL
SELECT 4, 'Close before create: same day, other close time', NULL,
       count(*) FILTER (WHERE closed_at < created_at AND days_to_close = 0 AND NOT close_is_date_only),
       count(*), 'all rows'
FROM clean_requests

UNION ALL
SELECT 5, 'Close before create: 1 calendar day earlier (flagged)', NULL,
       count(*) FILTER (WHERE days_to_close = -1), count(*), 'all rows'
FROM clean_requests

UNION ALL
SELECT 6, 'Close before create: 2+ calendar days earlier (flagged)', NULL,
       count(*) FILTER (WHERE days_to_close <= -2), count(*), 'all rows'
FROM clean_requests

UNION ALL
-- 4. The county's actual_completed_days vs. our days_to_close.
SELECT 7, 'actual_completed_days disagrees with date math', NULL,
       count(*) FILTER (WHERE actual_completed_days <> days_to_close), count(*), 'all rows'
FROM clean_requests

UNION ALL
SELECT 8, 'Has a close date but no actual_completed_days', NULL,
       count(*) FILTER (WHERE closed_at IS NOT NULL AND actual_completed_days IS NULL),
       count(*), 'all rows'
FROM clean_requests

UNION ALL
-- 5. Missing goal_days: these can't get an on-time result.
SELECT 9, 'Missing goal_days', NULL,
       count(*) FILTER (WHERE goal_days IS NULL), count(*), 'all rows'
FROM clean_requests

UNION ALL
-- 6. Missing priority or channel.
SELECT 10, 'Missing sr_priority', NULL,
       count(*) FILTER (WHERE sr_priority IS NULL), count(*), 'all rows'
FROM clean_requests

UNION ALL
SELECT 11, 'Missing method_received (channel)', NULL,
       count(*) FILTER (WHERE method_received IS NULL), count(*), 'all rows'
FROM clean_requests

UNION ALL
-- 7. Close time stamped at exactly midnight Miami time (date only, no real time), by year.
SELECT 12, 'Close stamped at midnight (date only)', data_year,
       count(*) FILTER (WHERE close_is_date_only), count(closed_at), 'rows with a close date'
FROM clean_requests
GROUP BY data_year;

UPDATE quality_results
SET pct = round(100.0 * flagged_rows / nullif(out_of, 0), 2);
