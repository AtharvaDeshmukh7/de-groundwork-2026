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

## How to run
```bash
# from the 3-spark-fundamentals folder, with `docker compose up -d` running
docker exec spark-iceberg spark-submit /home/iceberg/notebooks/notebooks/spark_fundamentals_job.py

# unit tests (needs local Java + Spark)
pip install -r requirements.txt
python -m pytest

# independent pandas check
python verification/answer_key_pandas.py <folder containing the CSVs>
```

## Results

### Answers to the four questions
*Computed with pandas (`verification/answer_key_pandas.py`) over 24,025 matches, 151,761 player-match rows and 755,229 medal rows.*

| Question | Answer |
|---|---|
| Player with the most kills per game | **gimpinator14** – 109 kills, but from only 1 game. With a minimum of 10 games: **Stop Shooting** – 27.17 average over 23 games |
| Most played playlist | **f72e0ef0-7c4a-4307-af78-8e38dac3fdba** – 9,350 matches |
| Most played map | **Breakout Arena** – 8,587 matches |
| Map with the most Killing Spree medals | **Breakout Arena** – 6,744 medals (next: Alpine 5,393, Glacier 3,408) |

### Sort experiment
*Parquet (snappy) via pyarrow: the same 151,761 rows in 4 chunks, sorted inside each chunk (`verification/parquet_sort_experiment.py`).*

| Sort order | Size (KB) |
|---|---|
| `mapid` | 2,421.8 |
| `playlist_id, mapid` | 2,440.7 |
| unsorted | 2,450.5 |
| `match_id` | 2,451.1 |
| `player_gamertag` | 2,490.3 |

### Spark job output
The join-plan check and the Spark/Iceberg versions of both tables are in [`week3_results.md`](./week3_results.md), written by the job when it runs.

## What I noticed
- **The top "average kills" player is misleading.** The leader played one game, so the 109 is a single result, not an average. Requiring at least 10 games changes the answer, so the job reports both.
- **Inner joins shrink the counts.** Joining with `match_details` first leaves fewer matches than `matches.csv` holds (for example the top playlist drops from 9,350 to 7,657), but the winners stay the same.
- **Sort order barely moved the file size here.** The best order (`mapid`) was only about 1% smaller than unsorted. Parquet already dictionary-encodes low-cardinality columns, and the high-cardinality `match_id` UUID column makes up most of the file, so sorting by `mapid` can't shrink much. Sorting by `player_gamertag` came out *larger* than unsorted. Sorting pays off most when the sorted column is a large share of the data.

## Connection to my work
In my production AWS Glue pipeline, the biggest speed-up came from changing how data moves, not from rewriting logic: running partners in parallel and partitioning data on S3 so queries read only what they need. This week covered the Spark side of the same idea: broadcast small lookups, avoid shuffles on big joins, and lay data out so the engine does less work.
