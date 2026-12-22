"""PS-004 group B job for the box's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)      calls only reader.get(path, params); GET under /trade-api/v2; stops on Refused.

What it does: the cells of PS-004 that were registered on 2026-12-21 and deferred for lack of read budget: the
late favourite (ask 0.95-0.99, held to settlement, net of the taker fee) on the HOURLY ladders of ETH, SOL, XRP and
DOGE (KXETHD, KXSOLD, KXXRPD, KXDOGED; KXBTCD is Hurst's and is not read). Research only: public market data in,
files out. No order, no account endpoint, no key handling.

Call bound: at most MAX_CALLS = 6,000 reader.get calls (about 50 minutes at two a second). Expected about 4,000:
  listings   4 series, about 150 pages of 1,000 markets in all
  candles    the final 12 minutes of every strike, 40 tickers a call (a longer ticker list drew HTTP 414 on the
             box on 2026-12-22), so about 3 calls per close hour, about 3,700 in all
Resumable: responses are cached under out_dir/raw/ps004b (stays on the box).
Summary: out_dir/summary/ps004b.json, the registered cells only (a few kB, no account data).
"""
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

T0 = int(datetime(2026, 10, 28, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp())
SERIES = ["KXETHD", "KXSOLD", "KXXRPD", "KXDOGED"]
MS = [10, 5, 3, 2, 1]
BANDS = {"0.95-0.99": (0.95, 0.99), "0.95-0.97": (0.95, 0.9699), "0.97-0.99": (0.97, 0.99)}
HALF = datetime(2026, 11, 21, 12, tzinfo=timezone.utc).timestamp()
MAX_CALLS = 6000


class Budget(RuntimeError):
    pass


def ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def px(d):
    d = d or {}
    if d.get("close_dollars") not in (None, ""):
        return float(d["close_dollars"])
    if d.get("close") not in (None, ""):
        return float(d["close"]) / 100
    return None


def fee100(p):
    return math.ceil(7 * 100 * p * (1 - p) - 1e-9) / 100


def fee1(p):
    return math.ceil(7 * p * (1 - p) - 1e-9)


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


def rows(c):
    M = {}
    for s in SERIES:
        cur, page = None, 0
        while True:
            j = c.get(f"list_{s}_{page}", "/markets", dict(series_ticker=s, min_close_ts=T0, max_close_ts=T1 - 1, limit=1000, **({"cursor": cur} if cur else {})))
            for m in j.get("markets") or []:
                if m.get("result") in ("yes", "no"):
                    M[m["ticker"]] = (s, ts(m["close_time"]), m["result"])
            cur, page = j.get("cursor"), page + 1
            if not cur or not j.get("markets"):
                break
    by = defaultdict(list)
    for t, (s, cl, _) in M.items():
        by[cl].append(t)
    out, cov = [], defaultdict(int)
    cov["markets"], cov["close_times"] = len(M), len(by)
    for cl in sorted(by):
        tick = sorted(by[cl])
        for part in range(0, len(tick), 40):          # 40 tickers a call: longer lists drew HTTP 414 on the box
            j = c.get(f"cand_{cl}_{part}", "/markets/candlesticks", dict(market_tickers=",".join(tick[part:part + 40]), start_ts=cl - 720, end_ts=cl, period_interval=1))
            for x in j.get("markets") or []:
                if x.get("market_ticker") not in M:
                    continue
                s, _, res = M[x["market_ticker"]]
                q = {k["end_period_ts"]: (px(k.get("yes_bid")), px(k.get("yes_ask"))) for k in x.get("candlesticks") or []}
                for lead in MS:
                    k = q.get(cl - lead * 60)
                    if not k or k[0] is None or k[1] is None:
                        cov[f"no_candle_m{lead}"] += 1
                        continue
                    bid, ask = k
                    side = None
                    if 0.95 <= ask <= 0.99:
                        side, p = "yes", ask
                    elif 0.95 <= round(1 - bid, 4) <= 0.99:
                        side, p = "no", round(1 - bid, 4)
                    if side:
                        win = res == side
                        out.append(dict(series=s, lead=lead, p=p, win=win, close=cl, r100=100 * win - 100 * p - fee100(p), r1=100 * win - 100 * p - fee1(p)))
    return out, dict(cov)


def stat(v, key="r100"):
    n = len(v)
    if not n:
        return dict(n=0)
    mean = sum(r[key] for r in v) / n
    cl = defaultdict(float)
    for r in v:
        cl[r["close"]] += r[key] - mean
    G = len(cl)
    se = math.sqrt(sum(e * e for e in cl.values()) * G / max(G - 1, 1)) / n
    avgp = sum(r["p"] for r in v) / n
    tot = defaultdict(float)
    for r in v:
        tot[r["close"]] += r[key]
    return dict(n=n, close_times=G, avg_ask=round(avgp, 4), loss_rate=round(sum(not r["win"] for r in v) / n, 5),
                break_even_loss=round(1 - avgp - sum(fee100(r["p"]) for r in v) / n / 100, 5),
                net_c=round(mean, 3), se_c=round(se, 3), t=round(mean / se, 2) if se else None, worst_close_time_c=round(min(tot.values()), 0))


def job(reader, out_dir):
    out_dir = Path(out_dir)
    c = Cache(reader, out_dir / "raw" / "ps004b")
    status, res = "complete", {}
    try:
        R, cov = rows(c)
        res = dict(coverage=cov, cells={})
        for lead in MS:
            for b, (lo, hi) in BANDS.items():
                sub = [r for r in R if r["lead"] == lead and lo <= r["p"] <= hi]
                res["cells"][f"m={lead} {b}"] = stat(sub)
        m3 = [r for r in R if r["lead"] == 3]
        res["m=3 0.95-0.99 one-contract fee"] = stat(m3, "r1")
        res["m=3 first half"] = stat([r for r in m3 if r["close"] < HALF])
        res["m=3 second half"] = stat([r for r in m3 if r["close"] >= HALF])
        for s in SERIES:
            res[f"m=3 {s}"] = stat([r for r in m3 if r["series"] == s])
    except Budget:
        status = "stopped at the call bound; rerun to resume from the cache"
    except Exception as e:  # the reader's Refused (401/403/429): stop, keep the cache
        if type(e).__name__ != "Refused":
            raise
        status = "stopped: " + str(e)[:120]
    s = dict(test="PS-004 group B", status=status, calls_this_run=c.calls, rows=res,
             note="cents per contract held to settlement, net of the Kalshi 100-lot taker fee; clusters = close times")
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "ps004b.json").write_text(json.dumps(s, indent=1))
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
            for i in range(page * 1000, min((page + 1) * 1000, 1176 * 30)):
                cl = T0 + 3600 * (i // 30 + 1)
                ms.append(dict(ticker=f"{s}-{cl}-T{i % 30}", close_time=datetime.fromtimestamp(cl, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                               result="yes" if i % 30 < 15 else "no"))
            return dict(markets=ms, cursor=str(page + 1) if (page + 1) * 1000 < 1176 * 30 else "")
        out = []
        for t in p["market_tickers"].split(","):
            k = int(t.rsplit("T", 1)[1])
            rg = random.Random(t)
            a = min(0.99, max(0.01, 0.99 - 0.068 * (k - 0.0) + rg.uniform(-0.01, 0.01))) if k < 15 else max(0.02, 0.5 - 0.035 * (k - 14))
            out.append(dict(market_ticker=t, candlesticks=[dict(end_period_ts=p["end_ts"] - 60 * j, yes_bid=dict(close_dollars=f"{a - 0.01:.4f}"), yes_ask=dict(close_dollars=f"{a:.4f}")) for j in range(0, 12)]))
        return dict(markets=out)


if __name__ == "__main__":
    import sys
    import tempfile
    if sys.argv[1:] == ["selftest"]:
        with tempfile.TemporaryDirectory() as d:
            f = _Fake()
            s = job(f, d)
            print(s["status"], "calls", f.calls, s["rows"]["coverage"])
            print(json.dumps(s["rows"]["cells"]["m=3 0.95-0.99"]))
