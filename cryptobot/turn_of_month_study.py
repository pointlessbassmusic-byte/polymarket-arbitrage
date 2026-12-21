"""`turn-of-month-etf`: hold SPY or QQQ only over the turn of the month.

Written before any price was fetched. The window is the four trading
days Lakonishok and Smidt (1988) describe: the last trading day of the
month and the first three of the next. Buy at the close of the
second-to-last trading day, sell at the close of the third trading day
of the new month. Cost 10 bp a round trip (Kalshi's SPY and QQQ perps:
4 bp a side and a 1 to 2 bp spread; funding over four days is not
modelled). Yahoo adjusted daily closes, 2000-01-03 to 2026-12-18.

    python -m cryptobot.turn_of_month_study fetch --scratch <dir>
    python -m cryptobot.turn_of_month_study run --scratch <dir>
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path

from .stock_reversal_study import tstat, yahoo_daily

SYMBOLS = ("SPY", "QQQ")
START, END = "2000-01-01", "2026-12-18"
COST = 0.0010
RECENT_FROM = 2017                     # "the last ten years"
MIN_MONTHS, T_NET, T_DIFF = 250, 2.5, 2.0


def fetch(scratch: Path) -> dict:
    import httpx
    scratch.mkdir(parents=True, exist_ok=True)
    out = {}
    with httpx.Client(timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s in SYMBOLS:
            rows = yahoo_daily(c, s, START, END)
            (scratch / f"tom_{s}.json").write_text(json.dumps(rows))
            out[s] = len(rows)
    return out


def load(scratch: Path) -> dict:
    return {s: json.loads((scratch / f"tom_{s}.json").read_text()) for s in SYMBOLS}


def windows(rows: list) -> tuple[list[dict], list[float], list[float]]:
    """(one trade per month turn, daily returns inside the window, daily
    returns outside it)."""
    month = [d[:7] for d, _ in rows]
    last = [i for i in range(len(rows) - 1) if month[i] != month[i + 1]]      # index of each month's last trading day
    in_win, trades = set(), []
    for i in last:
        if i - 1 < 0 or i + 3 >= len(rows) or month[i + 3] != month[i + 1]:
            continue
        gross = rows[i + 3][1] / rows[i - 1][1] - 1
        trades.append({"month": month[i + 1], "gross": gross, "net": gross - COST})
        in_win.update(range(i, i + 4))
    daily = [(k, rows[k][1] / rows[k - 1][1] - 1) for k in range(1, len(rows))]
    return trades, [r for k, r in daily if k in in_win], [r for k, r in daily if k not in in_win]


def welch_t(a: list[float], b: list[float]) -> float:
    if len(a) < 3 or len(b) < 3:
        return 0.0
    se = math.sqrt(statistics.variance(a) / len(a) + statistics.variance(b) / len(b))
    return (statistics.fmean(a) - statistics.fmean(b)) / se if se > 0 else 0.0


def summarize(rows: list) -> dict:
    trades, inside, outside = windows(rows)
    net = [t["net"] for t in trades]
    h = len(rows) // 2
    _, in1, out1 = windows(rows[:h])
    _, in2, out2 = windows(rows[h:])
    recent = [t["net"] for t in trades if int(t["month"][:4]) >= RECENT_FROM]
    years = len(rows) / 252
    hold = (rows[-1][1] / rows[0][1]) ** (1 / years) - 1
    comp = math.prod(1 + x for x in net) ** (1 / years) - 1
    return {"n": len(trades), "net": statistics.fmean(net), "t": tstat(net), "hit": sum(x > 0 for x in net) / len(net),
            "in_day": statistics.fmean(inside), "out_day": statistics.fmean(outside), "t_diff": welch_t(inside, outside),
            "diff1": statistics.fmean(in1) - statistics.fmean(out1), "diff2": statistics.fmean(in2) - statistics.fmean(out2),
            "split": rows[h][0], "recent": statistics.fmean(recent) if recent else 0.0, "n_recent": len(recent),
            "annual": comp, "hold_annual": hold, "share_in": len(inside) / (len(inside) + len(outside))}


def candidate(s: dict) -> bool:
    return bool(s["n"] >= MIN_MONTHS and s["net"] > 0 and s["t"] >= T_NET and s["t_diff"] >= T_DIFF
                and s["diff1"] > 0 and s["diff2"] > 0 and s["recent"] > 0)


def verdict(res: dict) -> str:
    if any(candidate(s) for s in res.values()):
        return "CANDIDATE"
    if all(s["diff2"] <= 0 for s in res.values()):
        return "KILLED"
    return "inconclusive"


def run(data: dict) -> dict:
    return {s: summarize(rows) for s, rows in data.items()}


def render(res: dict) -> str:
    o = ["turn-of-month-etf: long from the close of the second-to-last trading day to the close of the third day of the new month; 10 bp a round trip"]
    for sym, s in res.items():
        o.append(f"  {sym}: {s['n']} month turns; net {s['net'] * 1e4:+.1f} bp a trade (t {s['t']:+.1f}), hit {s['hit']:.0%}; "
                 f"since {RECENT_FROM} {s['recent'] * 1e4:+.1f} bp x{s['n_recent']}")
        o.append(f"      a day inside the window {s['in_day'] * 1e4:+.1f} bp, outside {s['out_day'] * 1e4:+.1f} bp (difference t {s['t_diff']:+.1f}); "
                 f"difference by half (split {s['split']}) {s['diff1'] * 1e4:+.1f} / {s['diff2'] * 1e4:+.1f} bp")
        o.append(f"      {s['annual']:+.1%} a year in the market {s['share_in']:.0%} of days, against {s['hold_annual']:+.1%} a year buying and holding")
    o.append(f"verdict by the registered rule: {verdict(res)}")
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("fetch", "run"))
    ap.add_argument("--scratch", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        print(fetch(a.scratch))
        return 0
    print(render(run(load(a.scratch))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
