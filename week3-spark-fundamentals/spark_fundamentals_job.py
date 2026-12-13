"""
Week 3 - Spark Fundamentals homework (runs in the bootcamp spark-iceberg container)

1. Disable automatic broadcast joins
2. Explicitly broadcast-join the small tables: medals and maps
3. Bucket-join match_details, matches and medals_matches_players on match_id with 16 buckets
   (Iceberg tables PARTITIONED BY bucket(16, match_id), joined as a storage-partitioned join)
4. Answer the four homework questions
5. sortWithinPartitions experiment: compare output size for different sort orders

Run from PowerShell on your laptop:
    docker exec spark-iceberg spark-submit /home/iceberg/notebooks/notebooks/spark_fundamentals_job.py

Everything printed is also saved to week3_results.md next to this file.
"""
import os
import traceback
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

DATA_PATH = os.environ.get("DATA_PATH", "/home/iceberg/data")
RESULTS_PATH = os.environ.get("RESULTS_PATH", "/home/iceberg/notebooks/notebooks/week3_results.md")
CATALOG = os.environ.get("CATALOG", "demo")
DB = f"{CATALOG}.bootcamp"
NUM_BUCKETS = 16
MIN_GAMES = 10   # minimum games for the "fair" version of question 1

lines = []


def log(text=""):
    print(text, flush=True)
    lines.append(text)


