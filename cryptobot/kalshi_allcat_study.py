"""`kalshi-favourite-all-categories` and `kalshi-bucket-arithmetic`: the
favourite bet and the buy-every-bucket check on Kalshi's recurring
event contracts outside crypto and sports.

Written before any price in the window was pulled.

Universe  every series Kalshi marks hourly, daily, weekly or monthly,
          except the Crypto and Sports categories (crypto holds the
          desk's unread forward tests; sports is another business);
          settled markets closing 2026-10-31 00:00 UTC to 2026-12-19
          00:00 UTC (what the live API still serves).
Prices    hourly candles of the last 27 hours of each market: the bid
          and ask at each hour's end.

FAVOURITE at 24 hours and at 2 hours before the close: the side whose
          ask is 0.85 to 0.97, spread at most 5 cents, quote no more
          than two hours old; markets with 100+ contracts traded, open
          at least twice the lead time, and closed on a five-minute
          mark (amended 2026-12-21: can_close_early is set on nearly
          every market; a market stopped early by its outcome closes at
          an arbitrary second, and that is not a clock anyone can trade on).
          Fee 0.07 x p x (1 - p) times the series' multiplier. One
          observation per event: the mean of its qualifying trades.
          t clustered by closing date.
BUCKETS   events whose markets split one number into ranges (a
          "between" strike, three or more markets, exactly one settled
          yes). At each hour end with every bucket quoted: buying every
          yes costs sum(ask) + fees; buying every no costs
          sum(1 - bid) + fees against a payout of n - 1. An arbitrage
          is a cost at least one cent under the payout.

    python -m cryptobot.kalshi_allcat_study pull --scratch <dir>     # hours; resumable
    python -m cryptobot.kalshi_allcat_study status --scratch <dir>
    python -m cryptobot.kalshi_allcat_study run --scratch <dir>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
import time
from collections import defaultdict
from pathlib import Path

from .data.nasdaq import append_jsonl, read_jsonl
from .kalshi_binaries import BASE, UA, _f, _ts
from .stock_reversal_study import tstat

UTC = dt.timezone.utc
SINCE = int(dt.datetime(2026, 10, 31, tzinfo=UTC).timestamp())
UNTIL = int(dt.datetime(2026, 12, 19, tzinfo=UTC).timestamp())
SPLIT = int(dt.datetime(2026, 11, 25, tzinfo=UTC).timestamp())
FREQS = ("hourly", "daily", "weekly", "monthly")
SKIP_CATEGORIES = ("Crypto", "Sports")
LEADS = {"24h": 24 * 3600, "2h": 2 * 3600}
FAV_LO, FAV_HI, MAX_SPREAD, STALE_S, MIN_VOLUME = 0.85, 0.97, 0.05, 2 * 3600, 100.0
FEE = 0.07
# AMENDMENT 2026-12-21, before any result under it: Kalshi sets can_close_early on 99.9% of markets (92,795 of 92,851
# with 100+ contracts), so it says nothing about whether a market closed on its clock. A close that falls exactly on
# a five-minute mark is taken as the scheduled one; a market stopped early by its outcome closes at an arbitrary second.
ON_SCHEDULE_S = 300
BARS_S = 27 * 3600
ARB_EDGE = 0.01
POOLED = {"events": 1000, "dates": 30, "t": 2.5}
CATEGORY = {"events": 200, "dates": 25, "t": 3.0}


# ------------------------------------------------------------------ pull

class Api:
    """GET with the pacing Kalshi's own headers ask for."""

    def __init__(self, client=None):
        import httpx
        self.c = client or httpx.Client(timeout=40, headers=UA)

    def get(self, path: str, params: dict) -> dict:
        for attempt in range(12):
            try:
                r = self.c.get(BASE + path, params=params)
            except Exception:                              # noqa: BLE001 - a dropped connection is retried
                time.sleep(5 * (attempt + 1))
                continue
            if r.status_code == 200:
                rem, cost = _f(r.headers.get("x-ratelimit-remaining")), _f(r.headers.get("x-ratelimit-cost")) or 10
                time.sleep(2.0 if rem is not None and rem < 3 * cost else 0.35)
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(min(60, 4 * (attempt + 1)))
                continue
            raise RuntimeError(f"{path} -> {r.status_code}: {r.text[:200]}")
        raise RuntimeError(f"{path}: refused 12 times")


def pick_series(all_series: list[dict]) -> list[dict]:
    return [{"ticker": s["ticker"], "category": s.get("category"), "frequency": s.get("frequency"),
             "fee_mult": _f(s.get("fee_multiplier")) if s.get("fee_multiplier") is not None else 1.0}
            for s in all_series
            if s.get("frequency") in FREQS and s.get("category") not in SKIP_CATEGORIES and "MVE" not in s["ticker"]]


