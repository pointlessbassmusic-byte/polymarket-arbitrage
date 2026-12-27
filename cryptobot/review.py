"""Weekly review: is the live bounce-short trading like its backtest, and
where does every forward test stand?

1. Live vs backtest. The benchmark (cryptobot/data/bounce_benchmark.json)
   is every trade the live rule would have taken on DOGE and kSHIB from
   2022 on Hyperliquid daily candles, at Kalshi's 18 bp round trip, with
   its exit (take_profit / stop_loss / time_exit). The review reads the
   desk's books (state/cryptobot_{sim,real}_portfolio.json) and compares
   the closed trades' mean return, win rate and exit mix with it. The
   bootstrap p is the share of random same-size draws from the benchmark
   whose mean is at or below the live mean: under 5% is a warning that
   the live rule is doing worse than its history, not just unlucky.
2. Sim vs real: the per-trade gap is the execution cost the paper book
   does not pay.
3. The forward tests, with their read dates.

    python -m cryptobot.review --state state
    python -m cryptobot.review --build-benchmark hl_daily.pkl     # regenerate the benchmark
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pickle
import random
import statistics
from pathlib import Path
from typing import Optional

BENCH = Path(__file__).parent / "data" / "bounce_benchmark.json"
COST = 0.0018

# Ids whose registry verdict is the backtest's, not this forward stage's
# (the ORB backtest is alive; its 60-session paper pilot is still running).
PRIOR_STAGE_VERDICT = {"orb-qqq-pilot"}

# (registry id, what, read when) - kept in step with cryptobot/hypotheses.yaml
FORWARD = (
    ("btc-leads-us500-intraday", "BTC perp leads the US500 perp hour to hour", dt.date(2026, 11, 5), "500 consecutive shared hours (about 16 a day)"),
    ("kalshi-book-imbalance", "order-book imbalance on 8 perps", dt.date(2026, 11, 12), "30 days with snapshots (READ 2026-12-21 on 48 days: killed, gross +0.1 to +0.3 bp a trade against 18 bp taker / 4 bp maker)"),
    ("kalshi-btc-daily-favourite-oos", "daily BTC favourite at 11:00 ET", dt.date(2027, 2, 11), "120 days, the last read (60-day read 2026-12-13: inconclusive, +1.10% per $ at t 0.53)"),
    ("hype-mention-fade", "attention spikes fade on the Kalshi coins", dt.date(2027, 2, 5), "90 days WITH snapshots, not before 2027-01-12 (date moved by the 2026-11-17 to 12-10 hole)"),
    ("kalshi-btc-carry-etf-hedge", "short BTC perp vs long IBIT while funding > 4%/yr", dt.date(2027, 2, 12), "120 days"),
    ("btc-vrp-ladder-oos", "IBIT option ladder, out of sample", dt.date(2027, 11, 1), "12 months (252) of recorded IBIT rows"),
    ("orb-qqq-pilot", "QQQ opening-range paper pilot", None, "60 traded sessions"),
    ("daytrade-timeblock", "day trading bot, time-block scalper V0-V2 (paper; backtest: no edge on any instrument)", None, "100 paper trades per variant"),
    ("daytrade-bear-cross-bounce", "UP 15-minute binary after the evening down-cross", None, "300 logged forward entries (about 2027-06 after the hole)"),
    ("meme-judge-forward", "memecoin launch judge (paper, new solana/base pools)", None, "200 BUYs with a 4h outcome and 45 recorded days (about 2027-01-13 at the earliest)"),
    ("macro pilot (2s10s -> XLF)", "macro paper pilot", None, "20 closed trades"),
    ("late-day-momentum-etf", "late-day momentum on SPY and QQQ", None, "READ 2026-12-21: killed (-3 to -4 bp a trade on both, every year negative)"),
    ("perp-rule-tournament-2026-12", "paper tournament: 24 rule variants on 46 perps", dt.date(2027, 2, 15), "8 weeks of paper trades (./desk.sh tournament)"),
    ("kalshi-btc-hourly-favourite-oos", "hourly BTC favourite, out of sample", None, "READ 2026-12-21: inconclusive (+0.12% per $ at t 0.25; the fee takes the one-point edge)"),
)


def build_benchmark(pkl: Path, coins=("DOGE", "kSHIB")) -> dict:
    from .perp_study import outcome
    from .research import Barrier
    bar, horizon = Barrier(target=0.20, stop=0.10), 14
    d = pickle.load(open(pkl, "rb"))
    trades = []
    for coin in coins:
        v = d[coin]
        cs = next((x for x in v if isinstance(x, list)), None) if isinstance(v, tuple) else v
        closes = [c.close for c in cs]
        highs = [c.high for c in cs]
        lows = [c.low for c in cs]
        one, three, busy = [], [], -1
        for i in range(3, len(cs) - 1):
            m1 = closes[i] / closes[i - 1] - 1
            m3 = closes[i] / closes[i - 3] - 1
            if len(one) >= 60 and i > busy:
                o, t = sorted(one), sorted(three)
                if m1 >= o[2 * len(o) // 3] and m3 <= t[len(t) // 3] and i + horizon < len(cs):
                    win, pnl = outcome(highs, lows, closes, i, closes[i], bar, horizon, "short")
                    reason = "take_profit" if win else ("stop_loss" if abs(pnl + bar.stop) < 1e-12 else "time_exit")
                    end = i + horizon
                    for j in range(i + 1, i + horizon + 1):
                        if highs[j] >= closes[i] * (1 + bar.stop) or lows[j] <= closes[i] * (1 - bar.target):
                            end = j
                            break
                    busy = end
                    trades.append({"coin": coin, "date": dt.datetime.fromtimestamp(cs[i].ts, dt.timezone.utc).date().isoformat(),
                                   "ret": round(pnl - COST, 6), "exit": reason})
            one.append(m1)
            three.append(m3)
    rets = [t["ret"] for t in trades]
    return {"rule": "short when the 1-day move is in its top tercile and the 3-day move in its bottom tercile; -20% target, +10% stop, 14 days",
            "coins": list(coins), "cost": COST, "n": len(trades), "mean": statistics.fmean(rets),
            "hit": statistics.fmean(1.0 if r > 0 else 0.0 for r in rets),
            "exits": {k: sum(1 for t in trades if t["exit"] == k) / len(trades) for k in ("take_profit", "stop_loss", "time_exit")},
            "first": min(t["date"] for t in trades), "last": max(t["date"] for t in trades), "trades": trades}


def load_closed(state: Path, book: str) -> list[dict]:
    p = state / f"cryptobot_{book}_portfolio.json"
    if not p.exists():
        return []
    try:
        return json.loads(p.read_text()).get("closed", [])
    except (OSError, ValueError):
        return []


def compare(closed: list[dict], bench: dict, rng: Optional[random.Random] = None, draws: int = 5000) -> dict:
    rets = [t["pnl_usd"] / t["size_usd"] for t in closed if t.get("size_usd")]
    out = {"n": len(rets)}
    if not rets:
        return out
    mean = statistics.fmean(rets)
    out.update({"mean": mean, "hit": statistics.fmean(1.0 if r > 0 else 0.0 for r in rets),
                "exits": {k: sum(1 for t in closed if t.get("exit_reason") == k) / len(closed) for k in ("take_profit", "stop_loss", "time_exit")},
                "pnl_usd": sum(t["pnl_usd"] for t in closed)})
    pool = [t["ret"] for t in bench["trades"]]
    rng = rng or random.Random(11)
    below = sum(1 for _ in range(draws) if statistics.fmean(rng.choices(pool, k=len(rets))) <= mean)
    out["p_low"] = below / draws
    out["status"] = ("too few trades to judge" if len(rets) < 5 else
                     "WARNING: worse than the backtest beyond bad luck" if out["p_low"] < 0.05 else
                     "within the backtest's range")
    return out


def holds_line(closed: list[dict], bench: dict) -> Optional[str]:
    """Days each real trade was held, newest last. The edge needs the full
    hold, so live trades exiting much earlier than the backtest's are a flag."""
    rows = [t for t in closed if t.get("opened_at") is not None and t.get("closed_at") is not None]
    if not rows:
        return None
    days = [(t["closed_at"] - t["opened_at"]) / 86400 for t in rows]
    each = ", ".join(f"{t.get('symbol', '?')} {d:.1f}d ({t.get('exit_reason', '?')}, {t['pnl_usd'] / t['size_usd']:+.1%})"
                     for t, d in zip(rows[-10:], days[-10:]) if t.get("size_usd"))
    full = bench.get("exits", {}).get("time_exit")
    ref = f"; the backtest ran the full 14 days on {full:.0%} of trades" if full is not None else ""
    return f"hold length, real: mean {statistics.fmean(days):.1f} days over {len(days)} trades{ref}. Last {min(10, len(rows))}: {each}"


