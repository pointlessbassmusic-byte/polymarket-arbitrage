"""Program 12 (DT-14): time-of-day windows on index ETFs, extended hours included. See PROGRAM-12.md."""
import json
import pickle
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np

from experimental.daytrader.program1 import HERE, OUT, nw_t, p_one, holm, dsr

P6 = HERE / "data" / "p6"
NY = ZoneInfo("America/New_York")
ETFS = ["SPY", "QQQ", "IWM"]
PTS = [(4, 0), (6, 0), (8, 0), (9, 0), (9, 30), (10, 0), (10, 30), (11, 0), (12, 0), (13, 0), (14, 0), (15, 0), (15, 30), (16, 0), (17, 0), (18, 0), (20, 0)]
MIN = [h * 60 + m for h, m in PTS]
REG = [9 * 60 + 30 <= x <= 16 * 60 for x in MIN]
IS0, OOS0, N_TRIALS = 20160105, 20220103, 1048


def point_prices(bars):
    """{day: [price at each point]} for full regular sessions."""
    by = {}
    for b in bars:
        t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        m = t.hour * 60 + t.minute
        if 240 <= m < 1200:
            by.setdefault(int(t.strftime("%Y%m%d")), []).append((m, b["o"], b["c"]))
    out = {}
    for d, bs in by.items():
        bs.sort()
        if sum(1 for m, _, _ in bs if 570 <= m < 960) < 13:
            continue
        starts = {m: (o, c) for m, o, c in bs}
        px = []
        for x in MIN:
            if x == 960:
                px.append(starts[930][1])
            elif x == 1200:
                px.append(bs[-1][2])
            elif x in starts:
                px.append(starts[x][0])
            else:
                prev = [c for m, o, c in bs if m < x]
                px.append(prev[-1] if prev else float("nan"))
        out[d] = px
    return out


def windows(P):
    """{(i, j, nextday): {day: log return bp}} for one ETF."""
    days = sorted(P)
    W = {}
    n = len(PTS)
    for a, d in enumerate(days):
        p = P[d]
        nxt = P[days[a + 1]] if a + 1 < len(days) else None
        for i in range(n):
            for j in range(n):
                if j > i:
                    r = np.log(p[j] / p[i])
                elif nxt is not None:
                    r = np.log(nxt[j] / p[i])
                else:
                    continue
                W.setdefault((i, j), {})[d] = 1e4 * r
    return W


def cost(i, j, mult=1.0):
    return mult * ((1 if REG[i] else 3) + (1 if REG[j] else 3))


def span(i, j):
    """Set of half-hour marks (minutes from 04:00 day 0) the window covers."""
    a = MIN[i]; b = MIN[j] if j > i else MIN[j] + 1440
    return set(x % 1440 for x in range(a, b, 30))


def st(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2),
            "hit": round(float((x > 0).mean()), 3), "worst_bp": round(float(x.min()), 1), "sd_bp": round(float(x.std()), 1)}


def name(i, j, side):
    f = lambda k: f"{PTS[k][0]:02d}:{PTS[k][1]:02d}"
    return f"{'long' if side > 0 else 'short'} {f(i)} -> {f(j)}{' next day' if j <= i else ''}"


def main():
    W = {s: windows(point_prices(pickle.load(open(P6 / f"{s}.pkl", "rb")))) for s in ETFS}
    days = sorted(set.intersection(*[set(W[s][(0, 1)]) for s in ETFS]))
    dv = np.array(days)
    ins = (dv >= IS0) & (dv < OOS0); oos = dv >= OOS0
    cands = []
    for (i, j) in W["SPY"]:
        per = np.array([[W[s][(i, j)].get(d, np.nan) for d in days] for s in ETFS])
        g = np.nanmean(per, axis=0)
        for side in (1, -1):
            cands.append({"i": i, "j": j, "side": side, "key": name(i, j, side), "is": st(side * g[ins] - cost(i, j))})
    assert len(cands) == 578, len(cands)
    ok = sorted([c for c in cands if c["is"].get("mean_bp", -1) > 0 and c["is"].get("t", 0) >= 3], key=lambda c: -c["is"]["t"])
    picked = []
    for c in ok:
        s = span(c["i"], c["j"])
        if all(len(s & span(p["i"], p["j"])) <= 0.5 * min(len(s), len(span(p["i"], p["j"]))) for p in picked) and len(picked) < 5:
            picked.append(c)
    res = []
    for c in picked:
        i, j, side = c["i"], c["j"], c["side"]
        per = np.array([[W[s][(i, j)].get(d, np.nan) for d in days] for s in ETFS])
        g = side * np.nanmean(per, axis=0)
        x = g[oos] - cost(i, j); x = x[~np.isnan(x)]
        res.append({"key": c["key"], "cost_bp": cost(i, j), "in_sample": c["is"], "oos": st(g[oos] - cost(i, j)), "oos_gross": st(g[oos]),
                    "oos_double_cost": st(g[oos] - cost(i, j, 2)),
                    "oos_per_etf": {s: st(side * per[k][oos] - cost(i, j)).get("mean_bp") for k, s in enumerate(ETFS)},
                    "by_year_net_bp": {str(y): round(float(np.nanmean(g[(dv // 10000) == y]) - cost(i, j)), 2) for y in range(2016, 2027)},
                    "dsr_n1048": round(dsr(list(x), N_TRIALS), 3)})
    adj = holm({r["key"]: p_one(r["oos"].get("t", 0)) for r in res}) if res else {}
    for r in res:
        r["holm_p"] = round(adj[r["key"]], 4)
        r["confirmed"] = bool(r["oos"].get("mean_bp", -1) > 0 and r["holm_p"] < 0.05 and sum((v or -1) > 0 for v in r["oos_per_etf"].values()) >= 2
                              and r["oos_double_cost"].get("mean_bp", -1) > 0)
    out = {"days": [days[0], days[-1], len(days)], "candidates": 578, "in_sample_passing_t3": len(ok),
           "in_sample_top25": [(c["key"], c["is"]["mean_bp"], c["is"]["t"]) for c in ok[:25]], "picked": res,
           "in_sample_all": [(c["key"], c["is"].get("mean_bp"), c["is"].get("t")) for c in cands]}
    (OUT / "program12.json").write_text(json.dumps(out, indent=1))
    print(out["days"], "in-sample passing:", len(ok))
    for k, m, t in out["in_sample_top25"][:12]:
        print(f"  IS {k:36s} net {m:6.2f} t {t:5.2f}")
    for r in res:
        print(json.dumps(r))


if __name__ == "__main__":
    sys.exit(main())
