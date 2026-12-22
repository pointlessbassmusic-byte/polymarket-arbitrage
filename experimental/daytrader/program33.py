"""Program 33 (DT-34): entry and exit both decided at 15:50. See PROGRAM-33.md."""
import json
import math
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, dsr
from experimental.daytrader.program31 import derived, view, MAIN, OOS0, K1550

N_TRIALS = 1214


def trades(X):
    d, O, pos = X["d"], X["O"][:, K1550], X["pos"][:, K1550]
    out, i, n = [], 0, len(d)
    while i < n - 6:
        if pos[i] < 0.30:
            j = i + 5
            for k in range(i + 1, i + 6):
                if pos[k] > 0.5:
                    j = k
                    break
            out.append((int(d[i]), j - i, 1e4 * math.log(O[j] / O[i])))
            i = j
        else:
            i += 1
    return out


def main():
    D = {s: derived(s) for s in MAIN}
    T = {s: trades(D[s]) for s in MAIN}
    by = {}
    for tr in T.values():
        for d, h, r in tr:
            by.setdefault(d, []).append(r)
    S = {d: float(np.mean(v)) for d, v in sorted(by.items())}

    def st(lo, hi, c=2):
        x = np.array([v for d, v in S.items() if lo <= d < hi]) - c
        t = float(nw_t(list(x)))
        return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(t, 2), "t_unrounded": t, "hit": round(float((x > 0).mean()), 3)}
    per = {s: round(float(np.mean([r for d, h, r in T[s] if d >= OOS0])) - 2, 2) for s in MAIN}
    a = {"in_sample": st(0, OOS0), "oos": st(OOS0, 10**9), "oos_4bp": st(OOS0, 10**9, 4), "oos_per_etf_net_bp": per,
         "avg_hold_sessions": round(float(np.mean([h for s in MAIN for d, h, r in T[s]])), 2),
         "y2026_per_trade_net_bp": round(float(np.mean([r for s in MAIN for d, h, r in T[s] if d >= 20260101])) - 2, 1),
         "dsr": round(dsr([v - 2 for d, v in S.items() if d >= OOS0], N_TRIALS), 3)}
    ok = a["oos"]["mean_bp"] > 0 and a["oos"]["t_unrounded"] >= 2 and a["in_sample"]["mean_bp"] > 0 and sum(v > 0 for v in per.values()) >= 2 and a["oos_4bp"]["mean_bp"] > 0
    out = {"DT-34 entry and exit at 15:50": a, "DT-32 entry 15:50, exit on close signal": view(D, K1550, "slot"), "verdict": "supported" if ok else "not supported"}
    (OUT / "program33.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    sys.exit(main())
