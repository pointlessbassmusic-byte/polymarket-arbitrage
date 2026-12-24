"""
Batch 29, 2026-12-24: T-1020 of the 2026-12-24 discovery sweep. Is T-349's pre-holiday gain in IWM its own effect, or
T-59's turn of the month seen again? One daily regression: pre-holiday flag, month-window flag, weekday dummies.
It uses the events T-349 already read, so a pass removes one objection and is not a replication.
"""

from __future__ import annotations

from datetime import date

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch6c_cal import IWM_B, MAX_SEEDS, N_SEEDS, RUT_B, SEED, _daily, _has, day_returns, mean_ci, pre_holiday_sessions, studentized_p_escalated
from mandel.experiments.batch16_discovery import _need

BLOCK, BOUND, SPLIT, MIN_N, COST = 10, 0.0008, "2013-01-01", 230, 0.0002


def month_window(ds: list, last: int = 4, first: int = 3) -> np.ndarray:
    """T-59's window: the last four and the first three sessions of each month. The sample's own first and last month are
    counted from the sessions there are; callers drop the final, unfinished month from the 'last four' side."""
    by, out = {}, np.zeros(len(ds), bool)
    for i, d in enumerate(ds):
        by.setdefault(d[:7], []).append(i)
    final = ds[-1][:7]
    for m, ix in by.items():
        out[ix[:first]] = True
        if m != final or int(ds[-1][8:]) >= 28:
            out[ix[-last:]] = True
    return out


def coefficient(r: np.ndarray, x: np.ndarray, others: np.ndarray) -> tuple:
    """(least-squares coefficient on x, a daily series whose mean is that coefficient) after the other regressors."""
    X = np.column_stack([np.ones(len(r)), others]).astype(float)
    x = x.astype(float)
    xr = x - X @ np.linalg.lstsq(X, x, rcond=None)[0]
    s = float(xr @ xr)
    b = float(xr @ r) / s
    full = np.column_stack([x, X])
    e = r - full @ np.linalg.lstsq(full, r, rcond=None)[0]
    return b, b + len(r) * xr * e / s


def design(ds: list) -> tuple:
    pre = pre_holiday_sessions(ds[0], ds[-1])
    h = np.array([d in pre for d in ds])
    ny = np.array(["new year" in pre.get(d, "").lower() for d in ds])
    w = month_window(ds)
    wd = np.array([date.fromisoformat(d).weekday() for d in ds])
    return h, w, np.column_stack([w] + [wd == k for k in range(1, 5)]), ny


def read(ds: list, r: np.ndarray, pvals: bool = True) -> dict:
    h, w, other, _ = design(ds)
    b, series = coefficient(r, h, other)
    out = {"n": int(h.sum()), "in_window": int((h & w).sum()), "coef_bp": 1e4 * b, "ci_bp": [1e4 * x for x in mean_ci(series, BLOCK)]}
    if pvals:
        out["p"], _, out["draws"] = studentized_p_escalated(series, BLOCK, None, SEED, N_SEEDS, MAX_SEEDS)
    return out


def b29_preholiday_net_of_month(archive):
    miss = _need(archive, [IWM_B])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    days, close = _daily(archive, IWM_B)[:2]
    ds, r = day_returns(days, close, "2000-01-01")
    h, w, other, ny = design(ds)
    a, arr = read(ds, r), np.array(ds)
    half = {k: read([d for d in ds if (d < SPLIT) == (k == "2000_2012")], r[(arr < SPLIT) == (k == "2000_2012")], False) for k in ("2000_2012", "2013_2026")}
    ctrl = r - other @ np.linalg.lstsq(np.column_stack([other, np.ones(len(r)), h]), r, rcond=None)[0][:other.shape[1]]
    res = {**a, "halves": half, "net_bp": a["coef_bp"] - 1e4 * COST, "outside_window_bp": 1e4 * float(ctrl[h & ~w].mean() - ctrl[~h].mean()), "inside_window_bp": 1e4 * float(ctrl[h & w].mean() - ctrl[~h].mean()),
           "window_coef_bp": 1e4 * coefficient(r, w, np.column_stack([h, other[:, 1:]]))[0], "without_controls_bp": 1e4 * float(r[h].mean() - r[~h].mean()), "without_new_year_bp": 1e4 * coefficient(r, h & ~ny, np.column_stack([ny, other]))[0]}
    if _has(archive, RUT_B):
        rd, rc = _daily(archive, RUT_B, "close")[:2]
        res["RUT_1987"] = read(*day_returns(rd, rc, "1987-01-01"))
    lo, hi = a["ci_bp"]
    ok = a["coef_bp"] > 1e4 * BOUND and a["p"] < 0.05 and all(x["coef_bp"] > 0 for x in half.values())
    v = "inconclusive" if a["n"] < MIN_N else "supported" if ok else "inconclusive" if lo <= 0 and hi >= 1e4 * BOUND else "not_supported"
    return _out(res, a["n"], v,
                f"{a['n']} pre-holiday sessions, {a['in_window']} of them inside the turn-of-month window: IWM's pre-holiday coefficient is {a['coef_bp']:+.1f} bp (95% {lo:+.1f} to {hi:+.1f}, one-sided p {a['p']:.3f}) with the window and weekday held fixed, against "
                f"{res['without_controls_bp']:+.1f} without; halves {half['2000_2012']['coef_bp']:+.1f} and {half['2013_2026']['coef_bp']:+.1f}; {res['outside_window_bp']:+.1f} on events outside the window and {res['inside_window_bp']:+.1f} inside; net of 2 bp {res['net_bp']:+.1f}"
                + (f"; Russell 2000 from 1987 {res['RUT_1987']['coef_bp']:+.1f} (p {res['RUT_1987']['p']:.3f})" if "RUT_1987" in res else "") + ". The events are T-349's own, so this is a decomposition and no new evidence")


HARNESSES = {"b29_preholiday_net_of_month": b29_preholiday_net_of_month}
THEORY_MAP = {"T-1020": "b29_preholiday_net_of_month"}
BUNDLES = {"b29_preholiday_net_of_month": [IWM_B]}
