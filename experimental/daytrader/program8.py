"""Program 8 (DT-10a): overnight hold through earnings releases. See PROGRAM-8.md."""
import datetime as dt
import json
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, dsr
from experimental.daytrader.program3_fetch import load_daily
from experimental.daytrader.program4 import P4, ET, IS0, OOS0, nasdaq_listed, event_sessions

COST, COST_HI = 10.0, 20.0


def kinds(accs, sessions, sess_set):
    """{event session: 'pre' (accepted before 09:25 that day) or 'post' (after an earlier close)}."""
    out = {}
    for a in accs:
        t = dt.datetime.fromisoformat(a.replace("Z", "+00:00")).astimezone(ET)
        day = t.year * 10000 + t.month * 100 + t.day
        for d in event_sessions([a], sessions, sess_set):
            out[d] = "pre" if d == day else "post"
    return out


def stats(x):
    x = [v for v in x if np.isfinite(v)]
    if len(x) < 30:
        return {"n": len(x)}
    a = np.array(x)
    return {"n": len(x), "mean_bp": round(float(a.mean()), 2), "t": round(nw_t(x), 2),
            "hit": round(float((a > 0).mean()), 3), "worst_bp": round(float(a.min()), 1), "sd_bp": round(float(a.std()), 1)}


def main():
    daily = load_daily()
    sessions = daily["SPY"]["raw"][:, 0].astype(int)
    sess_set = set(sessions.tolist())
    nasdaq = nasdaq_listed()
    ev, ctl = {}, {}  # day -> list of (gap bp, is_nasdaq, kind) ; day -> [sum, n]
    for line in open(P4 / "events.jsonl"):
        r = json.loads(line)
        s = r["sym"]
        v = daily.get(s)
        if not v or "raw" not in v or "split" not in v:
            continue
        raw, a = v["raw"], v["split"]
        if len(raw) < 20 or len(raw) != len(a):
            continue
        k = kinds(r["acc"], sessions, sess_set)
        dates = raw[:, 0].astype(int)
        f = raw[:, 4] / a[:, 4]
        vol_raw = a[:, 5] / f
        isn = s in nasdaq
        for i in range(15, len(raw)):
            d = int(dates[i])
            if d < IS0 or raw[i - 1, 4] <= 5 or vol_raw[i - 14:i].mean() < 1e6:
                continue
            g = a[i, 1] / a[i - 1, 4] - 1
            if not np.isfinite(g) or abs(g) > 3:
                continue
            if d in k:
                ev.setdefault(d, []).append((1e4 * g, isn, k[d]))
            else:
                c = ctl.setdefault(d, [0.0, 0])
                c[0] += 1e4 * g; c[1] += 1
    days = sorted(ev)
    def nightly(pred, lo, hi=99999999, cost=COST):
        out = []
        for d in days:
            if lo <= d < hi:
                x = [g for g, isn, kd in ev[d] if pred(isn, kd)]
                if x:
                    out.append(float(np.mean(x)) - cost)
        return out
    allp = lambda isn, kd: True
    o = nightly(allp, OOS0)
    evo = [g for d in days if d >= OOS0 for g, _, _ in ev[d]]
    evi = [g for d in days if IS0 <= d < OOS0 for g, _, _ in ev[d]]
    exc = [float(np.mean([g for g, _, _ in ev[d]])) - ctl[d][0] / ctl[d][1] for d in days if d >= OOS0 and d in ctl]
    res = {
        "oos": stats(o), "oos_events": len(evo), "oos_gross": stats(nightly(allp, OOS0, cost=0)),
        "oos_20bp": stats(nightly(allp, OOS0, cost=COST_HI)),
        "in_sample": stats(nightly(allp, IS0, OOS0)), "in_sample_events": len(evi),
        "oos_excess_over_non_event": stats(exc),
        "oos_non_event_gross": stats([ctl[d][0] / ctl[d][1] for d in sorted(ctl) if d >= OOS0]),
        "oos_nasdaq": stats(nightly(lambda isn, kd: isn, OOS0)), "oos_other": stats(nightly(lambda isn, kd: not isn, OOS0)),
        "oos_post_close": stats(nightly(lambda isn, kd: kd == "post", OOS0)),
        "oos_pre_open": stats(nightly(lambda isn, kd: kd == "pre", OOS0)),
        "dsr_n45": round(dsr(o, 45), 3),
        "oos_per_event": {"n": len(evo), "mean_gross_bp": round(float(np.mean(evo)), 2), "median_bp": round(float(np.median(evo)), 2),
                          "hit": round(float((np.array(evo) > 0).mean()), 3), "sd_bp": round(float(np.std(evo)), 1),
                          "worst_bp": round(float(min(evo)), 1), "best_bp": round(float(max(evo)), 1)},
        "is_per_event_mean_gross_bp": round(float(np.mean(evi)), 2),
        "by_year_net_bp": {str(y): stats(nightly(allp, y * 10000, (y + 1) * 10000)).get("mean_bp") for y in range(2020, 2027)},
    }
    m = lambda q: q.get("mean_bp", -1)
    checks = [bool(x) for x in (
        m(res["oos"]) > 0 and res["oos"]["t"] >= 2, m(res["in_sample"]) > 0,
        m(res["oos_excess_over_non_event"]) > 0 and res["oos_excess_over_non_event"]["t"] >= 2,
        m(res["oos_nasdaq"]) > 0 and m(res["oos_other"]) > 0, len(evo) >= 1000, res["dsr_n45"] >= 0.95)]
    v = "supported" if all(checks) else ("not_supported" if m(res["oos"]) <= 0 or res["oos"]["t"] < 1 else "inconclusive")
    res["verdict"] = {"verdict": v, "checks": checks}
    (OUT / "program8.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    sys.exit(main())
