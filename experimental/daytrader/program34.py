"""Program 34 (DT-35): does volume on the weak day matter? See PROGRAM-34.md."""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, HERE, welch_t
from experimental.daytrader.program3_fetch import D

MAIN = ["SPY", "QQQ", "IWM"]


def bars(sym):
    a = pickle.load(open(HERE / "data" / "p21" / "bars.pkl", "rb"))[sym]["split"]
    b = None
    for f in sorted((D / "daily").glob("g*.pkl")):
        x = pickle.load(open(f, "rb"))
        if sym in x:
            b = x[sym]["split"]
            break
    b = b[b[:, 0] > a[-1, 0]]
    k = a[-1, 4] / a[-1, 4]  # both split-adjusted to today; no rescale needed
    return np.vstack([a, b]) * np.array([1, k, k, k, k, 1])


def main():
    rows = []
    for s in MAIN:
        a = bars(s)
        d, h, l, c, v = a[:, 0].astype(int), a[:, 2], a[:, 3], a[:, 4], a[:, 5]
        ibs = (c - l) / np.maximum(h - l, 1e-9)
        i, n = 21, len(a)
        while i < n - 6:
            if ibs[i] < 0.30:
                j = i + 5
                for k in range(i + 1, i + 6):
                    if ibs[k] > 0.5:
                        j = k
                        break
                rows.append((int(d[i]), float(v[i] / v[i - 20:i].mean()), 1e4 * float(np.log(c[j] / c[i])) - 2))
                i = j
            else:
                i += 1
    out = {}
    for nm, lo, hi in (("2016-2020", 0, 20210101), ("2021-2026", 20210101, 10**9), ("all", 0, 10**9)):
        R = [r for r in rows if lo <= r[0] < hi]
        hi_v = [r[2] for r in R if r[1] >= 1.25]; lo_v = [r[2] for r in R if r[1] < 1.25]
        x = np.array([r[1] for r in R]); y = np.array([r[2] for r in R])
        out[nm] = {"n_high": len(hi_v), "mean_high_bp": round(float(np.mean(hi_v)), 1), "n_rest": len(lo_v), "mean_rest_bp": round(float(np.mean(lo_v)), 1),
                   "diff_bp": round(float(np.mean(hi_v) - np.mean(lo_v)), 1), "welch_t": round(float(welch_t(hi_v, lo_v)), 2),
                   "slope_bp_per_unit_relvol": round(float(np.polyfit(x, y, 1)[0]), 1), "corr": round(float(np.corrcoef(x, y)[0, 1]), 3)}
    ok = out["all"]["diff_bp"] > 0 and out["all"]["welch_t"] >= 2 and out["2016-2020"]["diff_bp"] > 0 and out["2021-2026"]["diff_bp"] > 0
    out["verdict"] = "supported" if ok else "not supported"
    (OUT / "program34.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
