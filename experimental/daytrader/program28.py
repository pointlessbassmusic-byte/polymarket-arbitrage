"""Program 28 (DT-30): hourly breakouts in coins. See PROGRAM-28.md."""
import json
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, dsr
from experimental.daytrader.program19 import load, MAIN, SECOND, OOS0

N_TRIALS, COST = 1209, 50.0


def grid(coin):
    """Hourly close on a full grid, forward-filled over gaps of up to 3 hours."""
    ts, px = load(coin)
    n = int((ts[-1] - ts[0]) // 3600) + 1
    g = np.full(n, np.nan); g[((ts - ts[0]) // 3600).astype(int)] = px
    for i in range(1, n):
        if g[i] != g[i] and i >= 1 and g[i - 1] == g[i - 1] and np.isfinite(g[max(0, i - 3):i]).any():
            g[i] = g[i - 1]
    return int(ts[0]), g


def trades(t0, g, N, ex):
    """[(entry ts, hours held, bp, drift-adjusted bp)]"""
    lg = np.log(g)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    hiN = np.full(len(g), np.nan); hiN[N:] = sw(g, N).max(1)[:-1]
    M = N // 2
    loM = np.full(len(g), np.nan); loM[M:] = sw(g, M).min(1)[:-1]
    out, i, n = [], N, len(g)
    while i < n - 73:
        if g[i] == g[i] and hiN[i] == hiN[i] and g[i] > hiN[i]:
            if ex in (24, 48):
                j = i + ex
            else:
                j = i + 72
                for k in range(i + 1, i + 73):
                    if g[k] == g[k] and loM[k] == loM[k] and g[k] < loM[k]:
                        j = k
                        break
            if g[j] == g[j]:
                out.append((t0 + i * 3600, j - i, 1e4 * (lg[j] - lg[i])))
            i = j
        else:
            i += 1
    return out


def drift_per_hour(t0, g, lo, hi):
    lg = np.log(g); idx = np.arange(len(g)); ts = t0 + idx * 3600
    m = (ts >= lo) & (ts < hi) & np.isfinite(lg)
    k = idx[m]
    return 1e4 * (lg[k[-1]] - lg[k[0]]) / (k[-1] - k[0])


def daily(T, G, lo, hi, excess):
    by = {}
    for c, tr in T.items():
        dph = drift_per_hour(*G[c], lo, hi) if excess else 0.0
        for t, h, r in tr:
            if lo <= t < hi:
                by.setdefault(t // 86400, []).append(r - dph * h)
    return [float(np.mean(v)) for _, v in sorted(by.items())]


def st(x, cost):
    x = np.asarray(x, float) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 1), "t": round(float(nw_t(list(x))), 2), "hit": round(float((x > 0).mean()), 3)}


def main():
    G = {c: grid(c) for c in MAIN + SECOND}
    lo0 = 0
    keys = [(N, ex) for N in (24, 72, 168) for ex in (24, 48, "channel")]
    lab = lambda k: f"new {k[0]}h high, exit {k[1] if k[1] == 'channel' else str(k[1]) + 'h'}"
    C = {k: {c: trades(*G[c], *k) for c in MAIN} for k in keys}
    out = {"in_sample": {}}
    for k in keys:
        out["in_sample"][lab(k)] = {"net": st(daily(C[k], G, lo0, OOS0, False), COST), "excess_over_drift_net": st(daily(C[k], G, lo0, OOS0, True), COST),
                                    "avg_hours": round(float(np.mean([h for c in MAIN for t, h, r in C[k][c] if t < OOS0])), 1)}
    ok = [k for k in keys if out["in_sample"][lab(k)]["net"].get("mean_bp", -1) > 0 and out["in_sample"][lab(k)]["net"].get("t", 0) >= 3
          and out["in_sample"][lab(k)]["excess_over_drift_net"].get("t", 0) >= 2]
    if ok:
        k = max(ok, key=lambda k: out["in_sample"][lab(k)]["excess_over_drift_net"]["t"])
        T = C[k]; oo = daily(T, G, OOS0, 10**12, False)
        per = {c: round(float(np.mean([r for t, h, r in T[c] if t >= OOS0])) - COST, 1) for c in MAIN}
        T2 = {c: trades(*G[c], *k) for c in SECOND}
        r = {"picked": lab(k), "oos": st(oo, COST), "oos_excess_over_drift_net": st(daily(T, G, OOS0, 10**12, True), COST), "per_coin_net_bp": per,
             "second_universe": st(daily(T2, G, OOS0, 10**12, False), COST), f"dsr_n{N_TRIALS}": round(dsr([v - COST for v in oo], N_TRIALS), 3)}
        r["confirmed"] = bool(r["oos"]["mean_bp"] > 0 and r["oos"]["t"] >= 2 and r["oos_excess_over_drift_net"]["mean_bp"] > 0
                              and sum(v > 0 for v in per.values()) >= 2 and r["second_universe"].get("mean_bp", -1) > 0)
        out["scored"] = r
    else:
        out["verdict"] = "not supported (nothing passes in sample; out of sample not read)"
    (OUT / "program28.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
