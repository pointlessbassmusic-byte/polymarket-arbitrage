"""PS-003 fetch: minute-end quotes of the hourly threshold ladder and range buckets around the money, for the
seeded close hours in draws/ps003_close_hours.json. One batch-candle call per coin-hour (100 tickers x 60 minutes).
The money is located by the strike of the 15-minute market closing on the same hour (the index average 15 minutes
earlier), from the PS-004 market lists. Resume-safe; raw output under $PS_DATA_DIR/ps003 (not in git)."""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import kx

HERE = Path(__file__).parent
OUT = kx.DATA / "ps003"
OUT.mkdir(parents=True, exist_ok=True)
COINS = {"BTC": dict(step=100, d="KXBTCD", r="KXBTC", m15="KXBTC15M", dec=0),
         "ETH": dict(step=5, d="KXETHD", r="KXETH", m15="KXETH15M", dec=1)}
NSIDE = 25  # strikes each side of the money
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 150


def ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def tickers(coin, tag, spot):
    c = COINS[coin]
    j0 = int(spot // c["step"])
    th, bk = [], []
    for j in range(j0 - NSIDE + 1, j0 + NSIDE + 1):
        lo = j * c["step"]
        th.append((f"{c['d']}-{tag}-T{lo - 0.01:.2f}", lo - 0.01))
        mid = lo + c["step"] / 2
        bk.append((f"{c['r']}-{tag}-B{int(mid)}", lo))  # bucket named by its midpoint, truncated (B45850, B1502)
    return th, bk


if __name__ == "__main__":
    draw = json.loads((HERE / "draws/ps003_close_hours.json").read_text())
    strikes = {}
    for coin, c in COINS.items():
        for m in json.loads((kx.DATA / "ps004" / f"{c['m15']}_markets.json").read_text()):
            strikes[(coin, m["close_time"])] = (m["ticker"], m["floor_strike"])
    of = OUT / "quotes.jsonl"
    done = {(json.loads(l)["coin"], json.loads(l)["close"]) for l in of.read_text().splitlines()} if of.exists() else set()
    for n, h in enumerate(draw["close_hours"][:LIMIT]):
        for coin in COINS:
            if (coin, h) in done:
                continue
            if (coin, h) not in strikes or not strikes[(coin, h)][1]:
                rec = dict(coin=coin, close=h, skip="no 15-minute market on this hour")
            else:
                t15, s = strikes[(coin, h)]
                th, bk = tickers(coin, draw["event_tag"][h], s)
                j = kx.g("/markets/candlesticks", {"market_tickers": ",".join(t for t, _ in th + bk), "start_ts": ts(h) - 3600, "end_ts": ts(h), "period_interval": 1}) or {}
                got = {x["market_ticker"]: [[k["end_period_ts"], (k.get("yes_bid") or {}).get("close_dollars"), (k.get("yes_ask") or {}).get("close_dollars")] for k in x["candlesticks"]] for x in j.get("markets", [])}
                rec = dict(coin=coin, close=h, t15=t15, s15=s, th=[[t, k, got.get(t, [])] for t, k in th], bk=[[t, k, got.get(t, [])] for t, k in bk])
            with of.open("a") as f:
                f.write(json.dumps(rec) + "\n")
        if n % 5 == 0:
            print(time.strftime("%H:%M:%S"), n, h, kx.stats, round(kx.PACE, 1), flush=True)
    print("finished", flush=True)
