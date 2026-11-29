-- Q5: Incremental SCD load – combine 2020 SCD with 2021 snapshot
CREATE TYPE scd_type AS (
    quality_class quality_class,
    is_active     BOOLEAN,
    start_year    INTEGER,
    end_year      INTEGER
);

INSERT INTO actors_history_scd
WITH last_year_scd AS (          -- open (latest) records
    SELECT * FROM actors_history_scd
    WHERE current_year = 2020 AND end_year = 2020
),
historical_scd AS (              -- closed records, carried as-is
    SELECT actorid, actor, quality_class, is_active, start_year, end_year
    FROM actors_history_scd
    WHERE current_year = 2020 AND end_year < 2020
),
this_year AS (
    SELECT * FROM actors WHERE current_year = 2021
),
unchanged AS (                   -- same values -> extend end_year
    SELECT t.actorid, t.actor, t.quality_class, t.is_active,
           l.start_year, t.current_year AS end_year
    FROM this_year t
    JOIN last_year_scd l ON t.actorid = l.actorid
    WHERE t.quality_class = l.quality_class
      AND t.is_active     = l.is_active
),
changed AS (                     -- values changed -> close old, open new
    SELECT t.actorid, t.actor,
           UNNEST(ARRAY[
               ROW(l.quality_class, l.is_active, l.start_year, l.end_year)::scd_type,
               ROW(t.quality_class, t.is_active, t.current_year, t.current_year)::scd_type
           ]) AS rec
    FROM this_year t
    JOIN last_year_scd l ON t.actorid = l.actorid
    WHERE t.quality_class IS DISTINCT FROM l.quality_class
       OR t.is_active     IS DISTINCT FROM l.is_active
),
unnested_changed AS (
    SELECT actorid, actor,
           (rec).quality_class, (rec).is_active, (rec).start_year, (rec).end_year
    FROM changed
),
new_records AS (                 -- brand-new actors
    SELECT t.actorid, t.actor, t.quality_class, t.is_active,
           t.current_year AS start_year, t.current_year AS end_year
    FROM this_year t
    LEFT JOIN last_year_scd l ON t.actorid = l.actorid
    WHERE l.actorid IS NULL
)
SELECT a.*, 2021 AS current_year
FROM (
    SELECT * FROM historical_scd
    UNION ALL SELECT * FROM unchanged
    UNION ALL SELECT * FROM unnested_changed
    UNION ALL SELECT * FROM new_records
) a;
