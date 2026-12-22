"""PS-024 job for the box's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)       the registered variant search: fit on the first half, one read of the second half
    nightly(reader, out_dir)   the rolling re-score (run it through the module ps024_nightly, whose job() is this)

Both call only reader.get(path, params), GET under /trade-api/v2, and stop on Refused. Research only: public market
data in, files out. No order, no account endpoint, no key handling, and nothing here changes a live parameter.

What it does: PS-023 showed that a bid at the minute-1 best bid on the streak-reversal side of a Kalshi 15-minute
crypto window fills mostly when it is about to lose. PS-024 searches a FIXED family of resting-order variants (side,
entry minute, depth behind the best bid, cancel time, cross-coin state, streak length; 480 cells) for one that is not
picked off, judged per ORDER PLACED under the through-fill rule, fit on windows closing before SPLIT and scored once
on the rest.

Call bounds:
  job       0 new calls when PS-023's cache is on the box (out_dir/raw/ps023); otherwise it rebuilds that cache with
            ps023_job.fetch, at most 1,200 calls.
  nightly   at most 150 calls a run: 5 to 10 listing pages and one batch candle call per 11 new close times
            (about 15 calls for one new day).
Summaries: out_dir/summary/ps024.json and out_dir/summary/ps024_nightly.json (each well under 200 kB, no account data).
"""
import json
import math
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import ps023_job as base

SPLIT = int(datetime(2026, 11, 24, 12, tzinfo=timezone.utc).timestamp())   # fit: closes before this; hold-out: the rest
END = base.T1                                                             # the search never reads past PS-023's window
COINS = list(base.SER)
SIDES, MINS, DEPTHS, CANCELS = ("R", "C"), (1, 3, 5, 8), (0, 1, 2, 3, 5), ("2min", "min13")
FILTERS, STREAKS = ("any", "broad", "btc"), (3, 5)
NIGHT_CALLS = 150


def qpx(d, key):
    d = d or {}
    if d.get(key + "_dollars") not in (None, ""):
        return float(d[key + "_dollars"])
    if d.get(key) not in (None, ""):
        return float(d[key]) / 100
    return None


def load(dirs):
    """Every cached listing and candle response under the given raw directories ->
    {(coin, close): dict(up, q={minute: (bid, ask, ask_low, bid_high)})}"""
    rev = {v: k for k, v in base.SER.items()}
    M = {}
    for d in dirs:
        for f in sorted(d.glob("list_*.json")):
            for m in json.loads(f.read_text()).get("markets") or []:
                s = m["ticker"].split("-")[0]
                if s in rev and m.get("result") in ("yes", "no"):
                    M[m["ticker"]] = dict(coin=rev[s], close=base.ts(m["close_time"]), up=m["result"] == "yes", q={})
    for d in dirs:
        for f in sorted(d.glob("cand_*.json")):
            for x in json.loads(f.read_text()).get("markets") or []:
                m = M.get(x.get("market_ticker"))
                if not m:
                    continue
                for k in x.get("candlesticks") or []:
                    mins = round((k["end_period_ts"] - (m["close"] - 900)) / 60)
                    if 1 <= mins <= 15:
                        b, a = qpx(k.get("yes_bid"), "close"), qpx(k.get("yes_ask"), "close")
                        lo, hi = qpx(k.get("yes_ask"), "low"), qpx(k.get("yes_bid"), "high")
                        m["q"][mins] = (b, a, a if lo is None else lo, b if hi is None else hi, lo is not None and hi is not None)
    return {(m["coin"], m["close"]): m for m in M.values()}


def states(W):
    """Per window: streak length and direction of the windows before it, and how many coins share that direction."""
    S = {}
    for (coin, close), m in W.items():
        n, last = 0, None
        for k in range(1, 12):
            p = W.get((coin, close - 900 * k))
            if p is None or (last is not None and p["up"] != last):
                break
            last, n = p["up"], n + 1
        if n:
            d = W[(coin, close - 900)]["up"]
            share = sum(1 for c in COINS if (c, close - 900) in W and W[(c, close - 900)]["up"] == d)
            S[(coin, close)] = (n, d, share)
    return S


