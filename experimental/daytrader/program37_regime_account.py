"""Account view of regime-sized versions of the weak-close rule, 2016-2026 (descriptive; no new trial).

Signal from SPY/QQQ/IWM daily bars; three slots; dividend-adjusted; cash earns nothing. Regime = SPY close
against its own 200-day average on the entry day. Books:
  all_1x        every entry in the 1x fund
  below_only_1x entries only when SPY is below its 200-day average, 1x fund
  above_1x_below_2x  1x fund above the average, 2x fund (SSO/QLD/UWM) below it
"""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, HERE

SIG = ["SPY", "QQQ", "IWM"]; X2 = ["SSO", "QLD", "UWM"]


def main():
    B = pickle.load(open(HERE / "data" / "p29" / "bars.pkl", "rb"))
    days = sorted(set.intersection(*[set(B[s]) for s in SIG + X2]))
    c = {s: np.array([B[s][d][2] for d in days]) for s in SIG + X2}
    ibs = {s: np.array([(B[s][d][2] - B[s][d][1]) / (B[s][d][0] - B[s][d][1]) if B[s][d][0] > B[s][d][1] else np.nan for d in days]) for s in SIG}
    sma = np.full(len(days), np.nan); cs = np.cumsum(c["SPY"]); sma[199:] = (cs[199:] - np.r_[0, cs[:-200]]) / 200
    below = c["SPY"] < sma
    out = {}
    for book in ("all_1x", "below_only_1x", "above_1x_below_2x"):
        eq, held, curve, ntr, t0 = 1.0, {}, [], 0, 200
        for t in range(t0 + 1, len(days)):
            pnl = sum(w * (c[f][t] / c[f][t - 1] - 1) for j, (w, a, f) in held.items())
            prev = eq; eq *= 1 + pnl
            held = {j: (w * (c[f][t] / c[f][t - 1]) * prev / eq, a + 1, f) for j, (w, a, f) in held.items()}
            for j in [j for j, (w, a, f) in held.items() if ibs[SIG[j]][t] > 0.5 or a >= 5]:
                eq *= 1 - held[j][0] * (2e-4 if held[j][2] in SIG else 4e-4); del held[j]; ntr += 1
            for j in range(3):
                if j not in held and ibs[SIG[j]][t] < 0.30:
                    if book == "below_only_1x" and not below[t]:
                        continue
                    held[j] = (1 / 3, 0, X2[j] if (book == "above_1x_below_2x" and below[t]) else SIG[j])
            curve.append(eq)
        k = np.array(curve); r = np.diff(np.log(np.r_[1.0, k])); yrs = len(k) / 252
        by = {}
        for d, x in zip(days[t0 + 1:], r):
            by[d // 10000] = by.get(d // 10000, 0) + x
        out[book] = {"years": round(yrs, 1), "trades_per_year": round(ntr / yrs), "return_per_year_pct": round(100 * (k[-1] ** (1 / yrs) - 1), 1),
                     "volatility_pct": round(100 * r.std() * 252 ** .5, 1), "max_drawdown_pct": round(100 * float((k / np.maximum.accumulate(k) - 1).min()), 1),
                     "worst_day_pct": round(100 * float(np.expm1(r.min())), 1), "by_year_pct": {str(y): round(100 * float(np.expm1(v)), 1) for y, v in sorted(by.items())}}
    sp = c["SPY"][200:]; yrs = len(sp) / 252
    out["spy_hold"] = {"return_per_year_pct": round(100 * ((sp[-1] / sp[0]) ** (1 / yrs) - 1), 1), "max_drawdown_pct": round(100 * float((sp / np.maximum.accumulate(sp) - 1).min()), 1)}
    out["share_of_days_spy_below_200d"] = round(float(below[200:].mean()), 3)
    (OUT / "program37_regime_account.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    sys.exit(main())
