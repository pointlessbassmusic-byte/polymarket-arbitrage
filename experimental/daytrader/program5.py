"""Program 5 (DT-7a/b): persistence of each stock's day leg and night leg. See PROGRAM-5.md."""
import json
import pickle
import sys

import numpy as np

from experimental.daytrader.program1 import HERE, OUT, nw_t, p_one, holm, dsr
from experimental.daytrader.program4 import nasdaq_listed

D = HERE / "data" / "p3"
COST, COST_HI = 10.0, 20.0
IS0, OOS0 = 20200803, 20240102
LOOK, MIN_PX, MIN_DV, CLIP = 20, 5.0, 20e6, 0.5


def matrices():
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
    o = np.full((T, N), np.nan); c = o.copy(); px = o.copy(); dv = o.copy()
    for j, s in enumerate(syms):
        r, a = daily[s]["raw"], daily[s]["split"]
        idx = np.array([di.get(int(d), -1) for d in r[:, 0]])
        ok = idx >= 0
        o[idx[ok], j] = a[ok, 1]; c[idx[ok], j] = a[ok, 4]
        px[idx[ok], j] = r[ok, 4]; dv[idx[ok], j] = r[ok, 4] * r[ok, 5]
    return np.array(days), syms, o, c, px, dv


def roll_sum(x, n):
    """Sum of the n rows ending at t-1 (NaN if any missing)."""
    cs = np.cumsum(np.where(np.isnan(x), 0, x), axis=0)
    bad = np.cumsum(np.isnan(x), axis=0)
    out = np.full_like(x, np.nan)
    s = cs[n - 1:-1] - np.r_[np.zeros((1, x.shape[1])), cs[:-n]][: len(cs) - n]
    b = bad[n - 1:-1] - np.r_[np.zeros((1, x.shape[1])), bad[:-n]][: len(cs) - n]
    out[n:] = np.where(b == 0, s, np.nan)
    return out


def build(o, c, px, dv):
    with np.errstate(invalid="ignore", divide="ignore"):
        Dl = np.log(c / o)
        Nl = np.full_like(o, np.nan); Nl[1:] = np.log(o[1:] / c[:-1])
    bad = (np.abs(Dl) > CLIP) | (np.abs(Nl) > CLIP)
    Dl[bad] = np.nan; Nl[bad] = np.nan
    ID, ON = roll_sum(Dl, LOOK), roll_sum(Nl, LOOK)
    adv = roll_sum(dv, LOOK) / LOOK
    ppx = np.full_like(px, np.nan); ppx[1:] = px[:-1]
    elig = (ppx > MIN_PX) & (adv >= MIN_DV) & ~np.isnan(ID) & ~np.isnan(ON) & ~np.isnan(Dl) & ~np.isnan(Nl)
    return Dl, Nl, ID, ON, elig


def decile_series(sig, leg, elig, mask=None):
    """Per day: mean leg return (bp) in each signal decile, the universe mean, names in top decile, top set."""
    T = sig.shape[0]
    dec = np.full((T, 10), np.nan); uni = np.full(T, np.nan); n_top = np.zeros(T); tops = [None] * T
    for t in range(T):
        e = elig[t] if mask is None else elig[t] & mask
        idx = np.where(e)[0]
        if len(idx) < 100:
            continue
        order = idx[np.argsort(sig[t, idx], kind="stable")]
        parts = np.array_split(order, 10)
        dec[t] = [1e4 * leg[t, p].mean() for p in parts]
        uni[t] = 1e4 * leg[t, idx].mean()
        n_top[t] = len(parts[-1]); tops[t] = set(parts[-1].tolist())
    return dec, uni, n_top, tops


def stats(x, cost=0.0):
    x = np.asarray(x, float); x = x[~np.isnan(x)] - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(nw_t(list(x)), 2),
            "hit": round(float((x > 0).mean()), 3), "worst_bp": round(float(x.min()), 1),
            "sd_bp": round(float(x.std()), 1)}


def claim(name, sig, leg, elig, days, isn):
    dec, uni, n_top, tops = decile_series(sig, leg, elig)
    ins = (days >= IS0) & (days < OOS0); oos = days >= OOS0
    top = dec[:, 9]
    o_net = top[oos] - COST
    res = {
        "oos": stats(top[oos], COST), "oos_gross": stats(top[oos]), "oos_20bp": stats(top[oos], COST_HI),
        "in_sample": stats(top[ins], COST), "in_sample_gross": stats(top[ins]),
        "oos_excess_over_universe": stats(top[oos] - uni[oos]),
        "oos_universe_leg_gross": stats(uni[oos]),
        "oos_nasdaq": stats(decile_series(sig, leg, elig, isn)[0][oos, 9], COST),
        "oos_other": stats(decile_series(sig, leg, elig, ~isn)[0][oos, 9], COST),
        "dsr_n40": round(dsr(list(o_net[~np.isnan(o_net)]), 40), 3),
        "deciles_oos_gross_bp": [round(float(np.nanmean(dec[oos, k])), 2) for k in range(10)],
        "deciles_is_gross_bp": [round(float(np.nanmean(dec[ins, k])), 2) for k in range(10)],
        "mean_names_top": round(float(n_top[oos].mean()), 1),
        "by_year_net_bp": {str(y): round(float(np.nanmean(top[(days // 10000) == y]) - COST), 2)
                           for y in sorted(set((days[days >= IS0] // 10000).tolist()))},
    }
    tv = [len(tops[t] - tops[t - 1]) / max(len(tops[t]), 1) for t in range(1, len(tops)) if tops[t] and tops[t - 1] and days[t] >= OOS0]
    res["top_decile_daily_turnover"] = round(float(np.mean(tv)), 3)
    return res


def cross(sig, leg, elig, days):
    dec = decile_series(sig, leg, elig)[0]
    oos = days >= OOS0
    return [round(float(np.nanmean(dec[oos, k])), 2) for k in range(10)]


def main():
    days, syms, o, c, px, dv = matrices()
    Dl, Nl, ID, ON, elig = build(o, c, px, dv)
    nas = nasdaq_listed()
    isn = np.array([s in nas for s in syms])
    out = {"days": [int(days[0]), int(days[-1])], "symbols": len(syms),
           "DT-7a": claim("DT-7a", ID, Dl, elig, days, isn),
           "DT-7b": claim("DT-7b", ON, Nl, elig, days, isn),
           "cross_oos_gross_bp": {"day_leg_by_ON20": cross(ON, Dl, elig, days),
                                  "night_leg_by_ID20": cross(ID, Nl, elig, days)}}
    ps = {k: p_one(out[k]["oos"]["t"]) for k in ("DT-7a", "DT-7b")}
    adj = holm(ps)
    out["verdicts"] = {}
    for k in ("DT-7a", "DT-7b"):
        r = out[k]
        checks = [bool(x) for x in (r["oos"]["mean_bp"] > 0 and adj[k] < 0.05, r["in_sample"]["mean_bp"] > 0,
                  r["oos_excess_over_universe"]["mean_bp"] > 0 and r["oos_excess_over_universe"]["t"] >= 2,
                  r["oos_nasdaq"]["mean_bp"] > 0 and r["oos_other"]["mean_bp"] > 0, r["dsr_n40"] >= 0.95)]
        v = "supported" if all(checks) else ("not_supported" if r["oos"]["mean_bp"] <= 0 or r["oos"]["t"] < 1 else "inconclusive")
        out["verdicts"][k] = {"verdict": v, "holm_p": round(adj[k], 4), "checks": checks}
    (OUT / "program5.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
