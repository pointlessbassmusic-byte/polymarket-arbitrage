"""CS-014 results pull: 5-minute Up/Down results for four coins between two dates (inclusive). Results only."""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pmus import get
COINS = ["btc", "eth", "sol", "xrp"]
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "cs014"); os.makedirs(OUT, exist_ok=True)
def run(d0, d1, tag):
    t = dt.datetime.fromisoformat(d0); end = dt.datetime.fromisoformat(d1) + dt.timedelta(days=1)
    path = os.path.join(OUT, f"results_{tag}.jsonl"); hp = os.path.join(OUT, f"hours_{tag}.txt")
    hours = set(open(hp).read().split()) if os.path.exists(hp) else set()
    f, fh, n = open(path, "a"), open(hp, "a"), 0
    while t < end:
        key = t.strftime("%Y-%m-%dT%H")
        if key not in hours:
            slugs = [f"{c}-updown-5m-{(t + dt.timedelta(minutes=5 * k)).strftime('%Y-%m-%d-%H%M')}z" for k in range(12) for c in COINS]
            d = get("/v1/events", {"slug": slugs, "limit": 50})
            for e in (d or {}).get("events", []):
                m = e["markets"][0]; a = m.get("assetPriceTerms") or {}
                f.write(json.dumps({"slug": e["slug"], "start": a.get("windowStart") or e.get("startDate"), "status": m.get("status"),
                                    "outcomePrices": m.get("outcomePrices"), "combo": m.get("comboEnabled")}) + "\n"); n += 1
            f.flush(); fh.write(key + "\n"); fh.flush()
        t += dt.timedelta(hours=1)
    print(tag, "rows written", n, flush=True)
if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3])
