"""Program 42 (DT-42): shorting forward splits from the open of split day. See PROGRAM-42.md."""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, dsr
from experimental.daytrader.program3_fetch import D
from experimental.daytrader.program41 import splits, OOS0

N_TRIALS = 1349


def events():
    A = {}
    for f in (D / "daily").glob("g*.pkl"):
        A.update(pickle.load(open(f, "rb")))
    etf = set(json.load(open(D / "universe.json"))["etf"]); spy = A["SPY"]["split"]; sess = spy[:, 0].astype(int)
    out, seen = [], set()
    for sym, ex, ty, nr, orr in splits():
        v = A.get(sym); E = int(ex.replace("-", ""))
        if ty != "forward" or not v or sym in etf or "split" not in v or "raw" not in v or len(v["raw"]) != len(v["split"]) or (sym, E) in seen:
            continue
        seen.add((sym, E)); a, r = v["split"], v["raw"]; k = int(np.searchsorted(sess, E)); i = int(np.searchsorted(a[:, 0], E))
        if k >= len(sess) - 2 or i < 27 or i + 2 >= len(a) or k < 7 or not np.array_equal(a[i - 6:i + 3, 0].astype(int), sess[k - 6:k + 3]):
            continue
        adv = float(np.median(r[i - 26:i - 6, 4] * r[i - 26:i - 6, 5]))
        if adv < 2e6 or abs((r[i, 4] / r[i - 1, 4]) / (a[i, 4] / a[i - 1, 4]) / (orr / nr) - 1) > 0.02:
            continue
        g = lambda e: -1e4 * float(np.log(a[i + e, 4] / a[i, 1]) - np.log(spy[k + e, 4] / spy[k, 1]))
        out.append((int(sess[k]), sym, adv, g(0), g(2)))
    return out


def st(ev, cost, col=4):
    by = {}
    for r in ev:
        by.setdefault(r[0], []).append(r[col])
    x = [float(np.mean(v)) - cost for _, v in sorted(by.items())]; e = [r[col] - cost for r in ev]
    if len(x) < 10:
        return {"days": len(x)}
    return {"days": len(x), "events": len(e), "mean_bp": round(float(np.mean(x)), 1), "t": float(nw_t(x)), "median_event_bp": round(float(np.median(e)), 1),
            "hit": round(float(np.mean([v > 0 for v in e])), 3), "worst_event_bp": round(min(e), 0)}


def main():
    ev = events(); o = [r for r in ev if r[0] >= OOS0]
    r = {"in_sample": st([x for x in ev if x[0] < OOS0], 30), "oos": st(o, 30), "oos_60bp": st(o, 60), "oos_without_best_3": st(sorted(o, key=lambda x: -x[4])[3:], 30),
         "oos_adv_20m": st([x for x in o if x[2] >= 2e7], 30), "oos_first_day_gross": st(o, 0, 3),
         "by_year_event_mean_bp": {y: round(float(np.mean([x[4] - 30 for x in o if x[0] // 10000 == y])), 1) for y in (2024, 2025, 2026)}}
    by = {}
    for x in o:
        by.setdefault(x[0], []).append(x[4] - 30)
    r["dsr"] = round(dsr([float(np.mean(v)) for v in by.values()], N_TRIALS), 3)
    r["checks"] = [r["oos"]["mean_bp"] > 0, r["oos"]["t"] >= 2, r["oos"]["median_event_bp"] > 0, r["oos_60bp"]["mean_bp"] > 0, r["oos_without_best_3"]["mean_bp"] > 0, r["oos_adv_20m"]["mean_bp"] > 0]
    r["verdict"] = "supported" if all(r["checks"]) else "not supported"
    (OUT / "program42.json").write_text(json.dumps(r, indent=1)); print(json.dumps(r, indent=1))


if __name__ == "__main__":
    sys.exit(main())
