"""CS-004 pull: for NBA games already listed by CS-003, the main first-half total and each team's main team total."""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pmus import get
from cs003_pull import main_line, slim, iso, pregame
D = os.path.join(os.path.dirname(__file__), "..", "data")
tag, part, nparts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
games = [json.loads(l) for l in open(os.path.join(D, "cs003", f"games_{tag}.jsonl"))]
games = [g for g in games if g["league"] == "nba" and g.get("ml") and g.get("ml_q") and g.get("total_q")]
os.makedirs(os.path.join(D, "cs004"), exist_ok=True)
path = os.path.join(D, "cs004", f"games_{tag}_{part}.jsonl")
done = {json.loads(l)["slug"] for l in open(path)} if os.path.exists(path) else set()
f = open(path, "a")
for i, g in enumerate(games):
    if i % nparts != part or g["slug"] in done: continue
    e = get("/v1/events/slug/" + g["slug"]); e = (e or {}).get("event", e) or {}
    mk = e.get("markets", []); ts = int(iso(g["start"]).timestamp())
    row = {"slug": g["slug"], "start": g["start"], "score": g["score"]}
    ml = [m for m in mk if (m.get("sportsMarketType") or "") == "basketball_team_full_game_winner"]
    row["teams"] = [(s.get("team") or {}).get("abbreviation") for s in ml[0]["marketSides"]] if ml else None
    fh = sorted([m for m in mk if m.get("sportsMarketType") == "basketball_team_first_half_total" and m.get("line") is not None], key=lambda m: float(m["line"]))
    if len(fh) >= 2:
        m, q, _ = main_line(fh, ts); row["fh"] = slim(m) if m else None; row["fh_q"] = q
    for k, ab in enumerate(row["teams"] or []):
        tt = sorted([m for m in mk if m.get("sportsMarketType") == "basketball_team_total_points" and m.get("line") is not None
                     and (m["marketSides"][0].get("team") or {}).get("abbreviation") == ab], key=lambda m: float(m["line"]))
        if len(tt) >= 2:
            m, q, _ = main_line(tt, ts); row[f"tt{k}"] = slim(m) if m else None; row[f"tt{k}_q"] = q
        elif len(tt) == 1:
            row[f"tt{k}"] = slim(tt[0]); row[f"tt{k}_q"] = pregame(tt[0]["slug"], ts)
    f.write(json.dumps(row) + "\n"); f.flush()
print("done", tag, part, flush=True)
