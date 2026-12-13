-- Query 3: Window functions on game_details
--   a) What is the most games a team has won in a 90 game stretch?
--   b) How many games in a row did LeBron James score over 10 points a game?

-- a) Most wins in any 90-game stretch
--    One row per team per game, then a sliding window of the current game and the 89 before it.
--    Only full 90-game windows count, so a team's first 89 games are skipped.
WITH games_deduped AS (
    SELECT game_id, game_date_est, home_team_id, home_team_wins,
           ROW_NUMBER() OVER (PARTITION BY game_id ORDER BY game_date_est) AS rn
    FROM games
),
team_games AS (
    SELECT gd.game_id,
           gd.team_id,
           MAX(gd.team_abbreviation) AS team_abbreviation,
           MAX(g.game_date_est)      AS game_date_est,
           MAX(CASE WHEN gd.team_id = g.home_team_id THEN g.home_team_wins ELSE 1 - g.home_team_wins END) AS team_won
    FROM game_details gd
    JOIN games_deduped g ON gd.game_id = g.game_id AND g.rn = 1
    GROUP BY gd.game_id, gd.team_id
),
rolling AS (
    SELECT team_id,
           team_abbreviation,
           COUNT(*) OVER (PARTITION BY team_id ORDER BY game_date_est, game_id
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS game_number,
           SUM(team_won) OVER (PARTITION BY team_id ORDER BY game_date_est, game_id
                               ROWS BETWEEN 89 PRECEDING AND CURRENT ROW)    AS wins_in_last_90
    FROM team_games
)
SELECT team_id,
       MAX(team_abbreviation)  AS team_abbreviation,
       MAX(wins_in_last_90)    AS most_wins_in_90_games
FROM rolling
WHERE game_number >= 90
GROUP BY team_id
ORDER BY most_wins_in_90_games DESC
LIMIT 1;

-- b) LeBron James: longest run of consecutive games with more than 10 points
--    Gaps and islands: every game that is not over 10 points starts a new group,
--    so the games inside one group form an unbroken streak.
--    A game with no points recorded (did not play) counts as not over 10 and breaks the streak.
--    "In a row" means consecutive games that appear in game_details for him.
WITH games_deduped AS (
    SELECT game_id, game_date_est,
           ROW_NUMBER() OVER (PARTITION BY game_id ORDER BY game_date_est) AS rn
    FROM games
),
lebron AS (
    SELECT gd.game_id,
           MAX(g.game_date_est) AS game_date_est,
           CASE WHEN MAX(gd.pts) > 10 THEN 1 ELSE 0 END AS over_10
    FROM game_details gd
    JOIN games_deduped g ON gd.game_id = g.game_id AND g.rn = 1
    WHERE gd.player_name = 'LeBron James'
    GROUP BY gd.game_id
),
grouped AS (
    SELECT game_id,
           game_date_est,
           over_10,
           SUM(CASE WHEN over_10 = 0 THEN 1 ELSE 0 END)
               OVER (ORDER BY game_date_est, game_id
                     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS streak_group
    FROM lebron
)
SELECT MAX(streak_length) AS longest_streak_over_10_points
FROM (
    SELECT streak_group, SUM(over_10) AS streak_length
    FROM grouped
    GROUP BY streak_group
) s;
