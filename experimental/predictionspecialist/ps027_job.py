"""PS-027 job for the box's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)      reader.get only (GET under /trade-api/v2); stops on Refused.

What it does: three registered reads on four Kalshi 15-minute series this desk has catalogued and never tested:
KXGOLD15M, KXEURUSD15M, KXGBPUSD15M (settled on a Pyth price at the exact close time) and KXNEAR15M (CF Benchmarks).
  (a) liveness: windows listed, windows a day, contracts traded, how often the book is two-sided and how wide, by minute;
  (b) PS-023's streak-reversal statistic, unchanged (ps023_job.score), same bar;
  (c) the late-window favourite of PS-004/PS-005 (ask 0.95-0.99 with 5, 3, 2, 1 minutes left), same statistic.
Research only: public market data in, files out. No order, no account endpoint, no key handling.

Call bound: at most MAX_CALLS = 1,500 reader.get calls (about 12 minutes at two a second). Expected about 520:
  series     4 (fee fields)
  listings   4 series x about 6 pages                              =  25
  candles    one batch call per 11 consecutive close times, at most 40 tickers a call, about 490
Resumable: responses are cached under out_dir/raw/ps027 (stays on the box).
Summary: out_dir/summary/ps027.json (a few kB, no account data).
"""
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import ps023_job as base

T0, T1 = base.T0, base.T1
SER = {"gold": "KXGOLD15M", "eurusd": "KXEURUSD15M", "gbpusd": "KXGBPUSD15M", "near": "KXNEAR15M"}
MAX_CALLS = 1500
LEADS = (5, 3, 2, 1)


class Cache(base.Cache):
    def get(self, name, path, params):
        f = self.raw / (name + ".json")
        if f.exists():
            return json.loads(f.read_text())
        if self.calls >= MAX_CALLS:
            raise base.Budget("call bound reached")
        self.calls += 1
        j = self.r.get(path, params)
        f.write_text(json.dumps(j))
        return j


def fetch(c):
    fees, M = {}, {}
    for name, s in SER.items():
        j = (c.get(f"series_{s}", f"/series/{s}", None) or {}).get("series") or {}
        fees[name] = dict(fee_type=j.get("fee_type"), fee_multiplier=j.get("fee_multiplier"))
        cur, page = None, 0
        while True:
            j = c.get(f"list_{s}_{page}", "/markets", dict(series_ticker=s, min_close_ts=T0, max_close_ts=T1 - 1, limit=1000, **({"cursor": cur} if cur else {})))
            for m in j.get("markets") or []:
                if m.get("result") in ("yes", "no"):
                    v = m.get("volume_fp", m.get("volume"))
                    M[m["ticker"]] = dict(coin=name, close=base.ts(m["close_time"]), up=m["result"] == "yes", q={}, vol=float(v) if v not in (None, "") else None)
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
        for part in range(0, len(tick), 40):
            j = c.get(f"cand_{ch[0]}_{part}", "/markets/candlesticks", dict(market_tickers=",".join(tick[part:part + 40]), start_ts=ch[0] - 900, end_ts=ch[-1], period_interval=1))
            for x in j.get("markets") or []:
                m = M.get(x.get("market_ticker"))
                if not m:
                    continue
                for k in x.get("candlesticks") or []:
                    mins = round((k["end_period_ts"] - (m["close"] - 900)) / 60)
                    if 1 <= mins <= 15:
                        m["q"][mins] = (base.px(k.get("yes_bid")), base.px(k.get("yes_ask")))
    return M, fees


def two_sided(q):
    return bool(q) and q[0] is not None and q[1] is not None and q[0] > 0 and q[1] < 1


