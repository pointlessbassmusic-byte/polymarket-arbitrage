"""Program 41 (DT-41): the days around a stock split. See PROGRAM-41.md."""
import datetime as dt
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, HERE, nw_t, p_one, holm, dsr
from experimental.daytrader.program3_fetch import D

P = HERE / "data" / "p41"
OOS0, N_TRIALS = 20240102, 1348
CANDS = {"forward: long close E-6 to close E-1": ("forward", -6, "c", -1), "forward: long close E-1 to close E": ("forward", -1, "c", 0),
         "forward: long open E to close E+2": ("forward", 0, "o", 2), "reverse: short close E-1 to close E": ("reverse", -1, "c", 0),
         "reverse: short open E to close E+2": ("reverse", 0, "o", 2)}
COST = {"forward": 20.0, "reverse": 60.0}


def splits():
    f = P / "splits.json"
    if not f.exists():
        from experimental.daytrader.sip import Client
        P.mkdir(parents=True, exist_ok=True); c = Client(); out = []
        d = dt.date(2020, 8, 1)
        while d < dt.date(2026, 12, 18):
            e = min(d + dt.timedelta(days=85), dt.date(2026, 12, 18))
            for x in c.corporate_actions("forward_split,reverse_split", str(d), str(e)):
                out.append([x["symbol"], x["ex_date"], x["_type"].split("_")[0], x["new_rate"], x["old_rate"]])
            d = e + dt.timedelta(days=1)
        f.write_text(json.dumps(out))
    return json.loads(f.read_text())


def rows():
    A = {}
    for f in (D / "daily").glob("g*.pkl"):
        A.update(pickle.load(open(f, "rb")))
    etf = set(json.load(open(D / "universe.json"))["etf"])
    spy = A["SPY"]["split"]; sess = spy[:, 0].astype(int); R = {k: [] for k in CANDS}; seen = set(); n = {"forward": 0, "reverse": 0}
    for sym, ex, ty, *_ in splits():
        v = A.get(sym); E = int(ex.replace("-", ""))
        if not v or sym in etf or "split" not in v or "raw" not in v or len(v["raw"]) != len(v["split"]) or (sym, E) in seen:
            continue
        seen.add((sym, E)); a, r = v["split"], v["raw"]
        k = int(np.searchsorted(sess, E)); i = int(np.searchsorted(a[:, 0], E))
        if k >= len(sess) - 2 or i < 27 or i + 2 >= len(a) or k < 7:
            continue
        if not np.array_equal(a[i - 6:i + 3, 0].astype(int), sess[k - 6:k + 3]):
            continue
        if np.median(r[i - 26:i - 6, 4] * r[i - 26:i - 6, 5]) < 2e6:
            continue
        n[ty] += 1
        for nm, (t, e0, px, e1) in CANDS.items():
            if t == ty:
                c0 = 1 if px == "o" else 4
                x = np.log(a[i + e1, 4] / a[i + e0, c0]) - np.log(spy[k + e1, 4] / spy[k + e0, c0])
                R[nm].append((int(sess[k]), 1e4 * float(x) * (1 if ty == "forward" else -1)))
    print("events used", n)
    return R


def st(rs, lo, hi, cost):
    by = {}
    for d, x in rs:
        if lo <= d < hi:
            by.setdefault(d, []).append(x)
    x = [float(np.mean(v)) - cost for _, v in sorted(by.items())]; ev = [y - cost for v in by.values() for y in v]
    if len(x) < 20:
        return {"n": len(x)}, x
    return {"n": len(x), "events": len(ev), "mean_bp": round(float(np.mean(x)), 1), "t": float(nw_t(x)), "median_event_bp": round(float(np.median(ev)), 1), "worst_event_bp": round(min(ev), 0)}, x


def main():
    R = rows(); ins = {k: st(R[k], 0, OOS0, COST[c[0]])[0] for k, c in CANDS.items()}
    res = {}
    for ty in ("forward", "reverse"):
        ok = [k for k in CANDS if CANDS[k][0] == ty and ins[k].get("mean_bp", -1) > 0 and ins[k].get("t", 0) >= 2.5 and ins[k]["n"] >= 60]
        if ok:
            k = max(ok, key=lambda k: ins[k]["t"]); o, x = st(R[k], OOS0, 10**9, COST[ty])
            res[k] = {"oos": o, "oos_double_cost": st(R[k], OOS0, 10**9, 2 * COST[ty])[0], "dsr": round(dsr(x, N_TRIALS), 3)}
    adj = holm({k: p_one(v["oos"].get("t", 0)) for k, v in res.items()}) if res else {}
    for k, v in res.items():
        o = v["oos"]; v["holm_p"] = adj[k]
        v["confirmed"] = bool(o.get("mean_bp", -1) > 0 and adj[k] < 0.05 and o["t"] >= 2 and o["median_event_bp"] > 0 and v["oos_double_cost"]["mean_bp"] > 0)
    out = {"in_sample": ins, "scored": res, "verdict": "confirmed" if any(v["confirmed"] for v in res.values()) else "not supported" + ("" if res else " (nothing passes in sample; out of sample not read)")}
    (OUT / "program41.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