def compact(m: dict) -> dict:
    return {"ticker": m["ticker"], "event": m.get("event_ticker"), "series": m["ticker"].split("-")[0],
            "strike_type": m.get("strike_type"), "open_ts": _ts(m["open_time"]), "close_ts": _ts(m["close_time"]),
            "result": m.get("result"), "volume": _f(m.get("volume_fp")) or 0.0, "early": bool(m.get("can_close_early"))}


def bucket_events(markets: list[dict]) -> set[str]:
    by = defaultdict(list)
    for m in markets:
        by[m["event"]].append(m)
    return {e for e, ms in by.items() if len(ms) >= 3 and any(m["strike_type"] == "between" for m in ms)
            and sum(m["result"] == "yes" for m in ms) == 1 and all(m["result"] in ("yes", "no") for m in ms)}


def wanted(markets: list[dict]) -> list[dict]:
    """The markets whose candles the two tests read."""
    be = bucket_events(markets)
    vol_by_event = defaultdict(float)
    for m in markets:
        vol_by_event[m["event"]] += m["volume"]
    traded = {e for e in be if vol_by_event[e] > 0}
    return [m for m in markets if m["result"] in ("yes", "no") and (m["volume"] >= MIN_VOLUME or m["event"] in traded)]


def pull(scratch: Path, api: Api | None = None, progress=print) -> None:
    api = api or Api()
    scratch.mkdir(parents=True, exist_ok=True)
    sf = scratch / "series.json"
    if not sf.exists():
        sf.write_text(json.dumps(pick_series(api.get("/series", {}).get("series") or [])))
    series = json.loads(sf.read_text())
    done_f, mk_f = scratch / "series_done.jsonl", scratch / "markets.jsonl"
    done = {r["ticker"] for r in read_jsonl(done_f)}
    for i, s in enumerate(series):
        if s["ticker"] in done:
            continue
        cursor, rows = None, []
        while True:
            p = {"series_ticker": s["ticker"], "status": "settled", "limit": 1000, "min_close_ts": SINCE, "max_close_ts": UNTIL}
            if cursor:
                p["cursor"] = cursor
            j = api.get("/markets", p)
            rows += [compact(m) for m in j.get("markets", []) if SINCE <= _ts(m["close_time"]) < UNTIL]
            cursor = j.get("cursor")
            if not cursor or not j.get("markets"):
                break
        for r in rows:
            append_jsonl(mk_f, r)
        append_jsonl(done_f, {"ticker": s["ticker"], "markets": len(rows)})
        if i % 50 == 0:
            progress(f"listing: series {i + 1} of {len(series)}")
    (scratch / "listed.ok").write_text("done\n")
    markets = read_jsonl(mk_f)
    cf = scratch / "candles.jsonl"
    have = {r["ticker"] for r in read_jsonl(cf)}
    todo = defaultdict(list)
    for m in wanted(markets):
        if m["ticker"] not in have:
            todo[m["close_ts"]].append(m["ticker"])
    batches = [(c, ts[k:k + 100]) for c, ts in sorted(todo.items()) for k in range(0, len(ts), 100)]
    progress(f"candles: {sum(len(b) for _, b in batches)} markets in {len(batches)} requests")
    for n, (close, tickers) in enumerate(batches):
        j = api.get("/markets/candlesticks", {"market_tickers": ",".join(tickers), "start_ts": close - BARS_S, "end_ts": close, "period_interval": 60})
        got = {x["market_ticker"]: x.get("candlesticks") or [] for x in j.get("markets", [])}
        for t in tickers:
            bars = [[int(c.get("end_period_ts") or 0), _f((c.get("yes_bid") or {}).get("close_dollars")),
                     _f((c.get("yes_ask") or {}).get("close_dollars")), _f(c.get("volume_fp")) or 0.0] for c in got.get(t, [])]
            append_jsonl(cf, {"ticker": t, "bars": bars})
        if n % 50 == 0:
            progress(f"candles: request {n + 1} of {len(batches)}")
    (scratch / "candles.ok").write_text("done\n")


def status(scratch: Path) -> str:
    if not (scratch / "series.json").exists():
        return "not started"
    ns = len(json.loads((scratch / "series.json").read_text()))
    nd = len(read_jsonl(scratch / "series_done.jsonl"))
    if not (scratch / "listed.ok").exists():
        return f"listing: {nd} of {ns} series"
    nm, nc = len(wanted(read_jsonl(scratch / "markets.jsonl"))), len(read_jsonl(scratch / "candles.jsonl"))
    return f"listing done; candles for {nc} of {nm} markets" + ("; COMPLETE" if (scratch / "candles.ok").exists() else "")


