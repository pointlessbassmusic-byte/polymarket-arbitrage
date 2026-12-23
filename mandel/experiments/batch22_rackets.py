"""
Batch 22, 2026-12-22: T-992, in-play underdog and favourite-dip entries in tennis and table tennis at obtainable prices.

A trigger is read on one stored minute and bought at the ask stored for the next. Both sides of a match are looked at in
the same way. One entry a match and cell, held to settlement. The first period selects, the second is opened only for
the cells it selected.
"""

from __future__ import annotations

import math
from collections import defaultdict

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch7_cal import holm
from mandel.experiments.batch16_discovery import _need

BUNDLE = "pmus-rackets-minute-2026-12-22"
SPLIT = "2026-11-11"
SPORTS = {"tennis": dict(wait=20, back=10), "table-tennis": dict(wait=5, back=5)}
CELLS = ("U1", "U2", "F1", "F2", "D3", "D6", "H", "UL", "UB", "PF", "PD")
FEE, FEE_APP, MAX_SPREAD, MOVED, MIN_N, T_FIT, KEEP = 0.0695, 0.11, 0.03, 0.05, 300, 2.0, 4
EPS = 1e-9


def quotes(q: list) -> dict:
    """{minute stamp: (ask of the long side, ask of the short side)} where both exist and the book is not crossed."""
    return {int(t): (float(a), float(b)) for t, a, b in q if a and b and 0 < a < 1 and 0 < b < 1 and a + b >= 1 - EPS}


def signals(ask: float, mid: float, hi: float, lo: float, before) -> list:
    """The cells one side satisfies on one minute. hi and lo are its highest and lowest mid over the look-back."""
    out, down, up = [], hi - mid, mid - lo
    for c, a, b in (("U1", 0.10, 0.25), ("U2", 0.25, 0.40), ("F1", 0.60, 0.75), ("F2", 0.75, 0.90)):
        if a - EPS <= ask < b - EPS or (c in ("U2", "F2") and abs(ask - b) < EPS):
            out.append(c)
    if 0.60 - EPS <= ask <= 0.88 + EPS:
        if 0.03 - EPS <= down < 0.06 - EPS:
            out.append("D3")
        if 0.06 - EPS <= down <= 0.15 + EPS:
            out.append("D6")
        if down <= 0.01 + EPS and up >= 0.05 - EPS:
            out.append("H")
    if 0.12 - EPS <= ask <= 0.40 + EPS:
        if up <= 0.01 + EPS and down >= 0.05 - EPS:
            out.append("UL")
        if up >= 0.03 - EPS and down >= 0.05 - EPS:
            out.append("UB")
    if before is not None and before >= 0.65 - EPS and 0.25 - EPS <= ask <= 0.45 + EPS:
        out.append("PF")
    if before is not None and before <= 0.35 + EPS and 0.55 - EPS <= ask <= 0.75 + EPS:
        out.append("PD")
    return out


