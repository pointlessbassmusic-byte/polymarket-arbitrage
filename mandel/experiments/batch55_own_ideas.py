"""Batch 55, 2026-12-30: two ideas of Mandel's own (T-1191, T-1192). Rules, costs and bars were registered before any result.

T-1191: bond traders and stock traders are different people. After an unusually large day in long Treasuries, shares whose value hangs on long rates
(property, utilities, homebuilders) may still have some of that move to make. T-1192: a forward split makes a share affordable in round lots and brings
small buyers in over the following weeks. Yahoo days adjusted for splits and dividends; a decision uses closes up to the day, the fill is the next open."""

from __future__ import annotations

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import STOCKS, carried, clustered, event_halves, late, passes, stock_panel
from mandel.experiments.batch52_own_ideas import days
from mandel.experiments.batch6_surf import _out

RATE = ("VNQ", "XLU", "ITB")
BIG, LOOK, BETA, HOLD, R_COST, R_MIN = 1.5, 60, 250, 3, 0.0010, 150
SPLITS, RATIO, S_HOLD, S_COST, S_MIN = "sp500-split-events-2026-12-30", 1.5, 20, 0.0020, 150
NEED_R = [f"daily-history-{s}" for s in (*RATE, "TLT", "SPY")]


def bond_days(P: dict) -> list:
    """[(entry day, signed return of the basket less beta x SPY after cost, sign of the bond move, move in SDs)]; one position at a time."""
    D = sorted(set.intersection(*(set(v) for v in P.values())))
    C = {s: np.array([P[s][d][1] for d in D]) for s in P}
    O = {s: np.array([P[s][d][0] for d in D]) for s in P}
    R = {s: np.r_[np.nan, C[s][1:] / C[s][:-1] - 1] for s in P}
    b = np.mean([R[s] for s in RATE], axis=0)
    out, free = [], 0
    for i in range(BETA + 1, len(D) - HOLD):
        z = R["TLT"][i] / R["TLT"][i - LOOK:i].std(ddof=1)
        if i < free or abs(z) < BIG:
            continue
        x, y = R["SPY"][i - BETA + 1:i + 1], b[i - BETA + 1:i + 1]
        beta = float(np.cov(x, y, ddof=1)[0, 1] / x.var(ddof=1))
        f = {s: C[s][i + HOLD] / O[s][i + 1] - 1 for s in P}
        g = float(np.sign(z))
        out.append((D[i + 1], g * (np.mean([f[s] for s in RATE]) - beta * f["SPY"]) - R_COST, g, float(z)))
        free = i + HOLD
    return out


def b55_bond_move_rate_shares(archive):
    if miss := _need(archive, NEED_R):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    E = bond_days({s: days(archive, s) for s in (*RATE, "TLT", "SPY")})
    c = lambda x: clustered([r[1] for r in x], [r[0][:7] for r in x])
    a, h = c(E), event_halves([(r[0], r[1]) for r in E])
    res = {"all": a, "halves": h, "bonds_up": c([r for r in E if r[2] > 0]), "bonds_down": c([r for r in E if r[2] < 0]), "from_2015": c([r for r in E if r[0] >= "2015"]),
           "faded_instead": clustered([-r[1] - 2 * R_COST for r in E], [r[0][:7] for r in E])}
    v = "inconclusive" if a["n"] < R_MIN else "supported" if passes(a, h, 2.24) else "not_supported"
    return _out(res, a["n"], v, f"property, utility and homebuilder funds less their SPY beta, 3 sessions in the direction of a large day in TLT, after 0.1%: {100 * a['mean']:+.2f}% a trade (t {a['t']:.1f}, {a['n']} trades), "
                f"halves {100 * h[0]['mean']:+.2f}% and {100 * h[1]['mean']:+.2f}%; after bonds up {100 * res['bonds_up']['mean']:+.2f}%, down {100 * res['bonds_down']['mean']:+.2f}%")


def split_trades(P: dict, events: list, start: str = "2005-01-01", skip: int = 0) -> list:
    """[(entry day, excess over the average member after cost, symbol)]. ``skip`` moves the window for the printed control."""
    D, A, O, M = P["D"], P["A"], P["O"], P["M"]
    at, sym, out = {d: i for i, d in enumerate(D)}, {s: j for j, s in enumerate(P["sym"])}, []
    for s, d, ratio in sorted(set(events), key=lambda e: (e[1], e[0])):
        i, j = at.get(d), sym.get(s)
        if i is None or j is None or ratio < RATIO or d < start or not M[i, j]:
            continue
        e, q = i + 1 + skip, i + S_HOLD + skip
        if e < 0 or q >= len(D) or not np.isfinite(O[e, j]):
            continue
        m = M[i] & np.isfinite(O[e])
        f = carried(A, e, q) / O[e] - 1
        if m.sum() >= 200 and np.isfinite(f[j]):
            out.append((D[e], float(f[j] - np.nanmean(f[m]) - S_COST), s))
    return out


def b55_after_forward_split(archive):
    if miss := _need(archive, STOCKS + [SPLITS]):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    ev = [(r["value"]["symbol"], r["observed_at"][:10], r["value"]["ratio"]) for r in archive.load(SPLITS)]
    P = stock_panel(archive)
    E, B = split_trades(P, ev), split_trades(P, ev, skip=-S_HOLD - 1)
    c = lambda x: clustered([r[1] for r in x], [r[0][:7] for r in x])
    a, h, z = c(E), event_halves([(r[0], r[1]) for r in E]), c([r for r in E if r[0] >= "2015"])
    res = {"all": a, "halves": h, "from_2015": z, "twenty_sessions_to_the_eve": c(B), "share_positive": float(np.mean([r[1] > 0 for r in E])) if E else None}
    v = "inconclusive" if a["n"] < S_MIN else late(passes(a, h, 2.24) and a["median"] > 0, z["mean"])
    return _out(res, a["n"], v, f"S&P 500 members after a forward split of 3-for-2 or more, 20 sessions from the next open, over the average member after 0.2%: {100 * (a['mean'] or 0):+.2f}% (median {100 * a.get('median', 0):+.2f}%, t {a['t']:.1f}, {a['n']} splits), "
                f"halves {100 * (h[0]['mean'] or 0):+.2f}% and {100 * (h[1]['mean'] or 0):+.2f}%, from 2015 {100 * (z['mean'] or 0):+.2f}%; the 20 sessions up to the split {100 * (res['twenty_sessions_to_the_eve']['mean'] or 0):+.2f}%")


HARNESSES = {"b55_bond_move_rate_shares": b55_bond_move_rate_shares, "b55_after_forward_split": b55_after_forward_split}
THEORY_MAP = {"T-1191": "b55_bond_move_rate_shares", "T-1192": "b55_after_forward_split"}
BUNDLES = {"b55_bond_move_rate_shares": NEED_R, "b55_after_forward_split": STOCKS + [SPLITS]}
