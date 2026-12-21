"""CS-002 results pull: 15-minute Up/Down results for five coins between two dates (inclusive), by slug batches."""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pmus import get
COINS = ["btc", "eth", "sol", "xrp", "doge"]
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "cs002"); os.makedirs(OUT, exist_ok=True)

def run(d0, d1, tag):
    t = dt.datetime.fromisoformat(d0); end = dt.datetime.fromisoformat(d1) + dt.timedelta(days=1)
    path = os.path.join(OUT, f"results_{tag}.jsonl"); done = set()
    if os.path.exists(path):
        done = {json.loads(l)["slug"] for l in open(path)}
    f = open(path, "a"); n = 0
    while t < end:
        # one hour of windows for all coins per call: 4 x 5 = 20 slugs
        slugs = [f"{c}-updown-15m-{(t + dt.timedelta(minutes=15 * k)).strftime('%Y-%m-%d-%H%M')}z" for k in range(4) for c in COINS]
        need = [s for s in slugs if s not in done]
        if need:
            d = get("/v1/events", {"slug": need, "limit": 50})
            for e in (d or {}).get("events", []):
                m = e["markets"][0]; a = m.get("assetPriceTerms") or {}
                f.write(json.dumps({"slug": e["slug"], "start": a.get("windowStart"), "status": m.get("status"),
                                    "outcomePrices": m.get("outcomePrices"),
                                    "beat": (a.get("priceToBeat") or {}).get("value"),
                                    "settle": (a.get("settlementPrice") or {}).get("value"),
                                    "combo": m.get("comboEnabled"), "mslug": m.get("slug")}) + "\n")
                n += 1
            f.flush()
        t += dt.timedelta(hours=1)
    print(tag, "rows written", n, flush=True)

if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], sys.argv[3])
