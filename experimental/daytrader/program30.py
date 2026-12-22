"""Program 30 (DT-31): the day's biggest losers on weak-close days. See PROGRAM-30.md."""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t
from experimental.daytrader.program3_fetch import D

IS0, OOS0 = 20200803, 20240102


def main():
    A = {}
    for f in sorted((D / "daily").glob("g*.pkl")):
        A.update(pickle.load(open(f, "rb")))
    etf = set(json.load(open(D / "universe.json"))["etf"])
    spy = A["SPY"]["split"]
    days = spy[:, 0].astype(int); di = {d: i for i, d in enumerate(days)}
    sibs = (spy[:, 4] - spy[:, 3]) / np.maximum(spy[:, 2] - spy[:, 3], 1e-9)
    syms = [s for s, v in A.items() if s not in etf and "raw" in v and "split" in v and len(v["raw"]) == len(v["split"]) and len(v["raw"]) > 70]
    T, N = len(days), len(syms)
    C = np.full((T, N), np.nan, dtype=np.float64); DV = np.full((T, N), np.nan, dtype=np.float32)
    for j, s in enumerate(syms):
        r, a = A[s]["raw"], A[s]["split"]
        idx = np.array([di.get(int(d), -1) for d in r[:, 0]]); ok = idx >= 0
        C[idx[ok], j] = a[ok, 4]; DV[idx[ok], j] = (r[:, 4] * r[:, 5])[ok]
    rows, i = [], 61
    while i < T - 6:
        if sibs[i] < 0.30:
            j = i + 5
            for k in range(i + 1, i + 6):
                if sibs[k] > 0.5:
                    j = k
                    break
            w = DV[i - 60:i]
            med = np.where(np.isnan(w).sum(0) <= 5, np.nanmedian(w, 0), -1)
            top = np.argsort(-med)[:500]
            ret = C[i, top] / C[i - 1, top] - 1
            top = top[np.isfinite(ret)]; ret = ret[np.isfinite(ret)]
            pick = top[np.argsort(ret)[:50]]
            px = C[i + 1:j + 1, pick]
            last = np.array([col[np.isfinite(col)][-1] if np.isfinite(col).any() else C[i, p] for col, p in zip(px.T, pick)])
            basket = 1e4 * float(np.mean(np.log(last / C[i, pick])))
            rows.append((int(days[i]), basket, 1e4 * float(np.log(spy[j, 4] / spy[i, 4])), int(np.isnan(C[j, pick]).sum())))
            i = j
        else:
            i += 1

    def st(x):
        x = np.asarray(x, float)
        return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 1), "t": round(float(nw_t(list(x))), 2), "hit": round(float((x > 0).mean()), 3), "worst_bp": round(float(x.min()), 0)}
    out = {}
    for nm, lo, hi in (("in_sample", IS0, OOS0), ("oos", OOS0, 10**9)):
        R = [r for r in rows if lo <= r[0] < hi]
        out[nm] = {"basket_net_10bp": st([b - 10 for _, b, s, _ in R]), "spy_net_2bp": st([s - 2 for _, b, s, _ in R]),
                   "excess": st([(b - 10) - (s - 2) for _, b, s, _ in R]), "excess_20bp": st([(b - 20) - (s - 2) for _, b, s, _ in R]),
                   "names_without_exit_price": int(sum(r[3] for r in R))}
    o, i_ = out["oos"], out["in_sample"]
    out["checks"] = [bool(o["excess"]["mean_bp"] > 0 and o["excess"]["t"] >= 2), bool(i_["excess"]["mean_bp"] > 0), bool(o["basket_net_10bp"]["mean_bp"] > 0), bool(o["excess_20bp"]["mean_bp"] > 0)]
    out["verdict"] = "supported" if all(out["checks"]) else "not supported"
    (OUT / "program30.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
