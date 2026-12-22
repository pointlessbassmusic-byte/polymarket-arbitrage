"""
Batch 21, 2026-12-22: T-991, the FOMC pairs basket split at 13:30 New York time.

Does the basket of T-858 and T-958 earn its FOMC-day excess before the 14:00 statement? Pre window: the prior official
close to the open of the bar that starts at 13:30. Post window: that open to the official close. The daily excess on
these days was seen before, so a pass says where a known total sits, not that it exists.
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timezone
from statistics import NormalDist, mean, stdev
from zoneinfo import ZoneInfo

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

ET = ZoneInfo("America/New_York")
PAIRS = (("EFA", "SPY"), ("SLV", "GLD"), ("SPHB", "SPLV"), ("XLK", "XLU"))
LEGS = tuple(s for p in PAIRS for s in p)
BUNDLES_991 = sorted([f"hourly-{s}" for s in LEGS] + [f"daily-history-{s}" for s in LEGS] + ["fomc-meetings"])
MIN_N, COST_BP = 16, 2.0


def one_sided(t: float) -> float:
    """P(Z > t): normal, which is a little generous at about 20 events; the t is printed beside it."""
    return 1 - NormalDist().cdf(t)


def noon_opens(rows: list) -> dict:
    """{day: open of the 13:30 bar} for full sessions only: the 15:30 bar must exist, which an early close lacks."""
    by = defaultdict(dict)
    for v in rows:
        d = datetime.fromtimestamp(v["t"], timezone.utc).astimezone(ET)
        by[d.date().isoformat()][d.strftime("%H:%M")] = v["open"]
    return {d: b["13:30"] for d, b in by.items() if b.get("13:30") and "15:30" in b}


def leg_returns(opens: dict, daily: dict) -> dict:
    """{day: (pre, post)} log returns. daily: {day: (close, adjusted close)}. A distribution lowers the raw price at the
    open, so the overnight leg is put back by the change in the adjusted-to-raw ratio."""
    days, out = sorted(daily), {}
    for prev, d in zip(days, days[1:]):
        if d in opens:
            c0, a0 = daily[prev]
            c1, a1 = daily[d]
            out[d] = (math.log(opens[d] / c0) + math.log((a1 / c1) / (a0 / c0)), math.log(c1 / opens[d]))
    return out


def basket(legs: dict) -> dict:
    """{day: (pre, post)}: the mean of the four pair differences, only where all eight legs are there."""
    days = set.intersection(*(set(legs[s]) for s in LEGS))
    return {d: tuple(mean(legs[a][d][k] - legs[b][d][k] for a, b in PAIRS) for k in (0, 1)) for d in sorted(days)}


def welch(x: list, y: list) -> dict:
    se = math.sqrt(stdev(x) ** 2 / len(x) + stdev(y) ** 2 / len(y))
    d = mean(x) - mean(y)
    return {"event_mean_bp": 1e4 * mean(x), "other_mean_bp": 1e4 * mean(y), "diff_bp": 1e4 * d, "se_bp": 1e4 * se, "t": d / se, "p_one": one_sided(d / se)}


def split(b: dict, events: set) -> dict:
    days = sorted(b)
    ev = [d for d in days if d in events]
    near = {days[j] for i, d in enumerate(days) if d in events for j in (i - 1, i + 1) if 0 <= j < len(days)}
    other = [d for d in days if d not in events and d not in near]
    if len(ev) < 2 or len(other) < 2:
        return {"n": len(ev), "n_other": len(other)}
    pre, post = (welch([b[d][k] for d in ev], [b[d][k] for d in other]) for k in (0, 1))
    m = [mean(b[d][k] for d in other) for k in (0, 1)]
    diff = [(b[d][0] - m[0]) - (b[d][1] - m[1]) for d in ev]
    t = mean(diff) / (stdev(diff) / math.sqrt(len(diff)))
    return {"n": len(ev), "n_other": len(other), "first": ev[0], "last": ev[-1], "pre": pre, "post": post,
            "pre_minus_post": {"mean_bp": 1e4 * mean(diff), "t": t, "p_one": one_sided(t)}, "min_detectable_pre_bp": 2.49 * pre["se_bp"],
            "pre_by_pair_day_bp": {d: [round(1e4 * x, 1) for x in b[d]] for d in ev}}


def verdict(s: dict) -> tuple:
    if s["n"] < MIN_N:
        return "inconclusive", f"{s['n']} events < min_n {MIN_N}"
    if s["pre"]["diff_bp"] > 0 and s["pre"]["p_one"] < 0.05 and s["pre_minus_post"]["mean_bp"] > 0 and s["pre_minus_post"]["p_one"] < 0.10:
        return "supported", "the excess sits before the statement"
    if s["post"]["diff_bp"] > 0 and s["post"]["p_one"] < 0.05 and s["pre"]["diff_bp"] <= 0:
        return "not_supported", "statement response: the excess sits after 13:30"
    return "not_supported", "the pre window does not clear both bars"


def b21_fomc_pairs_pre_statement(archive):
    miss = _need(archive, BUNDLES_991)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", "not archived: " + ", ".join(miss) + " (rule 9)")
    legs = {}
    for s in LEGS:
        daily = {}
        for r in archive.load(f"daily-history-{s}"):
            v = r["value"]
            if v.get("close") and v.get("adjclose"):
                daily[r["observed_at"][:10]] = (v["close"], v["adjclose"])
        daily.pop(max(daily), None)                                   # the newest bar may have been stored mid-session
        legs[s] = leg_returns(noon_opens([r["value"] for r in archive.load(f"hourly-{s}")]), daily)
    ev = {r["value"]["decision_day"] for r in archive.load("fomc-meetings") if r["value"].get("scheduled")}
    s = split(basket(legs), ev)
    v, why = verdict(s)
    if "pre" not in s:
        return _out(s, s["n"], v, why)
    pre, post, d = s["pre"], s["post"], s["pre_minus_post"]
    return _out(s, s["n"], v, f"{s['n']} scheduled FOMC decision days {s['first']} to {s['last']} against {s['n_other']} other full sessions (days next to a meeting left out). "
                f"Prior close to 13:30: {pre['diff_bp']:+.1f} bp over other days (t {pre['t']:.2f}, one-sided p {pre['p_one']:.3f}). 13:30 to the close: {post['diff_bp']:+.1f} bp (t {post['t']:.2f}, "
                f"p {post['p_one']:.3f}). Pre minus post on event days {d['mean_bp']:+.1f} bp (t {d['t']:.2f}, p {d['p_one']:.3f}). {why[0].upper() + why[1:]}. Smallest pre difference this many events could "
                f"show at 80% power: {s['min_detectable_pre_bp']:.0f} bp. Cost line, not judged: {COST_BP * 4:.0f} bp a round trip on a pair. The daily total on these days was seen before, so this is where it sits, "
                "not new evidence that it exists. Not done: XLY minus XLP (no hourly bars asked for)")


HARNESSES = {"b21_fomc_pairs_pre_statement": b21_fomc_pairs_pre_statement}
THEORY_MAP = {"T-991": "b21_fomc_pairs_pre_statement"}
BUNDLES = {"b21_fomc_pairs_pre_statement": BUNDLES_991}
