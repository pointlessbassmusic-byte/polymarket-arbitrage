"""Batch 67, 2027-01-02: two ideas of Mandel's own (T-1257, T-1258). Rules, costs and bars were registered before any result.

T-1257: a share split changes nothing in the business, but it lowers the price of a round lot and brings in small buyers and option sellers. If they come in
slowly, a member of the S&P 500 goes on gaining in the weeks after its split takes effect. Shares that split have usually risen a lot, so the judge is not
the market but ten members with the most similar last six months.
T-1258: funds that hold slow bonds (junk, loans, emerging, municipal, preferred) are sold at once when holders want cash, and the fund's price falls further
than shares and Treasuries explain. Dealers who can take the other side are few on such days, so part of the extra fall comes back within a week.
Yahoo days adjusted for splits and dividends. A signal uses closes up to its day; both trades start one session later or at a close known in advance."""

from __future__ import annotations

import numpy as np

from mandel.data.stock_splits import NAME as SPLITS
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import STOCKS, carried, clustered, event_halves, stock_panel
from mandel.experiments.batch52_own_ideas import days
from mandel.experiments.batch6_surf import _out

BAR = 2.24                                            # two ideas, two-sided 5 percent split in two
HOLD_S, LOOK, PEERS, COST_S, RATIO, S_MIN = 20, 126, 10, 0.0020, 1.5, 150
FUNDS = ("HYG", "JNK", "LQD", "VCIT", "MUB", "BKLN", "PFF", "EMB")
WIN, FALL, HOLD_B, COST_B, B_MIN = 250, 2.0, 5, 0.0010, 200
NEED_B = [f"daily-history-{s}" for s in (*FUNDS, "SPY", "IEF")]


def split_trades(P: dict, ex: list, hold: int = HOLD_S, shift: int = 0) -> list:
    """[(month, net return over the ten peers, over SPY, ex day, symbol)]: bought at the close of the first session of the new price, sold ``hold`` sessions later."""
    D, A, M = P["D"], P["A"], P["M"]
    pos, col, out = {d: i for i, d in enumerate(D)}, {s: j for j, s in enumerate(P["sym"])}, []
    for s, d in sorted(ex, key=lambda x: (x[1], x[0])):
        i, j = pos.get(d), col.get(s)
        if i is None or j is None:
            continue
        i += shift
        if i < LOOK or i + hold >= len(D) or not M[i, j] or not np.isfinite(A[i, j]) or not np.isfinite(A[i - LOOK, j]):
            continue
        past = A[i] / A[i - LOOK]
        k = np.flatnonzero(M[i] & np.isfinite(past))
        k = k[k != j]
        k = k[np.argsort(np.abs(past[k] - past[j]), kind="stable")[:PEERS]]
        end = carried(A, i, i + hold)
        r = end[j] / A[i, j] - 1
        spy = end[col["SPY"]] / A[i, col["SPY"]] - 1 if "SPY" in col else np.nan
        out.append((D[i][:7], float(r - (end[k] / A[i, k] - 1).mean() - COST_S), float(r - spy), D[i], s))
    return out


def b67_split_drift(archive):
    if miss := _need(archive, [SPLITS, *STOCKS]):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    P = stock_panel(archive)
    ex = [(r["value"]["symbol"], r["value"]["ex_date"]) for r in archive.load(SPLITS) if r["value"]["ratio"] >= RATIO]
    c = lambda R, q=1: clustered([r[q] for r in R], [r[0] for r in R])
    R = split_trades(P, ex)
    a, h = c(R), event_halves([(r[0], r[1]) for r in R])
    late = [r for r in R if r[3] >= "2015"]
    res = {"all": a, "halves": h, "from_2015": c(late), "over_spy": c(R, 2), "five_sessions": c(split_trades(P, ex, 5)), "sixty_sessions": c(split_trades(P, ex, 60)), "twenty_sessions_before": c(split_trades(P, ex, 19, -20)), "years": {y: sum(r[3][:4] == y for r in R) for y in sorted({r[3][:4] for r in R})}}
    ok = a["t"] >= BAR and a["mean"] > 0 and all((x["mean"] or 0) > 0 for x in h)
    return _out(res, a["n"], "inconclusive" if a["n"] < S_MIN else "supported" if ok else "not_supported",
                f"S&P 500 members bought at the close of the day a split took effect, held 20 sessions, less ten members with a like half-year and 0.2%: {100 * (a['mean'] or 0):+.2f}% (t {a['t']:.1f}, {a['n']} splits), halves {100 * (h[0]['mean'] or 0):+.2f}% and {100 * (h[1]['mean'] or 0):+.2f}%; "
                f"over SPY {100 * (res['over_spy']['mean'] or 0):+.2f}%; the 20 sessions before {100 * (res['twenty_sessions_before']['mean'] or 0):+.2f}%")


