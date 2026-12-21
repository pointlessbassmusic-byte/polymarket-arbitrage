"""Program 15 (DT-17): refining the ETF weak-close trade. See PROGRAM-15.md."""
import json
import math
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, p_one, holm, dsr
from experimental.daytrader.program2 import load_daily

MAIN = ["SPY", "QQQ", "IWM"]
SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
THR = (0.10, 0.15, 0.20, 0.25, 0.30)
EXITS = ("next_open", "close_1", "close_2", "close_3", "above_prev_high", "ibs_over_half")
OOS0, N_TRIALS = "2018-01-02", 1112


def arrays(sym):
    b = load_daily(sym)
    ds = sorted(b)
    o, h, l, c, ac = (np.array([b[d][k] for d in ds]) for k in range(5))
    f = ac / c
    ibs = np.where(h > l, (c - l) / np.where(h > l, h - l, 1), np.nan)
    sma = np.full(len(c), np.nan)
    cs = np.cumsum(ac)
    sma[199:] = (cs[199:] - np.r_[0, cs[:-200]]) / 200
    return ds, o * f, h, l, c, ac, ibs, sma


def trades(A, thr, ex, trend):
    """[(entry day, exit index - entry index, log return bp)] for one ETF, one position at a time."""
    ds, of, h, l, c, ac, ibs, sma = A
    out = []
    i, n = 200, len(ds)
    while i < n - 6:
        if ibs[i] == ibs[i] and ibs[i] < thr and (not trend or ac[i] > sma[i]):
            if ex == "next_open":
                j, px = i + 1, of[i + 1]; held = 0.3
            else:
                if ex.startswith("close_"):
                    j = i + int(ex[-1])
                else:
                    j = i + 5
                    for k in range(i + 1, i + 6):
                        if (ex == "above_prev_high" and c[k] > h[k - 1]) or (ex == "ibs_over_half" and ibs[k] > 0.5):
                            j = k
                            break
                px = ac[j]; held = j - i
            out.append((ds[i], held, 1e4 * math.log(px / ac[i])))
            i = j if ex != "next_open" else i + 1
        else:
            i += 1
    return out


def daily(tr_by_sym):
    by = {}
    for s, tr in tr_by_sym.items():
        for d, held, r in tr:
            by.setdefault(d, []).append(r)
    return {d: float(np.mean(v)) for d, v in sorted(by.items())}


def st(x, cost):
    x = np.asarray(x, float) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2),
            "hit": round(float((x > 0).mean()), 3), "worst_bp": round(float(x.min()), 1)}


def main():
    A = {s: arrays(s) for s in MAIN + SECT}
    cands = []
    for thr in THR:
        for ex in EXITS:
            for trend in (False, True):
                T = {s: trades(A[s], thr, ex, trend) for s in MAIN}
                S = daily(T)
                cands.append({"thr": thr, "exit": ex, "trend": trend, "T": T, "S": S,
                              "is": st([v for d, v in S.items() if d < OOS0], 2)})
    assert len(cands) == 60
    ok = sorted([c for c in cands if c["is"].get("mean_bp", -1) > 0 and c["is"]["n"] >= 300], key=lambda c: -c["is"]["t"])
    picked, seen = [], set()
    for c in ok:
        if c["exit"] not in seen and len(picked) < 3:
            picked.append(c); seen.add(c["exit"])
    res = []
    for c in picked:
        key = f"IBS<{c['thr']:.2f}, exit {c['exit']}, {'above 200d' if c['trend'] else 'no filter'}"
        oo = [v for d, v in c["S"].items() if d >= OOS0]
        all_tr = [(d, hd, r) for s in MAIN for d, hd, r in c["T"][s] if d >= OOS0]
        hold = float(np.mean([hd for _, hd, _ in all_tr])); mean_tr = float(np.mean([r for _, _, r in all_tr])) - 2
        yrs = (np.datetime64("2026-12-14") - np.datetime64(OOS0)).astype(int) / 365.25
        sec = daily({s: trades(A[s], c["thr"], c["exit"], c["trend"]) for s in SECT})
        r = {"key": key, "in_sample": c["is"], "oos": st(oo, 2), "oos_4bp": st(oo, 4), "oos_gross": st(oo, 0),
             "oos_per_etf_net_bp": {s: round(float(np.mean([x for d, _, x in c["T"][s] if d >= OOS0])) - 2, 2) for s in MAIN},
             "oos_sectors_4bp": st([v for d, v in sec.items() if d >= OOS0], 4),
             "oos_trades": len(all_tr), "trades_per_etf_per_year": round(len(all_tr) / 3 / yrs, 1), "avg_hold_sessions": round(hold, 2),
             "net_bp_per_trade": round(mean_tr, 2), "net_bp_per_session_held": round(mean_tr / hold, 2),
             "pct_per_year_per_etf_slot": round(mean_tr * len(all_tr) / 3 / yrs / 100, 2),
             "worst_trade_bp": round(min(x for _, _, x in all_tr), 0),
             f"dsr_n{N_TRIALS}": round(dsr([v - 2 for v in oo], N_TRIALS), 3),
             "by_year_net_bp": {str(y): round(float(np.mean([v for d, v in c["S"].items() if d[:4] == str(y)] or [np.nan])) - 2, 1) for y in range(2018, 2027)}}
        res.append(r)
    adj = holm({r["key"]: p_one(r["oos"].get("t", 0)) for r in res})
    for r in res:
        r["holm_p"] = round(adj[r["key"]], 4)
        r["confirmed"] = bool(r["oos"]["mean_bp"] > 0 and r["holm_p"] < 0.05 and sum(v > 0 for v in r["oos_per_etf_net_bp"].values()) >= 2
                              and r["oos_sectors_4bp"].get("mean_bp", -1) > 0 and r["oos_4bp"]["mean_bp"] > 0)
    out = {"in_sample_ranked": [(f"IBS<{c['thr']:.2f} {c['exit']} {'trend' if c['trend'] else 'all'}", c["is"].get("n"), c["is"].get("mean_bp"), c["is"].get("t")) for c in sorted(cands, key=lambda c: -c["is"].get("t", -9))],
           "picked": res}
    (OUT / "program15.json").write_text(json.dumps(out, indent=1))
    for x in out["in_sample_ranked"][:12]:
        print("IS", x)
    for r in res:
        print(json.dumps(r))


if __name__ == "__main__":
    sys.exit(main())
