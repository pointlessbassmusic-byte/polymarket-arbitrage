"""Program 35 (DT-36): the weak-close rule split by SPY's 200-day trend. See PROGRAM-35.md."""
import json
import math
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, welch_t
from experimental.daytrader.program15 import arrays, MAIN


def account(A, up, skip_down):
    """Three slots, daily mark to market on adjusted closes; returns (cagr %, max dd %, trades/yr)."""
    days = sorted(set.intersection(*[set(A[s][0]) for s in MAIN]))
    days = [d for d in days if d >= "2002-01-02"]
    idx = {s: {d: i for i, d in enumerate(A[s][0])} for s in MAIN}
    eq, held, curve, n = 1.0, {}, [], 0
    for t in range(1, len(days)):
        d, p = days[t], days[t - 1]
        pnl = 0.0
        for s, (w, age) in held.items():
            ac = A[s][5]; pnl += w * (ac[idx[s][d]] / ac[idx[s][p]] - 1)
        prev = eq; eq *= 1 + pnl
        new = {}
        for s, (w, age) in held.items():
            ac = A[s][5]; w2 = w * (ac[idx[s][d]] / ac[idx[s][p]]) * prev / eq
            if A[s][6][idx[s][d]] > 0.5 or age + 1 >= 5:
                eq *= 1 - w2 * 2e-4; n += 1
            else:
                new[s] = (w2, age + 1)
        held = new
        for s in MAIN:
            if s not in held and A[s][6][idx[s][d]] < 0.30 and (not skip_down or up.get(d, False)):
                held[s] = (1 / 3, 0)
        curve.append(eq)
    c = np.array(curve); yrs = len(c) / 252
    return {"return_per_year_pct": round(100 * (c[-1] ** (1 / yrs) - 1), 2), "max_drawdown_pct": round(100 * float((c / np.maximum.accumulate(c) - 1).min()), 1), "trades_per_year": round(n / yrs)}


def main():
    A = {s: arrays(s) for s in MAIN}
    sd, sac, ssma = A["SPY"][0], A["SPY"][5], A["SPY"][7]
    up = {d: bool(a > m) for d, a, m in zip(sd, sac, ssma) if m == m}
    rows = []
    for s in MAIN:
        ds, of, h, l, c, ac, ibs, sma = A[s]
        i, n = 200, len(ds)
        while i < n - 6:
            if ibs[i] == ibs[i] and ibs[i] < 0.30 and ds[i] in up and ds[i] >= "2002-01-02":
                j = i + 5
                for k in range(i + 1, i + 6):
                    if ibs[k] > 0.5:
                        j = k
                        break
                rows.append((ds[i], up[ds[i]], 1e4 * math.log(ac[j] / ac[i]) - 2))
                i = j
            else:
                i += 1
    out = {}
    for nm, lo, hi in (("2002-2013", "2002", "2014"), ("2014-2026", "2014", "9999"), ("all", "2002", "9999")):
        R = [r for r in rows if lo <= r[0] < hi]
        U = [r[2] for r in R if r[1]]; Dn = [r[2] for r in R if not r[1]]
        f = lambda x: {"trades": len(x), "mean_bp": round(float(np.mean(x)), 1), "sd_bp": round(float(np.std(x)), 0), "worst_bp": round(float(min(x)), 0), "hit": round(float(np.mean([v > 0 for v in x])), 3)}
        out[nm] = {"spy_above_200d": f(U), "spy_below_200d": f(Dn), "diff_below_minus_above_bp": round(float(np.mean(Dn) - np.mean(U)), 1), "welch_t": round(float(welch_t(Dn, U)), 3)}
    out["account_all_entries"] = account(A, up, False)
    out["account_skip_below_200d"] = account(A, up, True)
    ok = out["all"]["welch_t"] <= -2 and out["2002-2013"]["diff_below_minus_above_bp"] < 0 and out["2014-2026"]["diff_below_minus_above_bp"] < 0
    out["verdict"] = "supported" if ok else "not supported"
    (OUT / "program35.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
