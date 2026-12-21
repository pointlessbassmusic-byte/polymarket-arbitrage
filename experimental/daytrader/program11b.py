"""Program 11 addendum: market-neutral decile spreads. See PROGRAM-11.md."""
import json
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, p_one, holm, dsr
from experimental.daytrader.program4 import nasdaq_listed
from experimental.daytrader.program5 import IS0, OOS0
from experimental.daytrader.program11 import load, build, extremes, st, OPEN_LEGS, CLOSE_LEGS, SEEN

COST, COST_HI, N_TRIALS = 20.0, 40.0, 470


def main():
    days, syms, M = load()
    S, L, elig = build(M)
    ins = (days >= IS0) & (days < OOS0); oos = days >= OOS0
    cands = []
    for sname, sig in S.items():
        for leg in OPEN_LEGS + CLOSE_LEGS:
            if sname == "GAP" and leg in CLOSE_LEGS:
                continue
            ex = extremes(sig, L[leg], elig)
            sp = ex[:, 1] - ex[:, 0]
            for side, name in ((1, f"long top / short bottom {sname} / {leg}"), (-1, f"long bottom / short top {sname} / {leg}")):
                cands.append({"key": name, "signal": sname, "leg": leg, "side": side, "is": st(side * sp[ins] - COST)})
    assert len(cands) == 138
    ok = sorted([c for c in cands if c["is"].get("mean_bp", -1) > 0 and c["is"].get("t", 0) >= 3], key=lambda c: -c["is"]["t"])
    picked, per = [], {}
    for c in ok:
        if per.get(c["signal"], 0) < 2 and len(picked) < 5:
            picked.append(c); per[c["signal"]] = per.get(c["signal"], 0) + 1
    nas = nasdaq_listed()
    isn = np.array([s in nas for s in syms])
    res = []
    for c in picked:
        sig, leg, side = S[c["signal"]], L[c["leg"]], c["side"]
        ex = extremes(sig, leg, elig); g = side * (ex[:, 1] - ex[:, 0])
        en = extremes(sig, leg, elig, isn); eo = extremes(sig, leg, elig, ~isn)
        long_leg = ex[:, 1] if side > 0 else ex[:, 0]; short_leg = ex[:, 0] if side > 0 else ex[:, 1]
        x = g[oos] - COST; x = x[~np.isnan(x)]
        res.append({"key": c["key"], "seen_before": c["signal"] in SEEN, "close_entry": c["leg"] in CLOSE_LEGS, "in_sample": c["is"],
                    "oos": st(g[oos] - COST), "oos_gross": st(g[oos]), "oos_40bp": st(g[oos] - COST_HI),
                    "oos_nasdaq": st(side * (en[oos, 1] - en[oos, 0]) - COST), "oos_other": st(side * (eo[oos, 1] - eo[oos, 0]) - COST),
                    "oos_long_leg_gross_bp": round(float(np.nanmean(long_leg[oos])), 2), "oos_short_leg_gross_bp": round(float(np.nanmean(short_leg[oos])), 2),
                    "by_year_net_bp": {str(y): round(float(np.nanmean(g[(days // 10000) == y]) - COST), 1) for y in range(2020, 2027)},
                    "dsr_n470": round(dsr(list(x), N_TRIALS), 3)})
    adj = holm({r["key"]: p_one(r["oos"].get("t", 0)) for r in res}) if res else {}
    for r in res:
        m = lambda q: q.get("mean_bp", -1)
        r["holm_p"] = round(adj[r["key"]], 4)
        r["confirmed"] = bool(m(r["oos"]) > 0 and r["holm_p"] < 0.05 and m(r["oos_nasdaq"]) > 0 and m(r["oos_other"]) > 0 and m(r["oos_40bp"]) > 0)
    out = {"candidates": 138, "in_sample_passing_t3": len(ok), "in_sample_ranked": [(c["key"], c["is"].get("mean_bp"), c["is"].get("t")) for c in sorted(cands, key=lambda c: -c["is"].get("t", -9))],
           "picked": res}
    (OUT / "program11b.json").write_text(json.dumps(out, indent=1))
    print("in-sample passing:", len(ok))
    for k, m_, t in out["in_sample_ranked"][:15]:
        print(f"  IS {k:48s} net {m_:7.2f} t {t:5.2f}")
    for r in res:
        print(json.dumps(r))


if __name__ == "__main__":
    sys.exit(main())
