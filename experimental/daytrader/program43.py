"""Program 43 (DT-43): quiet 8% falls in non-index stocks, Mandel's T-1128. See PROGRAM-43.md.

  python3 -m experimental.daytrader.program43 /path/to/mandel/archive/data
"""
import gzip
import json
import math
import pickle
import sys
from pathlib import Path

import numpy as np

from experimental.daytrader.program1 import OUT
from experimental.daytrader.program3_fetch import D

N_TRIALS = 1350


def members(arch):
    """day (yyyymmdd) -> set of index members, by undoing dated changes from the archived member list."""
    rd = lambda f: [json.loads(x)["value"] for x in gzip.open(Path(arch) / f, "rt")]
    now = {r["symbol"].replace("-", ".") for r in rd("wikipedia-sp500-constituents.jsonl.gz")}
    ch = sorted(((int(r["effective_date"].replace("-", "")), (r.get("added_ticker") or "").replace("-", "."), (r.get("removed_ticker") or "").replace("-", "."))
                 for r in rd("wikipedia-sp500-changes.jsonl.gz")), reverse=True)

    def at(day):
        s = set(now)
        for eff, add, rem in ch:
            if eff <= day:
                break
            s.discard(add)
            if rem:
                s.add(rem)
        return s
    return at, sorted({c[0] for c in ch})


def panel(arch):
    etf = set(json.load(open(D / "universe.json"))["etf"])
    A = {}
    for f in (D / "daily").glob("g*.pkl"):
        A.update(pickle.load(open(f, "rb")))
    sess = A["SPY"]["split"][:, 0].astype(int); T = len(sess)
    names, cols = [], {k: [] for k in ("C", "O", "E", "V")}; last = {}
    for s, v in A.items():
        if s in etf or "raw" not in v or "split" not in v or len(v["raw"]) != len(v["split"]) or len(v["raw"]) < 62:
            continue
        r, a = v["raw"], v["split"]; dv = r[:, 4] * r[:, 5]
        if dv.max() < 5e6:
            continue
        W = np.lib.stride_tricks.sliding_window_view
        md = np.full(len(a), np.nan); md[60:] = np.median(W(dv, 60), 1)[:-1]
        mv = np.full(len(a), np.nan); mv[60:] = np.median(W(a[:, 5], 60), 1)[:-1]
        el = (r[:, 4] >= 5) & (md >= 5e6)
        if not el.any():
            continue
        p = np.searchsorted(sess, a[:, 0].astype(int)); p = np.minimum(p, T - 1); ok = sess[p] == a[:, 0]
        new = {k: np.full(T, np.nan) for k in ("C", "O", "V")}; e = np.zeros(T, bool)
        new["C"][p[ok]] = a[ok, 4]; new["O"][p[ok]] = np.where(a[ok, 1] > 0, a[ok, 1], np.nan); new["V"][p[ok]] = (a[:, 5] / np.where(mv > 0, mv, np.nan))[ok]; e[p[ok]] = el[ok]
        names.append(s); last[s] = int(a[-1, 0])
        for k in new:
            cols[k].append(new[k])
        cols["E"].append(e)
    P = {k: np.array(v).T for k, v in cols.items()}
    at, eff = members(arch); idx = np.zeros_like(P["E"]); cur, key = None, None
    for i, d in enumerate(sess):
        k = np.searchsorted(eff, d, side="right")
        if k != key:
            m = at(int(d)); cur = np.array([n in m for n in names]); key = k
        idx[i] = cur
    P["M"] = P["E"] & ~idx
    P.update(D=sess, names=names, last=last, index_seen=idx)
    return P


def clustered(v, k):
    v = np.asarray(v, float)
    if v.size < 8:
        return {"n": int(v.size)}
    _, c = np.unique(np.asarray(k), return_inverse=True); g = np.bincount(c, v - v.mean())
    return {"n": int(v.size), "days": int(c.max() + 1), "mean_pct": round(100 * float(v.mean()), 3), "t": float(v.mean() / math.sqrt(g @ g) * v.size),
            "median_pct": round(100 * float(np.median(v)), 3), "won": round(float((v > 0).mean()), 3), "worst_pct": round(100 * float(v.min()), 1)}


def main():
    P = panel(sys.argv[1]); C, O, V, M, D_ = P["C"], P["O"], P["V"], P["M"], P["D"]
    rows, busy = [], {}
    for i in range(61, len(D_) - 5):
        r = C[i] / C[i - 1] - 1
        m = M[i] & np.isfinite(r) & np.isfinite(O[i + 1])
        if m.sum() < 200:
            continue
        ev = m & (r - r[m].mean() <= -0.08) & np.isfinite(V[i])
        px = C[i + 1].copy()
        for q in range(i + 2, i + 6):
            px = np.where(np.isfinite(C[q]), C[q], px)
        f = px / O[i + 1] - 1; base = float(np.nanmean(f[m]))
        for j in np.flatnonzero(ev):
            if busy.get(j, -1) >= i or not np.isfinite(f[j]):
                continue
            busy[j] = i + 5; rows.append((int(D_[i]), float(f[j] - base - 0.004), bool(V[i, j] < 2), P["names"][j]))
    q = [r for r in rows if r[2]]; h = [r for r in rows if not r[2]]
    s = lambda x: clustered([r[1] for r in x], [r[0] for r in x])
    ds = sorted({r[0] for r in q}); mid = ds[len(ds) // 2]
    elig = [n for n, e in zip(P["names"], M.any(0)) if e]; gone = {n for n in elig if P["last"][n] < 20261201}
    out = {"first_event": ds[0], "last_event": ds[-1], "quiet": s(q), "halves": [s([r for r in q if r[0] < mid]), s([r for r in q if r[0] >= mid])], "split_at": mid,
           "without_2020": s([r for r in q if r[0] // 10000 != 2020]), "heavy_volume": s(h),
           "quiet_by_year_mean_pct": {str(y): round(100 * float(np.mean([r[1] for r in q if r[0] // 10000 == y])), 2) for y in sorted({r[0] // 10000 for r in q})},
           "eligible_stocks": len(elig), "of_which_stopped_trading": len(gone), "quiet_events_in_stopped": sum(r[3] in gone for r in q),
           "index_members_matched_per_day_mean": round(float(P["index_seen"].sum(1).mean()), 1), "eligible_per_day_mean": round(float(M[61:].sum(1).mean()), 0)}
    a = out["quiet"]
    out["checks"] = {"mean>=0.5%": a["mean_pct"] >= 0.5, "t>=2.5": a["t"] >= 2.5, "both_halves>0": all(x["mean_pct"] > 0 for x in out["halves"]), "without_2020>0": out["without_2020"]["mean_pct"] > 0, "n>=1000": a["n"] >= 1000}
    out["verdict"] = "supported" if all(out["checks"].values()) else "not supported"
    (OUT / "program43.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
