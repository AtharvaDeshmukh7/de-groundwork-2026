-- Q6: Incremental load of host_activity_datelist
-- Loads day by day (Jan 1-3, 2023): yesterday's snapshot FULL OUTER JOIN today's events
-- Rerun: TRUNCATE hosts_cumulated; first
DO $$
DECLARE d DATE;
BEGIN
  FOR d IN SELECT generate_series(DATE '2023-01-01', DATE '2023-01-03', INTERVAL '1 day')::DATE LOOP
    INSERT INTO hosts_cumulated
    WITH yesterday AS (
        SELECT * FROM hosts_cumulated WHERE date = d - 1
    ),
    today AS (
        SELECT host, DATE(CAST(event_time AS TIMESTAMP)) AS date_active
        FROM events
        WHERE DATE(CAST(event_time AS TIMESTAMP)) = d
        GROUP BY host, DATE(CAST(event_time AS TIMESTAMP))
    )
    SELECT COALESCE(t.host, y.host),
           CASE WHEN y.host_activity_datelist IS NULL THEN ARRAY[t.date_active]
                WHEN t.date_active IS NULL THEN y.host_activity_datelist
                ELSE ARRAY[t.date_active] || y.host_activity_datelist
           END,
           d
    FROM today t
    FULL OUTER JOIN yesterday y ON t.host = y.host;
  END LOOP;
END $$;

-- Check: SELECT * FROM hosts_cumulated WHERE date = '2023-01-03';
