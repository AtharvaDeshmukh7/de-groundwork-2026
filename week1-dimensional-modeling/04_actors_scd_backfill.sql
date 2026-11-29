-- Q4: Backfill the whole SCD history in ONE query (up to 2020)
-- Pattern: LAG -> change indicator -> running SUM = streak id -> group streaks
INSERT INTO actors_history_scd
WITH with_previous AS (
    SELECT actorid, actor, current_year, quality_class, is_active,
           LAG(quality_class) OVER (PARTITION BY actorid ORDER BY current_year) AS prev_quality_class,
           LAG(is_active)     OVER (PARTITION BY actorid ORDER BY current_year) AS prev_is_active
    FROM actors
    WHERE current_year <= 2020
),
indicators AS (
    SELECT *,
           CASE WHEN quality_class IS DISTINCT FROM prev_quality_class
                  OR is_active     IS DISTINCT FROM prev_is_active
                THEN 1 ELSE 0 END AS change_indicator
    FROM with_previous
),
streaks AS (
    SELECT *,
           SUM(change_indicator) OVER (PARTITION BY actorid ORDER BY current_year) AS streak_id
    FROM indicators
)
SELECT actorid,
       actor,
       quality_class,
       is_active,
       MIN(current_year) AS start_year,
       MAX(current_year) AS end_year,
       2020              AS current_year
FROM streaks
GROUP BY actorid, actor, streak_id, quality_class, is_active
ORDER BY actorid, start_year;
