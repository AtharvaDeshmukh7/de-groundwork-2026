-- Q8: Day-by-day incremental load into host_activity_reduced (Jan 1-3, 2023)
-- One row per host per month; arrays hold one value per day
-- Rerun: TRUNCATE host_activity_reduced; first
DO $$
DECLARE d DATE;
BEGIN
  FOR d IN SELECT generate_series(DATE '2023-01-01', DATE '2023-01-03', INTERVAL '1 day')::DATE LOOP
    INSERT INTO host_activity_reduced
    WITH daily AS (
        SELECT host, COUNT(1) AS hits, COUNT(DISTINCT user_id) AS visitors
        FROM events
        WHERE DATE(CAST(event_time AS TIMESTAMP)) = d
        GROUP BY host
    ),
    existing AS (
        SELECT * FROM host_activity_reduced WHERE month = DATE '2023-01-01'
    )
    SELECT DATE '2023-01-01',
           COALESCE(dl.host, e.host),
           -- host first seen mid-month: pad earlier days with 0
           COALESCE(e.hit_array, ARRAY_FILL(0::BIGINT, ARRAY[d - DATE '2023-01-01']))
             || ARRAY[COALESCE(dl.hits, 0)],
           COALESCE(e.unique_visitors, ARRAY_FILL(0::BIGINT, ARRAY[d - DATE '2023-01-01']))
             || ARRAY[COALESCE(dl.visitors, 0)]
    FROM daily dl
    FULL OUTER JOIN existing e ON dl.host = e.host
    ON CONFLICT (month, host)
    DO UPDATE SET hit_array       = EXCLUDED.hit_array,
                  unique_visitors = EXCLUDED.unique_visitors;
  END LOOP;
END $$;

-- Check: SELECT host, hit_array, unique_visitors FROM host_activity_reduced;
