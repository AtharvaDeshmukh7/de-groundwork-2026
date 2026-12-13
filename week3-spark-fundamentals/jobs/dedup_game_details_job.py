"""Week 2 query rewritten as a SparkSQL job: deduplicate game_details on its grain (game, team, player)."""
from pyspark.sql import DataFrame, SparkSession

QUERY = """
WITH deduped AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY game_id, team_id, player_id ORDER BY game_id) AS rn
    FROM game_details
)
SELECT game_id, team_id, player_id, pts
FROM deduped
WHERE rn = 1
"""


def do_dedup_transformation(spark: SparkSession, game_details: DataFrame) -> DataFrame:
    game_details.createOrReplaceTempView("game_details")
    return spark.sql(QUERY)
