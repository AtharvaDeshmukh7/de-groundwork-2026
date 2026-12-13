from collections import namedtuple

from chispa.dataframe_comparer import assert_df_equality

from jobs.actors_scd_job import do_actors_scd_transformation

Actor = namedtuple("Actor", "actorid actor current_year quality_class is_active")
ActorScd = namedtuple("ActorScd", "actorid actor quality_class is_active start_year end_year")


def test_scd_groups_unchanged_years_and_splits_on_change(spark):
    source = spark.createDataFrame([
        Actor("a1", "Actor One", 2000, "good", True),
        Actor("a1", "Actor One", 2001, "good", True),    # unchanged -> same streak
        Actor("a1", "Actor One", 2002, "star", True),    # quality changed -> new streak
        Actor("a1", "Actor One", 2003, "star", False),   # activity changed -> new streak
        Actor("a2", "Actor Two", 2001, "bad", True),
    ])
    expected = spark.createDataFrame([
        ActorScd("a1", "Actor One", "good", True, 2000, 2001),
        ActorScd("a1", "Actor One", "star", True, 2002, 2002),
        ActorScd("a1", "Actor One", "star", False, 2003, 2003),
        ActorScd("a2", "Actor Two", "bad", True, 2001, 2001),
    ])
    actual = do_actors_scd_transformation(spark, source)
    assert_df_equality(actual, expected, ignore_row_order=True, ignore_nullable=True)
