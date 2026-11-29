-- Q1: Remove duplicates from game_details (grain = game + team + player)
WITH deduped AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY game_id, team_id, player_id
                              ORDER BY game_id) AS rn
    FROM game_details
)
SELECT *
FROM deduped
WHERE rn = 1;
