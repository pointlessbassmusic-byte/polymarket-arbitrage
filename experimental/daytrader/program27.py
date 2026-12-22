"""Program 27 (DT-29): shorting extreme opening gap-downs for the day. See PROGRAM-27.md."""
import json
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, dsr
from experimental.daytrader.program26 import events, IS0, OOS0

N_TRIALS, COST = 1200, 40.0


def series(ev, thr, lo, hi, min_adv=0):
    by = {}
    for d, g, r0, _, adv in ev:
        if g <= thr and lo <= d < hi and adv >= min_adv:
            by.setdefault(d, []).append(-r0)
    return dict(sorted((d, float(np.mean(v))) for d, v in by.items())), [x for v in by.values() for x in v]


def st(x, cost=COST):
    x = np.asarray(list(x), float) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 1), "median_bp": round(float(np.median(x)), 1), "t": round(float(nw_t(list(x))), 2),
            "hit": round(float((x > 0).mean()), 3), "worst_bp": round(float(x.min()), 0)}


def main():
    ev = events()
    ins = {thr: st(series(ev, thr, IS0, OOS0)[0].values()) for thr in (-0.15, -0.25, -0.40)}
    thr = max(ins, key=lambda k: ins[k]["t"])
    S, tr = series(ev, thr, OOS0, 10**9)
    Sb, _ = series(ev, thr, OOS0, 10**9, 2e7)
    yrs = {str(y): round(float(np.mean([v for d, v in S.items() if d // 10000 == y])) - COST, 1) for y in (2024, 2025, 2026)}
    x = np.array(list(S.values())) - COST
    r = {"in_sample": {f"gap<={int(k * 100)}%": v for k, v in ins.items()}, "picked": f"gap<={int(thr * 100)}%",
         "oos": st(S.values()), "oos_80bp": st(S.values(), 80), "oos_trades": st(tr), "oos_adv_20m_up": st(Sb.values()),
         "by_year_net_bp": yrs, "trades_per_year": round(len(tr) / 2.96), "share_days_worse_than_-5pct": round(float((x < -500).mean()), 3),
         f"dsr_n{N_TRIALS}": round(dsr(list(x), N_TRIALS), 3)}
    r["checks"] = [bool(r["oos"]["mean_bp"] > 0 and r["oos"]["t"] >= 2), bool(r["oos_80bp"]["mean_bp"] > 0), bool(r["oos_trades"]["median_bp"] > 0),
                   bool(r["oos_adv_20m_up"].get("mean_bp", -1) > 0), sum(v > 0 for v in yrs.values()) >= 2]
    r["verdict"] = "supported" if all(r["checks"]) else "not supported"
    (OUT / "program27.json").write_text(json.dumps(r, indent=1))
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    sys.exit(main())
