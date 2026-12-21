"""PS-012 fetch: Polymarket US 15-minute windows, 2026-10-16..2026-12-20, BTC ETH SOL XRP. Per window the
one-minute display prices, strike, settlement and outcome; per coin the index at 5-second buckets.
Keyless, read-only, resume-safe. Output $PS_DATA_DIR/ps012 (not in git)."""
import json
import os
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

G = "https://gateway.polymarket.us"
COINS = os.environ.get("PS_COINS", "btc,eth,sol,xrp").split(",")
T0 = int(os.environ.get("PS_T0", datetime(2026, 10, 16, tzinfo=timezone.utc).timestamp()))
T1 = int(os.environ.get("PS_T1", datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp()))
OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / os.environ.get("PS_FETCH_DIR", "ps012")
OUT.mkdir(parents=True, exist_ok=True)
lock = threading.Lock()
stats = dict(calls=0, err=0, s429=0)


def get(path):
    for i in range(6):
        try:
            with lock:
                stats["calls"] += 1
            req = urllib.request.Request(G + path, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=15))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            with lock:
                stats["s429" if e.code == 429 else "err"] += 1
            time.sleep(60 if e.code == 429 else 3 * (i + 1))   # long pause on a rate refusal
        except Exception:
            with lock:
                stats["err"] += 1
            time.sleep(3 * (i + 1))
    return None


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d-%H%Mz")


def window(k):
    c, w = k
    time.sleep(0.25)
    slug = f"{c}-updown-15m-{stamp(w)}"
    ph = get(f"/v1/price-history?symbol={'cpc' if c == 'btc' else 'cpc' + c}-{slug}&timestamp.startTimestamp={w - 30}&timestamp.endTimestamp={w + 930}&fidelity=1") or {}
    e = (get(f"/v1/events/slug/{slug}") or {}).get("event") or {}
    mk = (e.get("markets") or [{}])[0]
    a = mk.get("assetPriceTerms") or {}
    return dict(coin=c, w=w, strike=(a.get("priceToBeat") or {}).get("value"), settle=(a.get("settlementPrice") or {}).get("value"),
                prices=mk.get("outcomePrices"), ph=[[x["timestamp"] - w, x.get("longPrice"), x.get("shortPrice")] for x in ph.get("history", [])])


def index_chunk(k):
    c, t = k
    time.sleep(0.25)
    j = get(f"/v1/asset-prices/history?assets=crypto:{c}&from={t}&to={t + 17995}&bucket=ASSET_PRICE_BUCKET_5S") or {}
    cs = [[int(x["timestamp"]), x["close"]] for s in j.get("series", []) for x in s.get("candles", []) if t <= int(x["timestamp"]) < t + 18000]
    return dict(coin=c, t=t, c=cs)


def run(fname, keys, fn, keyf):
    f = OUT / fname
    done = {keyf(json.loads(l)) for l in f.read_text().splitlines()} if f.exists() else set()
    todo = [k for k in keys if k not in done]
    print(time.strftime("%H:%M:%S"), fname, "todo", len(todo), flush=True)
    with ThreadPoolExecutor(4) as ex, f.open("a") as fh:
        for n, r in enumerate(ex.map(fn, todo), 1):
            fh.write(json.dumps(r) + "\n")
            if n % 500 == 0:
                fh.flush()
                print(time.strftime("%H:%M:%S"), fname, n, "/", len(todo), stats, flush=True)


run("index5.jsonl", [(c, t) for c in COINS for t in range(T0 - 18000, T1, 18000)], index_chunk, lambda r: (r["coin"], r["t"]))
run("windows.jsonl", [(c, w) for w in range(T0, T1, 900) for c in COINS], window, lambda r: (r["coin"], r["w"]))
print("finished", stats, flush=True)
