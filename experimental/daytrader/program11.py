"""Program 11 (DT-13): open exploration across US stocks with shorts. See PROGRAM-11.md."""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import HERE, OUT, nw_t, p_one, holm, dsr
from experimental.daytrader.program4 import nasdaq_listed
from experimental.daytrader.program5 import roll_sum, IS0, OOS0, LOOK, MIN_PX, MIN_DV, CLIP

D = HERE / "data" / "p3"
COST, COST_HI, N_TRIALS = 10.0, 20.0, 332
SEEN = {"R1", "ID20", "ON20", "GAP"}


def load():
    uni = json.load(open(D / "universe.json"))
    etf = set(uni["etf"])
    daily = {}
    for f in sorted((D / "daily").glob("g*.pkl")):
        daily.update(pickle.load(open(f, "rb")))
    syms = [s for s, v in daily.items() if s not in etf and "raw" in v and "split" in v
            and len(v["raw"]) == len(v["split"]) and len(v["raw"]) > LOOK + 1]
    cnt = {}
    for s in syms:
        for d in daily[s]["raw"][:, 0].astype(int):
            cnt[d] = cnt.get(d, 0) + 1
    days = sorted(d for d, n in cnt.items() if n >= 1000)
    di = {d: i for i, d in enumerate(days)}
    T, N = len(days), len(syms)
    M = {k: np.full((T, N), np.nan) for k in ("o", "h", "l", "c", "v", "px", "dv")}
    for j, s in enumerate(syms):
        r, a = daily[s]["raw"], daily[s]["split"]
        idx = np.array([di.get(int(d), -1) for d in r[:, 0]])
        ok = idx >= 0
        for k, col in (("o", 1), ("h", 2), ("l", 3), ("c", 4), ("v", 5)):
            M[k][idx[ok], j] = a[ok, col]
        M["px"][idx[ok], j] = r[ok, 4]; M["dv"][idx[ok], j] = r[ok, 4] * r[ok, 5]
    return np.array(days), syms, M


def lag(x, n=1):
    out = np.full_like(x, np.nan)
    out[n:] = x[:-n]
    return out


def lead(x, n=1):
    out = np.full_like(x, np.nan)
    out[:-n] = x[n:]
    return out


def build(M):
    o, h, l, c, v = M["o"], M["h"], M["l"], M["c"], M["v"]
    with np.errstate(invalid="ignore", divide="ignore"):
        Dl = np.log(c / o); Nl = np.log(o / lag(c))
        bad = (np.abs(Dl) > CLIP) | (np.abs(Nl) > CLIP)
        Dl[bad] = np.nan; Nl[bad] = np.nan
        c1 = lag(c)
        hi20 = lag(h)
        for k in range(2, 21):
            hi20 = np.maximum(hi20, lag(h, k))
        S = {"R1": np.log(c1 / lag(c, 2)), "R5": np.log(c1 / lag(c, 6)), "R20": np.log(c1 / lag(c, 21)),
             "D1": lag(Dl), "N1": lag(Nl), "ID20": roll_sum(Dl, 20), "ON20": roll_sum(Nl, 20),
             "RVOL1": lag(v) / (roll_sum(lag(v), 20) / 20), "RNG1": lag((h - l) / c),
             "IBS1": lag((c - l) / np.where(h > l, h - l, np.nan)), "HI20": c1 / hi20 - 1, "GAP": Nl.copy()}
    adv = roll_sum(M["dv"], LOOK) / LOOK
    elig = (lag(M["px"]) > MIN_PX) & (adv >= MIN_DV) & ~np.isnan(S["ID20"]) & ~np.isnan(S["ON20"]) & ~np.isnan(Dl) & ~np.isnan(Nl)
    L = {"DAY": Dl, "O2O1": Dl + lead(Nl), "O2O2": Dl + lead(Nl) + lead(Dl) + lead(Nl, 2),
         "NIGHT": Nl, "C2C1": Nl + Dl, "C2C2": Nl + Dl + lead(Nl) + lead(Dl)}
    return S, L, elig


OPEN_LEGS, CLOSE_LEGS = ("DAY", "O2O1", "O2O2"), ("NIGHT", "C2C1", "C2C2")


