"""PS-030 fetch: outcomes of 15-minute windows from Alpaca market data, 2023-01-01 on. Coins: one-minute quote bars, kept
only for the last minute of each window, whose (o+h+l+c)/4 stands in for the venue's 60-second settlement average. Funds
(gold, silver, oil, gas, S&P): 15-minute bars of the regular session. Read-only, at most 2 calls a second in all, long wait on
429, stops on a refusal, resume-safe by symbol and month. Output $PS_DATA_DIR/ps030 (not in git)."""
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

G = "https://data.alpaca.markets/"
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "BCH", "ADA", "BNB", "HYPE", "ZEC"]
FUNDS = ["GLD", "SLV", "USO", "UNG", "SPY"]
OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps030"
END = "2026-12-22T22:30:00Z"
lock, slot = threading.Lock(), [0.0]


def get(path, q):
    for i in range(6):
        with lock:
            t = max(time.time(), slot[0])
            slot[0] = t + 0.5
        time.sleep(max(0, t - time.time()))
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(G + path + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "research-reader/1.0"}), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404):
                raise RuntimeError(f"refused {e.code} {q.get('symbols')}")
            with lock:
                slot[0] = time.time() + (120 if e.code == 429 else 5)
        except Exception:
            time.sleep(5 * (i + 1))
    raise RuntimeError("gave up")


def ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def job(a):
    sym, kind, lo, hi = a
    f = OUT / f"{sym}_{lo[:7]}.json"
    if f.exists():
        return
    coin = kind == "coin"
    s = sym + "/USD" if coin else sym
    q = dict(symbols=s, timeframe="1Min" if coin else "15Min", start=lo, end=hi, limit=10000)
    if not coin:
        q.update(feed="sip", adjustment="raw")
    rows = []
    while True:
        j = get("v1beta3/crypto/us/bars" if coin else "v2/stocks/bars", q)
        for b in (j.get("bars") or {}).get(s, []):
            t = ts(b["t"])
            if not coin:
                rows.append([t, b["o"], b["c"]])
            elif t % 900 == 840:
                rows.append([t - 840, (b["o"] + b["h"] + b["l"] + b["c"]) / 4])
        if not j.get("next_page_token"):
            break
        q["page_token"] = j["next_page_token"]
    f.write_text(json.dumps(rows))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    ms = [f"{y}-{m:02d}-01T00:00:00Z" for y in (2023, 2024, 2025, 2026) for m in range(1, 13)] + [END]
    jobs = [(s, k, a, b) for a, b in zip(ms, ms[1:]) for k, L in (("coin", COINS), ("fund", FUNDS)) for s in L]
    with ThreadPoolExecutor(8) as p:
        list(p.map(job, jobs))
    print("done", len(list(OUT.glob("*.json"))), "of", len(jobs), flush=True)
