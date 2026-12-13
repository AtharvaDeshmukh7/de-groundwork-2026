import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

SQL = Path(__file__).resolve().parent.parent / "sql"


def read(name):
    return (SQL / name).read_text()


def statement(text, token):
    """First ';'-terminated statement containing `token`, comment lines removed."""
    for chunk in text.split(";"):
        if token in chunk:
            return "\n".join(l for l in chunk.splitlines() if not l.strip().startswith("--")).strip()
    raise AssertionError(f"no statement containing {token!r}")


def db():
    con = sqlite3.connect(":memory:")
    con.executescript("""
        CREATE TABLE player_seasons (player_name TEXT, season INT);
        CREATE TABLE games (game_id INT, game_date_est TEXT, season INT, home_team_id INT, home_team_wins INT);
        CREATE TABLE game_details (game_id INT, team_id INT, team_abbreviation TEXT,
                                   player_id INT, player_name TEXT, pts INT);
    """)
    return con


def test_state_change_tracking_all_five_states():
    con = db()
    rows = [("A", 2000), ("A", 2001),                       # A retires after 2001
            ("B", 2000), ("B", 2003),                       # B retires, stays retired, returns
            ("C", 2000), ("C", 2001), ("C", 2002), ("C", 2003)]  # C makes sure every season exists
    con.executemany("INSERT INTO player_seasons VALUES (?,?)", rows)
    q = statement(read("01_state_change_tracking_players.sql"), "WITH first_seen")
    got = {(n, s): st for n, s, _, st in con.execute(q)}
    assert got[("A", 2000)] == "New"
    assert got[("A", 2001)] == "Continued Playing"
    assert got[("A", 2002)] == "Retired"
    assert got[("A", 2003)] == "Stayed Retired"
    assert got[("B", 2000)] == "New"
    assert got[("B", 2001)] == "Retired"
    assert got[("B", 2002)] == "Stayed Retired"
    assert got[("B", 2003)] == "Returned from Retirement"
    assert [got[("C", y)] for y in range(2000, 2004)] == ["New"] + ["Continued Playing"] * 3
    assert ("A", 1999) not in got            # no rows before a player's first season


def test_most_wins_in_a_90_game_stretch():
    random.seed(7)
    con = db()
    start = date(2000, 1, 1)
    expected, gid = {}, 0
    for team in (1, 2, 3):
        results = [random.randint(0, 1) for _ in range(150)]
        if team == 3:
            results[20:110] = [1] * 90           # a guaranteed hot streak
        for i, won in enumerate(results):
            gid += 1
            con.execute("INSERT INTO games VALUES (?,?,?,?,?)",
                        (gid, (start + timedelta(days=i)).isoformat(), 2000, team, won))
            for pid in range(3):                  # 3 player rows per game: wins must not be triple counted
                con.execute("INSERT INTO game_details VALUES (?,?,?,?,?,?)",
                            (gid, team, f"T{team}", pid, f"P{pid}", 10))
        expected[team] = max(sum(results[i:i + 90]) for i in range(len(results) - 89))
    q = statement(read("03_window_functions_game_details.sql"), "most_wins_in_90_games").replace("LIMIT 1", "")
    got = {t: w for t, _, w in con.execute(q)}
    assert got == expected and got[3] == 90


def test_90_game_window_needs_a_full_window():
    con = db()
    for i in range(50):
        con.execute("INSERT INTO games VALUES (?,?,?,?,?)", (i, f"2000-02-{i:03d}", 2000, 1, 1))
        con.execute("INSERT INTO game_details VALUES (?,?,?,?,?,?)", (i, 1, "T1", 1, "P", 10))
    q = statement(read("03_window_functions_game_details.sql"), "most_wins_in_90_games").replace("LIMIT 1", "")
    assert con.execute(q).fetchall() == []


def test_duplicate_game_ids_do_not_double_count():
    con = db()
    for i in range(100):                          # 100 games, all wins; every game row duplicated in `games`
        d = (date(2001, 1, 1) + timedelta(days=i)).isoformat()
        for _ in range(2):
            con.execute("INSERT INTO games VALUES (?,?,?,?,?)", (i, d, 2001, 1, 1))
        con.execute("INSERT INTO game_details VALUES (?,?,?,?,?,?)", (i, 1, "T1", 1, "P", 10))
    q = statement(read("03_window_functions_game_details.sql"), "most_wins_in_90_games").replace("LIMIT 1", "")
    assert con.execute(q).fetchall()[0][2] == 90


def test_lebron_longest_streak_over_10_points():
    con = db()
    pts = [12, 15, 9, 20, 22, 30, 11, None, 40, 41, 12, 13, 14, 5]
    for i, p in enumerate(pts):
        d = (date(2010, 1, 1) + timedelta(days=i)).isoformat()
        con.execute("INSERT INTO games VALUES (?,?,?,?,?)", (i, d, 2010, 1, 1))
        con.execute("INSERT INTO game_details VALUES (?,?,?,?,?,?)", (i, 1, "CLE", 23, "LeBron James", p))
        con.execute("INSERT INTO game_details VALUES (?,?,?,?,?,?)", (i, 1, "CLE", 7, "Someone Else", 50))
    con.execute("INSERT INTO game_details VALUES (?,?,?,?,?,?)", (3, 1, "CLE", 23, "LeBron James", 20))  # duplicate row
    longest = run = 0
    for p in pts:
        run = run + 1 if (p or 0) > 10 else 0
        longest = max(longest, run)
    q = statement(read("03_window_functions_game_details.sql"), "longest_streak_over_10_points")
    assert con.execute(q).fetchone()[0] == longest == 5


def test_dedup_and_win_logic_behind_grouping_sets():
    con = db()
    con.executemany("INSERT INTO games VALUES (?,?,?,?,?)",
                    [(1, "2020-01-01", 2019, 10, 1), (1, "2020-01-01", 2019, 10, 1),   # duplicated game row
                     (2, "2020-01-02", 2019, 10, 0)])
    con.executemany("INSERT INTO game_details VALUES (?,?,?,?,?,?)", [
        (1, 10, "AAA", 1, "P1", 20), (1, 10, "AAA", 1, "P1", 20),   # exact duplicate
        (1, 10, "AAA", 2, "P2", 5),
        (1, 20, "BBB", 3, "P3", 8),
        (2, 10, "AAA", 1, "P1", 11), (2, 20, "BBB", 3, "P3", 30)])
    text = read("02_grouping_sets_game_details.sql")
    ctes = text[text.index("WITH games_deduped"):text.index("SELECT\n    CASE")]
    q = ctes + """
    SELECT 'player__team', player_name, team_abbreviation, SUM(pts),
           COUNT(DISTINCT CASE WHEN team_won = 1 THEN game_id END)
    FROM filtered GROUP BY player_name, team_abbreviation
    UNION ALL
    SELECT 'team', '(all)', team_abbreviation, SUM(pts),
           COUNT(DISTINCT CASE WHEN team_won = 1 THEN game_id END)
    FROM filtered GROUP BY team_abbreviation"""
    got = {(a, p, t): (pts, w) for a, p, t, pts, w in con.execute(q)}
    assert got[("player__team", "P1", "AAA")] == (31, 1)     # 20 + 11, the duplicate is gone
    assert got[("team", "(all)", "AAA")] == (36, 1)          # won game 1 only, not 3 wins from 3 player rows
    assert got[("team", "(all)", "BBB")] == (38, 1)          # won game 2 only
