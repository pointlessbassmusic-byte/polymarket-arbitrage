"""CS-003 pull: NBA and NFL games, moneyline + main spread + main total, pre-game asks and results."""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pmus import get
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "cs003"); os.makedirs(OUT, exist_ok=True)

def iso(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))

def pregame(slug, start_ts):
    d = get("/v1/price-history", {"symbol": slug, "timestamp.startTimestamp": start_ts - 3600,
                                  "timestamp.endTimestamp": start_ts, "fidelity": 1})
    h = [x for x in (d or {}).get("history", []) if x["timestamp"] <= start_ts and x.get("longPrice") and x.get("shortPrice")]
    if not h: return None
    x = h[-1]
    return {"ts": x["timestamp"], "long_ask": x["longPrice"], "short_ask": x["shortPrice"]}

def main_line(mkts, start_ts):
    """mkts sorted by line; long mid is monotone in the line. Returns (market, quote) nearest 0.50, calls used."""
    cache = {}
    def q(i):
        if i not in cache: cache[i] = pregame(mkts[i]["slug"], start_ts)
        return cache[i]
    def mid(i):
        x = q(i); return None if x is None else (x["long_ask"] + 1 - x["short_ask"]) / 2
    lo, hi = 0, len(mkts) - 1
    mlo, mhi = mid(lo), mid(hi)
    if mlo is None or mhi is None:
        # ends of a ladder are often unquoted: walk inward
        while lo < hi and mid(lo) is None: lo += 1
        while hi > lo and mid(hi) is None: hi -= 1
        if lo >= hi: return None, None, len(cache)
        mlo, mhi = mid(lo), mid(hi)
    inc = mhi > mlo
    while hi - lo > 1:
        m = (lo + hi) // 2; v = mid(m)
        if v is None:
            # unquoted middle: fall back to scanning every line between lo and hi
            best = min((i for i in range(lo, hi + 1) if mid(i) is not None), key=lambda i: abs(mid(i) - 0.5))
            return mkts[best], q(best), len(cache)
        if (v > 0.5) == inc: hi = m
        else: lo = m
    best = min((lo, hi), key=lambda i: abs(mid(i) - 0.5))
    return mkts[best], q(best), len(cache)

def slim(m):
    return {"slug": m["slug"], "type": m.get("sportsMarketType"), "line": m.get("line"),
            "outcomePrices": m.get("outcomePrices"), "sides": [s.get("description") for s in m.get("marketSides", [])],
            "status": m.get("status"), "combo": m.get("comboEnabled")}

def run(d0, d1, tag):
    path = os.path.join(OUT, f"games_{tag}.jsonl")
    done = {json.loads(l)["slug"] for l in open(path)} if os.path.exists(path) else set()
    f = open(path, "a")
    day = dt.date.fromisoformat(d0); last = dt.date.fromisoformat(d1)
    while day <= last:
        games = []
        for sid in ("2", "4"):      # series nfl-2025 and nba-2025 (ids read from /v1/series)
            off = 0
            while True:
                d = get("/v1/events", {"seriesId": sid, "startTimeMin": f"{day}T00:00:00Z",
                                       "startTimeMax": f"{day + dt.timedelta(days=1)}T00:00:00Z",
                                       "closed": "true", "limit": 100, "offset": off})
                ev = (d or {}).get("events", [])
                games += [e for e in ev if e["slug"].startswith(("nba-", "nfl-")) and e.get("startTime")]
                if len(ev) < 100: break
                off += 100
        for g in games:
            if g["slug"] in done: continue
            st = iso(g["startTime"])
            if not (day <= st.date() <= day): continue
            full = get("/v1/events/slug/" + g["slug"]); e = (full or {}).get("event", full) or {}
            mk = e.get("markets", [])
            row = {"slug": g["slug"], "league": g["slug"][:3], "start": g["startTime"], "score": g.get("score"), "n_markets": len(mk)}
            ts = int(st.timestamp())
            ml = [m for m in mk if (m.get("sportsMarketType") or "").endswith("_team_full_game_winner")]
            sp = sorted([m for m in mk if (m.get("sportsMarketType") or "").endswith("_team_full_game_spread") and m.get("line") is not None], key=lambda m: float(m["line"]))
            to = sorted([m for m in mk if (m.get("sportsMarketType") or "").endswith("_team_full_game_total") and m.get("line") is not None], key=lambda m: float(m["line"]))
            row["n_spread"], row["n_total"] = len(sp), len(to)
            if ml:
                row["ml"] = slim(ml[0]); row["ml_q"] = pregame(ml[0]["slug"], ts)
            for name, lad in (("spread", sp), ("total", to)):
                if len(lad) >= 2:
                    m, q, calls = main_line(lad, ts)
                    row[name] = slim(m) if m else None; row[name + "_q"] = q; row[name + "_calls"] = calls
            f.write(json.dumps(row) + "\n"); f.flush(); done.add(g["slug"])
        day += dt.timedelta(days=1)
    print(tag, "done", len(done), flush=True)

if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3])