def load(scratch: Path) -> tuple[list[dict], dict, dict]:
    series = {s["ticker"]: s for s in json.loads((scratch / "series.json").read_text())}
    bars = {r["ticker"]: r["bars"] for r in read_jsonl(scratch / "candles.jsonl")}
    return read_jsonl(scratch / "markets.jsonl"), bars, series


# ------------------------------------------------------------- favourite

def fee(p: float, mult: float = 1.0) -> float:
    return FEE * mult * p * (1 - p)


def quote_at(bars: list, target: int):
    best = None
    for b in bars:
        if target - STALE_S <= b[0] <= target and b[1] is not None and b[2] is not None:
            best = b
    return best


def favourite_trade(m: dict, bars: list, lead_s: int, mult: float):
    if m["close_ts"] % ON_SCHEDULE_S or m["volume"] < MIN_VOLUME or m["close_ts"] - m["open_ts"] < 2 * lead_s or m["result"] not in ("yes", "no"):
        return None
    q = quote_at(bars, m["close_ts"] - lead_s)
    if q is None or q[2] - q[1] > MAX_SPREAD + 1e-9 or q[2] <= 0 or q[1] < 0:
        return None
    for side, p in (("yes", q[2]), ("no", 1 - q[1])):
        if FAV_LO - 1e-9 <= p <= FAV_HI + 1e-9:
            f = fee(p, mult)
            return {"p": p, "win": m["result"] == side, "net": ((1.0 if m["result"] == side else 0.0) - p - f) / (p + f)}
    return None


def cluster_t(xs: list[float], groups: list) -> float:
    by = defaultdict(float)
    for x, g in zip(xs, groups):
        by[g] += x
    n, k = len(xs), len(by)
    if k < 3:
        return 0.0
    mean = sum(xs) / n
    cnt = defaultdict(int)
    for g in groups:
        cnt[g] += 1
    var = sum((by[g] - cnt[g] * mean) ** 2 for g in by) * k / (k - 1) / n ** 2
    return mean / var ** 0.5 if var > 0 else 0.0


def favourite(markets: list[dict], bars: dict, series: dict) -> dict:
    out = {}
    for lead, lead_s in LEADS.items():
        ev = defaultdict(list)
        for m in markets:
            s = series.get(m["series"])
            if s is None or m["ticker"] not in bars:
                continue
            t = favourite_trade(m, bars[m["ticker"]], lead_s, s["fee_mult"] if s["fee_mult"] is not None else 1.0)
            if t:
                ev[(s["category"], m["event"], m["close_ts"])].append(t)
        rows = [{"cat": c, "ts": ts, "date": dt.datetime.fromtimestamp(ts, UTC).date().isoformat(),
                 "net": statistics.fmean(t["net"] for t in ts_), "p": statistics.fmean(t["p"] for t in ts_),
                 "win": statistics.fmean(t["win"] for t in ts_), "n": len(ts_)} for (c, _, ts), ts_ in ev.items()]
        cells = {"ALL": rows}
        for r in rows:
            cells.setdefault(r["cat"], []).append(r)
        out[lead] = {k: _cell(v) for k, v in cells.items()}
    return out


def _cell(rows: list[dict]) -> dict:
    if not rows:
        return {"events": 0}
    net = [r["net"] for r in rows]
    a = [r["net"] for r in rows if r["ts"] < SPLIT]
    b = [r["net"] for r in rows if r["ts"] >= SPLIT]
    return {"events": len(rows), "trades": sum(r["n"] for r in rows), "dates": len({r["date"] for r in rows}),
            "net": statistics.fmean(net), "t": cluster_t(net, [r["date"] for r in rows]), "t_naive": tstat(net),
            "hit": statistics.fmean(r["win"] for r in rows), "implied": statistics.fmean(r["p"] for r in rows),
            "half1": statistics.fmean(a) if a else None, "half2": statistics.fmean(b) if b else None}


def _passes(c: dict, bar: dict) -> bool:
    return bool(c.get("events", 0) >= bar["events"] and c["dates"] >= bar["dates"] and c["net"] > 0 and c["t"] >= bar["t"]
                and (c["half1"] or 0) > 0 and (c["half2"] or 0) > 0)


def favourite_verdict(res: dict) -> tuple[str, list[str]]:
    cats = sorted({k for lead in res.values() for k in lead if k != "ALL"})
    cand = [c for c in cats if all(_passes(res[lead].get(c, {}), CATEGORY) for lead in LEADS)]
    alls = [res[lead].get("ALL", {}) for lead in LEADS]
    if all(_passes(a, POOLED) for a in alls):
        return "CANDIDATE (pooled)", cand
    if cand:
        return "CANDIDATE in " + ", ".join(cand) + " (needs the earlier window as confirmation)", cand
    if all(a.get("events") and a["net"] < 0 for a in alls):
        return "KILLED", cand
    return "inconclusive", cand


