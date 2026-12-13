# Week 3 – Spark Fundamentals

## What this week covers
Spark splits data into partitions and processes them in parallel. Most Spark performance work comes down to one idea: **move less data across the network (avoid shuffles).**

- **Broadcast join:** a small table is copied to every executor, so the large table never has to shuffle for that join. Automatic broadcasting is turned off (`autoBroadcastJoinThreshold = -1`), so every broadcast in the job is deliberate. `medals` and `maps` are broadcast explicitly.
- **Bucket join:** the three large match tables are written as **Apache Iceberg** tables bucketed into 16 buckets on `match_id`. Matching buckets line up, so Spark can join them without a shuffle. The job checks the physical plan for an `Exchange` step to confirm it.
- **sortWithinPartitions:** the same data is written with different sort orders and the output sizes are compared.
- **Unit testing PySpark:** two SQL queries from Weeks 1–2 are rewritten as PySpark functions and tested with `pytest` and `chispa` on small fake datasets.

**Dataset:** Halo match data – `match_details`, `matches`, `medals_matches_players`, `medals`, `maps`

## Files
| File | What it does |
|---|---|
| `spark_fundamentals_job.py` | Main homework job: bucketed Iceberg tables, bucket + broadcast joins, the four questions, sort experiment. Writes `week3_results.md`. |
| `jobs/dedup_game_details_job.py` | Week 2 dedup query as a SparkSQL job |
| `jobs/actors_scd_job.py` | Week 1 SCD Type 2 query as a SparkSQL job |
| `tests/` | `pytest` + `chispa` tests with fake input and expected output for both jobs |
| `verification/answer_key_pandas.py` | Recomputes the four answers with pandas, as an independent check on the Spark output |
| `verification/parquet_sort_experiment.py` | Plain-Python (pyarrow) version of the sort experiment |

## Connection to my work
In my production AWS Glue pipeline, the biggest speed-up came from changing how data moves, not from rewriting logic: running partners in parallel and partitioning data on S3 so queries read only what they need. This week covered the Spark side of the same idea: broadcast small lookups, avoid shuffles on big joins, and lay data out so the engine does less work.
