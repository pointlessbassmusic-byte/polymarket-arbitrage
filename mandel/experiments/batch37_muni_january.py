"""Batch 37, 2026-12-26: T-1074, does XMPT (an ETF that holds municipal closed-end funds) beat its bond benchmark in January?
Written before any January return was computed. One window a year, 15 of them; an ETF's own costs are in its price."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch6_surf import _out

NEED = ["daily-history-XMPT", "daily-history-MUB", "daily-history-HYD"]
YEARS, COST, DRAWS, SEED, T90 = range(2012, 2027), 0.0020, 10_000, 1074, 1.761          # t(14), 90% two-sided


def series(archive, sym: str) -> dict:
    """{date: total-return price}"""
    return {datetime.fromtimestamp(r["value"]["t"], timezone.utc).date(): float(r["value"]["adjclose"]) for r in archive.load(f"daily-history-{sym}") if r["value"].get("adjclose")}


def month_ends(px: dict) -> dict:
    out: dict = {}
    for d in sorted(px):
        out[d.year, d.month] = d
    return out


def beta(a: dict, b: dict, end: date, weeks: int = 104, least: int = 18) -> float:
    """Slope of weekly returns (last common close of each ISO week) over the `weeks` weeks to `end`."""
    last: dict = {}
    for d in sorted(set(a) & set(b)):
        if end - timedelta(weeks=weeks + 1) < d <= end:
            last[d.isocalendar()[:2]] = d
    ds = list(last.values())
    if len(ds) - 1 < least:
        return float("nan")
    x, y = (np.diff(np.log([p[d] for d in ds])) for p in (b, a))
    return float(np.cov(x, y)[0, 1] / x.var(ddof=1))


def excess(a: dict, b: dict, ea: dict, y: int, m: int, be: float):
    """Month (y, m), last close to last close, net of the round trip; None when a close is missing."""
    p = (y, m - 1) if m > 1 else (y - 1, 12)
    if p not in ea or (y, m) not in ea or ea[p] not in b or ea[y, m] not in b:
        return None
    r = lambda q: q[ea[y, m]] / q[ea[p]] - 1
    return r(a) - be * r(b) - COST


def study(a: dict, b: dict, years=YEARS, rng=None) -> dict:
    ea = month_ends(a)
    # a listing month is not a full month, and a year needs its January and its beta
    first = min(ea)
    rows, pools = {}, []
    for y in years:
        be = beta(a, b, ea.get((y - 1, 11), date(1900, 1, 1)))
        x = excess(a, b, ea, y, 1, be)
        if x is None or be != be:
            continue
        others = [excess(a, b, ea, y - 1, m, be) for m in range(2, 13) if (y - 1, m - 1) >= first]
        rows[y] = {"beta": be, "excess_pct": 100 * x}
        pools.append(np.array([v for v in others if v is not None]))
    v = np.array([r["excess_pct"] for r in rows.values()])
    rng = rng or np.random.default_rng(SEED)
    draws = 100 * np.mean([p[rng.integers(0, len(p), DRAWS)] for p in pools], axis=0)
    se = float(v.std(ddof=1) / np.sqrt(len(v)))
    return {"n": len(v), "mean": float(v.mean()), "se": se, "t": float(v.mean() / se), "p": float((1 + (draws >= v.mean()).sum()) / (DRAWS + 1)), "other_months_mean": float(draws.mean()),
            "positive_years": int((v > 0).sum()), "median": float(np.median(v)), "without_best": float(np.sort(v)[:-1].mean()), "interval90": [float(v.mean() - T90 * se), float(v.mean() + T90 * se)],
            "since_2020": float(np.mean([r["excess_pct"] for y, r in rows.items() if y >= 2020])) if max(rows) >= 2020 else None, "years": rows}


def b37_muni_january(archive):
    miss = _need(archive, NEED)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    a, b, h = (series(archive, s) for s in ("XMPT", "MUB", "HYD"))
    s = study(a, b)
    both = {d: float(np.exp(0.5 * np.log(b[d]) + 0.5 * np.log(h[d]))) for d in set(b) & set(h)}
    s["against_half_HYD"] = {k: v for k, v in study(a, both).items() if k in ("mean", "t", "p")}
    ok = s["mean"] >= 0.75 and s["p"] < 0.05 and s["since_2020"] > 0
    v = "inconclusive" if s["n"] < 15 else "supported" if ok else "inconclusive" if s["interval90"][1] >= 1 else "not_supported"
    return _out(s, s["n"], v, f"XMPT less beta x MUB in January, net of 0.20%: {s['mean']:+.2f} points a year (t {s['t']:.1f}, one-sided p {s['p']:.3f} against other months, {s['positive_years']} of {s['n']} years positive, "
                f"median {s['median']:+.2f}, without the best year {s['without_best']:+.2f}, 2020-2026 {s['since_2020']:+.2f}); 90% interval {s['interval90'][0]:+.2f} to {s['interval90'][1]:+.2f}; "
                f"other months average {s['other_months_mean']:+.2f}; with half HYD in the benchmark {s['against_half_HYD']['mean']:+.2f}")


HARNESSES = {"b37_muni_january": b37_muni_january}
THEORY_MAP = {"T-1074": "b37_muni_january"}
BUNDLES = {"b37_muni_january": NEED}
