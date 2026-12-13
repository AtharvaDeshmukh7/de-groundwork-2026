"""Week 1 query rewritten as a SparkSQL job: SCD Type 2 history for actors (LAG + running SUM streaks)."""
from pyspark.sql import DataFrame, SparkSession

QUERY = """
WITH with_previous AS (
    SELECT actorid, actor, current_year, quality_class, is_active,
           LAG(quality_class) OVER (PARTITION BY actorid ORDER BY current_year) AS prev_quality_class,
           LAG(is_active)     OVER (PARTITION BY actorid ORDER BY current_year) AS prev_is_active
    FROM actors
),
indicators AS (
    SELECT *,
           CASE WHEN prev_quality_class IS NULL
                  OR quality_class <> prev_quality_class
                  OR is_active <> prev_is_active
                THEN 1 ELSE 0 END AS change_indicator
    FROM with_previous
),
streaks AS (
    SELECT *,
           SUM(change_indicator) OVER (PARTITION BY actorid ORDER BY current_year) AS streak_id
    FROM indicators
)
SELECT actorid, actor, quality_class, is_active,
       MIN(current_year) AS start_year,
       MAX(current_year) AS end_year
FROM streaks
GROUP BY actorid, actor, streak_id, quality_class, is_active
"""


def do_actors_scd_transformation(spark: SparkSession, actors: DataFrame) -> DataFrame:
    actors.createOrReplaceTempView("actors")
    return spark.sql(QUERY)
