"""Program 21 (DT-23): the weak-close rule on 2016-01..2020-05. See PROGRAM-21.md."""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader import program17 as p17
from experimental.daytrader.program1 import OUT, HERE, p_one, holm
from experimental.daytrader.sip import Client

P = HERE / "data" / "p21"
KEEP = {"DT-19a leveraged": "DT-23a leveraged", "DT-19d commodities": "DT-23d commodities", "DT-19f us funds": "DT-23f us funds"}
p17.N_TRIALS = 1163


def fetch():
    P.mkdir(parents=True, exist_ok=True)
    f = P / "bars.pkl"
    if f.exists():
        return pickle.load(open(f, "rb"))
    syms = sorted({s for k in KEEP for s in p17.GROUPS[k][0]} | set(p17.SIG.values()))
    raw = Client().bars(syms, "1Day", "2016-01-04", "2020-05-29", "split")
    A = {s: {"split": np.array([[int(b["t"][:10].replace("-", "")), b["o"], b["h"], b["l"], b["c"], b["v"]] for b in bs], float)} for s, bs in raw.items()}
    pickle.dump(A, open(f, "wb"))
    return A


def main():
    A = fetch()
    res = {}
    for old, new in KEEP.items():
        syms, cost = p17.GROUPS[old]
        T = {s: p17.trades(A[s]["split"], A[p17.SIG[s]]["split"] if s in p17.SIG else None) for s in syms if s in A}
        r = p17.score(T, cost)
        r["by_year_net_bp"] = {y: v for y, v in r["by_year_net_bp"].items() if v == v}
        yrs = {}
        S = p17.daily(T)
        for d, v in S.items():
            yrs.setdefault(d // 10000, []).append(v - cost)
        r["by_year_net_bp"] = {str(y): round(float(np.mean(v)), 1) for y, v in sorted(yrs.items())}
        if old.startswith("DT-19a"):
            r["unlevered_same_rule_2bp"] = p17.score({p17.SIG[s]: p17.trades(A[p17.SIG[s]]["split"]) for s in syms}, 2)
        res[new] = r
    adj = holm({k: p_one(v["t"]) for k, v in res.items()})
    for k, v in res.items():
        v["holm_p"] = round(adj[k], 4)
        good = v["net_bp"] > 0 and v["n_days"] >= 200 and v["net_bp_double_cost"] > 0 and v["breadth_ok"]
        v["verdict"] = ("supported" if good and v["holm_p"] < 0.05 else
                        "inconclusive" if v["net_bp"] > 0 and p_one(v["t"]) < 0.05 else "not supported")
    (OUT / "program21.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    sys.exit(main())
