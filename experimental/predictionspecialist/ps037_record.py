"""PS-037 recorder: Polymarket US 5-minute books for BTC, ETH, SOL and XRP. Two keyless views (book and bbo), each a copy
refreshed about every 30 s at its own moment, read every 10 s (under one call a second). No orders.
A 401 or 403 ends the program; a 429 pauses it for five minutes. Output $PS_DATA_DIR/ps037/ticks.jsonl (not in git)."""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

G = "https://gateway.polymarket.us"
COINS = ("btc", "eth", "sol", "xrp")
OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps037"
state = {"stop": None, "pause": 0.0}


def slug(c, w):
    return ("cpc" if c == "btc" else "cpc" + c) + datetime.fromtimestamp(w, timezone.utc).strftime(f"-{c}-updown-5m-%Y-%m-%d-%H%Mz")


def view(k):
    c, w, e = k
    try:
        req = urllib.request.Request(f"{G}/v1/markets/{slug(c, w)}/{e}", headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
        m = json.load(urllib.request.urlopen(req, timeout=4))["marketData"]
    except urllib.error.HTTPError as x:
        if x.code in (401, 403):
            state["stop"] = x.code
        if x.code == 429:
            state["pause"] = time.time() + 300
        return None
    except Exception:
        return None
    v = lambda x: (x or {}).get("value")
    if e == "book":
        s, b, o = m.get("stats") or {}, m.get("bids") or [], m.get("offers") or []
        r = dict(bid=v(b[0]["px"]) if b else None, ask=v(o[0]["px"]) if o else None, bq=b[0]["qty"] if b else None, aq=o[0]["qty"] if o else None,
                 ltp=v(s.get("lastTradePx")), vol=s.get("sharesTraded"), tt=m.get("transactTime"))
    else:
        r = dict(bid=v(m.get("bestBid")), ask=v(m.get("bestAsk")), ltp=v(m.get("lastTradePx")), vol=m.get("sharesTraded"), tt=(m.get("lastPriceSample") or {}).get("ts"))
    return dict(c=c, w=w, e=e, t=round(time.time(), 2), **r)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    end = time.time() + (float(sys.argv[1]) if len(sys.argv) > 1 else 1.9) * 3600
    pool, seen = ThreadPoolExecutor(4), {}
    with (OUT / "ticks.jsonl").open("a") as f:
        while time.time() < end and not state["stop"]:
            tick = time.time()
            if tick < state["pause"]:
                time.sleep(5)
                continue
            w = int(tick) // 300 * 300
            if tick - w >= 12:
                for r in pool.map(view, [(c, w, e) for c in COINS for e in ("book", "bbo")]):
                    if r and r["tt"] and seen.get((r["c"], r["e"])) != (w, r["tt"]):
                        seen[(r["c"], r["e"])] = (w, r["tt"])
                        f.write(json.dumps(r) + "\n")
                f.flush()
            time.sleep(max(0, tick + 10 - time.time()))
    print("finished", state, flush=True)
