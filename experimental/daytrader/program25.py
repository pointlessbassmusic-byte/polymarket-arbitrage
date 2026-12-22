"""Program 25 (DT-27): the weak-close rule on coins. See PROGRAM-25.md."""
import json
import math
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, dsr
from experimental.daytrader.program19 import load, MAIN, SECOND

OOS0, N_TRIALS, COST = 19723, 1188, 50.0  # 2024-01-01 as days since epoch


def daybars(coin):
    ts, px = load(coin)
    by = {}
    for t, p in zip(ts, px):
        by.setdefault(int((t - 1) // 86400), []).append(p)  # the 00:00 close belongs to the day that ends there
    ds = sorted(by)
    out = []
    for a, d in zip(ds, ds[1:]):
        if d != a + 1 or len(by[d]) < 20:
            continue
        v = [by[a][-1]] + by[d]
        hi, lo, c = max(v), min(v), v[-1]
        out.append((d, c, (c - lo) / (hi - lo) if hi > lo else None))
    return out


def trades(B, thr, ex):
    out, i = [], 0
    while i < len(B) - 6:
        d, c, pos = B[i]
        if pos is not None and pos < thr and all(B[i + k][0] == d + k for k in range(1, 6)):
            j = i + 1 if ex == "next" else i + 5
            if ex != "next":
                for k in range(i + 1, i + 6):
                    if B[k][2] is not None and B[k][2] > 0.5:
                        j = k
                        break
            out.append((d, 1e4 * math.log(B[j][1] / c)))
            i = j
        else:
            i += 1
    return out


def daily(T, lo, hi):
    by = {}
    for tr in T.values():
        for d, r in tr:
            if lo <= d < hi:
                by.setdefault(d, []).append(r)
    return [float(np.mean(v)) for _, v in sorted(by.items())]


def st(x, cost=COST):
    x = np.asarray(x, float) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 1), "gross_bp": round(float(x.mean() + cost), 1), "t": round(float(nw_t(list(x))), 2), "hit": round(float((x > 0).mean()), 3)}


def main():
    B = {c: daybars(c) for c in MAIN + SECOND}
    cands = {(thr, ex): {c: trades(B[c], thr, ex) for c in MAIN} for thr in (0.2, 0.3) for ex in ("next", "pos>0.5")}
    lab = lambda k: f"position<{k[0]}, exit {k[1]}"
    out = {"in_sample": {lab(k): st(daily(T, 0, OOS0)) for k, T in cands.items()}}
    ok = [k for k in cands if out["in_sample"][lab(k)].get("mean_bp", -1) > 0 and out["in_sample"][lab(k)].get("t", 0) >= 2.5]
    if ok:
        k = max(ok, key=lambda k: out["in_sample"][lab(k)]["t"])
        T = cands[k]; oo = daily(T, OOS0, 10**9)
        per = {c: round(float(np.mean([r for d, r in T[c] if d >= OOS0])) - COST, 1) for c in MAIN}
        r = {"picked": lab(k), "oos": st(oo), "oos_30bp": st(oo, 30), "per_coin_net_bp": per,
             "second_universe": st(daily({c: trades(B[c], *k) for c in SECOND}, OOS0, 10**9)), f"dsr_n{N_TRIALS}": round(dsr([v - COST for v in oo], N_TRIALS), 3)}
        r["confirmed"] = bool(r["oos"]["mean_bp"] > 0 and r["oos"]["t"] >= 2 and sum(v > 0 for v in per.values()) >= 2 and r["second_universe"].get("mean_bp", -1) > 0)
        out["scored"] = r
    else:
        out["verdict"] = "not supported (nothing passes in sample; out of sample not read)"
    (OUT / "program25.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