# --------------------------------------------------------------- buckets

def buckets(markets: list[dict], bars: dict, series: dict) -> dict:
    be = bucket_events(markets)
    by = defaultdict(list)
    for m in markets:
        if m["event"] in be:
            by[m["event"]].append(m)
    n_events = n_quoted = n_bars = 0
    arb_bars, arb_events, persist_events, sizes, cats = 0, 0, 0, [], defaultdict(int)
    for e, ms in by.items():
        if any(m["ticker"] not in bars for m in ms):
            continue
        n_events += 1
        s = series.get(ms[0]["series"]) or {}
        mult = s.get("fee_mult") if s.get("fee_mult") is not None else 1.0
        per = [{b[0]: b for b in bars[m["ticker"]] if b[1] is not None and b[2] is not None and b[2] > 0} for m in ms]
        common = sorted(set.intersection(*(set(p) for p in per))) if per else []
        flags = []
        for ts in common:
            asks = [p[ts][2] for p in per]
            bids = [p[ts][1] for p in per]
            buy_all = 1.0 - (sum(asks) + sum(fee(a, mult) for a in asks))
            sell_all = (len(ms) - 1) - (sum(1 - b for b in bids) + sum(fee(1 - b, mult) for b in bids))
            edge = max(buy_all, sell_all)
            flags.append(edge >= ARB_EDGE)
            if edge >= ARB_EDGE:
                sizes.append(edge)
        if common:
            n_quoted += 1
            n_bars += len(common)
            arb_bars += sum(flags)
            if any(flags):
                arb_events += 1
                cats[s.get("category")] += 1
            if any(x and y for x, y in zip(flags, flags[1:])):
                persist_events += 1
    return {"events": n_events, "quoted": n_quoted, "bars": n_bars, "arb_bars": arb_bars, "arb_events": arb_events,
            "persist_events": persist_events, "median_edge": statistics.median(sizes) if sizes else 0.0, "by_category": dict(cats)}


def bucket_verdict(b: dict) -> str:
    if b["quoted"] < 100:
        return "inconclusive (fewer than 100 fully quoted events)"
    share = b["persist_events"] / b["quoted"]
    if share >= 0.02:
        return "WORTH RECORDING LIVE"
    if share < 0.005:
        return "KILLED"
    return "inconclusive"


def render(fav: dict, b: dict) -> str:
    o = ["kalshi-favourite-all-categories: favourite 0.85-0.97 at the ask with the fee; one observation per event; t clustered by closing date"]
    for lead, cells in fav.items():
        o.append(f"  {lead} before the close:")
        for k in ["ALL"] + sorted((c for c in cells if c != "ALL"), key=lambda c: -cells[c]["events"]):
            c = cells[k]
            if not c.get("events"):
                continue
            h = " / ".join("n/a" if x is None else f"{x:+.2%}" for x in (c["half1"], c["half2"]))
            o.append(f"    {k:24s} {c['events']:5d} events ({c['trades']} trades, {c['dates']} dates): net {c['net']:+.2%} per $ "
                     f"(t {c['t']:+.1f}), hit {c['hit']:.1%} vs {c['implied']:.1%} implied, halves {h}")
    v, _ = favourite_verdict(fav)
    o.append(f"  verdict by the registered rule: {v}")
    o.append("kalshi-bucket-arithmetic: buy every yes, or every no, at least one cent under the payout after fees")
    o.append(f"  {b['events']} range events with candles for every bucket, {b['quoted']} with all buckets quoted at some hour end ({b['bars']} such hours)")
    if b["quoted"]:
        o.append(f"  arbitrage at {b['arb_bars']} hours ({b['arb_bars'] / max(1, b['bars']):.2%}); in {b['arb_events']} events ({b['arb_events'] / b['quoted']:.2%}); "
                 f"lasting two hour ends in a row in {b['persist_events']} ({b['persist_events'] / b['quoted']:.2%}); median edge {b['median_edge'] * 100:.1f} cents; by category {b['by_category']}")
    o.append(f"  verdict by the registered rule: {bucket_verdict(b)}")
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("pull", "status", "run"))
    ap.add_argument("--scratch", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "pull":
        pull(a.scratch, progress=lambda s: print(s, flush=True))
    print(status(a.scratch))
    if a.cmd == "run":
        if not (a.scratch / "candles.ok").exists():
            print("the pull is not complete; the read is refused until it is")
            return 1
        markets, bars, series = load(a.scratch)
        print(render(favourite(markets, bars, series), buckets(markets, bars, series)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