def liveness(M):
    out = {}
    for name in SER:
        ms = [m for m in M.values() if m["coin"] == name]
        if not ms:
            out[name] = dict(windows=0)
            continue
        days = defaultdict(int)
        for m in ms:
            days[m["close"] // 86400] += 1
        vols = sorted(m["vol"] for m in ms if m["vol"] is not None)
        o = dict(windows=len(ms), days_listed=len(days), windows_per_listed_day=round(len(ms) / len(days), 1), up_share=round(sum(m["up"] for m in ms) / len(ms), 4),
                 contracts_median=vols[len(vols) // 2] if vols else None, contracts_mean=round(sum(vols) / len(vols), 1) if vols else None,
                 windows_with_zero_volume=sum(1 for v in vols if v == 0))
        for mn in (1, 5, 10, 14):
            sp = sorted(m["q"][mn][1] - m["q"][mn][0] for m in ms if two_sided(m["q"].get(mn)))
            o[f"minute_{mn}"] = dict(two_sided_share=round(len(sp) / len(ms), 4), spread_median_c=round(100 * sp[len(sp) // 2], 1) if sp else None,
                                     spread_mean_c=round(100 * sum(sp) / len(sp), 2) if sp else None)
        out[name] = o
    return out


def favourite(M):
    rows = []
    for m in M.values():
        for lead in LEADS:
            q = m["q"].get(15 - lead)
            if not q or q[0] is None or q[1] is None:
                continue
            bid, ask = q
            side = None
            if 0.95 <= ask <= 0.99:
                side, p = True, ask
            elif 0.95 <= round(1 - bid, 4) <= 0.99:
                side, p = False, round(1 - bid, 4)
            if side is not None:
                win = m["up"] == side
                rows.append(dict(coin=m["coin"], lead=lead, p=p, win=win, close=m["close"], r=float(win) - p - base.kfee(p)))

    def st(v):
        if not v:
            return dict(n=0)
        s = base.stat([(r["r"], r["close"]) for r in v])
        avg = sum(r["p"] for r in v) / len(v)
        s.update(avg_ask=round(avg, 4), loss_rate=round(sum(not r["win"] for r in v) / len(v), 5),
                 break_even_loss=round(1 - avg - sum(base.kfee(r["p"]) for r in v) / len(v), 5))
        return s
    out = {}
    for lead in LEADS:
        sub = [r for r in rows if r["lead"] == lead]
        out[f"{lead} min left"] = st(sub)
        if lead == 3:
            cs = sorted(r["close"] for r in sub)
            if cs:
                h = cs[len(cs) // 2]
                out["3 min left, first half"] = st([r for r in sub if r["close"] < h])
                out["3 min left, second half"] = st([r for r in sub if r["close"] >= h])
            for name in SER:
                out[f"3 min left, {name}"] = st([r for r in sub if r["coin"] == name])
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    c = Cache(reader, out_dir / "raw" / "ps027")
    status, res = "complete", {}
    try:
        M, fees = fetch(c)
        old = base.SER
        base.SER = SER                                    # ps023_job.score reports per series from this mapping
        try:
            streak = base.score(M)
        finally:
            base.SER = old
        res = dict(fees=fees, liveness=liveness(M), streak_reversal=streak, late_favourite=favourite(M))
    except Exception as e:
        if type(e).__name__ not in ("Refused", "Budget"):
            raise
        status = "stopped: " + str(e)[:120]
    s = dict(test="PS-027", status=status, calls_this_run=c.calls, rows=res,
             note="returns in cents per contract held to settlement, taker net of ceil(7 x 100 x p x (1-p))/100 cents; clusters = close times; the fee fields of each series are reported so a different fee rule is visible")
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "ps027.json").write_text(json.dumps(s, indent=1))
    return s


class _Fake(base._Fake):
    def get(self, path, params=None):
        if path.startswith("/series/"):
            self.calls += 1
            return dict(series=dict(fee_type="quadratic", fee_multiplier=1))
        j = super().get(path, params)
        if path == "/markets":
            for m in j["markets"]:
                m["volume_fp"] = "120.00"
        return j


if __name__ == "__main__":
    import sys
    import tempfile
    if sys.argv[1:] == ["selftest"]:
        with tempfile.TemporaryDirectory() as d:
            f = _Fake()
            s = job(f, d)
            r = s["rows"]
            print(s["status"], "calls", f.calls, r["fees"]["gold"])
            print(json.dumps(r["liveness"]["gold"]))
            print(json.dumps(r["streak_reversal"]["PRIMARY streak>=3"]["taker"]), list(r["streak_reversal"])[-4:])
            print(json.dumps(r["late_favourite"]))
