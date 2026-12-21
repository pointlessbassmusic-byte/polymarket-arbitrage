# ruff: noqa
# T-933 script (keyless Kalshi reads). The ticker list and windows come from a private trade record kept out of git.
import os
import json, time
from pathlib import Path
import httpx, pandas as pd
R = Path(os.environ.get("MANDEL_TRADES_DIR", "mandel/ml_data/user_trades"))
OUT = R / "public_trades.jsonl"
B = "https://api.elections.kalshi.com/trade-api/v2"
d = pd.read_csv(R / "kalshi_realized.csv"); d = d[d.market_ticker.str.match(r"KX(BTCD|BTC15M)-")]
for c in ("open_timestamp", "close_timestamp"): d[c] = pd.to_datetime(d[c], utc=True)
win = d.groupby("market_ticker").agg(a=("open_timestamp", "min"), b=("close_timestamp", "max"))
src = {json.loads(l)["ticker"]: json.loads(l)["src"] for l in (R / "candles.jsonl").read_text().splitlines()}
done = {json.loads(l)["ticker"] for l in OUT.read_text().splitlines()} if OUT.exists() else set()
c = httpx.Client(timeout=30)
def get(u, p):
    for k in range(8):
        r = c.get(u, params=p)
        if r.status_code == 429 or r.status_code >= 500: time.sleep(min(60, 3 * 2 ** k)); continue
        if r.status_code == 404: return None
        r.raise_for_status(); return r.json()
for i, t in enumerate([t for t in win.index if t not in done]):
    p = {"ticker": t, "min_ts": int(win.loc[t, "a"].timestamp()) - 600, "max_ts": int(win.loc[t, "b"].timestamp()) + 3600, "limit": 1000}
    url = f"{B}/historical/trades" if src.get(t) == "historical" else f"{B}/markets/trades"
    rows, cur, pages = [], None, 0
    while True:
        q = dict(p, **({"cursor": cur} if cur else {}))
        j = get(url, q) or {}
        rows += [{k: x.get(k) for k in ("created_time", "count_fp", "yes_price_dollars", "taker_side")} for x in j.get("trades") or []]
        cur = j.get("cursor"); pages += 1
        time.sleep(1.1)
        if not cur or not j.get("trades") or pages > 60: break
    with OUT.open("a") as f: f.write(json.dumps({"ticker": t, "trades": rows}) + "\n")
    if i % 25 == 0: print(i, t, len(rows), flush=True)
print("finished", flush=True)
