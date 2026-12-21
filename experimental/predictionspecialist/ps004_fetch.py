"""PS-004 fetch: every settled market of the group A series in the registered window, plus final-minutes candles.
Resume-safe; raw output under $PS_DATA_DIR/ps004 (not in git)."""
import json
import os
import sys
import time
from datetime import datetime, timezone

import kx

T0 = int(datetime(2026, 10, 28, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp())
SERIES = sys.argv[1:] or ["KXBTC15M", "KXETH15M", "KXSOL15M", "KXXRP15M", "KXDOGE15M"]
OUT = kx.DATA / "ps004"
OUT.mkdir(parents=True, exist_ok=True)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, kx.stats, round(kx.PACE, 1), flush=True)


def ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


for s in SERIES:
    mf = OUT / f"{s}_markets.json"
    if not mf.exists():
        ms = []
        for m in kx.paged("/markets", {"series_ticker": s, "min_close_ts": T0, "max_close_ts": T1 - 1, "limit": 1000}, "markets"):
            ms.append({k: m.get(k) for k in ("ticker", "event_ticker", "close_time", "open_time", "result", "status", "floor_strike", "cap_strike", "strike_type", "volume_fp", "expiration_value")})
            if len(ms) % 1000 == 0:
                log(s, "markets", len(ms))
        mf.write_text(json.dumps(ms))
# Candles: the batch endpoint caps tickers x minutes at 10,000 a call, so group the series by close time:
# 11 consecutive close times x 5 series = 55 tickers over 162 minutes.
allm = {s: json.loads((OUT / f"{s}_markets.json").read_text()) for s in SERIES}
by_close = {}
for s in SERIES:
    for m in allm[s]:
        by_close.setdefault(ts(m["close_time"]), []).append(m["ticker"])
log("close times", len(by_close))
cf = OUT / "candles.jsonl"
done = {json.loads(l)["ticker"] for l in cf.read_text().splitlines()} if cf.exists() else set()
# Blocks of up to 11 consecutive close times, fixed from the full list, then shuffled with the registered seed so
# that any prefix of the pull is a random sample of blocks (amendment of 2026-12-21, before any candle was read).
allc = sorted(by_close)
blocks, i = [], 0
while i < len(allc):
    ch = [allc[i]]
    while i + len(ch) < len(allc) and allc[i + len(ch)] - ch[0] <= 150 * 60 and len(ch) < 11:
        ch.append(allc[i + len(ch)])
    blocks.append(ch)
    i += len(ch)
import random
random.Random(20261221).shuffle(blocks)
NB = int(os.environ.get("PS004_BLOCKS", "190"))
log("blocks", len(blocks), "pulling first", NB)
for bi, ch in enumerate(blocks[:NB]):
    if all(t in done for c in ch for t in by_close[c]):
        continue
    tick = [t for c in ch for t in by_close[c]]
    j = kx.g("/markets/candlesticks", {"market_tickers": ",".join(tick), "start_ts": ch[0] - 12 * 60, "end_ts": ch[-1], "period_interval": 1}) or {}
    got = {x["market_ticker"]: x["candlesticks"] for x in j.get("markets", [])}
    with cf.open("a") as f:
        for t in tick:
            c = [[k["end_period_ts"], (k.get("yes_bid") or {}).get("close_dollars"), (k.get("yes_ask") or {}).get("close_dollars"), k.get("volume_fp")] for k in got.get(t, [])]
            f.write(json.dumps({"ticker": t, "c": c}) + "\n")
    log("block", bi, "/", NB, "n", sum(len(v) for v in got.values()))
log("finished")