def fills_line(state: Path) -> str:
    """Real fills against the price the order was sent at and the price the
    backtest assumes (positive bp = cost). Meaningful after about 10 fills."""
    p = Path(state) / "execution.jsonl"
    if not p.exists():
        return "fills: none logged yet"
    rows = []
    for line in p.open():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("kind") == "fill" and r.get("book") == "real":
            rows.append(r)
    if not rows:
        return "fills: none logged yet"
    slip = [float(r.get("slippage_bps") or 0.0) for r in rows]
    gap = [float(r.get("gap_vs_model_bps", r.get("slippage_bps")) or 0.0) for r in rows]
    worst = max(gap)
    note = "" if len(rows) >= 10 else f" (read after 10 fills; {len(rows)} so far)"
    return (f"fills: {len(rows)} real, mean {statistics.fmean(slip):+.1f} bp vs the price at order time, "
            f"mean {statistics.fmean(gap):+.1f} bp vs the backtest's price (worst {worst:+.1f} bp; positive = cost){note}")


def render(state: Path, bench: dict, today: Optional[dt.date] = None) -> str:
    today = today or dt.date.today()
    o = [f"weekly review {today}",
         f"benchmark: {bench['n']} backtest trades on {', '.join(bench['coins'])} {bench['first']} to {bench['last']}: "
         f"mean {bench['mean']:+.2%} a trade, win rate {bench['hit']:.0%}, exits "
         + ", ".join(f"{k} {v:.0%}" for k, v in bench["exits"].items())]
    per = {}
    for book in ("real", "sim"):
        closed = load_closed(state, book)
        c = compare(closed, bench)
        per[book] = c
        if not c["n"]:
            o.append(f"  {book}: no closed trades yet")
            continue
        o.append(f"  {book}: {c['n']} closed, P&L ${c['pnl_usd']:+,.2f}, mean {c['mean']:+.2%} a trade, win rate {c['hit']:.0%}, exits "
                 + ", ".join(f"{k} {v:.0%}" for k, v in c["exits"].items())
                 + f"; chance the backtest does this badly or worse {c['p_low']:.0%} -> {c['status']}")
    h = holds_line(load_closed(state, "real"), bench)
    if h:
        o.append("  " + h)
    if per.get("real", {}).get("n") and per.get("sim", {}).get("n"):
        o.append(f"  real minus sim, per trade: {per['real']['mean'] - per['sim']['mean']:+.2%} (execution cost the paper book does not pay)")
    o.append("  " + fills_line(state))
    try:
        from .meme_judge import render as meme_render, report as meme_report
        if (Path(state) / "meme" / "verdicts.jsonl").exists():
            o.append("  " + meme_render(meme_report(state)).replace("\n", "\n  "))
    except Exception:                                  # the review never fails on a research line
        pass
    o.append("forward tests:")
    read = _read_verdicts()
    for rid, what, when, need in FORWARD:
        if rid not in PRIOR_STAGE_VERDICT and read.get(rid) in ("killed", "alive", "adopted"):
            o.append(f"  {what}: READ, {read[rid]}  [{rid}]")
        elif when:
            left = (when - today).days
            o.append(f"  {what}: read {when} ({'due' if left <= 0 else f'{left} days'}), needs {need}  [{rid}]")
        else:
            o.append(f"  {what}: read after {need}  [{rid}]")
    try:
        from .strategy_runner import report as runner_report
        o.append(runner_report(state))
    except Exception:                 # the review never fails on a research line
        pass
    try:
        from .tournament import report as tournament_report
        if (state / "tournament").exists():
            o.append(tournament_report(state))
    except Exception:
        pass
    try:
        from .ibit_alpaca import stale
        o += [f"DATA STOPPED: {s}" for s in stale(state)]
    except Exception:
        pass
    return "\n".join(o)


