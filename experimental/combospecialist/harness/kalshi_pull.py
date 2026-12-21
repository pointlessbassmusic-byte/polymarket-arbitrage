"""CS-001 pull: Kalshi combo prints, combo objects, leg objects, milestones. Keyless, one call a minute.
Stops for good on a 429/403 that survives one spaced retry. Raw output goes to ../data (gitignored)."""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
BASE = "https://api.elections.kalshi.com/trade-api/v2"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "cs001")
PACE = 62
os.makedirs(OUT, exist_ok=True)
_last = [0.0]
LOG = open(os.path.join(OUT, "calls.log"), "a")

def get(path, params=None):
    url = BASE + path + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
    for attempt in (0, 1):
        wait = PACE - (time.time() - _last[0])
        if wait > 0: time.sleep(wait)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"}), timeout=60) as r:
                body = r.read()
                LOG.write(f"{time.time():.0f} 200 {path} {len(body)}\n"); LOG.flush()
                return json.loads(body)
        except urllib.error.HTTPError as e:
            LOG.write(f"{time.time():.0f} {e.code} {path}\n"); LOG.flush()
            if e.code in (429, 403) and attempt == 0:
                time.sleep(240); continue
            if e.code in (429, 403):
                print("refused twice, stopping", e.code, path, flush=True); sys.exit(3)
            return {"_error": e.code, "_body": e.read()[:300].decode("utf8", "replace")}
    return None

def save(name, obj):
    json.dump(obj, open(os.path.join(OUT, name), "w"))

def batch_markets(tickers, tag):
    out = {}
    size = 100
    i = 0
    while i < len(tickers):
        chunk = tickers[i:i + size]
        d = get("/markets", {"tickers": ",".join(chunk), "limit": 1000})
        if "_error" in d:
            if size > 20:
                size //= 2; continue
            print("batch failed", d, flush=True); break
        t = time.time()
        for m in d.get("markets", []):
            m["_read_ts"] = t; out[m["ticker"]] = m
        i += size
    save(tag, out)
    return out

def snapshot(n):
    d = get("/markets/trades", {"limit": 1000})
    trades = d.get("trades", [])
    save(f"snap{n}_trades.json", {"read_ts": time.time(), "trades": trades})
    combos = sorted({t["ticker"] for t in trades if t["ticker"].startswith("KXMVE")})
    print(f"snapshot {n}: {len(trades)} trades, {len(combos)} combo tickers", flush=True)
    cm = batch_markets(combos, f"snap{n}_combos.json")
    legs = sorted({l["market_ticker"] for m in cm.values() for l in (m.get("mve_selected_legs") or [])})
    print(f"snapshot {n}: {len(cm)} combo objects, {len(legs)} leg tickers", flush=True)
    lm = batch_markets(legs, f"snap{n}_legs.json")
    print(f"snapshot {n}: {len(lm)} leg objects", flush=True)
    return {m.get("event_ticker") for m in lm.values()}

if __name__ == "__main__":
    which = sys.argv[1]
    if which == "facts":
        save("series_crosscat.json", get("/series/KXMVECROSSCATEGORY"))
        save("collections.json", get("/multivariate_event_collections", {"limit": 200, "status": "open"}))
        save("series_multigame.json", get("/series/KXMVESPORTSMULTIGAMEEXTENDED"))
    elif which == "snap":
        snapshot(int(sys.argv[2]))
    elif which == "milestones":
        # all milestones starting from 12 h ago onward, paged
        import datetime
        start = (datetime.datetime.utcnow() - datetime.timedelta(hours=float(sys.argv[2]))).strftime("%Y-%m-%dT%H:%M:%SZ")
        cur, allm, pages = None, [], 0
        while pages < int(sys.argv[3]):
            p = {"limit": 500, "minimum_start_date": start}
            if cur: p["cursor"] = cur
            d = get("/milestones", p)
            if "_error" in d: print(d); break
            allm += d.get("milestones", []); cur = d.get("cursor"); pages += 1
            print("milestones page", pages, len(allm), flush=True)
            if not cur: break
        save("milestones.json", allm)
