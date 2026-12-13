-- 1) Columns the queries use 
SELECT table_name, column_name
FROM information_schema.columns
WHERE (table_name = 'player_seasons' AND column_name IN ('player_name', 'season'))
   OR (table_name = 'game_details'   AND column_name IN ('game_id', 'team_id', 'team_abbreviation', 'player_id', 'player_name', 'pts'))
   OR (table_name = 'games'          AND column_name IN ('game_id', 'game_date_est', 'season', 'home_team_id', 'home_team_wins'))
ORDER BY table_name, column_name;

-- 2) Row counts (all should be above 0)
SELECT 'player_seasons' AS tbl, COUNT(*) AS row_count FROM player_seasons
UNION ALL SELECT 'game_details', COUNT(*) FROM game_details
UNION ALL SELECT 'games', COUNT(*) FROM games;

-- 3) Is game_id unique in games? (if the two numbers differ, games has duplicates - the queries already handle that)
SELECT COUNT(*) AS rows_in_games, COUNT(DISTINCT game_id) AS distinct_games FROM games;

-- 4) Does game_details contain duplicate rows? (duplicates = rows_total minus distinct_rows)
SELECT COUNT(*) AS rows_total,
       COUNT(DISTINCT (game_id, team_id, player_id)) AS distinct_rows
FROM game_details;
