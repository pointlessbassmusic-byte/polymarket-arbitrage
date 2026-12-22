"""Program 31 (DT-32): reading the weak-close signal at 15:50. See PROGRAM-31.md."""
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
P = HERE / "data" / "p31"
MAIN = ["SPY", "QQQ", "IWM"]
OOS0, N_TRIALS = 20220103, 1211
K1530, K1550 = 36, 38  # bar index: 09:30 = 0, 10-minute steps


def fetch(sym):
    P.mkdir(parents=True, exist_ok=True)
    f = P / f"{sym}.pkl"
    if not f.exists():
        rows = []
        for b in Client().bars([sym], "10Min", "2016-01-04", "2026-12-19", "split")[sym]:
            t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
            k = (t.hour * 60 + t.minute - 570) // 10
            if 0 <= k < 39 and (t.minute % 10) == 0:
                rows.append((int(t.strftime("%Y%m%d")), k, b["o"], b["h"], b["l"], b["c"]))
        pickle.dump(rows, open(f, "wb"))
    return pickle.load(open(f, "rb"))


def derived(sym):
    by = {}
    for d, k, o, h, l, c in fetch(sym):
        by.setdefault(d, {})[k] = (o, h, l, c)
    days = sorted(d for d, m in by.items() if len(m) == 39)
    O = np.array([[by[d][k][0] for k in range(39)] for d in days]); H = np.array([[by[d][k][1] for k in range(39)] for d in days])
    L = np.array([[by[d][k][2] for k in range(39)] for d in days]); close = np.array([by[d][38][3] for d in days])
    hi, lo = np.maximum.accumulate(H, 1), np.minimum.accumulate(L, 1)
    ibs = (close - lo[:, 38]) / np.maximum(hi[:, 38] - lo[:, 38], 1e-9)
    pos = np.full(O.shape, np.nan)
    pos[:, 1:] = (O[:, 1:] - lo[:, :-1]) / np.maximum(hi[:, :-1] - lo[:, :-1], 1e-9)
    return {"d": np.array(days), "O": O, "close": close, "ibs": ibs, "pos": pos}


def trades(X, sig_slot, fill):
    """sig_slot: bar index or None (close signal). fill: 'slot' or 'close'."""
    d, close, ibs = X["d"], X["close"], X["ibs"]
    sig = ibs if sig_slot is None else X["pos"][:, sig_slot]
    px = close if (fill == "close" or sig_slot is None) else X["O"][:, sig_slot]
    out, i, n = [], 0, len(d)
    while i < n - 6:
        if sig[i] < 0.30:
            j = i + 5
            for k in range(i + 1, i + 6):
                if ibs[k] > 0.5:
                    j = k
                    break
            out.append((int(d[i]), 1e4 * math.log(close[j] / px[i])))
            i = j
        else:
            i += 1
    return out


def view(D, sig_slot, fill, cost=2):
    T = {s: trades(D[s], sig_slot, fill) for s in MAIN}
    by = {}
    for tr in T.values():
        for d, r in tr:
            by.setdefault(d, []).append(r)
    S = {d: float(np.mean(v)) for d, v in sorted(by.items())}

    def st(lo, hi, c=cost):
        x = np.array([v for d, v in S.items() if lo <= d < hi]) - c
        t = float(nw_t(list(x)))
        return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(t, 2), "t_unrounded": t, "hit": round(float((x > 0).mean()), 3)}
    return {"in_sample": st(0, OOS0), "oos": st(OOS0, 10**9), "oos_4bp": st(OOS0, 10**9, 4),
            "oos_per_etf_net_bp": {s: round(float(np.mean([r for d, r in T[s] if d >= OOS0])) - cost, 2) for s in MAIN},
            "y2026_per_trade_net_bp": round(float(np.mean([r for s in MAIN for d, r in T[s] if d >= 20260101])) - cost, 1),
            "dsr": round(dsr([v - cost for d, v in S.items() if d >= OOS0], N_TRIALS), 3)}


def main():
    D = {s: derived(s) for s in MAIN}
    a = view(D, K1550, "slot")
    out = {"DT-32 buy at 15:50 on the 15:50 signal": a,
           "buy at 15:30 on the 15:30 signal": view(D, K1530, "slot"),
           "buy the close on the 15:50 signal": view(D, K1550, "close"),
           "buy the close on the 15:30 signal": view(D, K1530, "close"),
           "buy the close on the close signal": view(D, None, "close"),
           "share_1550_signals_still_weak_at_close": round(float(np.mean([np.mean((D[s]["ibs"] < 0.30)[D[s]["pos"][:, K1550] < 0.30]) for s in MAIN])), 3),
           "share_close_signals_seen_at_1550": round(float(np.mean([np.mean((D[s]["pos"][:, K1550] < 0.30)[D[s]["ibs"] < 0.30]) for s in MAIN])), 3)}
    ok = a["oos"]["mean_bp"] > 0 and a["oos"]["t_unrounded"] >= 2 and a["in_sample"]["mean_bp"] > 0 and sum(v > 0 for v in a["oos_per_etf_net_bp"].values()) >= 2 and a["oos_4bp"]["mean_bp"] > 0
    out["verdict"] = "supported" if ok else "not supported"
    (OUT / "program31.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    sys.exit(main())
