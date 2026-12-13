"""
Week 3 - sortWithinPartitions experiment

Writes the same joined data set with different sortWithinPartitions orders and
compares output size. Parquet compresses better when equal values sit next to
each other (run-length / dictionary encoding), so sorting by LOW-cardinality
columns first (playlist_id, mapid) should give the smallest files.

Run after spark_fundamentals_job.py:
    spark-submit sort_within_partitions_experiment.py
"""
import os
from pyspark.sql import SparkSession

OUT = os.environ.get("SORT_OUT", "/tmp/week3_sort_experiment")

SORT_ORDERS = {
    "no_sort": [],
    "sort_match_id": ["match_id"],                      # high cardinality first
    "sort_player": ["player_gamertag"],                  # high cardinality
    "sort_mapid": ["mapid"],                             # low cardinality
    "sort_playlist_mapid": ["playlist_id", "mapid"],     # low -> low
    "sort_playlist_mapid_match": ["playlist_id", "mapid", "match_id"],
}


def dir_size_bytes(spark, path):
    """Total file size of a directory using the Hadoop FileSystem API (works locally and on S3/MinIO)."""
    jvm = spark._jvm
    conf = spark._jsc.hadoopConfiguration()
    p = jvm.org.apache.hadoop.fs.Path(path)
    fs = p.getFileSystem(conf)
    return fs.getContentSummary(p).getLength()


def main():
    spark = SparkSession.builder.appName("week3_sort_experiment").getOrCreate()
    df = spark.table("bootcamp.match_level_joined").repartition(16, "match_id")

    results = []
    for name, cols in SORT_ORDERS.items():
        path = f"{OUT}/{name}"
        out = df.sortWithinPartitions(*cols) if cols else df
        out.write.mode("overwrite").parquet(path)
        results.append((name, ", ".join(cols) or "-", dir_size_bytes(spark, path)))

    print(f"{'experiment':30} {'sort columns':35} {'size (KB)':>10}")
    for name, cols, size in sorted(results, key=lambda r: r[2]):
        print(f"{name:30} {cols:35} {size / 1024:>10.1f}")

    spark.stop()


if __name__ == "__main__":
    main()