def save_results():
    with open(RESULTS_PATH, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\n>>> Results saved to {RESULTS_PATH}", flush=True)


def fmt(v):
    if v is None:
        return ""
    return f"{v:.2f}" if isinstance(v, float) else str(v)


def md_table(df, n=5):
    cols = df.columns
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.limit(n).collect():
        out.append("| " + " | ".join(fmt(r[c]) for c in cols) + " |")
    return "\n".join(out)


def require(df, cols, name):
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise ValueError(f"{name}.csv is missing columns {missing}. Available: {df.columns}")


def get_spark():
    spark = (
        SparkSession.builder.appName("week3_spark_fundamentals")
        .config("spark.sql.sources.v2.bucketing.enabled", "true")
        .config("spark.sql.iceberg.planning.preserve-data-grouping", "true")
        .config("spark.sql.sources.v2.bucketing.pushPartValues.enabled", "true")
        .config("spark.sql.requireAllClusterKeysForCoPartition", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")   # 1. no automatic broadcasts
    return spark


def read_csv(spark, name):
    return spark.read.option("header", "true").option("inferSchema", "true").csv(f"{DATA_PATH}/{name}.csv")


def create_bucketed(spark, name, df):
    """Create an Iceberg table bucketed into 16 buckets on match_id and load df into it."""
    full = f"{DB}.{name}"
    spark.sql(f"DROP TABLE IF EXISTS {full}")
    cols = ", ".join(f"{f.name} {f.dataType.simpleString()}" for f in df.schema.fields)
    spark.sql(f"""
        CREATE TABLE {full} ({cols})
        USING iceberg
        PARTITIONED BY (bucket({NUM_BUCKETS}, match_id))
        TBLPROPERTIES ('write.distribution-mode' = 'hash')
    """)
    df.writeTo(full).append()
    return spark.table(full)


def table_size(spark, full):
    row = spark.sql(f"SELECT SUM(file_size_in_bytes) AS bytes, COUNT(1) AS files FROM {full}.files").collect()[0]
    return row["bytes"] or 0, row["files"] or 0


def main():
    spark = get_spark()
    log("# Week 3 - Spark Fundamentals: Results")
    log(f"\nCatalog in use: `{CATALOG}`")

    match_details = read_csv(spark, "match_details")
    matches = read_csv(spark, "matches")
    mmp = read_csv(spark, "medals_matches_players")
    medals = read_csv(spark, "medals")
    maps = read_csv(spark, "maps")

    require(match_details, ["match_id", "player_gamertag", "player_total_kills"], "match_details")
    require(matches, ["match_id", "mapid", "playlist_id"], "matches")
    require(mmp, ["match_id", "player_gamertag", "medal_id", "count"], "medals_matches_players")
    require(medals, ["medal_id", "name"], "medals")
    require(maps, ["mapid", "name"], "maps")
    log("\nStep 1/5: CSVs loaded, columns checked")

    spark.sql(f"CREATE NAMESPACE IF NOT EXISTS {DB}")
    md = create_bucketed(spark, "match_details_bucketed",
                         match_details.select("match_id", "player_gamertag", "player_total_kills"))
    m = create_bucketed(spark, "matches_bucketed", matches.select("match_id", "mapid", "playlist_id"))
    mp = create_bucketed(spark, "medals_matches_players_bucketed",
                         mmp.select("match_id", "player_gamertag", "medal_id", "count"))
    log(f"Step 2/5: 3 Iceberg tables written, bucketed into {NUM_BUCKETS} buckets on match_id")

    match_level = md.join(m, "match_id")
    plan = match_level._jdf.queryExecution().executedPlan().toString()
    shuffled = "Exchange hashpartitioning" in plan
    log("\n## Bucket join check")
    log(f"Shuffle (Exchange) before the join: **{'YES' if shuffled else 'NO - the bucket join avoided the shuffle'}**")
    log("\n```\n" + plan.strip() + "\n```")

    maps_small = maps.select("mapid", F.col("name").alias("map_name"))
    medals_small = medals.select("medal_id", F.col("name").alias("medal_name"))
    match_level = match_level.join(F.broadcast(maps_small), "mapid", "left")          # 2. explicit broadcast
    medal_level = (mp.join(m, "match_id")
                   .join(F.broadcast(medals_small), "medal_id")                        # 2. explicit broadcast
                   .join(F.broadcast(maps_small), "mapid", "left"))
    log("Step 3/5: joins built (bucket join on match_id, explicit broadcast joins on maps and medals)")

    log("\n## Answers")
    avg_kills = (md.groupBy("player_gamertag")
                 .agg(F.avg("player_total_kills").alias("avg_kills_per_game"),
                      F.countDistinct("match_id").alias("games_played")))
    log("\n### 1a. Highest average kills per game (any number of games)\n"
        + md_table(avg_kills.orderBy(F.desc("avg_kills_per_game"))))
    log(f"\n### 1b. Highest average kills per game ({MIN_GAMES}+ games)\n"
        + md_table(avg_kills.filter(F.col("games_played") >= MIN_GAMES).orderBy(F.desc("avg_kills_per_game"))))

    top_playlist = (m.groupBy("playlist_id").agg(F.countDistinct("match_id").alias("matches_played"))
                    .orderBy(F.desc("matches_played")))
    log("\n### 2. Most played playlist\n" + md_table(top_playlist))

    top_map = (match_level.groupBy("mapid", "map_name")
               .agg(F.countDistinct("match_id").alias("matches_played")).orderBy(F.desc("matches_played")))
    log("\n### 3. Most played map\n" + md_table(top_map))

    spree = (medal_level.filter(F.col("medal_name") == "Killing Spree").groupBy("mapid", "map_name")
             .agg(F.sum("count").alias("killing_spree_medals")).orderBy(F.desc("killing_spree_medals")))
    if spree.limit(1).count() == 0:
        names = [r["name"] for r in medals.filter(F.lower("name").contains("spree")).select("name").collect()]
        log(f"\n### 4. Killing Spree map\nNo medal named exactly 'Killing Spree'. Names containing 'spree': {names}")
    else:
        log("\n### 4. Map with the most Killing Spree medals\n" + md_table(spree))
    log("\nStep 4/5: questions answered")

    data = (md.join(m, "match_id")
            .select("match_id", "playlist_id", "mapid", "player_gamertag", "player_total_kills")
            .repartition(4))
    orders = {
        "unsorted": [],
        "sorted_match_id": ["match_id"],
        "sorted_player": ["player_gamertag"],
        "sorted_mapid": ["mapid"],
        "sorted_playlist_mapid": ["playlist_id", "mapid"],
    }
    results = []
    for name, cols in orders.items():
        full = f"{DB}.sort_{name}"
        out = data.sortWithinPartitions(*cols) if cols else data
        out.writeTo(full).using("iceberg").createOrReplace()
        size, files = table_size(spark, full)
        results.append((name, ", ".join(cols) or "-", size, files))
    results.sort(key=lambda r: r[2])
    log("\n## sortWithinPartitions experiment (smallest first)")
    log("| table | sort columns | size (KB) | files |\n|---|---|---|---|")
    for name, cols, size, files in results:
        log(f"| {name} | {cols} | {size / 1024:.1f} | {files} |")
    log("\nStep 5/5: done")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log("\n## FAILED\n```\n" + traceback.format_exc() + "\n```")
        raise
    finally:
        save_results()
