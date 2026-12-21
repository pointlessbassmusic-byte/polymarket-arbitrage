"""Program 16 (DT-18a): buying after initial Schedule 13D filings. See PROGRAM-16.md."""
import json
import sys
from datetime import date

import numpy as np

from experimental.daytrader.program1 import HERE, OUT, nw_t, dsr
from experimental.daytrader.program3_fetch import load_daily

P16 = HERE / "data" / "p16"
COST, COST_HI, IS0, OOS0 = 30.0, 50.0, 20200803, 20240102


def st(x, cost=0.0):
    x = np.asarray([v for v in x if v == v], float) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2),
            "hit": round(float((x > 0).mean()), 3), "worst_bp": round(float(x.min()), 1), "sd_bp": round(float(x.std()), 1)}


def main():
    ev = sorted({(e["sym"], e["date"]) for f in sorted(P16.glob("*.json")) for e in json.loads(f.read_text())})
    keep, last = [], {}
    for s, d in ev:
        dd = date(int(d[:4]), int(d[4:6]), int(d[6:]))
        if s not in last or (dd - last[s]).days > 60:
            keep.append((s, int(d)))
        last[s] = dd
    daily = load_daily()
    by_sym = {}
    for s, d in keep:
        by_sym.setdefault(s, []).append(d)
    rows, prof, csum = [], {}, {}
    for s, v in daily.items():
        if "raw" not in v or "split" not in v:
            continue
        raw, a = v["raw"], v["split"]
        if len(raw) < 30 or len(raw) != len(a):
            continue
        dates = raw[:, 0].astype(int)
        dv = raw[:, 4] * raw[:, 5]
        cs = np.r_[0, np.cumsum(dv)]
        adv = np.full(len(raw), np.nan); adv[20:] = (cs[20:-1] - cs[:-21]) / 20
        ok = np.zeros(len(raw), bool); ok[20:] = (raw[19:-1, 4] > 2) & (adv[20:] >= 1e6)
        with np.errstate(invalid="ignore", divide="ignore"):
            r3 = np.full(len(raw), np.nan); r3[:-2] = 1e4 * (a[2:, 4] / a[:-2, 1] - 1)
        good = ok & np.isfinite(r3) & (np.abs(r3) < 3e4)
        for i in np.where(good & (dates >= IS0))[0]:
            c = csum.setdefault(int(dates[i]), [0.0, 0]); c[0] += r3[i]; c[1] += 1
        for d in by_sym.get(s, []):
            i = int(np.searchsorted(dates, d, side="right"))
            if i >= len(raw) or i < 25 or not good[i] or dates[i] < IS0 or dates[i - 1] != d:
                continue
            rows.append((int(dates[i]), s, float(r3[i]), float(adv[i])))
            if i + 5 < len(raw):
                for k in range(-4, 5):
                    j = i - 1 + k
                    n = 1e4 * (a[j, 1] / a[j - 1, 4] - 1); dd = 1e4 * (a[j, 4] / a[j, 1] - 1)
                    if abs(n) < 3e4 and abs(dd) < 3e4:
                        prof.setdefault(f"D{k:+d} night", []).append(n); prof.setdefault(f"D{k:+d} day", []).append(dd)
    ctl = {d: c[0] / c[1] for d, c in csum.items()}
    def ser(lo, hi=99999999, p=lambda r: True):
        by = {}
        for r in rows:
            if lo <= r[0] < hi and p(r):
                by.setdefault(r[0], []).append(r[2])
        return {d: float(np.mean(v)) for d, v in sorted(by.items())}
    oo, ii = ser(OOS0), ser(IS0, OOS0)
    res = {"events_after_60d_rule": len(keep), "trades": len(rows), "oos_events": sum(1 for r in rows if r[0] >= OOS0),
           "oos": st(oo.values(), COST), "oos_gross": st(oo.values()), "oos_50bp": st(oo.values(), COST_HI),
           "in_sample": st(ii.values(), COST), "in_sample_gross": st(ii.values()),
           "oos_excess_over_universe": st([v - ctl[d] for d, v in oo.items() if d in ctl]),
           "oos_adv_20m_up": st(ser(OOS0, p=lambda r: r[3] >= 2e7).values(), COST),
           "dsr_n1113": round(dsr([v - COST for v in oo.values()], 1113), 3),
           "profile": {k: {"n": len(v), "mean_bp": round(float(np.mean(v)), 1), "median_bp": round(float(np.median(v)), 1), "up": round(float((np.array(v) > 0).mean()), 3)} for k, v in prof.items()}}
    m = lambda q: q.get("mean_bp", -1)
    checks = [bool(b) for b in (m(res["oos"]) > 0 and res["oos"].get("t", 0) >= 2, m(res["in_sample"]) > 0,
              m(res["oos_excess_over_universe"]) > 0 and res["oos_excess_over_universe"].get("t", 0) >= 2, m(res["oos_50bp"]) > 0, res["oos_events"] >= 200)]
    res["verdict"] = {"verdict": "supported" if all(checks) else ("not_supported" if m(res["oos"]) <= 0 or res["oos"].get("t", 0) < 1 else "inconclusive"), "checks": checks}
    (OUT / "program16.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        if k != "profile":
            print(k, json.dumps(v))
    for k in sorted(res["profile"], key=lambda x: (int(x[1:3]), x[4:] == "day")):
        print(k, res["profile"][k])


if __name__ == "__main__":
    sys.exit(main())