def residuals(y: np.ndarray, X: np.ndarray, win: int = WIN) -> tuple:
    """Daily return less what shares and Treasuries explain, loadings and the residual's spread from the ``win`` sessions before the day."""
    n, e, s, B = len(y), np.full(len(y), np.nan), np.full(len(y), np.nan), np.full((len(y), X.shape[1]), np.nan)
    for i in range(win, n):
        Z = np.column_stack([np.ones(win), X[i - win:i]])
        b = np.linalg.lstsq(Z, y[i - win:i], rcond=None)[0]
        e[i], s[i], B[i] = y[i] - b[0] - X[i] @ b[1:], np.std(y[i - win:i] - Z @ b), b[1:]
    return e, s, B


def fall_trades(H: dict, side: int = -1, hold: int = HOLD_B) -> list:
    """[(day, fund, net hedged return)]: after a residual fall of two spreads, in at the next open, out at the close of the fifth session held. One position a fund."""
    out = []
    for f in FUNDS:
        D = sorted(set(H[f]) & set(H["SPY"]) & set(H["IEF"]))
        O, C = (np.array([[H[s][d][q] for s in (f, "SPY", "IEF")] for d in D]) for q in (0, 1))
        r = np.vstack([np.full(3, np.nan), C[1:] / C[:-1] - 1])
        e, s, B = residuals(r[1:, 0], r[1:, 1:])
        free = 0
        for i in np.flatnonzero(side * e >= FALL * s) + 1:
            if i < free or i + hold >= len(D):
                continue
            g = C[i + hold] / O[i + 1] - 1
            out.append((D[i], f, float(-side * (g[0] - B[i - 1] @ g[1:]) - COST_B)))
            free = i + hold
    return sorted(out)


def b67_bond_fund_rebound(archive):
    if miss := _need(archive, NEED_B):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {miss} (rule 9)")
    H = {s: days(archive, s) for s in (*FUNDS, "SPY", "IEF")}
    c = lambda R: clustered([r[2] for r in R], [r[0][:7] for r in R])
    R = fall_trades(H)
    a, h = c(R), event_halves([(r[0][:7], r[2]) for r in R])
    calm = [r for r in R if not "2008-09" <= r[0][:7] <= "2009-03" and not "2020-02" <= r[0][:7] <= "2020-04"]
    res = {"all": a, "halves": h, "without_the_two_crises": c(calm), "from_2015": c([r for r in R if r[0] >= "2015"]), "by_fund": {f: c([r for r in R if r[1] == f]) for f in FUNDS}, "after_a_residual_rise": c(fall_trades(H, 1)), "one_session": c(fall_trades(H, -1, 1)), "ten_sessions": c(fall_trades(H, -1, 10))}
    ok = a["t"] >= BAR and a["mean"] > 0 and all((x["mean"] or 0) > 0 for x in h) and (res["without_the_two_crises"]["mean"] or 0) > 0
    return _out(res, a["n"], "inconclusive" if a["n"] < B_MIN else "supported" if ok else "not_supported",
                f"eight bond funds bought at the open after an unexplained fall of two spreads, hedged, held five sessions, after 0.1%: {100 * a['mean']:+.3f}% a trade (t {a['t']:.1f}, {a['n']} trades in {a['clusters']} months), halves {100 * (h[0]['mean'] or 0):+.3f}% and {100 * (h[1]['mean'] or 0):+.3f}%; "
                f"without the two crises {100 * (res['without_the_two_crises']['mean'] or 0):+.3f}%; selling after a like rise {100 * (res['after_a_residual_rise']['mean'] or 0):+.3f}%")


HARNESSES = {"b67_split_drift": b67_split_drift, "b67_bond_fund_rebound": b67_bond_fund_rebound}
THEORY_MAP = {"T-1257": "b67_split_drift", "T-1258": "b67_bond_fund_rebound"}
BUNDLES = {"b67_split_drift": [SPLITS, *STOCKS], "b67_bond_fund_rebound": NEED_B}
