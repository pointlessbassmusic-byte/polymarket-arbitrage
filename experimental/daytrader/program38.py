"""Program 38 (DT-38): short-volatility funds by session leg, hedged with SPY. See PROGRAM-38.md."""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, HERE, nw_t, dsr
from experimental.daytrader.sip import Client

P = HERE / "data" / "p38"
OOS0, N_TRIALS, WIN = 20220701, 1223, 60


def fetch():
    P.mkdir(parents=True, exist_ok=True)
    f = P / "bars.pkl"
    if not f.exists():
        raw = Client().bars(["SVXY", "VXX", "SPY"], "1Day", "2018-03-01", "2026-12-19", "all")
        pickle.dump({s: {int(b["t"][:10].replace("-", "")): (b["o"], b["h"], b["l"], b["c"]) for b in bs} for s, bs in raw.items()}, open(f, "wb"))
    return pickle.load(open(f, "rb"))


def legs(B, sym, days, leg):
    a = np.array([B[sym][d] for d in days]); o, c = a[:, 0], a[:, 3]
    if leg == "night":
        return o[1:] / c[:-1] - 1
    if leg == "day":
        return c[1:] / o[1:] - 1
    return c[1:] / c[:-1] - 1


def series(B, sym, leg, weak_only, sign=1):
    """[(signal day, raw bp, hedged bp)]; element i is the leg following session i."""
    days = sorted(set(B[sym]) & set(B["SPY"]))
    y, x = sign * legs(B, sym, days, leg), legs(B, "SPY", days, leg)
    s = np.array([B["SPY"][d] for d in days]); ibs = (s[:, 3] - s[:, 2]) / np.maximum(s[:, 1] - s[:, 2], 1e-9)
    out = []
    for i in range(WIN + 1, len(y)):
        if weak_only and not ibs[i] < 0.30:
            continue
        xx, yy = x[i - WIN:i], y[i - WIN:i]
        beta = np.cov(xx, yy)[0, 1] / xx.var(ddof=1)
        out.append((days[i], 1e4 * y[i], 1e4 * (y[i] - beta * x[i])))
    return out


def st(S, col, cost, lo, hi):
    v = np.array([r[col] for r in S if lo <= r[0] < hi]) - cost
    return {"n": int(len(v)), "mean_bp": round(float(v.mean()), 2), "t": float(nw_t(list(v))), "sd_bp": round(float(v.std()), 1)}


def main():
    B = fetch()
    keys = [(leg, w) for leg in ("night", "day", "24h") for w in (False, True)]
    lab = lambda k: f"{k[0]}, {'after weak SPY close' if k[1] else 'every session'}"
    C = {k: series(B, "SVXY", *k) for k in keys}
    out = {"first_day": {s: min(v) for s, v in B.items()},
           "in_sample": {lab(k): {"hedged_net": st(C[k], 2, 12, 0, OOS0), "raw_gross": st(C[k], 1, 0, 0, OOS0)} for k in keys}}
    ok = [k for k in keys if out["in_sample"][lab(k)]["hedged_net"]["mean_bp"] > 0 and out["in_sample"][lab(k)]["hedged_net"]["t"] >= 2.5]
    if ok:
        k = max(ok, key=lambda k: out["in_sample"][lab(k)]["hedged_net"]["t"])
        r = {"picked": lab(k), "oos": st(C[k], 2, 12, OOS0, 10**9), "oos_20bp": st(C[k], 2, 20, OOS0, 10**9),
             "vxx_short": st(series(B, "VXX", *k, sign=-1), 2, 12, OOS0, 10**9),
             "dsr": round(dsr([x[2] - 12 for x in C[k] if x[0] >= OOS0], N_TRIALS), 3)}
        out["scored"] = r
        out["verdict"] = "supported" if (r["oos"]["mean_bp"] > 0 and r["oos"]["t"] >= 2 and r["oos_20bp"]["mean_bp"] > 0 and r["vxx_short"]["mean_bp"] > 0) else "not supported"
    else:
        out["verdict"] = "not supported (nothing passes in sample; out of sample not read)"
    (OUT / "program38.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
