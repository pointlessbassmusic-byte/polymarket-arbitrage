"""Program 18 (DT-20): the weak-day trade inside the day. See PROGRAM-18.md."""
import json
import math
import pickle
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np

from experimental.daytrader.program1 import OUT, HERE, nw_t, p_one, holm, dsr

NY = ZoneInfo("America/New_York")
MAIN = ["SPY", "QQQ", "IWM"]
SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
SLOTS = [(9, 30), (10, 0), (10, 30), (11, 0), (11, 30), (12, 0), (12, 30), (13, 0), (13, 30), (14, 0), (14, 30), (15, 0), (15, 30)]
SI = {s: i for i, s in enumerate(SLOTS)}
OOS0, N_TRIALS = 20220103, 1132


def sessions(sym):
    """days, O[T,13], H, L, C (regular 30-minute bars)."""
    by = {}
    for b in pickle.load(open(HERE / "data" / "p6" / f"{sym}.pkl", "rb")):
        t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        k = SI.get((t.hour, t.minute))
        if k is not None:
            by.setdefault(int(t.strftime("%Y%m%d")), {})[k] = b
    days = sorted(d for d, m in by.items() if len(m) == 13)
    A = {f: np.array([[by[d][k][f] for k in range(13)] for d in days]) for f in "ohlc"}
    return np.array(days), A["o"], A["h"], A["l"], A["c"]


def derived(sym):
    d, O, H, L, C = sessions(sym)
    hi, lo = np.maximum.accumulate(H, 1), np.minimum.accumulate(L, 1)
    close = C[:, 12]
    ibs = np.where(hi[:, 12] > lo[:, 12], (close - lo[:, 12]) / np.maximum(hi[:, 12] - lo[:, 12], 1e-9), np.nan)
    pos = np.full(O.shape, np.nan)  # range position so far at the open of slot k (k >= 1)
    rng = hi[:, :-1] - lo[:, :-1]
    pos[:, 1:] = np.where(rng > 0, (O[:, 1:] - lo[:, :-1]) / np.maximum(rng, 1e-9), np.nan)
    return {"d": d, "O": O, "close": close, "ibs": ibs, "pos": pos}


def swing(X, slot, thr=0.30):
    """Entry at slot open (slot=None: at the close on full-day IBS); exit first later close with IBS>0.5, max 5."""
    d, close, ibs = X["d"], X["close"], X["ibs"]
    sig = ibs if slot is None else X["pos"][:, slot]
    px = close if slot is None else X["O"][:, slot]
    out, i, n = [], 0, len(d)
    while i < n - 6:
        if sig[i] == sig[i] and sig[i] < thr:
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


def nextday(X, slot, thr=0.30):
    """Buy close on IBS<thr, sell next session at slot open (slot 13 = close)."""
    d, close, ibs, O = X["d"], X["close"], X["ibs"], X["O"]
    return [(int(d[i]), 1e4 * math.log((close[i + 1] if slot == 13 else O[i + 1, slot]) / close[i]))
            for i in range(len(d) - 1) if ibs[i] == ibs[i] and ibs[i] < thr]


def sameday(X, slot, thr):
    d, close, O, pos = X["d"], X["close"], X["O"], X["pos"]
    return [(int(d[i]), 1e4 * math.log(close[i] / O[i, slot])) for i in range(len(d)) if pos[i, slot] == pos[i, slot] and pos[i, slot] < thr]


def daily(T):
    by = {}
    for tr in T.values():
        for d, r in tr:
            by.setdefault(d, []).append(r)
    return dict(sorted((d, float(np.mean(v))) for d, v in by.items()))


def st(S, cost, lo, hi):
    x = np.array([v for d, v in S.items() if lo <= d < hi]) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2), "hit": round(float((x > 0).mean()), 3)}


