"""PS-017 recorder: early-window signals on Polymarket US 15-minute crypto markets. For every window: Coinbase
public trades of the last minute before the open (taker side and size), then the venue's book top and last-trade
fields every 2 s for the first 70 s, for all eight coins. Keyless reads only; no orders.
Output $PS_DATA_DIR/ps017/{cb,ticks,outcomes}.jsonl (not in git)."""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ps016_shadow as sh

OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps017"
OUT.mkdir(parents=True, exist_ok=True)
HOURS = float(sys.argv[1]) if len(sys.argv) > 1 else 1.9
CB = {"btc": "BTC-USD", "eth": "ETH-USD", "sol": "SOL-USD", "xrp": "XRP-USD", "doge": "DOGE-USD"}


def cb(c):
    try:
        req = urllib.request.Request(f"https://api.exchange.coinbase.com/products/{CB[c]}/trades?limit=1000", headers={"User-Agent": "research-reader/1.0"})
        tr = json.load(urllib.request.urlopen(req, timeout=5))
        return dict(coin=c, t=round(time.time(), 2), tr=[[x["time"], x["side"], x["size"], x["price"]] for x in tr])
    except Exception as e:
        return dict(coin=c, t=round(time.time(), 2), tr=[], err=str(e)[:60])


if __name__ == "__main__":
    end = time.time() + HOURS * 3600
    pool = ThreadPoolExecutor(8)
    pend = []
    while True:
        T = (int(time.time()) // 900 + 1) * 900
        if T + 80 > end:
            break
        time.sleep(max(0, T - 1.0 - time.time()))
        with (OUT / "cb.jsonl").open("a") as f:
            for r in pool.map(cb, list(CB)):
                r["w"] = T
                f.write(json.dumps(r) + "\n")
        time.sleep(max(0, T + 2 - time.time()))
        with (OUT / "ticks.jsonl").open("a") as f:
            while time.time() < T + 100:   # 2026-12-22: to T+100 so the first copy dated after T+60 is always read
                tick = time.time()
                for r in pool.map(lambda c: sh.snap(c, T), sh.COINS):
                    f.write(json.dumps(r) + "\n")
                f.flush()
                time.sleep(max(0, tick + 2 - time.time()))
        pend.append((T + 900 + 240, [(c, T) for c in sh.COINS]))
        for due, s in [p for p in pend if time.time() >= p[0]]:
            pend.remove((due, s))
            sh.OUT = OUT
            sh.settle(s)
    print("finished", flush=True)
