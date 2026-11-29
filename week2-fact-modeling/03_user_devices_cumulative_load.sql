-- Q3: Cumulative load of device_activity_datelist (Jan 2023, day by day)
DO $$
DECLARE
    d DATE;
BEGIN
    FOR d IN SELECT generate_series(DATE '2023-01-01', DATE '2023-01-31', INTERVAL '1 day')::DATE LOOP
        INSERT INTO user_devices_cumulated
        WITH yesterday AS (
            SELECT * FROM user_devices_cumulated WHERE date = d - 1
        ),
        today AS (
            SELECT e.user_id::TEXT                    AS user_id,
                   dv.browser_type,
                   DATE(CAST(e.event_time AS TIMESTAMP)) AS date_active
            FROM events e
            JOIN devices dv ON e.device_id = dv.device_id
            WHERE DATE(CAST(e.event_time AS TIMESTAMP)) = d
              AND e.user_id IS NOT NULL
            GROUP BY 1, 2, 3
        )
        SELECT COALESCE(t.user_id, y.user_id),
               COALESCE(t.browser_type, y.browser_type),
               CASE WHEN y.device_activity_datelist IS NULL THEN ARRAY[t.date_active]
                    WHEN t.date_active IS NULL THEN y.device_activity_datelist
                    ELSE ARRAY[t.date_active] || y.device_activity_datelist
               END,
               d
        FROM today t
        FULL OUTER JOIN yesterday y
          ON t.user_id = y.user_id AND t.browser_type = y.browser_type;
    END LOOP;
END $$;