def entries(row: dict, tag: str) -> dict:
    """{cell: entry} for one match: the first trigger whose next minute can be bought."""
    cfg, q, t0 = SPORTS[tag], quotes(row["q"]), row["t0"]
    won = {"1": 1.0, "0": 0.0}.get(str(row["px"]))
    if won is None or not q:
        return {}
    pre = [t for t in q if t + 60 <= t0]
    b = q[max(pre)] if pre else None
    out, lo0, hi0 = {}, 9.0, -9.0
    for t in sorted(q):
        if t0 <= t < t0 + 60 * cfg["wait"]:
            m0 = (q[t][0] + 1 - q[t][1]) / 2
            lo0, hi0 = min(lo0, m0), max(hi0, m0)
        if t < t0 + 60 * cfg["wait"]:
            continue
        n_t = t + 60
        n = q.get(n_t)
        m0 = (q[t][0] + 1 - q[t][1]) / 2
        lo0, hi0 = min(lo0, m0), max(hi0, m0)
        back = [q[u] for u in range(t - 60 * cfg["back"], t + 1, 60) if u in q and q[u][0] + q[u][1] - 1 <= MAX_SPREAD + EPS]
        if n is None or n[0] + n[1] - 1 > MAX_SPREAD + EPS or len(back) < cfg["back"] or back[-1] is not q[t] or hi0 - lo0 < MOVED - EPS:
            continue
        for s in (0, 1):
            mids = [(x[s] + 1 - x[1 - s]) / 2 for x in back]
            before = None if b is None else (b[s] + 1 - b[1 - s]) / 2
            for c in signals(q[t][s], mids[-1], max(mids), min(mids), before):
                p = n[s]
                if c not in out and 0.05 <= p <= 0.95:
                    w = won if s == 0 else 1 - won
                    out[c] = dict(p=p, win=w, t=n_t, side=s, hour=t0 // 3600, day=t0 // 86400, r=w - p - FEE * p * (1 - p), r_app=w - p - FEE_APP * p * (1 - p))
    return out


def stat(v: list) -> dict:
    n = len(v)
    if n < 2:
        return {"n": n}
    m = sum(x["r"] for x in v) / n

    def se_by(key: str) -> tuple:
        cl = defaultdict(float)
        for x in v:
            cl[x[key]] += x["r"] - m
        G = len(cl)
        return math.sqrt(sum(e * e for e in cl.values()) * G / max(1, G - 1)) / n, G
    (sh, G), (sd, days) = se_by("hour"), se_by("day")
    se = max(sh, sd)                                                   # the harder of the two clusterings decides
    t = m / se if se else 0.0
    return {"n": n, "hours": G, "days": days, "price": round(sum(x["p"] for x in v) / n, 4), "won": round(sum(x["win"] for x in v) / n, 4), "mean_c": round(100 * m, 3),
            "se_c": round(100 * se, 3), "t": t, "p_one": 0.5 * math.erfc(t / math.sqrt(2)), "mean_c_app_fee": round(100 * sum(x["r_app"] for x in v) / n, 3)}


def table(rows: list) -> dict:
    by = defaultdict(list)
    for r in rows:
        for c, e in entries(r, r["tag"]).items():
            by[(r["tag"], c)].append(e)
    return {f"{s} {c}": stat(by[(s, c)]) for s in SPORTS for c in CELLS}


def evaluate(rows: list) -> dict:
    seen, uniq = set(), []
    for r in rows:
        if r["slug"] not in seen:
            seen.add(r["slug"])
            uniq.append(r)
    fit = [r for r in uniq if r["day"] < SPLIT]
    T = table(fit)
    ok = sorted((k for k, s in T.items() if s["n"] >= MIN_N and s["mean_c"] > 0 and s["t"] >= T_FIT), key=lambda k: -T[k]["t"])[:KEEP]
    out = {"matches": len(uniq), "matches_first": len(fit), "void_or_unsettled": sum(str(r["px"]) not in ("0", "1") for r in uniq), "first": T, "selected": ok, "second": {}, "passed": []}
    out["differences_c"] = {f"{s} {a} minus {b}": round(T[f"{s} {a}"]["mean_c"] - T[f"{s} {b}"]["mean_c"], 3) for s in SPORTS for a, b in (("D3", "H"), ("D6", "H"), ("U2", "F1"))
                            if T[f"{s} {a}"]["n"] > 1 and T[f"{s} {b}"]["n"] > 1}
    if ok:
        S = table([r for r in uniq if r["day"] >= SPLIT])
        ps = holm([S[k].get("p_one", 1.0) for k in ok])
        out["second"] = {k: {**S[k], "holm_p": p} for k, p in zip(ok, ps)}
        out["passed"] = [k for k, p in zip(ok, ps) if S[k].get("mean_c", 0) > 0 and p < 0.05]
    return out


def b22_rackets_inplay_entries(archive):
    if _need(archive, [BUNDLE]):
        return _out({"missing": [BUNDLE]}, 0, "inconclusive", f"not archived: {BUNDLE} (rule 9)")
    r = evaluate([x["value"] for x in archive.load(BUNDLE)])
    n = max((s["n"] for s in r["first"].values()), default=0)
    v = "supported" if r["passed"] else "not_supported" if n >= MIN_N else "inconclusive"
    f = lambda k, s: f"{k} {s['mean_c']:+.1f}c (t {s['t']:.1f}, n {s['n']}, paid {100 * s['price']:.0f}c, won {100 * s['won']:.0f}%)"
    line = "; ".join(f(k, s) for k, s in r["first"].items() if s["n"] > 1)
    sec = " ".join(f"Second period: {f(k, s)}, Holm p {s['holm_p']:.3f}." for k, s in r["second"].items() if s["n"] > 1) or "No cell cleared the first period, so the second was not opened."
    return _out(r, r["matches"], v, f"{r['matches']} settled matches ({r['matches_first']} before {SPLIT}), bought at the ask a minute after the trigger, fee {FEE}, held to the end; cents a share. First period: {line}. "
                f"{sec} Passed: {', '.join(r['passed']) or 'none'}. {'A table tennis pass is suspect: match-fixing risk. ' if any('table' in k for k in r['passed']) else ''}"
                "Not done: displayed size at the ask, moves inside a minute, any score-based model")


HARNESSES = {"b22_rackets_inplay_entries": b22_rackets_inplay_entries}
THEORY_MAP = {"T-992": "b22_rackets_inplay_entries"}
BUNDLES = {"b22_rackets_inplay_entries": [BUNDLE]}
