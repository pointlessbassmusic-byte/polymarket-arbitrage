"""Batch 45, 2026-12-27: T-1065, the overnight QQQ against the Nasdaq future; the trade is defined in mandel/data/night_lag.py. Written before any gap was read.
Fewer than 1% of marks triggering closes the question as 'priced from the future'."""

from __future__ import annotations

from collections import Counter

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch6_surf import _out

ROWS = "night-lag-2026-12-27"


def by_night(rows: list, key: str = "net") -> dict:
    """Mean per trade with the error clustered by night, one-sided normal p."""
    from math import erf
    g: dict = {}
    for r in rows:
        g.setdefault(r["d"], []).append(r[key])
    n = sum(map(len, g.values()))
    if len(g) < 10:
        return {"n": n, "nights": len(g), "mean": None, "p": 1.0}
    m = sum(map(sum, g.values())) / n
    u = np.array([sum(v) - m * len(v) for v in g.values()])
    se = float(np.sqrt((u ** 2).sum() * len(g) / (len(g) - 1)) / n)
    return {"n": n, "nights": len(g), "mean": round(m, 3), "t": round(m / se, 2), "p": round(0.5 * (1 - erf(m / se / 2 ** 0.5)), 4)}


def study(rows: list) -> dict:
    out = {}
    for s in ("QQQ", "SPY"):
        w = [r for r in rows if r["s"] == s]
        marks = [r for r in w if r.get("gap") is not None]
        hit = [r for r in marks if r["side"]]
        t = [r for r in hit if "net" in r]
        a = np.abs([r["gap"] for r in marks]) if marks else np.array([0.0])
        out[s] = {"marks": len(marks), "share": round(len(hit) / max(1, len(marks)), 4), "net": by_night(t), "zero_delay": by_night(t, "zero"), "mid_move": by_night(t, "mid"),
                  "gap_bp": [round(float(x), 2) for x in np.percentile(a, [50, 90, 99])], "half_bp": round(float(np.median([r["half"] for r in marks])), 2) if marks else None,
                  "lost": dict(Counter(r["why"] for r in w if "why" in r)), "halves": [by_night([r for r in t if (r["d"] < "2025-10-15") == k])["mean"] for k in (True, False)]}
    return out


def b45_night_lag(archive):
    if miss := _need(archive, [ROWS]):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    s = study([r["value"] for r in archive.load(ROWS)])
    q, p = s["QQQ"], s["SPY"]
    n, few = q["net"]["n"], q["share"] < 0.01
    ok = q["net"]["mean"] is not None and q["net"]["mean"] > 0 and q["net"]["p"] < 0.05 and (p["net"]["mean"] or -1) > 0
    v = "not_supported" if few else "inconclusive" if n < 300 else "supported" if ok else "not_supported"
    say = lambda x: "too few" if x["mean"] is None else f"{x['mean']:+.2f} bp (t {x['t']:+.1f}, {x['n']} trades, {x['nights']} nights)"
    return _out(s, n, v, ("priced from the future: " if few else "") + f"QQQ off the Nasdaq future by more than its half-spread plus 2 bp at {100 * q['share']:.1f}% of {q['marks']} marks; net after 60 s {say(q['net'])}, with no delay {say(q['zero_delay'])}, "
                f"mid to mid {say(q['mid_move'])}; SPY net {say(p['net'])} at {100 * p['share']:.1f}% of marks")


HARNESSES = {"b45_night_lag": b45_night_lag}
THEORY_MAP = {"T-1065": "b45_night_lag"}
BUNDLES = {"b45_night_lag": [ROWS]}
