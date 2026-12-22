"""Program 24 (DT-26): last half hour in stocks with leveraged single-stock funds. See PROGRAM-24.md."""
import json
import math
import pickle
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np

from experimental.daytrader.program1 import OUT, HERE, nw_t, dsr
from experimental.daytrader.sip import Client

NY = ZoneInfo("America/New_York")
P = HERE / "data" / "p24"
MAIN = ["TSLA", "NVDA", "MSTR", "COIN", "PLTR"]
SECOND = ["AMD", "AAPL", "MSFT", "AMZN", "META", "GOOGL", "SMCI"]
SLOTS = {(9 + (30 + 30 * i) // 60, (30 + 30 * i) % 60) for i in range(13)}
OOS0, N_TRIALS, COST = 20250102, 1184, 5.0


def fetch(sym):
    P.mkdir(parents=True, exist_ok=True)
    f = P / f"{sym}.pkl"
    if not f.exists():
        pickle.dump(Client().bars([sym], "30Min", "2023-01-03", "2026-12-19", "split")[sym], open(f, "wb"))
    return pickle.load(open(f, "rb"))


def days(sym):
    """[(day, move to 15:30 from prev close, last half hour log return bp)]"""
    by = {}
    for b in fetch(sym):
        t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        if (t.hour, t.minute) in SLOTS:
            by.setdefault(int(t.strftime("%Y%m%d")), {})[(t.hour, t.minute)] = b
    ds = sorted(d for d, m in by.items() if len(m) == 13)
    out = []
    for p, d in zip(ds, ds[1:]):
        pc, b = by[p][(15, 30)]["c"], by[d][(15, 30)]
        out.append((d, math.log(b["o"] / pc), 1e4 * math.log(b["c"] / b["o"])))
    return out


def series(D, syms, X, both):
    by = {}
    for s in syms:
        for d, mv, r in D[s]:
            if mv >= X:
                by.setdefault(d, []).append(r)
            elif mv <= -X and both:
                by.setdefault(d, []).append(-r)
    return dict(sorted((d, float(np.mean(v))) for d, v in by.items()))


def st(S, lo, hi, cost=COST):
    x = np.array([v for d, v in S.items() if lo <= d < hi]) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2), "hit": round(float((x > 0).mean()), 3)}


def main():
    D = {s: days(s) for s in MAIN + SECOND}
    cands = {(X, both): series(D, MAIN, X, both) for X in (0.03, 0.05) for both in (True, False)}
    lab = lambda k: f"|move|>={int(k[0] * 100)}%, {'both directions' if k[1] else 'long only'}"
    out = {"in_sample": {lab(k): st(S, 0, OOS0) for k, S in cands.items()}}
    ok = [k for k in cands if out["in_sample"][lab(k)].get("mean_bp", -1) > 0 and out["in_sample"][lab(k)].get("t", 0) >= 2]
    if ok:
        k = max(ok, key=lambda k: out["in_sample"][lab(k)]["t"])
        S = cands[k]
        per = {s: st(series(D, [s], *k), OOS0, 10**9).get("mean_bp") for s in MAIN}
        r = {"picked": lab(k), "oos": st(S, OOS0, 10**9), "oos_10bp": st(S, OOS0, 10**9, 10), "per_stock_net_bp": per,
             "second_set": st(series(D, SECOND, *k), OOS0, 10**9), f"dsr_n{N_TRIALS}": round(dsr([v - COST for d, v in S.items() if d >= OOS0], N_TRIALS), 3)}
        r["confirmed"] = bool(r["oos"].get("mean_bp", -1) > 0 and r["oos"].get("t", 0) >= 2 and sum((v or -1) > 0 for v in per.values()) >= 3
                              and r["oos_10bp"].get("mean_bp", -1) > 0 and r["second_set"].get("mean_bp", -1) > 0)
        out["scored"] = r
    else:
        out["verdict"] = "not supported (nothing passes in sample; out of sample not read)"
    (OUT / "program24.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
