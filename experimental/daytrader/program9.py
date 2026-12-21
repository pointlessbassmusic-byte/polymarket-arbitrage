"""Programs 9 and 10 (DT-11): one-day losers held open to open for h sessions. See PROGRAM-9.md."""
import json
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, dsr
from experimental.daytrader.program4 import nasdaq_listed
from experimental.daytrader.program5 import matrices, build, roll_sum, IS0, OOS0, stats

COST, COST_HI = 10.0, 20.0


def setup():
    days, syms, o, c, px, dv = matrices()
    Dl, Nl, ID, ON, elig = build(o, c, px, dv)
    with np.errstate(invalid="ignore", divide="ignore"):
        R = np.full_like(c, np.nan); R[2:] = np.log(c[1:-1] / c[:-2])      # known before the open of d
    nas = nasdaq_listed()
    return days, np.array([s in nas for s in syms]), o, Dl, Nl, R, elig


def hold(o, Dl, Nl, h):
    """ln(open_{d+h}/open_d) per stock (NaN if any bar missing or clipped on the way)."""
    T = o.shape[0]
    H = np.full_like(o, np.nan)
    acc = Dl[: T - h].copy()
    for j in range(1, h + 1):
        acc = acc + Nl[j: T - h + j]
        if j < h:
            acc = acc + Dl[j: T - h + j]
    H[: T - h] = acc
    return H


def deciles(sig, ret, elig, mask=None):
    T = sig.shape[0]
    dec = np.full((T, 10), np.nan); uni = np.full(T, np.nan); n = np.zeros(T)
    for t in range(T):
        e = elig[t] & ~np.isnan(sig[t]) & ~np.isnan(ret[t])
        if mask is not None:
            e &= mask
        idx = np.where(e)[0]
        if len(idx) < 100:
            continue
        parts = np.array_split(idx[np.argsort(sig[t, idx], kind="stable")], 10)
        dec[t] = [1e4 * ret[t, p].mean() for p in parts]
        uni[t] = 1e4 * ret[t, idx].mean(); n[t] = len(parts[0])
    return dec, uni, n


def score(days, isn, o, Dl, Nl, R, elig, h, n_trials, k=0):
    """k: decile bought (0 = losers). Daily series = the cohort entered that day, per-day-of-hold units:
    one h-th of capital enters each day, so the daily portfolio return is the cohort mean / h."""
    H = hold(o, Dl, Nl, h)
    dec, uni, n = deciles(R, H, elig)
    ins = (days >= IS0) & (days < OOS0); oos = days >= OOS0
    x = dec[:, k]
    net = x[oos] - COST
    res = {"hold_sessions": h,
           "oos": stats(x[oos], COST), "oos_gross": stats(x[oos]), "oos_20bp": stats(x[oos], COST_HI),
           "in_sample": stats(x[ins], COST), "in_sample_gross": stats(x[ins]),
           "oos_excess_over_universe": stats(x[oos] - uni[oos]), "oos_universe_gross": stats(uni[oos]),
           "oos_nasdaq": stats(deciles(R, H, elig, isn)[0][oos, k], COST),
           "oos_other": stats(deciles(R, H, elig, ~isn)[0][oos, k], COST),
           "deciles_oos_gross_bp": [round(float(np.nanmean(dec[oos, j])), 2) for j in range(10)],
           "deciles_is_gross_bp": [round(float(np.nanmean(dec[ins, j])), 2) for j in range(10)],
           "mean_names": round(float(n[oos & (n > 0)].mean()), 1),
           "by_year_net_bp": {str(y): round(float(np.nanmean(x[(days // 10000) == y]) - COST), 2) for y in range(2020, 2027)}}
    v = net[~np.isnan(net)]
    res[f"dsr_n{n_trials}"] = round(dsr(list(v), n_trials), 3)
    res["net_bp_per_day_of_hold"] = round(res["oos"]["mean_bp"] / h, 2)
    if h == 1:
        dd, du, _ = deciles(R, Dl, elig); nd, nu, _ = deciles(R, np.r_[Nl[1:], np.full((1, Nl.shape[1]), np.nan)], elig)
        res["oos_day_part_gross_bp"] = round(float(np.nanmean(dd[oos, k])), 2)
        res["oos_night_part_gross_bp"] = round(float(np.nanmean(nd[oos, k])), 2)
    m = lambda q: q.get("mean_bp", -1)
    checks = [bool(b) for b in (m(res["oos"]) > 0 and res["oos"]["t"] >= 2, m(res["in_sample"]) > 0,
              m(res["oos_excess_over_universe"]) > 0 and res["oos_excess_over_universe"]["t"] >= 2,
              m(res["oos_nasdaq"]) > 0 and m(res["oos_other"]) > 0, m(res["oos_20bp"]) > 0,
              res[f"dsr_n{n_trials}"] >= 0.95)]
    res["verdict"] = {"verdict": "supported" if all(checks) else ("not_supported" if m(res["oos"]) <= 0 or res["oos"]["t"] < 1 else "inconclusive"),
                      "checks": checks}
    return res


def main():
    S = setup()
    out = {"DT-11a": score(*S, h=1, n_trials=46)}
    (OUT / "program9.json").write_text(json.dumps(out, indent=1))
    for k, v in out["DT-11a"].items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    sys.exit(main())
