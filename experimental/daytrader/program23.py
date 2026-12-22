"""Program 23 (DT-25): IBS against the day's return. See PROGRAM-23.md."""
import json
import sys

import numpy as np

from experimental.daytrader.program1 import OUT
from experimental.daytrader.program2 import load_daily

MAIN = ["SPY", "QQQ", "IWM"]


def rows():
    R = []
    for j, s in enumerate(MAIN):
        b = load_daily(s); ds = sorted(b)
        h, l, c, ac = (np.array([b[d][k] for d in ds]) for k in (1, 2, 3, 4))
        r = np.r_[np.nan, np.diff(np.log(ac))]
        for i in range(21, len(ds) - 2):
            if ds[i] < "2006-07-03" or h[i] <= l[i]:
                continue
            sd = np.std(r[i - 20:i])
            R.append((ds[i], j, (c[i] - l[i]) / (h[i] - l[i]), r[i] / sd, 1e4 * np.log(ac[i + 2] / ac[i])))
    return R


def ols(R, cols):
    dates = sorted({r[0] for r in R}); di = {d: i for i, d in enumerate(dates)}
    X = np.array([[float(r[1] == k) for k in range(3)] + [r[c] for c in cols] for r in R])
    y = np.array([r[4] for r in R])
    XtXi = np.linalg.inv(X.T @ X); b = XtXi @ X.T @ y
    g = np.zeros((len(dates), X.shape[1]))
    np.add.at(g, [di[r[0]] for r in R], X * (y - X @ b)[:, None])
    S = g.T @ g
    for L in range(1, 6):
        w = 1 - L / 6; G = g[L:].T @ g[:-L]; S += w * (G + G.T)
    V = XtXi @ S @ XtXi
    return {n: {"coef": round(float(b[3 + i]), 2), "t": round(float(b[3 + i] / np.sqrt(V[3 + i, 3 + i])), 2)} for i, n in enumerate(["ibs", "day_ret_z"][c - 2] for c in cols)}


def main():
    R = rows()
    out = {}
    for nm, lo, hi in (("2006-2017", "2006", "2018"), ("2018 on", "2018", "9999"), ("all", "2006", "9999")):
        P = [r for r in R if lo <= r[0] < hi]
        cells = {}
        for a, fa in (("IBS<0.30", lambda r: r[2] < 0.30), ("IBS>=0.30", lambda r: r[2] >= 0.30)):
            for bname, fb in (("day<-0.5sd", lambda r: r[3] < -0.5), ("day>=-0.5sd", lambda r: r[3] >= -0.5)):
                x = [r[4] for r in P if fa(r) and fb(r)]
                cells[f"{a}, {bname}"] = {"n": len(x), "mean_bp": round(float(np.mean(x)), 1)}
        out[nm] = {"n": len(P), "both": ols(P, [2, 3]), "ibs_alone": ols(P, [2]), "day_alone": ols(P, [3]), "cells_2session_bp": cells,
                   "corr_ibs_day": round(float(np.corrcoef([r[2] for r in P], [r[3] for r in P])[0, 1]), 2)}
    a, b = out["2006-2017"]["both"], out["2018 on"]["both"]
    day_ok = all(x["day_ret_z"]["coef"] < 0 and abs(x["day_ret_z"]["t"]) >= 2 for x in (a, b))
    ibs_ok = all(x["ibs"]["coef"] < 0 and abs(x["ibs"]["t"]) >= 2 for x in (a, b))
    out["verdict"] = {"day_return_term_survives": day_ok, "ibs_term_survives": ibs_ok, "claim": "supported" if day_ok else "not supported"}
    (OUT / "program23.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
