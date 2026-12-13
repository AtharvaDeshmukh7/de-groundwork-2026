-- Query 1: State change tracking for players
--   entering the league        -> New
--   leaving the league         -> Retired
--   staying in the league      -> Continued Playing
--   coming out of retirement   -> Returned from Retirement
--   staying out of the league  -> Stayed Retired
--
-- How it works
--   1. A player is active in a season if player_seasons has a row for them.
--   2. Build one row per player per season, from the first season they played to the last season in the data
--      (so that seasons with no row show up as inactive).
--   3. Compare each season with the previous one using LAG, and label the change.
-- It uses only player_seasons, so it gives the same result as reading the Week 1 players table.

WITH first_seen AS (
    SELECT player_name, MIN(season) AS first_season
    FROM player_seasons
    GROUP BY player_name
),
all_seasons AS (
    SELECT DISTINCT season FROM player_seasons
),
player_grid AS (
    SELECT f.player_name, s.season AS current_season
    FROM first_seen f
    JOIN all_seasons s ON s.season >= f.first_season
),
played AS (
    SELECT DISTINCT player_name, season FROM player_seasons
),
flagged AS (
    SELECT g.player_name,
           g.current_season,
           (p.player_name IS NOT NULL) AS is_active
    FROM player_grid g
    LEFT JOIN played p
           ON p.player_name = g.player_name AND p.season = g.current_season
),
with_previous AS (
    SELECT player_name,
           current_season,
           is_active,
           LAG(is_active) OVER (PARTITION BY player_name ORDER BY current_season) AS previous_is_active
    FROM flagged
)
SELECT player_name,
       current_season,
       is_active,
       CASE
           WHEN is_active AND previous_is_active IS NULL     THEN 'New'
           WHEN NOT is_active AND previous_is_active         THEN 'Retired'
           WHEN is_active AND previous_is_active             THEN 'Continued Playing'
           WHEN is_active AND NOT previous_is_active         THEN 'Returned from Retirement'
           WHEN NOT is_active AND NOT previous_is_active     THEN 'Stayed Retired'
       END AS player_state
FROM with_previous
ORDER BY player_name, current_season;

