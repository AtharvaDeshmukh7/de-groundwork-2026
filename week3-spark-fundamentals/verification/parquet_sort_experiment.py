import os
import sys
import tempfile
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

D = sys.argv[1] if len(sys.argv) > 1 else "."
md = pd.read_csv(f"{D}/match_details.csv", usecols=["match_id", "player_gamertag", "player_total_kills"])
m = pd.read_csv(f"{D}/matches.csv", usecols=["match_id", "mapid", "playlist_id"])
df = md.merge(m, on="match_id")[["match_id", "playlist_id", "mapid", "player_gamertag", "player_total_kills"]]
df["chunk"] = df["match_id"].map(hash) % 4          # stand-in for 4 partitions

ORDERS = {
    "unsorted": [],
    "sorted_match_id": ["match_id"],
    "sorted_player": ["player_gamertag"],
    "sorted_mapid": ["mapid"],
    "sorted_playlist_mapid": ["playlist_id", "mapid"],
}

rows = []
for name, cols in ORDERS.items():
    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(4):
            part = df[df.chunk == i].drop(columns="chunk")
            if cols:
                part = part.sort_values(cols, kind="stable")
            path = os.path.join(tmp, f"part{i}.parquet")
            pq.write_table(pa.Table.from_pandas(part, preserve_index=False), path, compression="snappy")
            total += os.path.getsize(path)
    rows.append((name, ", ".join(cols) or "-", total / 1024))

print(f"{'order':24}{'sort columns':24}{'size KB':>10}")
for name, cols, kb in sorted(rows, key=lambda r: r[2]):
    print(f"{name:24}{cols:24}{kb:>10.1f}")
