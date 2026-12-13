import sys
import pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else "."
KILLING_SPREE = "Killing Spree"

md = pd.read_csv(f"{D}/match_details.csv", usecols=["match_id", "player_gamertag", "player_total_kills"])
m = pd.read_csv(f"{D}/matches.csv", usecols=["match_id", "mapid", "playlist_id"])
maps = pd.read_csv(f"{D}/maps.csv", usecols=["mapid", "name"]).rename(columns={"name": "map_name"})
medals = pd.read_csv(f"{D}/medals.csv", usecols=["medal_id", "name"])
mmp = pd.read_csv(f"{D}/medals_matches_players.csv")

print(f"matches: {len(m):,} | player-match rows: {len(md):,} | medal rows: {len(mmp):,}\n")

# Q1: player with the highest average kills per game
g = (md.groupby("player_gamertag")
       .agg(avg_kills=("player_total_kills", "mean"), games=("match_id", "nunique"))
       .sort_values("avg_kills", ascending=False))
print("Q1 top by average kills (any number of games):")
print(g.head(3).round(2).to_string(), "\n")
print("Q1 top by average kills (players with 10+ games):")
print(g[g.games >= 10].head(3).round(2).to_string(), "\n")

# Q2: most played playlist (distinct matches)s
print("Q2 most played playlist:")
print(m.groupby("playlist_id").match_id.nunique().sort_values(ascending=False).head(3).to_string(), "\n")

# Q3: most played map
mm = m.merge(maps, on="mapid", how="left")
print("Q3 most played map:")
print(mm.groupby("map_name").match_id.nunique().sort_values(ascending=False).head(3).to_string(), "\n")

# Q4: map with the most Killing Spree medals
ks = medals[medals.name == KILLING_SPREE]
x = mmp.merge(ks, on="medal_id").merge(m, on="match_id").merge(maps, on="mapid", how="left")
print("Q4 Killing Spree medals by map:")
print(x.groupby("map_name")["count"].sum().sort_values(ascending=False).head(5).to_string())
