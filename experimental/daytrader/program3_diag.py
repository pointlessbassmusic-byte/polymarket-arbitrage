"""Post-hoc diagnostic for DT-5 (NOT a verdict): how much of the result is the entry-bar fill rule?

Registered rule: a 1-minute bar that touches both the entry and the stop counts as stopped.
Optimistic bound here: on the entry bar only the bar's close can stop the trade.
"""
import json
import pickle

import numpy as np

from experimental.daytrader.program1 import OUT
from experimental.daytrader.program3 import OOS, TICK, buckets, sec_bp
from experimental.daytrader.program3_fetch import D, eligibility, load_daily


def sim_opt(side, level, atr, bars, close):
    dist = 0.1 * atr
    entry = None
    for m, o, h, l, c in bars:
        if entry is None:
            if side > 0 and h >= level:
                entry = o if o > level else level + TICK
            elif side < 0 and l <= level:
                entry = o if o < level else level - TICK
            if entry is None:
                continue
            stop = entry - side * dist
            if (side > 0 and c <= stop) or (side < 0 and c >= stop):
                return entry, stop - side * TICK, True
            continue
        if side > 0:
            if o <= stop:
                return entry, o, True
            if l <= stop:
                return entry, stop - TICK, True
        else:
            if o >= stop:
                return entry, o, True
            if h >= stop:
                return entry, stop + TICK, True
    return (entry, close, False) if entry is not None else None


def main():
    tr = pickle.load(open(D / "trades.pkl", "rb"))
    sel = pickle.load(open(D / "selections.pkl", "rb"))
    el = eligibility()
    need = {(t["sym"], t["d"]) for t in tr}
    closes = {}
    for s, v in load_daily().items():
        if "raw" in v:
            for row in v["raw"]:
                k = (s, int(row[0]))
                if k in need:
                    closes[k] = row[4]
    samp = [json.loads(x) for x in open(D / "quotes.jsonl")]
    pe, ae, tab = buckets(samp)
    out = {}
    for name, lo, hi in (("in_sample", 0, OOS), ("oos", OOS, 99999999)):
        Rg, Rn, st = [], [], []
        for d, picks in sel.items():
            f = D / "min" / f"{d}.pkl"
            if not (lo <= d < hi) or not f.exists():
                continue
            mins = pickle.load(open(f, "rb"))
            for p in picks:
                b, cl = mins.get(p["sym"]), closes.get((p["sym"], d))
                if b is None or len(b) == 0 or cl is None:
                    continue
                r = sim_opt(p["side"], p["h"] if p["side"] > 0 else p["l"], p["atr"], b, cl)
                if r is None:
                    continue
                e, x, stp = r
                risk = 0.1 * p["atr"]
                hs = tab[(int(np.digitize(e, pe)), int(np.digitize(el[d][p["sym"]][1], ae)))]
                cost = (hs * (2 if stp else 1) + sec_bp(d)) * 1e-4 * e / risk
                R = p["side"] * (x - e) / risk
                Rg.append(R); Rn.append(R - cost); st.append(stp)
        Rn = np.array(Rn)
        out[name] = dict(n=len(Rn), gross_R=round(float(np.mean(Rg)), 4), net_R=round(float(Rn.mean()), 4),
                         t=round(float(Rn.mean() / Rn.std(ddof=1) * np.sqrt(len(Rn))), 2),
                         stopped=round(float(np.mean(st)), 3), mean_cost_R=round(float(np.mean(Rg) - Rn.mean()), 4))
    out["median_risk_bp_of_price"] = round(float(np.median([1e4 * 0.1 * t["atr"] / t["entry"] for t in tr])), 1)
    out["median_tick_over_risk"] = round(float(np.median([0.01 / (0.1 * t["atr"]) for t in tr])), 3)
    out["registered_gross_R_winners_only"] = round(float(np.mean([t["R"] for t in tr if not t["stopped"]])), 2)
    (OUT / "program3_diag.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
