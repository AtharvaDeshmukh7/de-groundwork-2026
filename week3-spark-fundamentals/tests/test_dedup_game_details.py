from collections import namedtuple

from chispa.dataframe_comparer import assert_df_equality

from jobs.dedup_game_details_job import do_dedup_transformation

GameDetail = namedtuple("GameDetail", "game_id team_id player_id pts")


def test_duplicates_are_removed(spark):
    source = spark.createDataFrame([
        GameDetail(1, 10, 100, 25),
        GameDetail(1, 10, 100, 25),   # exact duplicate
        GameDetail(1, 10, 101, 12),
        GameDetail(2, 20, 100, 30),
    ])
    expected = spark.createDataFrame([
        GameDetail(1, 10, 100, 25),
        GameDetail(1, 10, 101, 12),
        GameDetail(2, 20, 100, 30),
    ])
    actual = do_dedup_transformation(spark, source)
    assert_df_equality(actual, expected, ignore_row_order=True, ignore_nullable=True)
