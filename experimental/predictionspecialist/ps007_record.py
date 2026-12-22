"""PS-007 recorder: Polymarket US 15-minute crypto windows, final 75 seconds. Reads the public book every 2 s for
each coin, then after the window the strike, settlement value and the per-second index history. Read-only, keyless,
no orders. Output: $PS_DATA_DIR/ps007/{books,windows,index}.jsonl (not in git)."""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

G = "https://gateway.polymarket.us"
COINS = ["btc", "eth", "sol", "xrp", "doge"]
OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps007"
OUT.mkdir(parents=True, exist_ok=True)
HOURS = float(sys.argv[1]) if len(sys.argv) > 1 else 1.9


def get(path, timeout=4):
    try:
        req = urllib.request.Request(G + path, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
        return json.load(urllib.request.urlopen(req, timeout=timeout))
    except Exception as e:  # a refusal or a miss is recorded, never retried in a loop
        return {"error": str(e)[:80]}


def slug(coin, w):
    return datetime.fromtimestamp(w, timezone.utc).strftime(f"{coin}-updown-15m-%Y-%m-%d-%H%Mz")


def lv(side):
    return [[x["px"]["value"], x["qty"]] for x in (side or [])[:3]]


def book(c, w):
    t0 = time.time()
    j = get(f"/v1/markets/{'cpc' if c == 'btc' else 'cpc' + c}-{slug(c, w)}/book", 1.8).get("marketData") or {}
    return dict(coin=c, w=w, t0=round(t0, 3), t1=round(time.time(), 3), bids=lv(j.get("bids")), offers=lv(j.get("offers")), tt=j.get("transactTime"), ok=bool(j))


def after(w):
    T = w + 900
    with (OUT / "windows.jsonl").open("a") as f, (OUT / "index.jsonl").open("a") as fi:
        for c in COINS:
            e = get(f"/v1/events/slug/{slug(c, w)}").get("event") or {}
            mk = (e.get("markets") or [{}])[0]
            a = mk.get("assetPriceTerms") or {}
            f.write(json.dumps(dict(coin=c, w=w, status=mk.get("status"), strike=(a.get("priceToBeat") or {}).get("value"),
                                    settle=(a.get("settlementPrice") or {}).get("value"), prices=mk.get("outcomePrices"),
                                    fee=mk.get("feeCoefficient"), dec=a.get("priceDecimals"))) + "\n")
            j = get(f"/v1/asset-prices/history?assets=crypto:{c}&from={w - 70}&to={T + 5}&bucket=ASSET_PRICE_BUCKET_1S", 10)
            cs = [[int(k["timestamp"]), k["close"], k.get("tickCount")] for s in j.get("series", []) for k in s.get("candles", [])]
            fi.write(json.dumps(dict(coin=c, w=w, c=cs)) + "\n")


end = time.time() + HOURS * 3600
pool = ThreadPoolExecutor(5)
while True:
    T = (int(time.time()) // 900 + 1) * 900
    if T + 260 > end:
        break
    time.sleep(max(0, T - 75 - time.time()))
    w = T - 900
    with (OUT / "books.jsonl").open("a") as f:
        while time.time() < T + 1:
            tick = time.time()
            for r in pool.map(lambda c: book(c, w), COINS):
                f.write(json.dumps(r) + "\n")
            f.flush()
            time.sleep(max(0, tick + 2 - time.time()))
    time.sleep(240)
    after(w)
    print(time.strftime("%H:%M:%S"), "window", w, flush=True)
print("finished", flush=True)