def _read_verdicts() -> dict:
    """Registry verdicts, so a forward test that has been read stops showing as due."""
    try:
        import yaml
        rows = yaml.safe_load((Path(__file__).parent / "hypotheses.yaml").read_text()) or []
        return {r["id"]: r.get("verdict") for r in rows if isinstance(r, dict) and "id" in r}
    except Exception:                                  # noqa: BLE001 - the review never fails on this
        return {}


def load_bench() -> dict:
    return json.loads(BENCH.read_text())


def real_status(state: Path, bench: Optional[dict] = None) -> str:
    """The real book's verdict against the benchmark, one word-ish: used to
    alert once when it turns into a warning."""
    c = compare(load_closed(state, "real"), bench or load_bench())
    return c.get("status", "no closed trades yet") if c.get("n") else "no closed trades yet"


async def review_once(state: Path, alerter, weekday: int = 0, now: Optional[dt.datetime] = None) -> str:
    """One daily step: write the review, alert once on a new warning, and
    send the full review on `weekday`. Returns the real book's status."""
    now = now or dt.datetime.now(dt.timezone.utc)
    state = Path(state)
    status_file = state / "review_status.txt"
    bench = load_bench()
    text = render(state, bench, today=now.date())
    (state / "review_latest.txt").write_text(text + "\n")
    st = real_status(state, bench)
    prev = status_file.read_text().strip() if status_file.exists() else ""
    if st.startswith("WARNING") and not prev.startswith("WARNING"):
        await alerter.send("REVIEW WARNING: the real book is doing worse than its backtest beyond bad luck.\n" + text)
    status_file.write_text(st + "\n")
    # A collection that stops is said once, when it stops; the Monday review repeats it.
    from .ibit_alpaca import stale
    gone, seen_file = stale(state, now), state / "stale_data.json"
    seen = json.loads(seen_file.read_text()) if seen_file.exists() else []
    names = [g.split(":")[0] for g in gone]
    if set(names) - set(seen):
        await alerter.send("DATA STOPPED\n" + "\n".join(gone))
    seen_file.write_text(json.dumps(names))
    if now.weekday() == weekday:
        await alerter.send(text)
    return st