def side_quote(q, yes):
    """(bid, ask, ask_low) of one side from a YES quote tuple; None when not two-sided."""
    if not q or q[0] is None or q[1] is None or not (q[0] > 0 and q[1] < 1):
        return None
    return (q[0], q[1], q[2]) if yes else (1 - q[1], 1 - q[0], 1 - q[3])


def order(W, S, key, side, mn, depth, cancel, filt, smin):
    """One order of one cell on one window -> (placed, filled_through, filled_touch, value_if_filled) or None."""
    st = S.get(key)
    if not st or st[0] < smin:
        return None
    n, d, share = st
    m = W[key]
    yes = (not d) if side == "R" else d                  # R: against the streak; C: with it
    if filt == "broad" and share < 4:
        return None
    if filt == "btc":
        if key[0] == "btc":
            return None
        bq = side_quote((W.get(("btc", key[1])) or {"q": {}})["q"].get(mn), True)
        if not bq:
            return None
        mid = (bq[0] + bq[1]) / 2
        if not ((mid > 0.5) == (not d)) or mid == 0.5:   # BTC's live window must lean the reversal way
            return None
    q = side_quote(m["q"].get(mn), yes)
    if not q:
        return None
    b = round(q[0] - depth / 100, 4)
    if not (0.05 <= b <= 0.95):
        return None
    last = mn + 2 if cancel == "2min" else 13
    thr = tch = False
    for k in range(mn + 1, min(last, 15) + 1):
        lq = side_quote(m["q"].get(k), yes)
        if not lq:
            continue
        thr = thr or lq[2] < b - 1e-9
        tch = tch or lq[2] <= b + 1e-9
    return thr, tch, float(m["up"] == yes) - b


def stat(v):
    """v: [(x, cluster)] -> mean in cents per order placed, close-time-clustered SE."""
    n = len(v)
    if not n:
        return dict(n=0)
    mu = sum(x for x, _ in v) / n
    cl = defaultdict(float)
    for x, g in v:
        cl[g] += x - mu
    G = len(cl)
    se = math.sqrt(sum(e * e for e in cl.values()) * G / max(G - 1, 1)) / n
    return dict(n=n, close_times=G, mean_c=round(100 * mu, 3), se_c=round(100 * se, 3), t=round(mu / se, 2) if se else None)


def cell_rows(W, S, keys, cell):
    out = []
    for key in keys:
        o = order(W, S, key, *cell)
        if o:
            out.append((key, o))
    return out


def describe(rows):
    thr = [(o[2] if o[0] else 0.0, k[1]) for k, o in rows]
    fills = [(o[2], k[1]) for k, o in rows if o[0]]
    return dict(orders=len(rows), through_fills=len(fills), per_order_through=stat(thr), per_fill_through=stat(fills),
                per_order_touch=stat([(o[2] if o[1] else 0.0, k[1]) for k, o in rows]),
                per_order_every_bid_filled=stat([(o[2], k[1]) for k, o in rows]))


def name(cell):
    return "side=%s min=%d depth=%dc cancel=%s filter=%s streak>=%d" % cell


