"""Program 36 (DT-37): weak-close edge by SPY trend on the sector SPDRs. See PROGRAM-36.md."""
import json
import math
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, welch_t, nw_t
from experimental.daytrader.program15 import arrays, SECT


def main():
    spy = arrays("SPY")
    up = {d: bool(a > m) for d, a, m in zip(spy[0], spy[5], spy[7]) if m == m}
    by = {}
    for s in SECT:
        ds, of, h, l, c, ac, ibs, sma = arrays(s)
        i, n = 200, len(ds)
        while i < n - 6:
            if ibs[i] == ibs[i] and ibs[i] < 0.30 and ds[i] in up and ds[i] >= "2002-01-02":
                j = i + 5
                for k in range(i + 1, i + 6):
                    if ibs[k] > 0.5:
                        j = k
                        break
                by.setdefault(ds[i], []).append(1e4 * math.log(ac[j] / ac[i]) - 4)
                i = j
            else:
                i += 1
    out = {}
    for nm, lo, hi in (("2002-2013", "2002", "2014"), ("2014-2026", "2014", "9999"), ("all", "2002", "9999")):
        U = [float(np.mean(v)) for d, v in sorted(by.items()) if lo <= d < hi and up[d]]
        Dn = [float(np.mean(v)) for d, v in sorted(by.items()) if lo <= d < hi and not up[d]]
        f = lambda x: {"entry_days": len(x), "mean_bp": round(float(np.mean(x)), 1), "nw_t": round(float(nw_t(x)), 2), "sd_bp": round(float(np.std(x)), 0)}
        out[nm] = {"spy_above_200d": f(U), "spy_below_200d": f(Dn), "diff_bp": round(float(np.mean(Dn) - np.mean(U)), 1), "welch_t_day_means": float(welch_t(Dn, U))}
    ok = (out["all"]["diff_bp"] > 0 and out["all"]["welch_t_day_means"] >= 2 and out["2002-2013"]["diff_bp"] > 0 and out["2014-2026"]["diff_bp"] > 0
          and out["all"]["spy_above_200d"]["mean_bp"] > 0)
    out["verdict"] = "supported" if ok else "not supported"
    (OUT / "program36.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
