# Week 1 – Dimensional Data Modeling

## What this week covers
Dimensional modeling is about designing tables that describe the *who* and *what* of the business (actors, users, providers) so they're easy to query and keep history correctly.

- **Cumulative tables:** each day or year's snapshot is built from the previous snapshot plus new data, so full history is carried forward without rescanning all raw data.
- **Complex types (structs and arrays):** related values (e.g. all films of an actor) are stored together in one row, which reduces joins and keeps data compact.
- **Slowly Changing Dimensions (SCD Type 2):** when an attribute changes, the old version is closed and a new version is opened with its own start and end dates, so you can always answer "what was true at that time?"

**Dataset:** `actor_films` (actor, film, year, votes, rating)

## Files
| File | What it does |
|---|---|
| `01_actors_ddl.sql` | Cumulative `actors` table: films as an array of structs, plus `quality_class` and `is_active` |
| `02_actors_cumulative_load.sql` | Builds the table year by year from the previous year's snapshot |
| `03_actors_history_scd_ddl.sql` | SCD Type 2 table tracking `quality_class` and `is_active` |
| `04_actors_scd_backfill.sql` | Builds the full history in one query by detecting changes and grouping unchanged periods |
| `05_actors_scd_incremental.sql` | Adds a new year to the SCD table: extends unchanged records, closes and opens changed ones, and inserts new actors |

## Connection to my work
In my healthcare provider data platform, we used **SCD Type 2 to track changes to provider records over time**, using the provider NPI as the business key. When a provider's attributes changed, the old record was closed with an end date and a new current record was opened. This kept a full audit history, which mattered for downstream reporting.

This week helped me revisit the same pattern from first principles, especially building history in a **single backfill query** versus loading it **incrementally**, and when each approach makes sense.
