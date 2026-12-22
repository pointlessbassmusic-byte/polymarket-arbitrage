"""Program 32 (DT-33): shorting strong closes on index funds. See PROGRAM-32.md."""
import json
import math
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, dsr
from experimental.daytrader.program15 import arrays, MAIN, SECT, OOS0

N_TRIALS = 1213


def trades(A, thr):
    ds, of, h, l, c, ac, ibs, sma = A
    out, i, n = [], 200, len(ds)
    while i < n - 6:
        if ibs[i] == ibs[i] and ibs[i] > thr:
            j = i + 5
            for k in range(i + 1, i + 6):
                if ibs[k] < 0.5:
                    j = k
                    break
            out.append((ds[i], -1e4 * math.log(ac[j] / ac[i])))
            i = j
        else:
            i += 1
    return out


def daily(T):
    by = {}
    for tr in T.values():
        for d, r in tr:
            by.setdefault(d, []).append(r)
    return {d: float(np.mean(v)) for d, v in sorted(by.items())}


def st(S, cost, lo, hi):
    x = np.array([v for d, v in S.items() if lo <= d < hi]) - cost
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2), "hit": round(float((x > 0).mean()), 3)}


def main():
    A = {s: arrays(s) for s in MAIN + SECT}
    out = {"in_sample": {}}
    best = None
    for thr in (0.80, 0.90):
        S = daily({s: trades(A[s], thr) for s in MAIN})
        r = st(S, 3, "0", OOS0)
        out["in_sample"][f"IBS>{thr}"] = r
        if r["mean_bp"] > 0 and r["t"] >= 3 and (best is None or r["t"] > best[1]):
            best = (thr, r["t"])
    if best:
        thr = best[0]
        T = {s: trades(A[s], thr) for s in MAIN}; S = daily(T)
        per = {s: round(float(np.mean([r for d, r in T[s] if d >= OOS0])) - 3, 2) for s in MAIN}
        sec = daily({s: trades(A[s], thr) for s in SECT})
        r = {"picked": f"IBS>{thr}", "oos": st(S, 3, OOS0, "9"), "oos_6bp": st(S, 6, OOS0, "9"), "per_fund_net_bp": per, "sectors_5bp": st(sec, 5, OOS0, "9"),
             "dsr": round(dsr([v - 3 for d, v in S.items() if d >= OOS0], N_TRIALS), 3)}
        r["confirmed"] = bool(r["oos"]["mean_bp"] > 0 and r["oos"]["t"] >= 2 and sum(v > 0 for v in per.values()) >= 2 and r["oos_6bp"]["mean_bp"] > 0 and r["sectors_5bp"]["mean_bp"] > 0)
        out["scored"] = r
    else:
        out["verdict"] = "not supported (nothing passes in sample; out of sample not read)"
    (OUT / "program32.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
