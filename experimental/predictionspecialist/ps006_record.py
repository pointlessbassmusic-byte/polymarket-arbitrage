"""PS-006 recorder: Polymarket US side only. Reads public books at each minute end for the live 15-minute crypto
windows, and each window's strike and settlement value after it closes. Read-only, keyless, no orders.
Output: $PS_DATA_DIR/ps006/books.jsonl and windows.jsonl (not in git)."""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

G = "https://gateway.polymarket.us"
COINS = ["btc", "eth", "sol", "xrp", "doge"]
OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps006"
OUT.mkdir(parents=True, exist_ok=True)
HOURS = float(sys.argv[1]) if len(sys.argv) > 1 else 1.9


def get(path):
    try:
        req = urllib.request.Request(G + path, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
        return json.load(urllib.request.urlopen(req, timeout=4))
    except Exception as e:  # a refusal or a miss is recorded, never retried in a loop
        return {"error": str(e)[:80]}


def slug(coin, w):
    return datetime.fromtimestamp(w, timezone.utc).strftime(f"{coin}-updown-15m-%Y-%m-%d-%H%Mz")


def lv(side):
    return [[x["px"]["value"], x["qty"]] for x in (side or [])[:3]]


end = time.time() + HOURS * 3600
pending = []
while time.time() < end:
    m = (int(time.time()) // 60 + 1) * 60
    time.sleep(max(0, m + 0.2 - time.time()))
    w = (m // 900) * 900 if m % 900 else m - 900  # the window this minute end belongs to
    with (OUT / "books.jsonl").open("a") as f:
        for c in COINS:
            j = get(f"/v1/markets/{'cpc' if c == 'btc' else 'cpc' + c}-{slug(c, w)}/book").get("marketData") or {}
            f.write(json.dumps(dict(coin=c, w=w, minute_end=m, t=round(time.time(), 2), bids=lv(j.get("bids")), offers=lv(j.get("offers")), tt=j.get("transactTime"), ok=bool(j))) + "\n")
    if m % 900 == 0:
        pending.append((w, m + 240))
    for w0, due in [p for p in pending if time.time() >= p[1]]:
        pending.remove((w0, due))
        with (OUT / "windows.jsonl").open("a") as f:
            for c in COINS:
                e = get(f"/v1/events/slug/{slug(c, w0)}").get("event") or {}
                mk = (e.get("markets") or [{}])[0]
                a = mk.get("assetPriceTerms") or {}
                f.write(json.dumps(dict(coin=c, w=w0, status=mk.get("status"), strike=(a.get("priceToBeat") or {}).get("value"), settle=(a.get("settlementPrice") or {}).get("value"), prices=mk.get("outcomePrices"), fee=mk.get("feeCoefficient"), rule=(mk.get("description") or "")[:400])) + "\n")
print("finished", flush=True)
