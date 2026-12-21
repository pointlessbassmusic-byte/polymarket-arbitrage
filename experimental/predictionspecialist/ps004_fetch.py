"""PS-004 fetch: every settled market of the group A series in the registered window, plus final-minutes candles.
Resume-safe; raw output under $PS_DATA_DIR/ps004 (not in git)."""
import json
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
    ms = sorted(json.loads(mf.read_text()), key=lambda m: m["close_time"])
    log(s, "markets total", len(ms))
    cf = OUT / f"{s}_candles.jsonl"
    done = {json.loads(l)["ticker"] for l in cf.read_text().splitlines()} if cf.exists() else set()
    todo = [m for m in ms if m["ticker"] not in done]
    for i in range(0, len(todo), 100):
        ch = todo[i:i + 100]
        a = min(ts(m["close_time"]) for m in ch) - 13 * 60
        b = max(ts(m["close_time"]) for m in ch)
        j = kx.g("/markets/candlesticks", {"market_tickers": ",".join(m["ticker"] for m in ch), "start_ts": a, "end_ts": b, "period_interval": 1}) or {}
        got = {x["market_ticker"]: x["candlesticks"] for x in j.get("markets", [])}
        with cf.open("a") as f:
            for m in ch:
                c = [[k["end_period_ts"], (k.get("yes_bid") or {}).get("close_dollars"), (k.get("yes_ask") or {}).get("close_dollars"), k.get("volume_fp")] for k in got.get(m["ticker"], [])]
                f.write(json.dumps({"ticker": m["ticker"], "c": c}) + "\n")
        log(s, "candles", i + len(ch), "/", len(todo), "n", sum(len(v) for v in got.values()))
log("finished")
