-- Q2: Cumulative load – builds `actors` one year at a time
-- (yesterday's snapshot FULL OUTER JOIN today's data)
DO $$
DECLARE
    y INTEGER;
BEGIN
    FOR y IN SELECT DISTINCT year FROM actor_films ORDER BY year LOOP
        INSERT INTO actors
        WITH last_year AS (
            SELECT * FROM actors WHERE current_year = y - 1
        ),
        this_year AS (
            SELECT actorid,
                   actor,
                   year,
                   ARRAY_AGG(ROW(film, votes, rating, filmid)::film_struct) AS films,
                   AVG(rating) AS avg_rating
            FROM actor_films
            WHERE year = y
            GROUP BY actorid, actor, year
        )
        SELECT
            COALESCE(t.actorid, l.actorid),
            COALESCE(t.actor,   l.actor),
            COALESCE(l.films, ARRAY[]::film_struct[])
              || COALESCE(t.films, ARRAY[]::film_struct[]),
            CASE
                WHEN t.year IS NOT NULL THEN
                    (CASE WHEN t.avg_rating > 8 THEN 'star'
                          WHEN t.avg_rating > 7 THEN 'good'
                          WHEN t.avg_rating > 6 THEN 'average'
                          ELSE 'bad' END)::quality_class
                ELSE l.quality_class      -- inactive: keep last known class
            END,
            t.year IS NOT NULL,
            y
        FROM this_year t
        FULL OUTER JOIN last_year l ON t.actorid = l.actorid;
    END LOOP;
END $$;

-- Check: SELECT current_year, COUNT(*) FROM actors GROUP BY 1 ORDER BY 1;