def extremes(sig, ret, elig, mask=None):
    """Per day: mean leg return (bp) of the bottom and top signal deciles."""
    T = sig.shape[0]
    out = np.full((T, 2), np.nan)
    for t in range(T):
        e = elig[t] & ~np.isnan(sig[t]) & ~np.isnan(ret[t])
        if mask is not None:
            e &= mask
        idx = np.where(e)[0]
        if len(idx) < 100:
            continue
        o = idx[np.argsort(sig[t, idx], kind="stable")]
        k = len(o) // 10
        out[t] = (1e4 * ret[t, o[:k]].mean(), 1e4 * ret[t, o[-k:]].mean())
    return out


def st(x):
    x = x[~np.isnan(x)]
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2),
            "hit": round(float((x > 0).mean()), 3), "worst_bp": round(float(x.min()), 1), "sd_bp": round(float(x.std()), 1)}


def main():
    days, syms, M = load()
    S, L, elig = build(M)
    ins = (days >= IS0) & (days < OOS0); oos = days >= OOS0
    cands, series = [], {}
    for sname, sig in S.items():
        for leg in OPEN_LEGS + CLOSE_LEGS:
            if sname == "GAP" and leg in CLOSE_LEGS:
                continue
            ex = extremes(sig, L[leg], elig)
            for di_, dec in ((0, "bottom"), (1, "top")):
                for side in (1, -1):
                    key = f"{'long' if side > 0 else 'short'} {dec} {sname} / {leg}"
                    net = side * ex[:, di_] - COST
                    series[key] = (sname, leg, di_, side)
                    s = st(net[ins])
                    cands.append({"key": key, "signal": sname, "leg": leg, "is": s, "is_gross_bp": round(s.get("mean_bp", 0) + COST, 2)})
    assert len(cands) == 276, len(cands)
    ok = sorted([c for c in cands if c["is"].get("mean_bp", -1) > 0 and c["is"].get("t", 0) >= 3], key=lambda c: -c["is"]["t"])
    picked, per = [], {}
    for c in ok:
        if per.get(c["signal"], 0) < 2 and len(picked) < 5:
            picked.append(c); per[c["signal"]] = per.get(c["signal"], 0) + 1
    nas = nasdaq_listed()
    isn = np.array([s in nas for s in syms])
    res = []
    for c in picked:
        sname, leg, di_, side = series[c["key"]]
        ex = extremes(S[sname], L[leg], elig)
        g = side * ex[:, di_]
        r = {"key": c["key"], "seen_before": sname in SEEN, "close_entry": leg in CLOSE_LEGS, "in_sample": c["is"],
             "oos": st(g[oos] - COST), "oos_gross": st(g[oos]), "oos_20bp": st(g[oos] - COST_HI),
             "oos_nasdaq": st(side * extremes(S[sname], L[leg], elig, isn)[oos, di_] - COST),
             "oos_other": st(side * extremes(S[sname], L[leg], elig, ~isn)[oos, di_] - COST),
             "by_year_net_bp": {str(y): round(float(np.nanmean(g[(days // 10000) == y]) - COST), 1) for y in range(2020, 2027)}}
        x = (g[oos] - COST); x = x[~np.isnan(x)]
        r["dsr_n332"] = round(dsr(list(x), N_TRIALS), 3)
        res.append(r)
    adj = holm({r["key"]: p_one(r["oos"].get("t", 0)) for r in res}) if res else {}
    for r in res:
        m = lambda q: q.get("mean_bp", -1)
        r["holm_p"] = round(adj[r["key"]], 4)
        r["confirmed"] = bool(m(r["oos"]) > 0 and r["holm_p"] < 0.05 and m(r["oos_nasdaq"]) > 0 and m(r["oos_other"]) > 0 and m(r["oos_20bp"]) > 0)
    out = {"candidates": 276, "in_sample_passing_t3": len(ok), "in_sample_top20": [(c["key"], c["is"].get("mean_bp"), c["is"].get("t")) for c in ok[:20]],
           "picked": res, "all_in_sample": [(c["key"], c["is"].get("mean_bp"), c["is"].get("t")) for c in cands]}
    (OUT / "program11.json").write_text(json.dumps(out, indent=1))
    print("in-sample passing:", len(ok))
    for k, m_, t in out["in_sample_top20"]:
        print("  IS", k, m_, t)
    for r in res:
        print(json.dumps({k: v for k, v in r.items()}))


if __name__ == "__main__":
    sys.exit(main())