def search(W):
    S = states(W)
    fit = [k for k in W if k[1] < SPLIT]
    hold = [k for k in W if SPLIT <= k[1] < END]
    cells = [(s, m, d, c, f, n) for s in SIDES for m in MINS for d in DEPTHS for c in CANCELS for f in FILTERS for n in STREAKS]
    table = []
    for cell in cells:
        r = describe(cell_rows(W, S, fit, cell))
        p = r["per_order_through"]
        table.append((cell, r, p.get("t") if r["orders"] >= 500 and r["through_fills"] >= 150 and p.get("mean_c", 0) > 0 else None))
    elig = sorted([x for x in table if x[2] is not None and x[2] >= 2.0], key=lambda x: -x[2])[:3]
    out = dict(cells=len(cells), fit_windows=len(fit), holdout_windows=len(hold),
               lows_in_candles=any(q[4] for m in W.values() for q in m["q"].values()),
               fit_eligible=sum(x[2] is not None for x in table),
               fit_positive=sum(1 for x in table if x[1]["per_order_through"].get("mean_c", -1) > 0),
               fit_top10=[dict(cell=name(c), orders=r["orders"], fills=r["through_fills"], **r["per_order_through"])
                          for c, r, _ in sorted(table, key=lambda x: -(x[1]["per_order_through"].get("t") or -99))[:10]],
               fit_bottom3=[dict(cell=name(c), orders=r["orders"], fills=r["through_fills"], **r["per_order_through"])
                            for c, r, _ in sorted(table, key=lambda x: (x[1]["per_order_through"].get("t") or 99))[:3]],
               selected=[], base_cell_fit=describe(cell_rows(W, S, fit, ("R", 1, 0, "2min", "any", 3))))
    for cell, r, t in elig:
        h = describe(cell_rows(W, S, hold, cell))
        p = h["per_order_through"]
        out["selected"].append(dict(cell=name(cell), key=list(cell), fit=r, holdout=h,
                                    passed=bool(p.get("mean_c", 0) > 0 and (p.get("t") or 0) >= 2.5 and h["through_fills"] >= 100)))
    out["verdict"] = ("nothing selected on the fit half; the hold-out half was not read for any variant" if not elig else
                      "PASS: " + "; ".join(s["cell"] for s in out["selected"] if s["passed"]) if any(s["passed"] for s in out["selected"]) else
                      "selected on the fit half but none cleared the hold-out bar")
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    status, res = "complete", {}
    try:
        base.fetch(base.Cache(reader, out_dir / "raw" / "ps023"))        # no calls when PS-023 already ran here
        res = search(load([out_dir / "raw" / "ps023"]))
    except Exception as e:
        if type(e).__name__ not in ("Refused", "Budget"):
            raise
        status = "stopped: " + str(e)[:120]
    s = dict(test="PS-024", status=status, split="2026-11-24T12:00Z", rows=res,
             note="cents per ORDER PLACED (an unfilled order earns 0), through-fill rule, maker fee 0, held to settlement; clusters = close times")
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "ps024.json").write_text(json.dumps(s, indent=1))
    return s


