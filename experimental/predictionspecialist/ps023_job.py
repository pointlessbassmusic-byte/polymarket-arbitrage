"""PS-023 job for the box's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)      calls only reader.get(path, params); GET under /trade-api/v2; stops on Refused.

What it does: the streak-reversal test (PS-014 on Polymarket US, T-965/T-967 on the coins) replicated on KALSHI's own
15-minute crypto markets, with Kalshi's own results, quotes and fee. Research only: public market data in, files out.
No order, no account endpoint, no key handling.

Call bound: at most MAX_CALLS = 1,200 reader.get calls (about 10 minutes at two a second). Expected about 520:
  listings   5 series x about 6 pages                          =  30
  candles    one batch call per 11 consecutive close times     = 490   (55 tickers x 165 minutes, under the 10,000 cap)
Resumable: every response is cached under out_dir/raw/ps023 (stays on the box).
Summary: out_dir/summary/ps023.json, the registered rows only (a few kB, no account data).
"""
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

T0 = int(datetime(2026, 10, 28, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 22, tzinfo=timezone.utc).timestamp())
SER = {"btc": "KXBTC15M", "eth": "KXETH15M", "sol": "KXSOL15M", "xrp": "KXXRP15M", "doge": "KXDOGE15M"}
MAX_CALLS = 1200


class Budget(RuntimeError):
    pass


def ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def px(d):
    """A candle's quote close in dollars, from close_dollars or close (cents)."""
    d = d or {}
    if d.get("close_dollars") not in (None, ""):
        return float(d["close_dollars"])
    if d.get("close") not in (None, ""):
        return float(d["close"]) / 100
    return None


def kfee(p):
    return math.ceil(7 * 100 * p * (1 - p) - 1e-9) / 10000


class Cache:
    def __init__(self, reader, raw):
        self.r, self.raw, self.calls = reader, raw, 0
        raw.mkdir(parents=True, exist_ok=True)

    def get(self, name, path, params):
        f = self.raw / (name + ".json")
        if f.exists():
            return json.loads(f.read_text())
        if self.calls >= MAX_CALLS:
            raise Budget("call bound reached")
        self.calls += 1
        j = self.r.get(path, params)
        f.write_text(json.dumps(j))
        return j


def fetch(c):
    """-> {(coin, close): dict(result, open, q={minute: (yes_bid, yes_ask)})}"""
    M = {}
    for coin, s in SER.items():
        cur, page = None, 0
        while True:
            j = c.get(f"list_{s}_{page}", "/markets", dict(series_ticker=s, min_close_ts=T0, max_close_ts=T1 - 1, limit=1000, **({"cursor": cur} if cur else {})))
            for m in j.get("markets") or []:
                if m.get("result") in ("yes", "no"):
                    M[m["ticker"]] = dict(coin=coin, close=ts(m["close_time"]), up=m["result"] == "yes", q={})
            cur, page = j.get("cursor"), page + 1
            if not cur or not j.get("markets"):
                break
    closes = sorted({m["close"] for m in M.values()})
    by = defaultdict(list)
    for t, m in M.items():
        by[m["close"]].append(t)
    i = 0
    while i < len(closes):
        ch = [closes[i]]
        while i + len(ch) < len(closes) and closes[i + len(ch)] - ch[0] <= 150 * 60 and len(ch) < 11:
            ch.append(closes[i + len(ch)])
        i += len(ch)
        tick = [t for x in ch for t in by[x]]
        j = c.get(f"cand_{ch[0]}", "/markets/candlesticks", dict(market_tickers=",".join(tick), start_ts=ch[0] - 900, end_ts=ch[-1], period_interval=1))
        for x in j.get("markets") or []:
            m = M.get(x.get("market_ticker"))
            if not m:
                continue
            for k in x.get("candlesticks") or []:
                mins = round((k["end_period_ts"] - (m["close"] - 900)) / 60)
                if 1 <= mins <= 3:
                    m["q"][mins] = (px(k.get("yes_bid")), px(k.get("yes_ask")))
    return M


def stat(v):
    """v: [(x, cluster)] -> mean in cents with a close-time-clustered standard error."""
    n = len(v)
    if not n:
        return dict(n=0)
    m = sum(x for x, _ in v) / n
    cl = defaultdict(float)
    for x, g in v:
        cl[g] += x - m
    G = len(cl)
    se = math.sqrt(sum(e * e for e in cl.values()) * G / max(G - 1, 1)) / n
    return dict(n=n, close_times=G, mean_c=round(100 * m, 3), se_c=round(100 * se, 3), t=round(m / se, 2) if se else None)


