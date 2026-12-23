"""PS-001 job for the box's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)      calls only reader.get(path, params); GET under /trade-api/v2; stops on Refused.

What it does: the T-947 maker-markout test on a seeded random draw, as registered in PS-001 and amended on
2026-12-22 (time-sampled prints). Research only: it reads public market data and writes files. No order, no account
endpoint, no key handling.

Call bound: at most MAX_CALLS = 10,000 reader.get calls (about 85 minutes at two a second). Expected about 9,000:
  listings   10 (15-minute series) + 200 (one per drawn hourly event)
  prints     300 x 3 x 2 coins (15-minute) + 100 x 8 x 2 x 2 coins (hourly)  = 5,000
  candles    600 (one per 15-minute market) + 3,200 (one per hourly sample)   = 3,800
The job is resumable: every response is cached under out_dir/raw (stays on the box), so a second run after a stop
spends calls only on what is missing. out_dir/summary/ps001.json holds the registered statistic and nothing else
(no account data; a few kB).
"""
import json
import math
import random
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

SEED = 20261221
T0 = int(datetime(2026, 10, 28, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp())
MAX_CALLS = 10_000
N15, K15 = 300, 3            # 15-minute markets drawn per coin, sample times per market
KH_MARKETS, KH = 8, 2        # hourly: the 8 highest-volume strikes of each drawn event, 2 sample times each
LOOK = 600                   # prints are kept if they fall within 600 s before the sample time
HORIZ = (60, 120, 300, 900)  # +1, +2, +5 (primary), +15 minutes
DRAWS = Path(__file__).parent / "draws" / "ps001_hourly_events.json"


class Budget(RuntimeError):
    pass


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def num(d, *names):
    for n in names:
        v = d.get(n)
        if v not in (None, ""):
            return float(v)
    return None


class Cache:
    """reader.get with a file cache under out_dir/raw and a hard call bound."""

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


def listing(c, name, params):
    out, cur, page = [], None, 0
    while True:
        j = c.get(f"list_{name}_{page}", "/markets", dict(params, limit=1000, **({"cursor": cur} if cur else {})))
        out += j.get("markets") or []
        cur, page = j.get("cursor"), page + 1
        if not cur or not j.get("markets"):
            return out


def yes_price(p):
    v = num(p, "yes_price_dollars")
    if v is None:
        v = num(p, "yes_price")
        v = v / 100 if v is not None else None
    return v


def plan(c):
    """The frozen draw -> [(coin, kind, market dict, [sample times])]. Deterministic given the listings."""
    hourly = json.loads(DRAWS.read_text())
    jobs = []
    for coin, s15, sh in (("btc", "KXBTC15M", "KXBTCD"), ("eth", "KXETH15M", "KXETHD")):
        ms = [m for m in listing(c, s15, dict(series_ticker=s15, min_close_ts=T0, max_close_ts=T1 - 1)) if m.get("result") in ("yes", "no")]
        by = {m["ticker"]: m for m in ms}
        for t in random.Random(SEED).sample(sorted(by), min(N15, len(by))):
            m = by[t]
            o, cl = ts(m["open_time"]), ts(m["close_time"])
            rg = random.Random(f"{SEED}:{t}")
            jobs.append((coin, "15m", m, sorted(rg.uniform(o + 60, cl - 60) for _ in range(K15))))
        for ev in hourly[sh + "_events"]:
            ms = [m for m in listing(c, ev, dict(event_ticker=ev)) if m.get("result") in ("yes", "no") and (num(m, "volume_fp", "volume") or 0) > 0]
            ms = sorted(ms, key=lambda m: (-(num(m, "volume_fp", "volume") or 0), m["ticker"]))[:KH_MARKETS]
            for m in ms:
                cl = ts(m["close_time"])
                rg = random.Random(f"{SEED}:{m['ticker']}")
                jobs.append((coin, "1h", m, sorted(rg.uniform(cl - 3600, cl - 60) for _ in range(KH))))
    return jobs


def candles(c, m, lo, hi, tag):
    j = c.get(f"cand_{m['ticker']}_{tag}", "/markets/candlesticks",
              dict(market_tickers=m["ticker"], start_ts=int(lo), end_ts=int(hi), period_interval=1))
    out = []
    for x in j.get("markets") or []:
        for k in x.get("candlesticks") or []:
            b, a = num(k.get("yes_bid") or {}, "close_dollars"), num(k.get("yes_ask") or {}, "close_dollars")
            if b is None:
                b = num(k.get("yes_bid") or {}, "close")
                b = b / 100 if b is not None else None
            if a is None:
                a = num(k.get("yes_ask") or {}, "close")
                a = a / 100 if a is not None else None
            out.append((k["end_period_ts"], b, a))
    return sorted(out)


def mid_at(cs, t, close):
    """Registered rule: first 1-minute candle with end in [t, t+180 s] and <= close, two-sided only."""
    for e, b, a in cs:
        if e < t:
            continue
        if e > t + 180 or e > close:
            return None, "no candle"
        if b is None or a is None or not (b > 0 and a < 1):
            return None, "one-sided"
        return (b + a) / 2, None
    return None, "no candle"


def collect(c, jobs, no_blocks=False):
    """-> print rows: dict(coin, kind, ticker, hour, day, w, p, s, left, mk={h: markout}, settle)"""
    rows, drops = [], defaultdict(int)
    for coin, kind, m, times in jobs:
        cl, o = ts(m["close_time"]), ts(m["open_time"])
        res = 1.0 if m["result"] == "yes" else 0.0
        if kind == "15m":
            cs = candles(c, m, o, cl, "all")
        for i, t in enumerate(times):
            j = c.get(f"tr_{m['ticker']}_{i}", "/markets/trades", dict(ticker=m["ticker"], max_ts=int(t), limit=200))
            pr = [p for p in (j.get("trades") or []) if t - LOOK <= ts(p["created_time"]) <= t]
            if not pr:
                drops["sample with no print in 600 s"] += 1
                continue
            full = len(j.get("trades") or []) >= 200 and len(pr) == len(j["trades"])
            span = max(t - min(ts(p["created_time"]) for p in pr), 1.0) if full else float(LOOK)
            if kind == "1h":
                cs = candles(c, m, t - LOOK - 60, min(cl, t + 900 + 240), str(i))
            for p in pr:
                y, n, tp = yes_price(p), num(p, "count_fp", "count"), ts(p["created_time"])
                side = p.get("taker_side")
                if no_blocks:
                    if "is_block_trade" not in p:
                        drops["no block flag on the print"] += 1
                    if p.get("is_block_trade"):
                        drops["block print"] += 1
                        continue
                    if p.get("taker_outcome_side") not in (None, side):
                        drops["taker_side differs from taker_outcome_side (kept, the second is used)"] += 1
                    side = p.get("taker_outcome_side") or side
                if y is None or not n or side not in ("yes", "no"):
                    drops["print unreadable"] += 1
                    continue
                if not (0.10 <= y <= 0.90):
                    drops["price outside 0.10-0.90"] += 1
                    continue
                if cl - tp <= 60:
                    drops["final 60 s"] += 1
                    continue
                s = -1.0 if side == "yes" else 1.0        # the maker holds the opposite of the taker's side
                mk = {}
                for h in HORIZ:
                    mid, why = mid_at(cs, tp + h, cl)
                    if mid is None:
                        if h == 300:
                            drops["+5 min: " + why] += 1
                        continue
                    mk[h] = s * (mid - y)
                rows.append(dict(coin=coin, kind=kind, ticker=m["ticker"], hour=int(cl // 3600), day=cl, w=n / span, n=n, p=y,
                                 left=cl - tp, mk=mk, settle=s * (res - y)))
    return rows, dict(drops)


def wmean(v):
    """v: [(x, weight, cluster)] -> weighted mean with a cluster-robust (linearised ratio) standard error."""
    W = sum(w for _, w, _ in v)
    if not v or W <= 0:
        return dict(n=0)
    m = sum(x * w for x, w, _ in v) / W
    cl = defaultdict(float)
    for x, w, g in v:
        cl[g] += w * (x - m)
    G = len(cl)
    se = math.sqrt(sum(e * e for e in cl.values()) * G / max(G - 1, 1)) / W
    return dict(n=len(v), clusters=G, mean_c=round(100 * m, 3), se_c=round(100 * se, 3), t=round(m / se, 2) if se else None)


def score(rows):
    out = {}
    for coin in ("btc", "eth"):
        R = [r for r in rows if r["coin"] == coin]
        if not R:
            continue
        o = {}
        for h in HORIZ:
            o[f"+{h // 60}min"] = wmean([(r["mk"][h], r["w"], r["hour"]) for r in R if h in r["mk"]])
        P = [r for r in R if 300 in r["mk"]]
        o["to_settlement"] = wmean([(r["settle"], r["w"], r["hour"]) for r in R])
        o["+5min_plain_count_weight"] = wmean([(r["mk"][300], r["n"], r["hour"]) for r in P])
        o["+5min_with_maker_fee_0.0175"] = wmean([(r["mk"][300] - 0.0175 * r["p"] * (1 - r["p"]), r["w"], r["hour"]) for r in P])
        per = defaultdict(lambda: [0.0, 0.0, 0])
        for r in P:
            a = per[r["ticker"]]
            a[0] += r["mk"][300] * r["w"]
            a[1] += r["w"]
            a[2] = r["hour"]
        o["+5min_equal_weight_per_market"] = wmean([(a[0] / a[1], 1.0, a[2]) for a in per.values() if a[1] > 0])
        days = sorted(r["day"] for r in P)
        if days:
            half = days[len(days) // 2]
            o["+5min_first_half"] = wmean([(r["mk"][300], r["w"], r["hour"]) for r in P if r["day"] < half])
            o["+5min_second_half"] = wmean([(r["mk"][300], r["w"], r["hour"]) for r in P if r["day"] >= half])
        for kind in ("15m", "1h"):
            o[f"+5min_{kind}"] = wmean([(r["mk"][300], r["w"], r["hour"]) for r in P if r["kind"] == kind])
        for lab, lo, hi in ((">30min", 1800, 1e9), ("15-30min", 900, 1800), ("5-15min", 300, 900), ("1-5min", 60, 300)):
            o[f"+1min_left_{lab}"] = wmean([(r["mk"][60], r["w"], r["hour"]) for r in R if 60 in r["mk"] and lo <= r["left"] < hi])
        for lab, lo, hi in (("0.10-0.30", 0.10, 0.30), ("0.30-0.70", 0.30, 0.70), ("0.70-0.90", 0.70, 0.9001)):
            o[f"+5min_price_{lab}"] = wmean([(r["mk"][300], r["w"], r["hour"]) for r in P if lo <= r["p"] < hi])
        out[coin] = o
    return out


def nonblock(reader, out_dir):
    """The registered T-947 filter the first run lacked: the same draw and score with block prints left out
    and the taker's side read from taker_outcome_side, as T-947 says. It reads the first run's cache only and makes NO reader call; a missing file ends it. Writes summary/ps001_nonblock.json."""
    out_dir = Path(out_dir)
    c = Cache(None, out_dir / "raw" / "ps001")

    def cached_only(name, path, params):
        return json.loads((c.raw / (name + ".json")).read_text())
    c.get = cached_only
    rows, drops = collect(c, plan(c), no_blocks=True)
    s = dict(test="PS-001 without block prints", status="complete", calls_this_run=0, kept_prints=len(rows),
             close_hours=len({r["hour"] for r in rows}), drops=drops, rows=score(rows))
    (out_dir / "summary" / "ps001_nonblock.json").write_text(json.dumps(s, indent=1))
    return s


def job(reader, out_dir):
    out_dir = Path(out_dir)
    c = Cache(reader, out_dir / "raw" / "ps001")
    status, rows, drops = "complete", [], {}
    try:
        rows, drops = collect(c, plan(c))
    except Budget:
        status = "stopped at the call bound; rerun to resume from the cache"
    except Exception as e:  # reader's Refused (401/403/429) lands here: stop, keep the cache, write what is known
        if type(e).__name__ != "Refused":
            raise
        status = "stopped: " + str(e)[:120]
    s = dict(test="PS-001", status=status, calls_this_run=c.calls, kept_prints=len(rows),
             close_hours=len({r["hour"] for r in rows}), drops=drops,
             rows=score(rows) if status == "complete" else {},
             note="markouts in cents per contract, maker side; weight = contracts / sample span; clusters = UTC close hours")
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "ps001.json").write_text(json.dumps(s, indent=1))
    return s


class _Fake:
    """Self-test reader: synthetic markets, prints and candles. No network."""

    def __init__(self):
        self.calls = 0

    def get(self, path, params=None):
        self.calls += 1
        p = params or {}
        if path == "/markets":
            if "series_ticker" in p:
                return dict(markets=[dict(ticker=f"{p['series_ticker']}-{i}", open_time=_iso(T0 + 900 * i), close_time=_iso(T0 + 900 * (i + 1)),
                                          result="yes" if i % 2 else "no") for i in range(400)])
            return dict(markets=[dict(ticker=f"{p['event_ticker']}-T{k}", open_time=_iso(T0), close_time=_iso(T0 + 86400 + 3600 * (hash(p['event_ticker']) % 500)),
                                      result="yes" if k % 2 else "no", volume_fp=str(100 * (k + 1))) for k in range(12)])
        if path == "/markets/trades":
            rg = random.Random(p["ticker"] + str(p["max_ts"]))
            return dict(trades=[dict(created_time=_iso(p["max_ts"] - rg.uniform(0, 300)), yes_price_dollars=f"{rg.uniform(0.05, 0.95):.4f}",
                                     count_fp=str(rg.randint(1, 50)), taker_side=rg.choice(["yes", "no"]), is_block_trade=rg.random() < 0.1) for _ in range(rg.choice([200, 40]))])
        if path == "/markets/candlesticks":
            return dict(markets=[dict(market_ticker=p["market_tickers"], candlesticks=[
                dict(end_period_ts=e, yes_bid=dict(close_dollars="0.4900"), yes_ask=dict(close_dollars="0.5100"))
                for e in range((p["start_ts"] // 60 + 1) * 60, p["end_ts"] + 1, 60)])])
        raise ValueError(path)


def _iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


if __name__ == "__main__":
    import sys
    import tempfile
    if sys.argv[1:] == ["selftest"]:
        with tempfile.TemporaryDirectory() as d:
            f = _Fake()
            s = job(f, d)
            print(json.dumps({k: v for k, v in s.items() if k != "rows"}), "\nreader calls", f.calls)
            print(json.dumps(s["rows"].get("btc", {}), indent=0)[:1500])
            f2 = _Fake()
            job(f2, d)
            print("second run calls (all cached):", f2.calls)
            n = nonblock(None, d)
            print("without blocks:", s["kept_prints"], "->", n["kept_prints"], n["drops"])
