"""PS-028 fetch: Polymarket US hourly Up/Down markets, 2026-10-16..2026-12-20, eight assets. Per window the stored
one-minute prices; the settlement value at every hour from the one-second index;
160 seeded events as a check of that. Keyless, read-only, resume-safe,
at most 5 calls a second in all. Output $PS_DATA_DIR/ps028 (not in git)."""
import json
import os
import random
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

G = "https://gateway.polymarket.us"
A = {"btc": ("cpc-btc", "crypto:btc"), "eth": ("cpceth-eth", "crypto:eth"), "sol": ("cpcsol-sol", "crypto:sol"), "xrp": ("cpcxrp-xrp", "crypto:xrp"),
     "gold": ("cpausp-gold", "commodity:gold"), "silver": ("cpagsp-silver", "commodity:silver"), "wti": ("cpwtif-wti", "commodity:wti"),
     "natgas": ("cpngf-natgas", "commodity:natgas")}
T0 = int(datetime(2026, 10, 16, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())
OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps028"
OUT.mkdir(parents=True, exist_ok=True)
lock, slot, stats = threading.Lock(), [0.0], dict(calls=0, missing=0, err=0, s429=0)


def get(path):
    for i in range(5):
        with lock:                                        # one shared pace for all threads
            t = max(time.time(), slot[0])
            slot[0] = t + 0.2
            stats["calls"] += 1
        time.sleep(max(0, t - time.time()))
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(G + path, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"}), timeout=15))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                stats["missing"] += 1
                return None
            if e.code in (401, 403):
                raise SystemExit(f"refused {e.code}")
            stats["s429" if e.code == 429 else "err"] += 1
            if e.code == 429:
                with lock:
                    slot[0] = time.time() + 120           # everyone waits
        except Exception:
            stats["err"] += 1
            time.sleep(2 * (i + 1))
    return dict(failed=True)


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d-%H%Mz")


def window(k):
    a, w = k
    j = get(f"/v1/price-history?symbol={A[a][0]}-updown-1h-{stamp(w)}&timestamp.startTimestamp={w - 30}&timestamp.endTimestamp={w + 3630}&fidelity=1") or {}
    return dict(a=a, w=w, failed=j.get("failed", False), ph=[[x["timestamp"] - w, x.get("longPrice"), x.get("shortPrice")] for x in j.get("history", [])])


def bound(k):
    """One-second candles at T-1 and T for all eight assets. Crypto settles on the T-1 candle (trailing 60 s average),
    commodities on the T candle (price at the hour). The coarse buckets close on raw spot, not on these values."""
    _, T = k
    q = "&".join("assets=" + v[1] for v in A.values())
    j = get(f"/v1/asset-prices/history?{q}&from={T - 1}&to={T}&bucket=ASSET_PRICE_BUCKET_1S") or {}
    v = {}
    for s in j.get("series", []):
        a, d = s["asset"]["symbol"], {int(x["timestamp"]): x["close"] for x in s.get("candles", [])}
        v[a] = d.get(T - 1 if s["asset"]["assetClass"] == "ASSET_CLASS_CRYPTO" else T)
    return dict(a="all", w=T, failed=j.get("failed", False), v=v)


def event(k):
    a, w = k
    e = (get(f"/v1/events/slug/{a}-updown-1h-{stamp(w)}") or {}).get("event") or {}
    m = (e.get("markets") or [{}])[0]
    t = m.get("assetPriceTerms") or {}
    return dict(a=a, w=w, strike=(t.get("priceToBeat") or {}).get("value"), settle=(t.get("settlementPrice") or {}).get("value"), prices=m.get("outcomePrices"), fee=m.get("feeCoefficient"))


def run(fname, keys, fn):
    f = OUT / fname
    done = {(r["a"], r["w"]) for r in map(json.loads, f.open()) if not r.get("failed")} if f.exists() else set()
    todo = [k for k in keys if k not in done]
    print(time.strftime("%H:%M:%S"), fname, "todo", len(todo), flush=True)
    with ThreadPoolExecutor(6) as ex, f.open("a") as fh:
        for n, r in enumerate(ex.map(fn, todo), 1):
            fh.write(json.dumps(r) + "\n")
            if n % 1000 == 0:
                fh.flush()
                print(time.strftime("%H:%M:%S"), fname, n, "/", len(todo), stats, flush=True)


if __name__ == "__main__":
    allw = [(a, w) for w in range(T0, T1, 3600) for a in A]
    run("bounds.jsonl", [("all", T) for T in range(T0, T1 + 1, 3600)], bound)
    run("windows.jsonl", allw, window)
    run("events.jsonl", random.Random(20261222).sample(allw, 160), event)
    print("finished", stats, flush=True)
