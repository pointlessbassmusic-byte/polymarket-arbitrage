"""Account-level view of the confirmed rule with 1x, 2x and 3x funds, 2016-2026 (descriptive; no new trial).

Signal always from SPY/QQQ/IWM daily bars (IBS<0.30 at the close; exit first close with IBS>0.5, max 5).
Three equal slots; cash earns nothing; dividend-adjusted bars; cost per round trip 2 bp (1x), 4 bp (2x, 3x).
"""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, HERE
from experimental.daytrader.sip import Client

P = HERE / "data" / "p29"
SIG = ["SPY", "QQQ", "IWM"]
SETS = {"1x SPY/QQQ/IWM": (SIG, 2e-4), "2x SSO/QLD/UWM": (["SSO", "QLD", "UWM"], 4e-4), "3x UPRO/TQQQ/TNA": (["UPRO", "TQQQ", "TNA"], 4e-4)}


def fetch():
    P.mkdir(parents=True, exist_ok=True)
    f = P / "bars.pkl"
    if not f.exists():
        syms = sorted({s for v in SETS.values() for s in v[0]})
        raw = Client().bars(syms, "1Day", "2016-01-04", "2026-12-19", "all")
        pickle.dump({s: {int(b["t"][:10].replace("-", "")): (b["h"], b["l"], b["c"]) for b in bs} for s, bs in raw.items()}, open(f, "wb"))
    return pickle.load(open(f, "rb"))


def run(B, syms, cost):
    days = sorted(set.intersection(*[set(B[s]) for s in syms + SIG]))
    ibs = {s: np.array([(B[s][d][2] - B[s][d][1]) / (B[s][d][0] - B[s][d][1]) if B[s][d][0] > B[s][d][1] else np.nan for d in days]) for s in SIG}
    C = {s: np.array([B[s][d][2] for d in days]) for s in syms}
    eq, held, curve, ntr = 1.0, {}, [], 0
    for t in range(1, len(days)):
        pnl = sum(w * (C[syms[j]][t] / C[syms[j]][t - 1] - 1) for j, (w, a) in held.items())
        prev = eq; eq *= 1 + pnl
        held = {j: (w * (C[syms[j]][t] / C[syms[j]][t - 1]) * prev / eq, a + 1) for j, (w, a) in held.items()}
        for j in [j for j, (w, a) in held.items() if ibs[SIG[j]][t] > 0.5 or a >= 5]:
            eq *= 1 - held[j][0] * cost; del held[j]; ntr += 1
        for j in range(3):
            if j not in held and ibs[SIG[j]][t] < 0.30:
                held[j] = (1 / 3, 0)
        curve.append(eq)
    c = np.array(curve); r = np.diff(np.log(np.r_[1.0, c])); yrs = len(c) / 252
    by = {}
    for d, x in zip(days[1:], r):
        by[d // 10000] = by.get(d // 10000, 0) + x
    sp = np.array([B["SPY"][d][2] for d in days])
    return {"years": round(yrs, 1), "trades_per_year": round(ntr / yrs), "return_per_year_pct": round(100 * (c[-1] ** (1 / yrs) - 1), 1),
            "volatility_pct": round(100 * r.std() * 252 ** .5, 1), "sharpe_0rf": round(float(r.mean() / r.std() * 252 ** .5), 2),
            "max_drawdown_pct": round(100 * float((c / np.maximum.accumulate(c) - 1).min()), 1), "worst_day_pct": round(100 * float(np.expm1(r.min())), 1),
            "by_year_pct": {str(y): round(100 * float(np.expm1(v)), 1) for y, v in sorted(by.items())},
            "losing_years": int(sum(v < 0 for v in by.values())),
            "spy_hold": {"return_per_year_pct": round(100 * ((sp[-1] / sp[0]) ** (1 / yrs) - 1), 1), "max_drawdown_pct": round(100 * float((sp / np.maximum.accumulate(sp) - 1).min()), 1)}}


def main():
    B = fetch()
    out = {k: run(B, *v) for k, v in SETS.items()}
    (OUT / "program29_levered_account.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    sys.exit(main())
