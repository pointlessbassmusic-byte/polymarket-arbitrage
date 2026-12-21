"""`bounce-short-kalshi-alts`: the live bounce-short rule, unchanged, on
the other crypto perps Kalshi lists. Written before any candle was fetched.

The exact logic of cryptobot.shadow_replay.replay (expanding per-coin
terciles after 60 days, entry at the signal close, conservative barriers
on daily highs and lows with the stop first, one position per coin,
18 bp), pooled over 14 alts, against an unconditional short entered on
every non-overlapping 14th day.

    python -m cryptobot.bounce_alts_study --scratch <dir> --fetch
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
from collections import namedtuple
from pathlib import Path

from . import shadow_replay as SR
from .binary_tails_study import cluster_t

COINS = ("SOL", "XRP", "LINK", "LTC", "BCH", "SUI", "NEAR", "ZEC", "ADA", "AAVE", "BNB", "HYPE", "UNI", "WLD")
BESIDE = ("BTC", "ETH")
SINCE = dt.date(2022, 1, 1)
C = namedtuple("C", "ts open high low close")


def fetch(scratch: Path) -> None:
    import asyncio
    from .data.hyperliquid import HyperliquidClient

    async def go():
        c = HyperliquidClient()
        try:
            for coin in COINS + BESIDE:
                try:
                    cs = await c.candles(coin, "1d", start_ms=int(dt.datetime(2022, 1, 1).timestamp() * 1000))
                except Exception as exc:
                    print(f"  {coin}: failed ({exc})")
                    continue
                (scratch / "bounce_alts").mkdir(parents=True, exist_ok=True)
                (scratch / "bounce_alts" / f"{coin}.json").write_text(
                    json.dumps([[x.ts, x.open, x.high, x.low, x.close] for x in cs]))
                print(f"  {coin}: {len(cs)} daily candles")
                await asyncio.sleep(0.3)
        finally:
            await c.close()
    asyncio.run(go())


def load(scratch: Path, coins) -> dict[str, list]:
    out = {}
    for coin in coins:
        p = scratch / "bounce_alts" / f"{coin}.json"
        if p.exists():
            rows = [C(*r) for r in json.loads(p.read_text())]
            # the last candle is still forming
            if rows and rows[-1].ts > dt.datetime.now(dt.timezone.utc).timestamp() - 86400:
                rows = rows[:-1]
            if len(rows) > 80:
                out[coin] = rows
    return out


def unconditional(candles: dict[str, list]) -> list[dict]:
    """A short on every non-overlapping 14th day with the same barriers."""
    trades = []
    for coin, cs in candles.items():
        i = 63
        while i + SR.HOLD <= len(cs) - 1:
            entry = cs[i].close
            ret, end = None, i + SR.HOLD
            for j in range(i + 1, i + SR.HOLD + 1):
                if cs[j].high >= entry * (1 + SR.STOP):
                    ret, end = -SR.STOP, j
                    break
                if cs[j].low <= entry * (1 - SR.TARGET):
                    ret, end = SR.TARGET, j
                    break
            if ret is None:
                ret = -(cs[end].close / entry - 1)
            trades.append({"coin": coin, "entry_day": dt.datetime.fromtimestamp(cs[i].ts, dt.timezone.utc).date().isoformat(),
                           "ret": ret - SR.COST})
            i = end + 1
    return trades


def week(day: str) -> str:
    y, w, _ = dt.date.fromisoformat(day).isocalendar()
    return f"{y}-{w:02d}"


def summarize(trades: list[dict]) -> dict:
    ts = sorted((t for t in trades if t.get("ret") is not None), key=lambda t: t["entry_day"])
    if len(ts) < 5:
        return {"n": len(ts)}
    rets = [t["ret"] for t in ts]
    mid = ts[len(ts) // 2]["entry_day"]
    a = [t["ret"] for t in ts if t["entry_day"] < mid]
    b = [t["ret"] for t in ts if t["entry_day"] >= mid]
    by_year: dict = {}
    for t in ts:
        by_year.setdefault(t["entry_day"][:4], []).append(t["ret"])
    return {"n": len(ts), "mean": statistics.fmean(rets), "t": cluster_t(rets, [week(t["entry_day"]) for t in ts]),
            "hit": statistics.fmean(1.0 if r > 0 else 0.0 for r in rets),
            "half1": statistics.fmean(a) if a else 0.0, "half2": statistics.fmean(b) if b else 0.0,
            "by_year": {y: (statistics.fmean(v), len(v)) for y, v in sorted(by_year.items())},
            "exits": {k: sum(1 for t in ts if t.get("exit_reason") == k) for k in ("take_profit", "stop_loss", "time_exit")}}


def run(candles: dict[str, list], beside: dict[str, list]) -> dict:
    trades = SR.replay(candles, since=SINCE)
    res = {"coins": sorted(candles), "pooled": summarize(trades), "uncond": summarize(unconditional(candles)),
           "per_coin": {c: summarize([t for t in trades if t["coin"] == c]) for c in sorted(candles)},
           "beside": {c: summarize(SR.replay({c: cs}, since=SINCE)) for c, cs in beside.items()}}
    res["verdict"] = passes(res)
    return res


def passes(res: dict) -> tuple[str, str]:
    """Written before any candle was fetched: candidate if pooled net >=
    +1% a trade at week-clustered t >= 2.0 over >= 150 trades, both halves
    positive, and above the unconditional short; killed if negative."""
    p, u = res["pooled"], res["uncond"]
    if p.get("n", 0) < 5:
        return "inconclusive", "too few trades"
    if p["mean"] < 0:
        return "killed", f"pooled net {p['mean']:+.2%} a trade"
    if (p["mean"] >= 0.01 and p["t"] >= 2.0 and p["n"] >= 150 and p["half1"] > 0 and p["half2"] > 0
            and p["mean"] > u.get("mean", 0.0)):
        return "candidate", f"pooled net {p['mean']:+.2%} a trade, t {p['t']:+.1f}, {p['n']} trades"
    return "inconclusive", f"pooled net {p['mean']:+.2%} a trade, t {p['t']:+.1f}, {p['n']} trades"


def _line(label: str, s: dict) -> str:
    if s.get("n", 0) < 5:
        return f"  {label:14s} n {s.get('n', 0)}"
    return (f"  {label:14s} n {s['n']:4d}: net {s['mean']:+.2%} a trade (t {s['t']:+.1f}), hit {s['hit']:.0%}, "
            f"halves {s['half1']:+.2%} / {s['half2']:+.2%}")


def render(res: dict) -> str:
    o = [f"bounce-short on Kalshi's other crypto perps: {len(res['coins'])} coins ({', '.join(res['coins'])}), 18 bp a round trip"]
    o.append(_line("pooled rule", res["pooled"]))
    if res["pooled"].get("by_year"):
        o.append("    by year: " + ", ".join(f"{y} {m:+.1%} x{n}" for y, (m, n) in res["pooled"]["by_year"].items()))
        o.append(f"    exits: {res['pooled']['exits']}")
    o.append(_line("unconditional", res["uncond"]))
    if res["uncond"].get("by_year"):
        o.append("    by year: " + ", ".join(f"{y} {m:+.1%} x{n}" for y, (m, n) in res["uncond"]["by_year"].items()))
    for c, s in res["per_coin"].items():
        o.append(_line(c, s))
    for c, s in res["beside"].items():
        o.append(_line(f"({c}, beside)", s))
    v, why = res["verdict"]
    o.append(f"verdict: {v} ({why})")
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scratch", type=Path, required=True)
    ap.add_argument("--fetch", action="store_true")
    a = ap.parse_args(argv)
    if a.fetch:
        fetch(a.scratch)
    candles = load(a.scratch, COINS)
    if not candles:
        print("no candles: run with --fetch")
        return 1
    print(render(run(candles, load(a.scratch, BESIDE))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
