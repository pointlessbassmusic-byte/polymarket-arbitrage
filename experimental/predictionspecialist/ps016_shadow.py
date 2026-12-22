"""PS-016 paper shadow (stage 1 of Mandel's T-967): Polymarket US 15-minute crypto windows. After a streak of 3+
same-direction windows on a market, log the post-only bid that WOULD be placed on the reversal side at the open,
then the best bid and ask, sizes and the venue's last-trade fields every second for five minutes.
No order is placed; there is no order code here. Keyless reads only. Output $PS_DATA_DIR/ps016 (not in git)."""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

G = "https://gateway.polymarket.us"
COINS = ["btc", "eth", "sol", "xrp", "doge", "bnb", "hype", "zec"]
OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps016"
OUT.mkdir(parents=True, exist_ok=True)
HOURS = float(sys.argv[1]) if len(sys.argv) > 1 else 1.9


def get(path, timeout=4):
    try:
        req = urllib.request.Request(G + path, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
        return json.load(urllib.request.urlopen(req, timeout=timeout))
    except Exception as e:
        return {"error": str(e)[:80]}


def mslug(c, w):
    return ("cpc" if c == "btc" else "cpc" + c) + "-" + eslug(c, w)


def eslug(c, w):
    return datetime.fromtimestamp(w, timezone.utc).strftime(f"{c}-updown-15m-%Y-%m-%d-%H%Mz")


def boundary(c, T):
    """(the index candle stamped T-1, the mean of the 60 candles T-60..T-1). Since the 2026-12-22 amendment the first
    is the boundary value: the keyless one-second candle is already the trailing 60 s settlement average, and the candle
    stamped T-1 equalled the venue's settlement value in 185 of 185 recorded windows. The mean is kept for comparison."""
    for _ in range(3):
        j = get(f"/v1/asset-prices/history?assets=crypto:{c}&from={T - 60}&to={T + 1}&bucket=ASSET_PRICE_BUCKET_1S", 6)
        d = {int(k["timestamp"]): float(k["close"]) for s in j.get("series", []) for k in s.get("candles", [])}
        a = [d.get(t) for t in range(T - 60, T)]
        if all(x is not None for x in a):
            return a[-1], sum(a) / 60
        time.sleep(1.2)
    return None, None


def snap(c, w):
    t0 = time.time()
    md = get(f"/v1/markets/{mslug(c, w)}/book", 1.5).get("marketData") or {}
    st = md.get("stats") or {}
    b, o = md.get("bids") or [], md.get("offers") or []
    return dict(coin=c, w=w, t=round(time.time(), 3), rt=round(time.time() - t0, 3),
                bid=b and [b[0]["px"]["value"], b[0]["qty"]], ask=o and [o[0]["px"]["value"], o[0]["qty"]],
                ltp=(st.get("lastTradePx") or {}).get("value"), ltq=st.get("lastTradeQty"), ltt=st.get("lastTradeSetTime"), vol=st.get("sharesTraded"), tt=md.get("transactTime"))


def settle(sig):
    with (OUT / "outcomes.jsonl").open("a") as f:
        for c, w in sig:
            mk = ((get(f"/v1/events/slug/{eslug(c, w)}", 8).get("event") or {}).get("markets") or [{}])[0]
            a = mk.get("assetPriceTerms") or {}
            f.write(json.dumps(dict(coin=c, w=w, status=mk.get("status"), prices=mk.get("outcomePrices"),
                                    strike=(a.get("priceToBeat") or {}).get("value"), settle=(a.get("settlementPrice") or {}).get("value"))) + "\n")


if __name__ == "__main__":
    end = time.time() + HOURS * 3600
    pool = ThreadPoolExecutor(8)
    T = int(time.time()) // 900 * 900
    A = {c: {} for c in COINS}   # boundary time -> average
    for c in COINS:              # the last nine boundaries, so streaks up to 8 are known at the first open
        for k in range(9):
            A[c][T - 900 * k] = boundary(c, T - 900 * k)[0]
    pend = []
    while True:
        T += 900
        if T + 310 > end:
            break
        time.sleep(max(0, T + 2.5 - time.time()))
        sig = []
        with (OUT / "signals.jsonl").open("a") as f:
            for c, (a, b) in zip(COINS, pool.map(lambda c: boundary(c, T), COINS)):
                A[c][T] = a
                outs = []
                for k in range(0, 9):   # outcome of the window that ended at T-900k
                    x, y = A[c].get(T - 900 * k), A[c].get(T - 900 * (k + 1))
                    if x is None or y is None:
                        break
                    outs.append(x >= y)
                n = 0
                for u in outs:
                    if u != outs[0]:
                        break
                    n += 1
                row = dict(coin=c, w=T, t=round(time.time(), 2), avgA=a, avgB=b, last_up=outs[0] if outs else None, streak=n, signal=n >= 3,
                           side=("no" if outs[0] else "yes") if n >= 3 else None)
                f.write(json.dumps(row) + "\n")
                if n >= 3:
                    sig.append((c, T))
        with (OUT / "ticks.jsonl").open("a") as f:
            while sig and time.time() < T + 302:
                tick = time.time()
                for r in pool.map(lambda k: snap(*k), sig):
                    f.write(json.dumps(r) + "\n")
                f.flush()
                time.sleep(max(0, tick + 1 - time.time()))
        pend.append((T + 900 + 240, sig))
        for due, s in [p for p in pend if time.time() >= p[0]]:
            pend.remove((due, s))
            settle(s)
        A = {c: {t: v for t, v in d.items() if t > T - 900 * 12} for c, d in A.items()}
    (OUT / "pending.json").write_text(json.dumps([s for _, s in pend]))
    print("finished", flush=True)
