# Week 4 – Applying Analytical Patterns

## What this week covers
Analytical patterns are reusable SQL shapes for answering common business questions.

| Pattern | The idea |
|---|---|
| **State change tracking** | Label how an entity moves between states over time by comparing each period with the previous one (`LAG`). |
| **Window functions** | Compute across neighbouring rows without collapsing them: rolling sums, previous values, running totals. |
| **Gaps and islands** | Find unbroken runs (like a scoring streak) by numbering the breaks and grouping on that number. |
| **GROUPING SETS** | Produce several different aggregations in a single pass over the data, instead of running and combining several queries. |

**Data:** NBA data from Weeks 1–2 (`player_seasons`, `game_details`, `games`), on the same Postgres database.


## Design notes
- **Wins are counted per game, not per row.** A game has many player rows, so the queries use `COUNT(DISTINCT game_id)`. Counting rows would multiply every win by the number of players.
- **De-duplication first.** Both `game_details` (one row per game, team and player) and `games` (one row per game id) are de-duplicated before anything is aggregated.
- **Full windows only.** The 90-game window skips a team's first 89 games, so partial windows are never reported.
- **Streak rule.** A game with no points recorded breaks LeBron's streak, and "in a row" means consecutive games that appear in `game_details` for him. The homework doesn't spell this out, so it is an assumption.
- **Teams are grouped by abbreviation,** as the homework suggests, so a team that changed abbreviation appears as two teams.
- **Query 1 reads `player_seasons` directly** and builds one row per player per season, which gives the same result as using the Week 1 `players` table.

