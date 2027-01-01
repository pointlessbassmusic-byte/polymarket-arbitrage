"""Batch 65, 2027-01-01: T-779, ten-year Treasuries on the eve of the quarterly refunding statement, run as registered on 2026-12-15.

The daily return is the synthetic one of T-574: the yield of the day before over 252, less duration times the change in yield. The regression takes out the
last, second-to-last and first session of a month, the day of a Fed statement and the day before it. Statement days come from the Treasury's own archive."""

from __future__ import annotations

import math
from datetime import date, timedelta

import numpy as np

from mandel.experiments.batch11_xasset import synth_returns
from mandel.experiments.batch13_calendar_b import fomc_scheduled
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import nw
from mandel.experiments.batch52_own_ideas import days
from mandel.experiments.batch59_late_funds import ols
from mandel.experiments.batch6_surf import _out

START, END, SPLIT, BAR, MIN_N, LAG = "2010-02-01", "2026-11-30", "2018-01-01", 0.0003, 60, 5
REF, FED = "treasury-refunding-statements", "fomc-meetings"
NEED = [REF, FED, "fred-DGS10", "fred-DGS30", "daily-history-IEF"]


def eves(D: list, events) -> np.ndarray:
    """1 on the last session before each event day."""
    f = np.zeros(len(D))
    for e in events:
        i = int(np.searchsorted(D, e)) - 1
        if 0 <= i and (date.fromisoformat(e) - date.fromisoformat(D[i])).days <= 5:
            f[i] = 1
    return f


def design(D: list, fed: list) -> np.ndarray:
    """Constant, last session, second-to-last, first, statement day, statement eve."""
    n, m = len(D), [d[:7] for d in D]
    last = np.array([i + 1 < n and m[i] != m[i + 1] for i in range(n)], float)
    return np.column_stack([np.ones(n), last, np.r_[last[1:], 0], np.array([i > 0 and m[i] != m[i - 1] for i in range(n)], float), np.isin(D, fed).astype(float), eves(D, fed)])


def read(D: list, r: np.ndarray, events: list, fed: list, keep=None) -> dict:
    k = np.ones(len(D), bool) if keep is None else keep
    X = np.column_stack([eves(D, events), design(D, fed)])[k]
    if X[:, 0].sum() < 3:
        return {"n": 0, "b": None}
    X = X[:, np.r_[True, X[:, 1:].any(0)]]
    o = ols(r[k], X, LAG)
    return {"events": int(X[:, 0].sum()), "b": o["b"], "se": o["se"], "t": o["t"], "p": 0.5 * math.erfc(o["t"] / math.sqrt(2))}


def b65_refunding_eve(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {miss} (rule 9)")
    def series(sid, years):
        Y = sorted((x["value"]["day"], x["value"]["value"]) for x in archive.load(f"fred-{sid}") if x["value"]["value"] is not None)
        return synth_returns([d for d, _ in Y], [v for _, v in Y], START, END, years)
    D, r = series("DGS10", 10)
    D30, r30 = series("DGS30", 30)
    fed = [d for d in fomc_scheduled(archive.load(FED)) if START <= d <= END]
    ev = sorted(x["value"]["day"] for x in archive.load(REF) if x["value"]["day"] and START <= x["value"]["day"] <= END)
    A = np.array(D)
    near = lambda e: any(abs(int(np.searchsorted(D, e)) - int(np.searchsorted(D, f))) <= 2 for f in fed)
    apart = [e for e in ev if not near(e)]
    week = [(date.fromisoformat(e) - timedelta(days=7)).isoformat() for e in ev]
    res = {"all": read(D, r, ev, fed), "to_2017": read(D, r, ev, fed, A < SPLIT), "from_2018": read(D, r, ev, fed, A >= SPLIT), "apart_from_the_fed": read(D, r, apart, fed), "after_2024_03": read(D, r, [e for e in ev if e > "2024-03-31"], fed),
           "one_week_earlier": read(D, r, week, fed), "thirty_year": read(D30, r30, ev, fed), "statement_days": ev}
    P = days(archive, "IEF")
    S = sorted(P)
    f = eves(S, ev)
    res["ief_eve_after_1bp"] = nw([P[S[i]][1] / P[S[i - 1]][1] - 1 - 0.0001 for i in np.flatnonzero(f) if i])
    a, n = res["all"], res["all"].get("events", 0)
    ok = n and a["b"] >= BAR and a["p"] < 0.05 and all((res[k]["b"] or 0) > 0 for k in ("to_2017", "from_2018", "apart_from_the_fed"))
    bp = lambda k: f"{1e4 * (res[k]['b'] or 0):+.1f}"
    return _out(res, n, "inconclusive" if n < MIN_N else "supported" if ok else "not_supported",
                f"ten-year Treasury return on the eve of {n} refunding statements beyond the month-turn and Fed calendar: {bp('all')} bp (t {a.get('t', 0):.1f}, needs +3); to 2017 {bp('to_2017')}, since {bp('from_2018')}; "
                f"apart from the Fed {bp('apart_from_the_fed')}; the same weekday a week earlier {bp('one_week_earlier')}; IEF {1e4 * res['ief_eve_after_1bp']['mean']:+.1f} bp an eve after 1 bp")


HARNESSES = {"b65_refunding_eve": b65_refunding_eve}
THEORY_MAP = {"T-779": "b65_refunding_eve"}
BUNDLES = {"b65_refunding_eve": NEED}
