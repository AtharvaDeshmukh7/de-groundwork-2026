# Week 2 – Fact Data Modeling.

## What this week covers
Fact tables record *events*: things that happened, such as a game played, a page visited, or a claim processed. They are usually the largest tables, so getting them right matters for cost and performance.

- **Grain:** the most important design decision. It defines what one row represents. Deduplication, joins and aggregations all depend on it.
- **Deduplication:** removing repeated events on the fact's grain so metrics aren't counted twice.
- **Cumulative datelists:** storing the dates a user or host was active as an array, built day by day from the previous day's snapshot.
- **Datelist as bits:** converting activity into a 32-bit integer (one bit per day), so "active in the last 7 or 30 days?" becomes a fast bit operation.
- **Reduced facts:** one row per entity per month, with an array holding one value per day, instead of one row per day. That means far fewer rows and much faster long-range analysis.

**Datasets:** `game_details`, `events`, `devices`

## Files
| File | What it does |
|---|---|
| `01_dedup_game_details.sql` | Removes duplicates on the grain (game, team, player) using `ROW_NUMBER` |
| `02_user_devices_cumulated_ddl.sql` | Table of active dates per user per browser type |
| `03_user_devices_cumulative_load.sql` | Loads the datelist day by day for January 2023 |
| `04_datelist_int.sql` | Converts the datelist to a 32-bit integer, with monthly and weekly active flags |
| `05_hosts_cumulated_ddl.sql` | Table of active dates per host |
| `06_hosts_cumulated_incremental.sql` | Incremental day-by-day load of host activity |
| `07_host_activity_reduced_ddl.sql` | Monthly reduced fact: daily hits and unique visitors stored as arrays |
| `08_host_activity_reduced_load.sql` | Loads the reduced fact day by day with an upsert |

## Connection to my work
In my healthcare data pipeline, the Gold layer held fact-style data used for downstream reporting. Defining the grain correctly and **deduplicating on the business key before loading** was essential to avoid double counting when upstream sources resent or overlapped records.

This week went beyond that with **datelists, bit-based activity tracking and reduced facts**, which are techniques for keeping large event tables small and fast to query over long time ranges.
