"""One pass per NBA game for CS-007 (player points) and CS-010 (half winners). One worker, slow pace."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pmus import get
from cs003_pull import slim, iso, pregame
D = os.path.join(os.path.dirname(__file__), "..", "data")
tag = sys.argv[1]
games = [json.loads(l) for l in open(os.path.join(D, "cs003", f"games_{tag}.jsonl"))]
games = [g for g in games if g["league"] == "nba" and g.get("ml") and g.get("ml_q") and g.get("total_q")]
for d in ("cs007", "cs010"): os.makedirs(os.path.join(D, d), exist_ok=True)
p7 = os.path.join(D, "cs007", f"games_{tag}_all.jsonl"); p10 = os.path.join(D, "cs010", f"games_{tag}.jsonl")
have7 = set()
import glob
for f in glob.glob(os.path.join(D, "cs007", f"games_{tag}_*.jsonl")):
    for l in open(f):
        try: have7.add(json.loads(l)["slug"])
        except Exception: pass
have10 = {json.loads(l)["slug"] for l in open(p10)} if os.path.exists(p10) else set()
f7, f10 = open(p7, "a"), open(p10, "a")
for g in games:
    if g["slug"] in have7 and g["slug"] in have10: continue
    e = get("/v1/events/slug/" + g["slug"]); e = (e or {}).get("event", e) or {}
    mk = e.get("markets", []); ts = int(iso(g["start"]).timestamp())
    ml = [m for m in mk if m.get("sportsMarketType") == "basketball_team_full_game_winner"]
    teams = [(s.get("team") or {}).get("abbreviation") for s in ml[0]["marketSides"]] if ml else []
    if g["slug"] not in have10:
        row = {"slug": g["slug"], "teams": teams}
        for key, typ in (("h1", "basketball_team_first_half_winner"), ("h2", "basketball_team_second_half_winner")):
            out = []
            for m in mk:
                if m.get("sportsMarketType") == typ:
                    x = slim(m); x["question"] = m.get("question"); x["title"] = m.get("title")
                    x["side_teams"] = [(s.get("team") or {}).get("abbreviation") for s in m.get("marketSides", [])]
                    x["q"] = pregame(m["slug"], ts); out.append(x)
            row[key] = out
        f10.write(json.dumps(row) + "\n"); f10.flush()
    if g["slug"] not in have7:
        row = {"slug": g["slug"], "teams": teams, "players": {}}
        by = collections.defaultdict(lambda: collections.defaultdict(list))
        for m in mk:
            if m.get("sportsMarketType") == "basketball_player_points" and m.get("line") is not None and "-pts-" in m["slug"]:
                ab = (m["marketSides"][0].get("team") or {}).get("abbreviation")
                by[ab][m["slug"].split("-pts-")[1].rsplit("-", 1)[0]].append(m)
        for ab in teams:
            ranked = sorted(by[ab].items(), key=lambda kv: (-max(float(m["line"]) for m in kv[1]), kv[0]))[:2]; out = []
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
        f7.write(json.dumps(row) + "\n"); f7.flush()
print("done", tag, flush=True)