def score(M):
    W = {(m["coin"], m["close"]): m for m in M.values()}
    rows, drop = [], defaultdict(int)
    for (coin, close), m in W.items():
        # streak of the windows that ended at close-900, close-1800, ...: all must be listed and settled
        n, last = 0, None
        for k in range(1, 12):
            p = W.get((coin, close - 900 * k))
            if p is None or (last is not None and p["up"] != last):
                break
            last, n = p["up"], n + 1
        if n == 0:
            drop["no previous window"] += 1
            continue
        first = W[(coin, close - 900)]["up"]
        yes = not first                                   # the reversal side: Up (YES) after a run of Down
        q = m["q"].get(1)
        if not q or q[0] is None or q[1] is None or not (q[0] > 0 and q[1] < 1):
            drop["no two-sided quote at minute 1"] += 1
            continue
        ask, bid = (q[1], q[0]) if yes else (1 - q[0], 1 - q[1])
        if not (0.05 <= ask <= 0.95):
            drop["ask outside 0.05-0.95"] += 1
            continue
        win = float(m["up"] == yes)
        later = [m["q"].get(k) for k in (2, 3)]
        la = [(x[1] if yes else 1 - x[0]) for x in later if x and x[0] is not None and x[1] is not None]
        rows.append(dict(coin=coin, close=close, n=n, ask=ask, bid=bid, win=win, taker=win - ask - kfee(ask), maker=win - bid,
                         thr=bool(la) and min(la) < bid - 1e-9, tch=bool(la) and min(la) <= bid + 1e-9))
    out = dict(windows=len(W), first_close=min(m["close"] for m in M.values()) if M else None,
               last_close=max(m["close"] for m in M.values()) if M else None, entries=len(rows), dropped=dict(drop))

    def block(sub):
        if not sub:
            return dict(n=0)
        b = dict(mean_ask=round(sum(r["ask"] for r in sub) / len(sub), 4), win_rate=round(sum(r["win"] for r in sub) / len(sub), 4),
                 taker=stat([(r["taker"], r["close"]) for r in sub]),
                 maker_every_bid_filled=stat([(r["maker"], r["close"]) for r in sub]),
                 maker_through=stat([(r["maker"], r["close"]) for r in sub if r["thr"]]),
                 maker_touch=stat([(r["maker"], r["close"]) for r in sub if r["tch"]]),
                 maker_never_touched=stat([(r["maker"], r["close"]) for r in sub if not r["tch"]]))
        return b
    S = [r for r in rows if r["n"] >= 3]
    out["PRIMARY streak>=3"] = block(S)
    cs = sorted(r["close"] for r in S)
    if cs:
        h = cs[len(cs) // 2]
        out["streak>=3 first half"] = block([r for r in S if r["close"] < h])
        out["streak>=3 second half"] = block([r for r in S if r["close"] >= h])
    for lab, f in (("streak=3", lambda r: r["n"] == 3), ("streak=4", lambda r: r["n"] == 4), ("streak>=5", lambda r: r["n"] >= 5),
                   ("CONTROL streak 1-2", lambda r: r["n"] <= 2)):
        out[lab] = block([r for r in rows if f(r)])
    for coin in SER:
        out[f"streak>=3 {coin}"] = block([r for r in S if r["coin"] == coin])
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    c = Cache(reader, out_dir / "raw" / "ps023")
    status, rows = "complete", {}
    try:
        rows = score(fetch(c))
    except Budget:
        status = "stopped at the call bound; rerun to resume from the cache"
    except Exception as e:  # the reader's Refused (401/403/429): stop, keep the cache
        if type(e).__name__ != "Refused":
            raise
        status = "stopped: " + str(e)[:120]
    s = dict(test="PS-023", status=status, calls_this_run=c.calls, rows=rows,
             note="returns in cents per contract held to settlement; taker net of the Kalshi 100-lot fee; maker fee 0; clusters = close times")
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "ps023.json").write_text(json.dumps(s, indent=1))
    return s


class _Fake:
    def __init__(self):
        self.calls = 0

    def get(self, path, params=None):
        import random
        self.calls += 1
        p = params or {}
        if path == "/markets":
            s, page = p["series_ticker"], int(p.get("cursor") or 0)
            ms = []
            for i in range(page * 1000, min((page + 1) * 1000, 5280)):
                cl = T0 + 900 * (i + 1)
                ms.append(dict(ticker=f"{s}-{cl}", close_time=datetime.fromtimestamp(cl, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                               result="yes" if random.Random(f"{s}{cl}").random() < 0.5 else "no"))
            return dict(markets=ms, cursor=str(page + 1) if (page + 1) * 1000 < 5280 else "")
        out = []
        for t in p["market_tickers"].split(","):
            cl = int(t.rsplit("-", 1)[1])
            rg = random.Random(t)
            b = round(rg.uniform(0.44, 0.52), 2)
            out.append(dict(market_ticker=t, candlesticks=[dict(end_period_ts=cl - 900 + 60 * k, yes_bid=dict(close_dollars=f"{b + 0.01 * rg.randint(-2, 2):.4f}"),
                                                                yes_ask=dict(close_dollars=f"{b + 0.02 + 0.01 * rg.randint(-2, 2):.4f}")) for k in range(1, 16)]))
        return dict(markets=out)


if __name__ == "__main__":
    import sys
    import tempfile
    if sys.argv[1:] == ["selftest"]:
        with tempfile.TemporaryDirectory() as d:
            f = _Fake()
            s = job(f, d)
            r = s["rows"]
            print(s["status"], "calls", f.calls, {k: r[k] for k in ("windows", "entries", "dropped")})
            print(json.dumps(r["PRIMARY streak>=3"]))
            print(json.dumps(r["CONTROL streak 1-2"]["taker"]))
