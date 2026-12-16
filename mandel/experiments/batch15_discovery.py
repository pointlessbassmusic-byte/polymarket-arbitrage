"""
Batch 15, the daily discovery sweeps (2026-12-15 onward): pre-registered sweep theories run as written.
=======================================================================================================

  * T-837  Emerging-market equity VRP: (VXEEM_t/100)^2 against EEM's realised variance over sessions t+1..t+21
           (dividend-adjusted log returns, annualised x 252/21). Entry every 21st EEM session from 2011-03-16;
           windows do not overlap. Statistic: mean gap and mean ratio 1 - RV/IV^2. Null: mean gap <= 0, one-sided
           circular block bootstrap (blocks of 6 windows, 20,000 draws, seed 0). Pass: mean gap > 0 with p < 0.01,
           mean ratio > 0.15, and the same three holding in both halves (2011-2018, 2019-2026); min_n 180 windows.
           No costs (existence test). Robustness reported only: RV from non-overlapping 2-day returns. The
           model-priced put spread named as a secondary report is not computed here and says so.
"""

from __future__ import annotations

import math

import numpy as np

from mandel.experiments.batch6_surf import _out

START = "2011-03-16"
SPLIT = "2019-01-01"
H = 21
BLOCK = 6
DRAWS = 20000
MIN_N = 180
BUNDLES_837 = ("cboe-VXEEM-history", "daily-history-EEM")


def _closes(archive, name: str, field: str) -> tuple[list, np.ndarray]:
    rows = {}
    for r in archive.load(name):
        v = r.get("value") or {}
        day = v.get("day") or r["observed_at"][:10]
        x = v.get(field)
        if x is not None and float(x) > 0:
            rows[day] = float(x)
    days = sorted(rows)
    return days, np.array([rows[d] for d in days])


def _boot_p_greater(x: np.ndarray, block: int, draws: int, seed: int = 0) -> float:
    """One-sided p for mean > 0: circular block bootstrap of the centred series."""
    n = len(x)
    if n < 2:
        return float("nan")
    rng = np.random.default_rng(seed)
    c = x - x.mean()
    nb = math.ceil(n / block)
    starts = rng.integers(0, n, size=(draws, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
    means = c[idx.reshape(draws, -1)[:, :n]].mean(axis=1)
    return float((np.sum(means >= x.mean()) + 1) / (draws + 1))


def vrp_windows(days: list, adj: np.ndarray, vdays: list, v: np.ndarray, start: str = START, h: int = H) -> list[dict]:
    """Non-overlapping windows: entry at every h-th session from ``start``; IV is the index close on the entry day
    or, when Cboe has no print that day, the last close before it (never a later one)."""
    lr = np.diff(np.log(adj))                      # lr[k] = log(adj[k+1]/adj[k])
    out = []
    i = next((k for k, d in enumerate(days) if d >= start), None)
    j = -1
    while i is not None and i + h < len(days):
        d = days[i]
        while j + 1 < len(vdays) and vdays[j + 1] <= d:
            j += 1
        if j >= 0:
            iv2 = (v[j] / 100.0) ** 2
            r = lr[i:i + h]                         # sessions i+1 .. i+h
            rv = float(np.sum(r ** 2) * 252 / h)
            r2 = np.log(adj[i + 2:i + h + 1:2] / adj[i:i + h - 1:2])     # non-overlapping 2-day returns
            rv2 = float(np.sum(r2 ** 2) * 252 / (2 * len(r2))) if len(r2) else float("nan")
            out.append({"day": d, "iv2": float(iv2), "rv": rv, "rv_2day": rv2, "gap": float(iv2 - rv),
                        "ratio": float(1 - rv / iv2), "stale_iv": vdays[j] != d})
        i += h
    return out


def _summ(ws: list[dict]) -> dict:
    if not ws:
        return {"n": 0}
    g = np.array([w["gap"] for w in ws])
    q = np.array([w["ratio"] for w in ws])
    p = _boot_p_greater(g, BLOCK, DRAWS)
    return {"n": len(ws), "mean_gap": float(g.mean()), "mean_ratio": float(q.mean()), "median_ratio": float(np.median(q)),
            "p_gap_greater": p, "share_positive": float(np.mean(g > 0)),
            "pass": bool(g.mean() > 0 and p < 0.01 and q.mean() > 0.15)}


def b15_vrp_eem_vxeem(archive):
    """T-837: VXEEM^2 exceeds EEM's realised variance over the next 21 sessions (non-overlapping, 2011-03..)."""
    missing = []
    for b in BUNDLES_837:
        try:
            archive.get(b)
        except KeyError:
            missing.append(b)
    if missing:
        return _out({"missing": missing}, 0, "inconclusive", f"not archived: {', '.join(missing)} (rule 9)")
    days, adj = _closes(archive, "daily-history-EEM", "adjclose")
    vdays, v = _closes(archive, "cboe-VXEEM-history", "close")
    ws = vrp_windows(days, adj, vdays, v)
    full = _summ(ws)
    first = _summ([w for w in ws if w["day"] < SPLIT])
    second = _summ([w for w in ws if w["day"] >= SPLIT])
    g2 = np.array([w["iv2"] - w["rv_2day"] for w in ws if np.isfinite(w["rv_2day"])])
    robust = {"mean_gap_rv_2day": float(g2.mean()) if len(g2) else None,
              "p_gap_greater_rv_2day": _boot_p_greater(g2, BLOCK, DRAWS) if len(g2) > 1 else None}
    n = full["n"]
    if n < MIN_N:
        verdict = "inconclusive"
        why = f"{n} windows < min_n {MIN_N}"
    elif full["pass"] and first.get("pass") and second.get("pass"):
        verdict = "supported"
        why = "full sample and both halves pass"
    else:
        verdict = "not_supported"
        fails = [k for k, s in (("full", full), ("2011-2018", first), ("2019-2026", second)) if not s.get("pass")]
        why = "fails in " + ", ".join(fails)
    stat = {"full": full, "first_half": first, "second_half": second, "robust_2day": robust,
            "windows": [{k: w[k] for k in ("day", "iv2", "rv", "gap", "ratio")} for w in ws],
            "stale_iv_windows": int(sum(w["stale_iv"] for w in ws)), "start": START, "split": SPLIT, "horizon": H,
            "block_windows": BLOCK, "draws": DRAWS, "costs": "none (existence test, as registered)",
            "secondary_put_spread": "not computed in this run (registered as a secondary report only)"}

    def f(s):
        return (f"gap {s['mean_gap']:+.4f}, ratio {s['mean_ratio']:+.3f}, p {s['p_gap_greater']:.4f}, n {s['n']}"
                if s.get("n") else "n 0")
    reason = (f"VXEEM^2 vs EEM 21-session RV, non-overlapping from {START}: full {f(full)}; 2011-2018 {f(first)}; "
              f"2019-2026 {f(second)}; 2-day RV robustness gap {robust['mean_gap_rv_2day']:+.4f} — {why}")
    return _out(stat, n, verdict, reason)


HARNESSES = {"b15_vrp_eem_vxeem": b15_vrp_eem_vxeem}
THEORY_MAP = {"T-837": "b15_vrp_eem_vxeem"}
