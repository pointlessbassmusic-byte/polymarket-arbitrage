"""Batch 64, 2027-01-01: T-783, tax-loss selling among S&P 500 members, run exactly as registered on 2026-12-15.

The tenth of members with the worst year to the last November close, less the tenth with the best, from that close to the last close on or before December 20
(window A, expected to lose) and from there to the close of January's sixth session (window B, expected to gain). Both legs are equal-weighted and equal in
size, so SPY cancels. The bars are on spreads after 0.1% a leg. Members that Yahoo no longer serves are missing, which flatters the worst tenth; the
share of members with a price is printed."""

from __future__ import annotations

import math

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import STOCKS, carried, nw, stock_panel
from mandel.experiments.batch6_surf import _out

COST, BAR, MIN_YEARS, SHARE, MEMBERS = 0.0020, 0.0050, 13, 0.70, 200


def spread(P: dict, r0: int, r1: int, a: int, b: int):
    """(worst tenth less best tenth over sessions r1 to a, and a to b), ranked on the return from session r0 to r1; None when too few members have prices."""
    A, M = P["A"], P["M"]
    j = np.flatnonzero(M[r1] & np.isfinite(A[r0]) & np.isfinite(A[r1]))
    if j.size < MEMBERS:
        return None
    o, n = j[np.argsort(A[r1, j] / A[r0, j], kind="stable")], j.size // 10
    at = {a: carried(A, r1, a), b: carried(A, r1, b)}
    f = lambda p, q: float((q[o[:n]] / p[o[:n]]).mean() - (q[o[-n:]] / p[o[-n:]]).mean())
    return f(A[r1], at[a]), f(at[a], at[b])


def years(P: dict, first: int = 2000, final: int = 2025) -> list:
    """One row a December: the year, the two windows for the real sort, for the June sort and for the July to November sort, and the share of members priced."""
    D, out = P["D"], []
    last = lambda m: max((i for i, d in enumerate(D) if d[:7] == m), default=None)
    for y in range(first, final + 1):
        e, n, j = last(f"{y - 1}-12"), last(f"{y}-11"), last(f"{y}-06")
        dec = [i for i, d in enumerate(D) if f"{y}-12-01" <= d <= f"{y}-12-20"]
        jan = [i for i, d in enumerate(D) if d[:7] == f"{y + 1}-01"]
        if None in (e, n, j) or not dec or len(jan) < 6:
            continue
        la, lb = dec[-1] - n, jan[5] - n
        real, june, late = spread(P, e, n, n + la, n + lb), spread(P, e, j, j + la, j + lb), spread(P, j, n, n + la, n + lb)
        if real and june and late:
            out.append((y, *real, *june, *late, float(np.isfinite(P["A"][n, P["M"][n]]).mean())))
    return out


def one_sided(x) -> float:
    """p that the mean is at or below zero, normal tail of the t."""
    return 0.5 * math.erfc(nw(x)["t"] / math.sqrt(2))


def b64_tax_losers(archive):
    if miss := _need(archive, STOCKS):
        return _out({"missing": miss[:5], "count": len(miss)}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    P = stock_panel(archive)
    R = years(P)
    x = np.array([r[1:7] for r in R])
    s = np.array([-1, 1] * 3) * x                                                      # every window signed so that a gain is what the claim expects
    net = s - COST
    res = {k: {**nw(net[:, i]), "p": one_sided(net[:, i]), "right_sign": float((s[:, i] > 0).mean()), "halves": [float(net[: len(R) // 2, i].mean()), float(net[len(R) // 2:, i].mean())]}
           for i, k in enumerate(("december", "turn", "june_december", "june_turn", "late_sort_december", "late_sort_turn"))}
    res["rows"], res["cover"] = R, [float(c) for d, c in zip(P["D"], P["cover"]) if np.isfinite(c) and d[5:7] == "11"]
    good = lambda k: res[k]["mean"] >= BAR and res[k]["p"] < 0.05 and res[k]["right_sign"] >= SHARE and res[k]["mean"] > res["june_" + k]["mean"]
    a, b = res["december"], res["turn"]
    v = "inconclusive" if len(R) < MIN_YEARS else "supported" if good("december") and good("turn") else "not_supported"
    return _out(res, len(R), v, f"worst tenth of the year less the best, after 0.2%: shorted from the last November close to December 20 {100 * a['mean']:+.2f}% (t {a['t']:.1f}, right in {100 * a['right_sign']:.0f}% of {len(R)} years), "
                f"bought from there to January's sixth close {100 * b['mean']:+.2f}% (t {b['t']:.1f}, {100 * b['right_sign']:.0f}%); the same after June {100 * res['june_december']['mean']:+.2f}% and {100 * res['june_turn']['mean']:+.2f}%")


HARNESSES = {"b64_tax_losers": b64_tax_losers}
THEORY_MAP = {"T-783": "b64_tax_losers"}
BUNDLES = {"b64_tax_losers": STOCKS}
