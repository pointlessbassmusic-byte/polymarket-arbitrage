"""Program 17 (DT-19): the confirmed weak-close rule on other instruments. See PROGRAM-17.md."""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, p_one, holm, dsr
from experimental.daytrader.program3_fetch import D

THR, EXIT_IBS, MAXH, N_TRIALS = 0.30, 0.5, 5, 1119
GROUPS = {
    "DT-19a leveraged": (["UPRO", "TQQQ", "TNA"], 4),
    "DT-19b international": ("EFA EEM EWJ EWZ FXI EWG EWU EWC EWA INDA EWT EWY VGK MCHI".split(), 4),
    "DT-19c bonds": ("TLT IEF LQD HYG TIP AGG EMB MUB".split(), 4),
    "DT-19d commodities": ("GLD SLV USO UNG DBC GDX XME XOP".split(), 4),
    "DT-19f us funds": ("DIA MDY VTI RSP SMH XBI IBB KRE XRT XHB IYR ITB ARKK XLC XLRE".split(), 4),
}
SIG = {"UPRO": "SPY", "TQQQ": "QQQ", "TNA": "IWM"}


def ibs_of(a):
    h, l, c = a[:, 2], a[:, 3], a[:, 4]
    return np.where(h > l, (c - l) / np.where(h > l, h - l, 1), np.nan)


def trades(a, sig=None, ok=None):
    """[(entry date, sessions held, log return bp)]; a = split-adjusted rows, sig = rows giving the signal."""
    if sig is not None:
        common = np.intersect1d(a[:, 0], sig[:, 0])
        a, sig = a[np.isin(a[:, 0], common)], sig[np.isin(sig[:, 0], common)]
    s = ibs_of(a if sig is None else sig)
    c, d = a[:, 4], a[:, 0].astype(int)
    out, i, n = [], 0, len(a)
    while i < n - MAXH - 1:
        if s[i] == s[i] and s[i] < THR and (ok is None or d[i] in ok):
            j = i + MAXH
            for k in range(i + 1, i + MAXH + 1):
                if s[k] > EXIT_IBS:
                    j = k
                    break
            out.append((int(d[i]), j - i, 1e4 * float(np.log(c[j] / c[i]))))
            i = j
        else:
            i += 1
    return out


def daily(T):
    by = {}
    for tr in T.values():
        for d, _, r in tr:
            by.setdefault(d, []).append(r)
    return {d: float(np.mean(v)) for d, v in sorted(by.items())}


def score(T, cost, by_year=False):
    S = daily(T)
    x = np.array(list(S.values())) - cost
    allr = [(d, h, r) for tr in T.values() for d, h, r in tr]
    per = {s: round(float(np.mean([r for _, _, r in tr])) - cost, 2) for s, tr in T.items() if len(tr) >= 20}
    yrs = {str(y): round(float(np.mean([v for d, v in S.items() if d // 10000 == y] or [np.nan])) - cost, 1) for y in range(2020, 2027)}
    r = {"n_days": int(len(x)), "n_trades": len(allr), "net_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2),
         "gross_bp": round(float(x.mean()) + cost, 2), "net_bp_double_cost": round(float(x.mean()) - cost, 2),
         "hit": round(float((x > 0).mean()), 3), "avg_hold": round(float(np.mean([h for _, h, _ in allr])), 2),
         "worst_trade_bp": round(min(r for _, _, r in allr), 0), "by_year_net_bp": yrs,
         f"dsr_n{N_TRIALS}": round(dsr(list(x), N_TRIALS), 3)}
    if by_year:
        r["breadth"] = f"{sum(v > 0 for v in yrs.values())}/{len(yrs)} years"
        r["breadth_ok"] = bool(sum(v > 0 for v in yrs.values()) > len(yrs) / 2)
    else:
        r["per_symbol_net_bp"] = per
        r["breadth"] = f"{sum(v > 0 for v in per.values())}/{len(per)} symbols"
        r["breadth_ok"] = bool(sum(v > 0 for v in per.values()) > len(per) / 2)
    return r


def top100(daily_all, etf):
    """{sym: set(dates eligible)}: top 100 by median dollar volume of the prior 60 sessions, raw prices."""
    syms = [s for s, v in daily_all.items() if s not in etf and "raw" in v and "split" in v
            and len(v["raw"]) == len(v["split"]) and len(v["raw"]) > 70]
    days = sorted({int(d) for d in daily_all["SPY"]["raw"][:, 0]})
    di = {d: i for i, d in enumerate(days)}
    M = np.full((len(days), len(syms)), np.nan, dtype=np.float32)
    for j, s in enumerate(syms):
        r = daily_all[s]["raw"]
        idx = np.array([di.get(int(d), -1) for d in r[:, 0]])
        M[idx[idx >= 0], j] = (r[:, 4] * r[:, 5])[idx >= 0]
    el = {}
    for t in range(60, len(days)):
        w = M[t - 60:t]
        med = np.where(np.isnan(w).sum(0) <= 5, np.nanmedian(w, 0), -1)
        for j in np.argsort(-med)[:100]:
            el.setdefault(syms[j], set()).add(days[t])
    return el


def main():
    A = {}
    for f in sorted((D / "daily").glob("g*.pkl")):
        A.update(pickle.load(open(f, "rb")))
    etf = set(json.load(open(D / "universe.json"))["etf"])
    res = {}
    for name, (syms, cost) in GROUPS.items():
        miss = [s for s in syms if s not in A or "split" not in A[s]]
        T = {s: trades(A[s]["split"], A[SIG[s]]["split"] if s in SIG else None) for s in syms if s not in miss}
        res[name] = score(T, cost)
        res[name]["missing"] = miss
        if name.startswith("DT-19a"):
            U = {SIG[s]: trades(A[SIG[s]]["split"]) for s in syms}
            res[name]["unlevered_same_rule_2bp"] = score(U, 2)
    el = top100(A, etf)
    T = {s: trades(A[s]["split"], ok=ok) for s, ok in el.items()}
    T = {s: tr for s, tr in T.items() if tr}
    res["DT-19e large stocks"] = score(T, 10, by_year=True)
    res["DT-19e large stocks"]["symbols_traded"] = len(T)
    adj = holm({k: p_one(v["t"]) for k, v in res.items()})
    for k, v in res.items():
        v["holm_p"] = round(adj[k], 4)
        good = v["net_bp"] > 0 and v["n_days"] >= 200 and v["net_bp_double_cost"] > 0 and v["breadth_ok"]
        v["verdict"] = ("supported" if good and v["holm_p"] < 0.05 else
                        "inconclusive" if v["net_bp"] > 0 and p_one(v["t"]) < 0.05 else "not supported")
    (OUT / "program17.json").write_text(json.dumps(dict(sorted(res.items())), indent=1))
    for k, v in sorted(res.items()):
        print(k, json.dumps({a: b for a, b in v.items() if a != "per_symbol_net_bp"}))
        if "per_symbol_net_bp" in v:
            print("   ", v["per_symbol_net_bp"])


if __name__ == "__main__":
    sys.exit(main())
