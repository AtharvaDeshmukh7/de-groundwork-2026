-- Q4: Convert device_activity_datelist to a 32-bit integer (bit per day)
-- Bit set = active that day; most recent day = leftmost bit
WITH users AS (
    SELECT * FROM user_devices_cumulated WHERE date = DATE '2023-01-31'
),
series AS (
    SELECT generate_series(DATE '2023-01-01', DATE '2023-01-31', INTERVAL '1 day')::DATE AS series_date
),
place_holder AS (
    SELECT u.user_id, u.browser_type,
           CASE WHEN u.device_activity_datelist @> ARRAY[s.series_date]
                THEN CAST(POW(2, 31 - (u.date - s.series_date)) AS BIGINT)
                ELSE 0
           END AS bit_value
    FROM users u
    CROSS JOIN series s
)
SELECT user_id,
       browser_type,
       CAST(SUM(bit_value) AS BIGINT)::BIT(32)                        AS datelist_int,
       BIT_COUNT(CAST(SUM(bit_value) AS BIGINT)::BIT(32)) > 0         AS is_monthly_active,
       BIT_COUNT(CAST('11111110000000000000000000000000' AS BIT(32))
                 & CAST(SUM(bit_value) AS BIGINT)::BIT(32)) > 0       AS is_weekly_active
FROM place_holder
GROUP BY user_id, browser_type;