def full(fn, D, *a):
    T = {s: fn(D[s], *a) for s in MAIN}
    S = daily(T)
    Ssec = daily({s: fn(D[s], *a) for s in SECT})
    oos = st(S, 2, OOS0, 10**9)
    per = {s: round(float(np.mean([r for d, r in T[s] if d >= OOS0])) - 2, 2) for s in MAIN}
    r = {"in_sample": st(S, 2, 0, OOS0), "oos": oos, "oos_4bp": st(S, 4, OOS0, 10**9), "oos_per_etf_net_bp": per,
         "oos_sectors_4bp": st(Ssec, 4, OOS0, 10**9), f"dsr_n{N_TRIALS}": round(dsr([v - 2 for d, v in S.items() if d >= OOS0], N_TRIALS), 3),
         "by_year_net_bp": {str(y): round(float(np.mean([v for d, v in S.items() if d // 10000 == y] or [np.nan])) - 2, 1) for y in range(2016, 2027)}}
    r["checks"] = [bool(oos["mean_bp"] > 0), bool(r["in_sample"]["mean_bp"] > 0), sum(v > 0 for v in per.values()) >= 2,
                   bool(r["oos_sectors_4bp"]["mean_bp"] > 0), bool(r["oos_4bp"]["mean_bp"] > 0)]
    return r


def main():
    D = {s: derived(s) for s in MAIN + SECT}
    out = {}
    a = full(swing, D, 12)
    a["close_entry_same_bars"] = full(swing, D, None)
    last = daily({s: [(int(d), 1e4 * math.log(c / o)) for d, c, o, p in zip(D[s]["d"], D[s]["close"], D[s]["O"][:, 12], D[s]["pos"][:, 12]) if p == p and p < 0.30] for s in MAIN})
    a["last_half_hour_on_signal_days_gross"] = {"in_sample": st(last, 0, 0, OOS0), "oos": st(last, 0, OOS0, 10**9)}
    agree = [float(np.mean((D[s]["ibs"] < 0.30)[(D[s]["pos"][:, 12] < 0.30)])) for s in MAIN]
    a["share_of_1530_signals_still_below_0.30_at_close"] = round(float(np.mean(agree)), 3)
    out["DT-20a"] = a
    scored = {"DT-20a": a}
    # b
    names = {0: "09:30", 1: "10:00", 3: "11:00", 5: "12:00", 9: "14:00", 13: "16:00"}
    cb = {nm: st(daily({s: nextday(D[s], k) for s in MAIN}), 2, 0, OOS0) for k, nm in names.items()}
    kb = max(names, key=lambda k: cb[names[k]].get("t", -9))
    b = full(nextday, D, kb); b["in_sample_candidates"] = cb; b["picked"] = names[kb]
    b["oos_all_exits_net"] = {nm: st(daily({s: nextday(D[s], k) for s in MAIN}), 2, OOS0, 10**9) for k, nm in names.items()}
    out["DT-20b"] = b; scored["DT-20b"] = b
    # c
    cc = {(k, thr): st(daily({s: sameday(D[s], k, thr) for s in MAIN}), 2, 0, OOS0) for k in (2, 5, 9) for thr in (0.2, 0.3)}
    kc = max(cc, key=lambda k: cc[k].get("t", -9))
    lab = lambda k: f"{SLOTS[k[0]][0]}:{SLOTS[k[0]][1]:02d} pos<{k[1]}"
    c = {"in_sample_candidates": {lab(k): v for k, v in cc.items()}, "picked": lab(kc)}
    if cc[kc].get("mean_bp", -1) > 0 and cc[kc].get("t", 0) >= 2:
        c.update(full(sameday, D, *kc)); scored["DT-20c"] = c
    else:
        c["verdict"] = "not supported (nothing passes in sample; out of sample not read)"
    out["DT-20c"] = c
    adj = holm({k: p_one(v["oos"]["t"]) for k, v in scored.items()})
    for k, v in scored.items():
        v["holm_p"] = round(adj[k], 4)
        ok = all(v["checks"])
        v["verdict"] = ("supported" if ok and v["holm_p"] < 0.05 and v["oos"]["t"] >= 2 else
                        "inconclusive" if v["oos"]["mean_bp"] > 0 and p_one(v["oos"]["t"]) < 0.05 else "not supported")
    (OUT / "program18.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
