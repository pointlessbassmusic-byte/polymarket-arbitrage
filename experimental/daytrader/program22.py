"""Program 22 (DT-24): sector funds against each other. See PROGRAM-22.md."""
import json
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, p_one, holm, dsr
from experimental.daytrader.program2 import load_daily

SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
OOS0, N_TRIALS = "2018-01-02", 1179
HOLDS = {"next open": 0, "1 close": 1, "2 closes": 2, "5 closes": 5}


def panel():
    B = {s: load_daily(s) for s in SECT}
    days = sorted(set.intersection(*[set(b) for b in B.values()]))
    AC = np.array([[B[s][d][4] for s in SECT] for d in days])
    OP = np.array([[B[s][d][0] * B[s][d][4] / B[s][d][3] for s in SECT] for d in days])
    return days, AC, OP


def series(days, AC, OP, F, H, ls):
    out = []
    step = max(H, 1)
    for i in range(F, len(days) - step - 1, step):
        form = AC[i] / AC[i - F] - 1
        order = np.argsort(form)
        px = OP[i + 1] if H == 0 else AC[i + H]
        r = 1e4 * np.log(px / AC[i])
        lo, hi = r[order[:2]].mean(), r[order[-2:]].mean()
        out.append((days[i], (lo - hi) / 1.0 if ls else lo - r.mean()))
    return out


def st(x, cost):
    x = np.asarray(x, float) - cost
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2), "hit": round(float((x > 0).mean()), 3)}


def main():
    days, AC, OP = panel()
    cands = {}
    for ls in (True, False):
        for F in (1, 5):
            for nm, H in HOLDS.items():
                S = series(days, AC, OP, F, H, ls)
                cost = 8 if ls else 4
                cands[(ls, F, nm)] = (S, cost, st([v for d, v in S if d < OOS0], cost))
    lab = lambda k: f"{'long-short' if k[0] else 'long-only vs mean'}, formation {k[1]}d, hold {k[2]}"
    out = {"first_day": days[0], "in_sample": {lab(k): v[2] for k, v in cands.items()}}
    res = {}
    for ls in (True, False):
        ok = [k for k, v in cands.items() if k[0] == ls and v[2]["mean_bp"] > 0 and v[2]["t"] >= 3]
        if ok:
            k = max(ok, key=lambda k: cands[k][2]["t"])
            S, cost, _ = cands[k]
            oo = [v for d, v in S if d >= OOS0]
            res[lab(k)] = {"oos": st(oo, cost), "oos_double_cost": st(oo, 2 * cost), f"dsr_n{N_TRIALS}": round(dsr([v - cost for v in oo], N_TRIALS), 3)}
    adj = holm({k: p_one(v["oos"]["t"]) for k, v in res.items()}) if res else {}
    for k, v in res.items():
        v["holm_p"] = round(adj[k], 4)
        v["confirmed"] = bool(v["oos"]["mean_bp"] > 0 and v["holm_p"] < 0.05 and v["oos_double_cost"]["mean_bp"] > 0)
    out["picked"] = res
    out["verdict"] = "see picked" if res else "not supported (nothing passes in sample; out of sample not read)"
    (OUT / "program22.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
