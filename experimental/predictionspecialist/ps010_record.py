"""PS-010 recorder: Polymarket US daily-horizon markets with a liquidity incentive program. Every 30 s the book
(levels within 8c of the best) of each open Up/Down 1d market and of the BTC and ETH above-day strikes nearest
the index. Market list from the public incentives listing, refreshed every 10 minutes.
Read-only, keyless, no orders. Output: $PS_DATA_DIR/ps010/books.jsonl (not in git)."""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ps008_record as r8  # get(), near(); importing it does not start its loop (guarded below)

OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps010"
OUT.mkdir(parents=True, exist_ok=True)
HOURS = float(sys.argv[1]) if len(sys.argv) > 1 else 1.9
PROGS = {"crypto_btc_updown_1d": "btc_updown_1d", "crypto_alt_updown_1d": "alt_updown_1d", "metals_gold_updown_1d": "gold_updown_1d",
         "metals_silver_updown_1d": "silver_updown_1d", "energy_wti_up_down_1d": "wti_updown_1d", "energy_natgas_up_down_1d": "natgas_updown_1d",
         "crypto_btc_above_day": "btc_above_day", "crypto_alt_above_day": "alt_above_day"}


def index(asset):
    j = r8.get(f"/v1/asset-prices/history?assets=crypto:{asset}&from={int(time.time()) - 20}&to=0&bucket=ASSET_PRICE_BUCKET_1S", 8)
    cs = [k for s in j.get("series", []) for k in s.get("candles", [])]
    return float(cs[-1]["close"]) if cs else None


def markets():
    out = []
    for q, n in (("updown-1d", 0), ("cpc-btc-above-day", 7), ("cpceth-eth-above-day", 5)):
        j = r8.get(f"/v1/incentives?page_size=100&statuses=active&query={q}", 8)
        ms = []
        for x in j.get("programs", []):
            if x.get("instrumentState") != "INSTRUMENT_STATE_OPEN":
                continue
            pid = (x.get("timePeriods") or [{}])[0].get("programId", "")
            prog = next((v for k, v in PROGS.items() if pid.startswith(k)), None)
            if prog:
                ms.append((prog, x["marketSlug"]))
        if n:
            px = index("btc" if "btc" in q else "eth")
            ms = [m for m in ms if m[1].rsplit("-", 1)[1].isdigit()]
            ms = sorted(ms, key=lambda m: abs(float(m[1].rsplit("-", 1)[1]) - px))[:n] if px else []
        out += ms
    return out


def book(item):
    prog, slug = item
    j = r8.get(f"/v1/markets/{slug}/book", 4).get("marketData") or {}
    return dict(p=prog, m=slug, t=round(time.time(), 2), b=r8.near(j.get("bids"), 1), o=r8.near(j.get("offers"), -1), tt=j.get("transactTime"), ok=bool(j))


if __name__ == "__main__":
    end = time.time() + HOURS * 3600
    pool = ThreadPoolExecutor(8)
    ms, last = [], 0
    while time.time() < end:
        tick = time.time()
        if tick - last > 600:
            new = markets()
            ms, last = (new or ms), tick
        with (OUT / "books.jsonl").open("a") as f:
            for r in pool.map(book, ms):
                f.write(json.dumps(r) + "\n")
        time.sleep(max(0, tick + 30 - time.time()))
    print("finished", flush=True)
