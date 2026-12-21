"""Program 6 (DT-8a/b): ETF momentum into the last half hour. See PROGRAM-6.md."""
import json
import math
import pickle
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np

from experimental.daytrader.program1 import HERE, OUT, nw_t, p_one, holm, dsr
from experimental.daytrader.sip import Client

P6 = HERE / "data" / "p6"
MAIN = ["SPY", "QQQ", "IWM"]
SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
NY = ZoneInfo("America/New_York")
IS0, OOS0 = 20160105, 20220103
SLOTS = [(9, 30), (10, 0), (10, 30), (11, 0), (11, 30), (12, 0), (12, 30), (13, 0), (13, 30), (14, 0), (14, 30), (15, 0), (15, 30)]


def fetch():
    P6.mkdir(parents=True, exist_ok=True)
    f = P6 / "bars.pkl"
    if f.exists():
        return pickle.load(open(f, "rb"))
    C = Client()
    res = {}
    for s in MAIN + SECT:
        g = P6 / f"{s}.pkl"
        if not g.exists():
            pickle.dump(C.bars([s], "30Min", "2016-01-04", "2026-12-19", "split")[s], open(g, "wb"))
        res[s] = pickle.load(open(g, "rb"))
        print(s, len(res[s]), C.calls, flush=True)
    pickle.dump(res, open(f, "wb"))
    return res


def sessions(bars):
    """{day: (P1000, P1530, close)} for sessions with all 13 regular bars."""
    by = {}
    for b in bars:
        t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        if (t.hour, t.minute) in SLOTS:
            by.setdefault(int(t.strftime("%Y%m%d")), {})[(t.hour, t.minute)] = b
    out = {}
    for d, m in by.items():
        if len(m) == 13:
            out[d] = (m[(9, 30)]["c"], m[(15, 30)]["o"], m[(15, 30)]["c"])
    return out


def trades(sess):
    """{day: (r1, r7, last)} in log units."""
    days = sorted(sess)
    out = {}
    for p, d in zip(days, days[1:]):
        pc = sess[p][2]
        a, b, c = sess[d]
        out[d] = (math.log(a / pc), math.log(b / pc), math.log(c / b))
    return out


def series(T, syms, which, side=0):
    """Daily basket return in bp (gross). which: 'a' or 'b'. side: 0 both, +1 long-signal only, -1 short."""
    by = {}
    for s in syms:
        for d, (r1, r7, last) in T[s].items():
            sig = r1 if which == "a" else r7
            if sig == 0 or (which == "b" and abs(r7) < 0.01):
                continue
            sg = 1 if sig > 0 else -1
            if side and sg != side:
                continue
            by.setdefault(d, []).append(1e4 * sg * last)
    return {d: float(np.mean(v)) for d, v in sorted(by.items())}


def stats(ser, cost, lo, hi=99999999):
    x = [v - cost for d, v in ser.items() if lo <= d < hi]
    if len(x) < 20:
        return {"n": len(x)}
    a = np.array(x)
    return {"n": len(x), "mean_bp": round(float(a.mean()), 2), "t": round(nw_t(x), 2),
            "hit": round(float((a > 0).mean()), 3), "worst_bp": round(float(a.min()), 1), "sd_bp": round(float(a.std()), 1)}


def slope(T, syms, which, lo):
    x, y = [], []
    for s in syms:
        for d, (r1, r7, last) in T[s].items():
            if d >= lo:
                x.append(r1 if which == "a" else r7); y.append(last)
    x, y = np.array(x), np.array(y)
    b = float(np.cov(x, y)[0, 1] / x.var())
    return round(b, 4), round(float(np.corrcoef(x, y)[0, 1]), 4)


def claim(T, which, min_n):
    g = series(T, MAIN, which)
    r = {"oos": stats(g, 2, OOS0), "oos_gross": stats(g, 0, OOS0), "oos_4bp": stats(g, 4, OOS0),
         "in_sample": stats(g, 2, IS0, OOS0), "in_sample_gross": stats(g, 0, IS0, OOS0),
         "oos_per_etf": {s: stats(series(T, [s], which), 2, OOS0) for s in MAIN},
         "oos_sectors_4bp": stats(series(T, SECT, which), 4, OOS0),
         "in_sample_sectors_4bp": stats(series(T, SECT, which), 4, IS0, OOS0),
         "oos_long_days": stats(series(T, MAIN, which, 1), 2, OOS0),
         "oos_short_days": stats(series(T, MAIN, which, -1), 2, OOS0),
         "by_year_net_bp": {}, "oos_slope_corr": slope(T, MAIN, which, OOS0), "is_slope_corr": slope(T, MAIN, which, IS0)}
    for y in range(2016, 2027):
        st = stats(g, 2, y * 10000, (y + 1) * 10000)
        r["by_year_net_bp"][str(y)] = (st.get("n"), st.get("mean_bp"))
    x = [v - 2 for d, v in g.items() if d >= OOS0]
    r["dsr_n42"] = round(dsr(x, 42), 3) if len(x) > 20 else None
    r["min_n"] = min_n
    return r


def main():
    bars = fetch()
    T = {s: trades(sessions(b)) for s, b in bars.items()}
    out = {"sessions": {s: len(T[s]) for s in T}, "DT-8a": claim(T, "a", 300), "DT-8b": claim(T, "b", 100)}
    un = {}
    for s in MAIN:
        for d, (_, _, last) in T[s].items():
            if d >= OOS0:
                un.setdefault(d, []).append(1e4 * last)
    out["oos_unconditional_last_half_hour"] = stats({d: float(np.mean(v)) for d, v in un.items()}, 0, 0)
    ps = {k: p_one(out[k]["oos"].get("t", 0)) for k in ("DT-8a", "DT-8b")}
    adj = holm(ps)
    out["verdicts"] = {}
    for k in ("DT-8a", "DT-8b"):
        r = out[k]; m = lambda q: q.get("mean_bp", -1)
        checks = [bool(x) for x in (
            m(r["oos"]) > 0 and adj[k] < 0.05, m(r["in_sample"]) > 0,
            sum(m(v) > 0 for v in r["oos_per_etf"].values()) >= 2, m(r["oos_sectors_4bp"]) > 0,
            m(r["oos_long_days"]) > 0, r["oos"]["n"] >= r["min_n"], (r["dsr_n42"] or 0) >= 0.95)]
        v = "supported" if all(checks) else ("not_supported" if m(r["oos"]) <= 0 or r["oos"].get("t", 0) < 1 else "inconclusive")
        out["verdicts"][k] = {"verdict": v, "holm_p": round(adj[k], 4), "checks": checks}
    (OUT / "program6.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
