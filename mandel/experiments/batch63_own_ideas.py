"""Batch 63, 2027-01-01: two ideas of Mandel's own (T-1234, T-1235). Rules, costs and bars were registered before any result.

T-1234: one commodity, two funds. USO and UNG hold the nearest contracts, USL and UNL spread the same money over twelve. Which one does better depends on the
shape of the futures curve, and storage gluts and shortages last for months. So the fund that led over the last three months should lead again next month.
T-1235: gas is priced on weather, and two days of forecast changes reach the market at once after a weekend. If holders of the gas fund adjust slowly, a large
weekend gap in UNG goes on from Monday's close. Yahoo days adjusted for splits; a signal uses closes up to its day and the trade starts one close later
(T-1234) or at that day's close (T-1235, a market-on-close order needs the gap only, known since the open)."""

from __future__ import annotations

from datetime import date

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import clustered, event_halves, halves, nw
from mandel.experiments.batch52_own_ideas import days
from mandel.experiments.batch6_surf import _out

PAIRS = {"oil": ("USO", "USL"), "gas": ("UNG", "UNL")}
LOOK, SWITCH, LAG, M_MIN = 63, 0.0020, 3, 150
GAP, HOLD, G_COST, G_MIN = 0.03, 3, 0.0015, 100
BAR = 2.24                                            # two ideas, two-sided 5 percent split in two
NEED_P = [f"daily-history-{s}" for p in PAIRS.values() for s in p]
NEED_G = ["daily-history-UNG", "daily-history-USO"]


def strip_switch(front: dict, strip: dict, look: int = LOOK) -> dict:
    """{month: (switch rule less half-and-half, after cost; front less strip over the month)}. Signal at a month's last close, traded at the next close."""
    D = sorted(set(front) & set(strip))
    f, s = (np.array([x[d][1] for d in D]) for x in (front, strip))
    last = [i for i in range(len(D) - 1) if D[i][:7] != D[i + 1][:7]]
    out, held = {}, None
    for a, b in zip(last, last[1:]):
        if a < look or b + 1 >= len(D):
            continue
        pick = bool(f[a] / f[a - look] > s[a] / s[a - look])
        rf, rs = f[b + 1] / f[a + 1] - 1, s[b + 1] / s[a + 1] - 1
        cost = SWITCH if held is not None and pick != held else 0.0
        out[D[a + 1][:7]] = ((rf if pick else rs) - (rf + rs) / 2 - cost, rf - rs)
        held = pick
    return out


def b63_curve_switch(archive):
    if miss := _need(archive, NEED_P):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    R = {k: strip_switch(days(archive, a), days(archive, b)) for k, (a, b) in PAIRS.items()}
    M = sorted(set().union(*R.values()))
    x = [float(np.mean([R[k][m][0] for k in R if m in R[k]])) for m in M]
    a, h = nw(x, LAG), halves(x, LAG)
    each = {k: nw([v[0] for _, v in sorted(R[k].items())], LAG) for k in R}
    res = {"all": a, "halves": h, "each": each, "front_less_strip": {k: nw([v[1] for _, v in sorted(R[k].items())], LAG) for k in R},
           "without_2020_03_to_06": nw([v for m, v in zip(M, x) if not "2020-03" <= m <= "2020-06"], LAG), "from_2015": nw([v for m, v in zip(M, x) if m >= "2015"], LAG)}
    ok = a["t"] >= BAR and all(y["mean"] > 0 for y in h) and res["without_2020_03_to_06"]["mean"] > 0
    v = "inconclusive" if a["n"] < M_MIN else "supported" if ok else "not_supported"
    return _out(res, a["n"], v, f"each month in whichever of the nearest-contract and twelve-month fund led over 63 sessions, less half in each, after 0.2% a switch: {100 * a['mean']:+.2f}% a month (t {a['t']:.1f}, {a['n']} months), "
                f"halves {100 * h[0]['mean']:+.2f}% and {100 * h[1]['mean']:+.2f}%; oil {100 * each['oil']['mean']:+.2f}%, gas {100 * each['gas']['mean']:+.2f}%; without March to June 2020 {100 * res['without_2020_03_to_06']['mean']:+.2f}%")


def gaps(P: dict, weekend: bool = True, hold: int = HOLD, cost: float = G_COST) -> list:
    """[(day, signed return after cost, sign)] from the close of a day that opened GAP or more away from the close before; one position at a time."""
    D, out, free = sorted(P), [], 0
    for i in range(1, len(D) - hold):
        wide = (date.fromisoformat(D[i]) - date.fromisoformat(D[i - 1])).days >= 3
        g = P[D[i]][0] / P[D[i - 1]][1] - 1
        if i < free or wide != weekend or abs(g) < GAP:
            continue
        out.append((D[i], float(np.sign(g)) * (P[D[i + hold]][1] / P[D[i]][1] - 1) - cost, float(np.sign(g))))
        free = i + hold
    return out


def b63_gas_weekend(archive):
    if miss := _need(archive, NEED_G):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    U, c = days(archive, "UNG"), lambda x: clustered([r[1] for r in x], [r[0][:7] for r in x])
    E = gaps(U)
    a, h = c(E), event_halves([(r[0], r[1]) for r in E])
    res = {"all": a, "halves": h, "up": c([r for r in E if r[2] > 0]), "down": c([r for r in E if r[2] < 0]), "winter": c([r for r in E if r[0][5:7] in ("11", "12", "01", "02", "03")]),
           "weekday_gaps": c(gaps(U, weekend=False)), "oil_weekends": c(gaps(days(archive, "USO"))), "faded_instead": clustered([-r[1] - 2 * G_COST for r in E], [r[0][:7] for r in E])}
    v = "inconclusive" if a["n"] < G_MIN else "supported" if a["t"] >= BAR and all((y["mean"] or 0) > 0 for y in h) else "not_supported"
    return _out(res, a["n"], v, f"UNG held 3 sessions in the direction of a weekend gap of 3% or more, from that day's close, after 0.15%: {100 * a['mean']:+.2f}% a trade (t {a['t']:.1f}, {a['n']} trades), "
                f"halves {100 * (h[0]['mean'] or 0):+.2f}% and {100 * (h[1]['mean'] or 0):+.2f}%; weekday gaps {100 * (res['weekday_gaps']['mean'] or 0):+.2f}%, the opposite trade {100 * res['faded_instead']['mean']:+.2f}%")


HARNESSES = {"b63_curve_switch": b63_curve_switch, "b63_gas_weekend": b63_gas_weekend}
THEORY_MAP = {"T-1234": "b63_curve_switch", "T-1235": "b63_gas_weekend"}
BUNDLES = {"b63_curve_switch": NEED_P, "b63_gas_weekend": NEED_G}