async def review_loop(state: Path, alerter, weekday: int = 0, hour_utc: int = 13, minute_utc: int = 10) -> None:
    """Daily at hour:minute UTC: review_once (full review sent on Mondays)."""
    import asyncio
    import logging
    log = logging.getLogger(__name__)
    while True:
        now = dt.datetime.now(dt.timezone.utc)
        nxt = now.replace(hour=hour_utc, minute=minute_utc, second=0, microsecond=0)
        if nxt <= now:
            nxt += dt.timedelta(days=1)
        await asyncio.sleep((nxt - now).total_seconds())
        try:
            await review_once(Path(state), alerter, weekday)
        except Exception as exc:                       # never let the review kill the desk
            log.warning("weekly review failed: %s", exc)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", type=Path, default=Path("state"))
    ap.add_argument("--build-benchmark", type=Path, default=None, help="Hyperliquid daily pickle with DOGE and kSHIB")
    a = ap.parse_args(argv)
    if a.build_benchmark:
        b = build_benchmark(a.build_benchmark)
        BENCH.parent.mkdir(parents=True, exist_ok=True)
        BENCH.write_text(json.dumps(b, indent=0))
        print(f"benchmark: {b['n']} trades, mean {b['mean']:+.2%}, win {b['hit']:.0%}, exits {b['exits']}, {b['first']} to {b['last']}")
        return 0
    print(render(a.state, load_bench()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
