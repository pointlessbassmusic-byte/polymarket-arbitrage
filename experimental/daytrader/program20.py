"""Program 20 (DT-22): fading the opening gap on index ETFs. See PROGRAM-20.md."""
import json
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, p_one, holm, dsr
from experimental.daytrader.program18 import MAIN, SECT, derived, OOS0

N_TRIALS = 1160
EXITS = {"10:00": 1, "12:00": 5, "16:00": 13}


def trades(X, side, k, ex):
    d, O, close = X["d"], X["O"], X["close"]
    gap = np.r_[np.nan, np.log(O[1:, 0] / close[:-1])]
    out = []
    for i in range(61, len(d)):
        s = np.std(gap[i - 60:i])
        if (side == "long" and gap[i] <= -k * s) or (side == "short" and gap[i] >= k * s):
            px = close[i] if ex == 13 else O[i, ex]
            r = 1e4 * float(np.log(px / O[i, 0]))
            out.append((int(d[i]), r if side == "long" else -r))
    return out


def daily(T, lo, hi):
    by = {}
    for tr in T.values():
        for d, r in tr:
            if lo <= d < hi:
                by.setdefault(d, []).append(r)
    return [float(np.mean(v)) for _, v in sorted(by.items())]


def st(x, cost):
    x = np.asarray(x, float) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2), "hit": round(float((x > 0).mean()), 3)}


def main():
    D = {s: derived(s) for s in MAIN + SECT}
    cands = {}
    for side in ("long", "short"):
        for k in (1, 2):
            for nm, ex in EXITS.items():
                T = {s: trades(D[s], side, k, ex) for s in MAIN}
                cands[(side, k, ex)] = (T, st(daily(T, 0, OOS0), 2), nm)
    lab = lambda key: f"{'buy gap down' if key[0] == 'long' else 'short gap up'} {key[1]} sigma, exit {cands[key][2]}"
    out = {"in_sample": {lab(k): v[1] for k, v in cands.items()}}
    picked = []
    for side in ("long", "short"):
        ok = [k for k, v in cands.items() if k[0] == side and v[1].get("mean_bp", -1) > 0 and v[1].get("t", 0) >= 3 and v[1]["n"] >= 100]
        if ok:
            picked.append(max(ok, key=lambda k: cands[k][1]["t"]))
    res = {}
    for key in picked:
        T = cands[key][0]
        oo = daily(T, OOS0, 10**9)
        sec = daily({s: trades(D[s], *key) for s in SECT}, OOS0, 10**9)
        per = {s: round(float(np.mean([r for d, r in T[s] if d >= OOS0])) - 2, 2) for s in MAIN}
        res[lab(key)] = {"oos": st(oo, 2), "oos_4bp": st(oo, 4), "per_etf_net_bp": per, "sectors_4bp": st(sec, 4),
                         f"dsr_n{N_TRIALS}": round(dsr([v - 2 for v in oo], N_TRIALS), 3)}
    adj = holm({k: p_one(v["oos"]["t"]) for k, v in res.items()}) if res else {}
    for k, v in res.items():
        v["holm_p"] = round(adj[k], 4)
        v["confirmed"] = bool(v["oos"]["mean_bp"] > 0 and v["holm_p"] < 0.05 and sum(x > 0 for x in v["per_etf_net_bp"].values()) >= 2
                              and v["sectors_4bp"]["mean_bp"] > 0 and v["oos_4bp"]["mean_bp"] > 0)
    out["picked"] = res
    out["verdict"] = "see picked" if res else "not supported (nothing passes in sample; out of sample not read)"
    (OUT / "program20.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