def nightly(reader, out_dir):
    out_dir = Path(out_dir)
    raw = out_dir / "raw" / "ps024"
    raw.mkdir(parents=True, exist_ok=True)
    status, calls, now = "complete", 0, int(time.time())
    try:
        W = load([out_dir / "raw" / "ps023", raw])
        have = max((k[1] for k, m in W.items() if m["q"]), default=END - 900)
        new = {}
        for coin, s in base.SER.items():
            cur, page = None, 0
            while True:
                if calls >= NIGHT_CALLS:
                    raise base.Budget("nightly call bound reached")
                calls += 1
                j = reader.get("/markets", dict(series_ticker=s, min_close_ts=have - 3600, max_close_ts=now, limit=1000, **({"cursor": cur} if cur else {})))
                (raw / f"list_{s}_{now}_{page}.json").write_text(json.dumps(j))
                for m in j.get("markets") or []:
                    if m.get("result") in ("yes", "no") and base.ts(m["close_time"]) > have:
                        new[m["ticker"]] = base.ts(m["close_time"])
                cur, page = j.get("cursor"), page + 1
                if not cur or not j.get("markets"):
                    break
        closes = sorted(set(new.values()))
        i = 0
        while i < len(closes):
            ch = [closes[i]]
            while i + len(ch) < len(closes) and closes[i + len(ch)] - ch[0] <= 150 * 60 and len(ch) < 11:
                ch.append(closes[i + len(ch)])
            i += len(ch)
            if calls >= NIGHT_CALLS:
                raise base.Budget("nightly call bound reached")
            calls += 1
            tick = [t for t, c in new.items() if c in ch]
            j = reader.get("/markets/candlesticks", dict(market_tickers=",".join(tick), start_ts=ch[0] - 900, end_ts=ch[-1], period_interval=1))
            (raw / f"cand_{ch[0]}.json").write_text(json.dumps(j))
    except Exception as e:
        if type(e).__name__ not in ("Refused", "Budget"):
            raise
        status = "stopped: " + str(e)[:120]
    W = load([out_dir / "raw" / "ps023", raw])
    S = states(W)
    fwd = [k for k in W if k[1] >= END]                                   # windows after the search's data: the forward record
    rules = {"registered rule (PS-023 base: reversal side, minute 1, best bid, 2 min, streak>=3)": ("R", 1, 0, "2min", "any", 3)}
    f = out_dir / "summary" / "ps024.json"
    if f.exists():
        for sel in (json.loads(f.read_text()).get("rows") or {}).get("selected") or []:
            if sel.get("passed"):
                rules["variant: " + sel["cell"]] = tuple(sel["key"])

    def taker(keys):
        v = []
        for k in keys:
            st = S.get(k)
            q = side_quote(W[k]["q"].get(1), not st[1]) if st and st[0] >= 3 else None
            if q and 0.05 <= q[1] <= 0.95:
                v.append((float(W[k]["up"] == (not st[1])) - q[1] - base.kfee(q[1]), k[1]))
        return stat(v)

    out = dict(test="PS-024 nightly", status=status, at=datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), calls=calls,
               forward_windows=len(fwd), last_close=max((k[1] for k in W), default=None), rules={},
               note="forward = windows closing on or after 2026-12-22T00:00Z. Nothing here changes a live parameter.")
    for label, cell in rules.items():
        r = dict(all_forward=describe(cell_rows(W, S, fwd, cell)), taker_minute1_forward=taker(fwd), by_coin={}, by_day={})
        for c in COINS:
            r["by_coin"][c] = describe(cell_rows(W, S, [k for k in fwd if k[0] == c], cell))["per_order_through"]
        days = sorted({k[1] // 86400 for k in fwd})[-21:]
        for d in days:
            dd = describe(cell_rows(W, S, [k for k in fwd if k[1] // 86400 == d], cell))
            r["by_day"][datetime.fromtimestamp(d * 86400, timezone.utc).strftime("%Y-%m-%d")] = dict(
                orders=dd["orders"], fills=dd["through_fills"], per_order_through_c=dd["per_order_through"].get("mean_c"),
                every_bid_filled_c=dd["per_order_every_bid_filled"].get("mean_c"))
        last7 = [k for k in fwd if k[1] >= now - 7 * 86400]
        r["last_7_days"] = describe(cell_rows(W, S, last7, cell))
        out["rules"][label] = r
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "ps024_nightly.json").write_text(json.dumps(out, indent=1))
    return out


class _Fake(base._Fake):
    """PS-023's synthetic reader, with listings that honour the requested close range (for the nightly mode)."""

    def get(self, path, params=None):
        p = params or {}
        if path == "/markets" and p.get("max_close_ts", 0) > base.T1:
            self.calls += 1
            s, lo, hi = p["series_ticker"], p["min_close_ts"], p["max_close_ts"]
            cl0 = (lo // 900 + 1) * 900
            return dict(markets=[dict(ticker=f"{s}-{cl}", close_time=datetime.fromtimestamp(cl, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                      result="yes" if (cl // 900) % 3 else "no") for cl in range(cl0, min(hi, cl0 + 900 * 990), 900)], cursor="")
        return super().get(path, p)


if __name__ == "__main__":
    import sys
    import tempfile
    if sys.argv[1:] == ["selftest"]:
        with tempfile.TemporaryDirectory() as d:
            f = _Fake()
            s = job(f, d)
            r = s["rows"]
            print(s["status"], "calls", f.calls, {k: r[k] for k in ("cells", "fit_windows", "holdout_windows", "fit_eligible", "fit_positive", "lows_in_candles")})
            print("verdict:", r["verdict"])
            print("top fit cell:", json.dumps(r["fit_top10"][0]))
            f2 = _Fake()
            n = nightly(f2, d)
            print("nightly:", n["status"], "calls", f2.calls, "forward windows", n["forward_windows"], list(n["rules"]))
            k = list(n["rules"])[0]
            print(json.dumps(n["rules"][k]["all_forward"]["per_order_through"]), "size", len(json.dumps(n)))
