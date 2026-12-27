"""Program 40 (DT-40): trading the open after each kind of 8-K. See PROGRAM-40.md."""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, HERE, nw_t, p_one, holm, dsr
from experimental.daytrader.program3_fetch import D
from experimental.daytrader.program4 import event_sessions

ITEMS = "1.01 1.02 1.03 2.01 2.03 2.05 2.06 3.01 3.02 3.03 4.01 4.02 5.01 5.02 5.03 5.07 7.01 8.01".split()
IS0, OOS0, N_TRIALS = 20200803, 20240102, 1343
COST = {"long": 15.0, "short": 25.0}


def rows():
    """[(d, item, adv, excess bp to close d, d+1, d+2)]"""
    A = {}
    for f in (D / "daily").glob("g*.pkl"):
        A.update(pickle.load(open(f, "rb")))
    spy = A["SPY"]["split"]; sess = spy[:, 0].astype(int); ss = set(sess.tolist()); si = {d: i for i, d in enumerate(sess.tolist())}
    out = []
    for line in open(HERE / "data" / "p40" / "events.jsonl"):
        e = json.loads(line)
        v = A.get(e["sym"])
        if not v or "raw" not in v or "split" not in v or len(v["raw"]) != len(v["split"]):
            continue
        r, a = v["raw"], v["split"]; idx = {int(d): i for i, d in enumerate(a[:, 0])}
        seen = set()
        for acc, items in e["ev"]:
            it = items.split(",")
            if "2.02" in it:
                continue
            for d in event_sessions([acc], sess, ss):
                i, k = idx.get(d), si[d]
                if i is None or i < 21 or k + 2 >= len(sess) or r[i - 1, 4] < 5:
                    continue
                adv = float(np.median(r[i - 20:i, 4] * r[i - 20:i, 5]))
                if adv < 5e6 or a[i, 1] <= 0:
                    continue
                x = []
                for h in range(3):
                    ok = i + h < len(a) and int(a[i + h, 0]) == int(sess[k + h])
                    x.append(1e4 * float(np.log(a[i + h, 4] / a[i, 1]) - np.log(spy[k + h, 4] / spy[k, 1])) if ok else None)
                for t in it:
                    if t in ITEMS and (t, d) not in seen:
                        seen.add((t, d)); out.append((d, t, adv, *x))
    return out


def series(R, item, h, side, lo, hi, adv=0):
    by, sg = {}, 1 if side == "long" else -1
    for r in R:
        if r[1] == item and lo <= r[0] < hi and r[2] >= adv and r[3 + h] is not None:
            by.setdefault(r[0], []).append(sg * r[3 + h])
    return [float(np.mean(v)) for _, v in sorted(by.items())], sum(len(v) for v in by.values())


def st(x, cost):
    x = np.asarray(x, float) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 1), "median_bp": round(float(np.median(x)), 1), "t": float(nw_t(list(x)))}


def main():
    R = rows()
    out, C = {"events": len(R), "in_sample": {}}, {}
    for it in ITEMS:
        for h in range(3):
            for side in ("long", "short"):
                x, n = series(R, it, h, side, IS0, OOS0)
                s = dict(st(x, COST[side]), events=n); C[(it, h, side)] = s
                out["in_sample"][f"{it} {side} to close +{h}"] = s
    ok = sorted([k for k, s in C.items() if s.get("mean_bp", -1) > 0 and s.get("t", 0) >= 3 and s["n"] >= 100], key=lambda k: -C[k]["t"])
    picked = []
    for k in ok:
        if k[0] not in {p[0] for p in picked} and len(picked) < 3:
            picked.append(k)
    res = {}
    for k in picked:
        x, n = series(R, *k, OOS0, 10**9); c = COST[k[2]]
        res[f"{k[0]} {k[2]} to close +{k[1]}"] = {"oos": st(x, c), "events": n, "oos_double_cost": st(x, 2 * c), "oos_adv_20m": st(series(R, *k, OOS0, 10**9, 2e7)[0], c),
                                               "dsr": round(dsr([v - c for v in x], N_TRIALS), 3)}
    adj = holm({k: p_one(v["oos"].get("t", 0)) for k, v in res.items()}) if res else {}
    for k, v in res.items():
        v["holm_p"] = adj[k]
        v["confirmed"] = bool(v["oos"].get("mean_bp", -1) > 0 and adj[k] < 0.05 and v["oos"]["t"] >= 2 and v["oos_double_cost"]["mean_bp"] > 0 and v["oos_adv_20m"].get("mean_bp", -1) > 0)
    out["scored"] = res
    out["verdict"] = ("confirmed: " + "; ".join(k for k, v in res.items() if v["confirmed"])) if any(v["confirmed"] for v in res.values()) else "not supported" + ("" if res else " (nothing passes in sample; out of sample not read)")
    (OUT / "program40.json").write_text(json.dumps(out, indent=1))
    print("event rows", len(R))
    for k in sorted(C, key=lambda k: -C[k].get("t", -99))[:12]:
        print(k, C[k])
    print(json.dumps({"scored": res, "verdict": out["verdict"]}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
