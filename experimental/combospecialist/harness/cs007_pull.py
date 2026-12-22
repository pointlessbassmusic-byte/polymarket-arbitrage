"""CS-007 pull: star and second scorer per team (by highest listed points threshold), main threshold, pre-game price."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pmus import get
from cs003_pull import slim, iso, pregame
D = os.path.join(os.path.dirname(__file__), "..", "data")
tag, part, nparts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
games = [json.loads(l) for l in open(os.path.join(D, "cs003", f"games_{tag}.jsonl"))]
games = [g for g in games if g["league"] == "nba" and g.get("ml") and g.get("ml_q") and g.get("total_q")]
os.makedirs(os.path.join(D, "cs007"), exist_ok=True)
path = os.path.join(D, "cs007", f"games_{tag}_{part}.jsonl")
done = {json.loads(l)["slug"] for l in open(path)} if os.path.exists(path) else set()
f = open(path, "a")
for i, g in enumerate(games):
    if i % nparts != part or g["slug"] in done: continue
    e = get("/v1/events/slug/" + g["slug"]); e = (e or {}).get("event", e) or {}
    mk = e.get("markets", []); ts = int(iso(g["start"]).timestamp())
    ml = [m for m in mk if m.get("sportsMarketType") == "basketball_team_full_game_winner"]
    teams = [(s.get("team") or {}).get("abbreviation") for s in ml[0]["marketSides"]] if ml else []
    row = {"slug": g["slug"], "teams": teams, "players": {}}
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for m in mk:
        if m.get("sportsMarketType") == "basketball_player_points" and m.get("line") is not None and "-pts-" in m["slug"]:
            ab = (m["marketSides"][0].get("team") or {}).get("abbreviation")
            code = m["slug"].split("-pts-")[1].rsplit("-", 1)[0]
            by[ab][code].append(m)
    for ab in teams:
        ranked = sorted(by[ab].items(), key=lambda kv: (-max(float(m["line"]) for m in kv[1]), kv[0]))[:2]
        out = []
        for code, ms in ranked:
            best = None
            for m in ms:
                q = pregame(m["slug"], ts)
                if q is None: continue
                mid = (q["long_ask"] + 1 - q["short_ask"]) / 2
                if best is None or abs(mid - 0.5) < abs(best[0] - 0.5): best = (mid, m, q)
            out.append({"code": code, "max_line": max(float(m["line"]) for m in ms), "n_lines": len(ms),
                        "m": slim(best[1]) if best else None, "q": best[2] if best else None})
        row["players"][ab] = out
    f.write(json.dumps(row) + "\n"); f.flush()
print("done", tag, part)
