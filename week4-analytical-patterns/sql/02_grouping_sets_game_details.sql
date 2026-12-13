-- Query 2: GROUPING SETS on game_details
-- One pass over the data produces three aggregations:
--   player + team    -> who scored the most points playing for one team?
--   player + season  -> who scored the most points in one season?
--   team             -> which team has won the most games?
--
-- Steps
--   1. games can contain duplicate game ids, so keep one row per game
--   2. game_details can contain duplicate rows, so keep one row per (game, team, player)
--   3. work out whether the player's team won that game
--   4. aggregate with GROUPING SETS
--
-- Wins are counted with COUNT(DISTINCT game_id), not by counting rows:
-- a game has many player rows, so counting rows would multiply every win by the number of players.
-- Note: teams are grouped by abbreviation, so a team that changed its abbreviation shows up as two teams.

DROP TABLE IF EXISTS game_details_grouped;

CREATE TABLE game_details_grouped AS
WITH games_deduped AS (
    SELECT game_id, game_date_est, season, home_team_id, home_team_wins,
           ROW_NUMBER() OVER (PARTITION BY game_id ORDER BY game_date_est) AS rn
    FROM games
),
deduped AS (
    SELECT g.season,
           g.home_team_id,
           g.home_team_wins,
           gd.game_id,
           gd.team_id,
           gd.team_abbreviation,
           gd.player_id,
           gd.player_name,
           gd.pts,
           ROW_NUMBER() OVER (PARTITION BY gd.game_id, gd.team_id, gd.player_id
                              ORDER BY gd.game_id) AS row_num
    FROM game_details gd
    JOIN games_deduped g ON gd.game_id = g.game_id AND g.rn = 1
),
filtered AS (
    SELECT *,
           CASE WHEN team_id = home_team_id THEN home_team_wins ELSE 1 - home_team_wins END AS team_won
    FROM deduped
    WHERE row_num = 1
)
SELECT
    CASE
        WHEN GROUPING(player_name) = 0 AND GROUPING(team_abbreviation) = 0 THEN 'player__team'
        WHEN GROUPING(player_name) = 0 AND GROUPING(season) = 0            THEN 'player__season'
        WHEN GROUPING(team_abbreviation) = 0                               THEN 'team'
    END AS aggregation_level,
    COALESCE(player_name, '(all)')                          AS player_name,
    COALESCE(team_abbreviation, '(all)')                    AS team_abbreviation,
    COALESCE(season::TEXT, '(all)')                         AS season,
    SUM(pts)                                                AS total_points,
    COUNT(DISTINCT CASE WHEN team_won = 1 THEN game_id END) AS games_won
FROM filtered
GROUP BY GROUPING SETS (
    (player_name, team_abbreviation),
    (player_name, season),
    (team_abbreviation)
);

-- Who scored the most points playing for one team?
SELECT player_name, team_abbreviation, total_points
FROM game_details_grouped
WHERE aggregation_level = 'player__team'
ORDER BY total_points DESC NULLS LAST
LIMIT 1;

-- Who scored the most points in one season?
SELECT player_name, season, total_points
FROM game_details_grouped
WHERE aggregation_level = 'player__season'
ORDER BY total_points DESC NULLS LAST
LIMIT 1;

-- Which team has won the most games?
SELECT team_abbreviation, games_won
FROM game_details_grouped
WHERE aggregation_level = 'team'
ORDER BY games_won DESC
LIMIT 1;
