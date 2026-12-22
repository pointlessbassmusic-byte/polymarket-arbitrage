"""Program 26 (DT-28): buying extreme opening gap-downs in stocks. See PROGRAM-26.md."""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, dsr
from experimental.daytrader.program3_fetch import D

IS0, OOS0, N_TRIALS, COST = 20200803, 20240102, 1194, 30.0


def events():
    """[(day, gap, r_open_close bp, r_open_close2 bp or None, adv)]"""
    etf = set(json.load(open(D / "universe.json"))["etf"])
    ev = []
    for f in sorted((D / "daily").glob("g*.pkl")):
        for s, v in pickle.load(open(f, "rb")).items():
            if s in etf or "raw" not in v or "split" not in v or len(v["raw"]) != len(v["split"]) or len(v["raw"]) < 25:
                continue
            r, a = v["raw"], v["split"]
            d, o, c = a[:, 0].astype(int), a[:, 1], a[:, 4]
            dv = r[:, 4] * r[:, 5]
            gap = o[1:] / c[:-1] - 1
            for i in np.nonzero((gap <= -0.15) & (gap > -0.9))[0] + 1:
                if i < 21 or r[i - 1, 4] < 2 or o[i] <= 0:
                    continue
                adv = float(np.median(dv[i - 20:i]))
                if adv < 2e6:
                    continue
                r2 = 1e4 * float(np.log(c[i + 2] / o[i])) if i + 2 < len(c) else None
                ev.append((int(d[i]), float(gap[i - 1]), 1e4 * float(np.log(c[i] / o[i])), r2, adv))
    return ev


def series(ev, thr, hold, lo, hi, min_adv=0):
    by, dropped = {}, 0
    for d, g, r0, r2, adv in ev:
        if g <= thr and lo <= d < hi and adv >= min_adv:
            r = r0 if hold == 0 else r2
            if r is None:
                dropped += 1
                continue
            by.setdefault(d, []).append(r)
    return [float(np.mean(v)) for _, v in sorted(by.items())], [x for v in by.values() for x in v], dropped


def st(x, cost=COST):
    x = np.asarray(x, float) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 1), "median_bp": round(float(np.median(x)), 1), "t": round(float(nw_t(list(x))), 2), "hit": round(float((x > 0).mean()), 3)}


def main():
    ev = events()
    lab = lambda k: f"gap<={int(k[0] * 100)}%, sell {'same close' if k[1] == 0 else 'close +2'}"
    keys = [(thr, h) for thr in (-0.15, -0.25, -0.40) for h in (0, 2)]
    out = {"events_total": len(ev), "in_sample": {}}
    for k in keys:
        S, tr, _ = series(ev, *k, IS0, OOS0)
        out["in_sample"][lab(k)] = dict(st(S), trades=len(tr))
    ok = [k for k in keys if out["in_sample"][lab(k)].get("mean_bp", -1) > 0 and out["in_sample"][lab(k)].get("t", 0) >= 3 and out["in_sample"][lab(k)]["n"] >= 100]
    if ok:
        k = max(ok, key=lambda k: out["in_sample"][lab(k)]["t"])
        S, tr, dropped = series(ev, *k, OOS0, 10**9)
        Sb, trb, _ = series(ev, *k, OOS0, 10**9, 2e7)
        r = {"picked": lab(k), "oos": st(S), "oos_60bp": st(S, 60), "oos_trades": dict(st(tr), dropped_no_exit=dropped),
             "oos_adv_20m_up": st(Sb), f"dsr_n{N_TRIALS}": round(dsr([v - COST for v in S], N_TRIALS), 3)}
        r["confirmed"] = bool(r["oos"].get("mean_bp", -1) > 0 and r["oos"].get("t", 0) >= 2 and r["oos_60bp"]["mean_bp"] > 0
                              and r["oos_trades"]["median_bp"] > 0 and r["oos_adv_20m_up"].get("mean_bp", -1) > 0)
        out["scored"] = r
    else:
        out["verdict"] = "not supported (nothing passes in sample; out of sample not read)"
    (OUT / "program26.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
