"""Account-level view of the confirmed weak-close rule (no new trials; describes DT-17 / DT-19f).

Slots of equal size; at each close, free slots go to the unheld ETFs with IBS<0.30, lowest IBS first.
Exit at the first close with IBS>0.5, max 5 sessions. Cash earns nothing. Alpaca daily, split-adjusted,
no dividends, 2020-06..2026-12. Cost per round trip: 2 bp SPY/QQQ/IWM, 4 bp others.
"""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT
from experimental.daytrader.program3_fetch import D

CORE = ["SPY", "QQQ", "IWM"]
WIDE = CORE + "DIA MDY VTI RSP SMH XBI IBB KRE XRT XHB IYR ITB ARKK XLC XLRE".split()


def run(A, syms, slots):
    days = sorted(set.intersection(*[set(A[s]["split"][:, 0].astype(int)) for s in syms]))
    di = {d: i for i, d in enumerate(days)}
    C = np.full((len(days), len(syms)), np.nan); I = C.copy()
    for j, s in enumerate(syms):
        a = A[s]["split"]
        for r in a:
            i = di.get(int(r[0]))
            if i is not None:
                C[i, j] = r[4]; I[i, j] = (r[4] - r[3]) / (r[2] - r[3]) if r[2] > r[3] else np.nan
    eq, held, curve, ntr, expo = 1.0, {}, [], 0, []
    for t in range(1, len(days)):
        pnl = sum(w * (C[t, j] / C[t - 1, j] - 1) for j, (w, _) in held.items())
        eq_prev = eq; eq *= 1 + pnl
        expo.append(sum(w for w, _ in held.values()))
        held = {j: (w * (C[t, j] / C[t - 1, j]) * eq_prev / eq, a + 1) for j, (w, a) in held.items()}
        for j in [j for j, (w, a) in held.items() if I[t, j] > 0.5 or a >= 5]:
            eq *= 1 - held[j][0] * (2e-4 if syms[j] in CORE else 4e-4); del held[j]; ntr += 1
        free = slots - len(held)
        cand = sorted((I[t, j], j) for j in range(len(syms)) if j not in held and I[t, j] < 0.30)
        for _, j in cand[:max(free, 0)]:
            held[j] = (1.0 / slots, 0)
        curve.append(eq)
    c = np.array(curve); r = np.diff(np.log(np.r_[1.0, c]))
    yrs = len(c) / 252
    spy = A["SPY"]["split"]; sp = spy[np.isin(spy[:, 0].astype(int), days), 4]; rs = np.diff(np.log(sp))
    by = {}
    for d, x in zip(days[1:], r):
        by[d // 10000] = by.get(d // 10000, 0) + x
    return {"slots": slots, "symbols": len(syms), "years": round(yrs, 2), "trades_per_year": round(ntr / yrs),
            "cagr_pct": round(100 * (c[-1] ** (1 / yrs) - 1), 2), "vol_pct": round(100 * r.std() * 252 ** .5, 2),
            "sharpe_0rf": round(float(r.mean() / r.std() * 252 ** .5), 2),
            "max_drawdown_pct": round(100 * float((c / np.maximum.accumulate(c) - 1).min()), 1),
            "avg_exposure": round(float(np.mean(expo)), 2), "worst_day_pct": round(100 * float(r.min()), 2),
            "by_year_pct": {str(y): round(100 * (np.exp(v) - 1), 1) for y, v in sorted(by.items())},
            "spy_buy_hold": {"cagr_pct": round(100 * ((sp[-1] / sp[0]) ** (1 / yrs) - 1), 2), "vol_pct": round(100 * rs.std() * 252 ** .5, 2),
                             "max_drawdown_pct": round(100 * float((sp / np.maximum.accumulate(sp) - 1).min()), 1)}}


def main():
    A = {}
    for f in sorted((D / "daily").glob("g*.pkl")):
        A.update({k: v for k, v in pickle.load(open(f, "rb")).items() if k in WIDE})
    out = {"core_3_slots": run(A, CORE, 3), "wide_3_slots": run(A, WIDE, 3), "wide_6_slots": run(A, WIDE, 6), "wide_18_slots": run(A, WIDE, 18)}
    (OUT / "program17_portfolio.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    sys.exit(main())
