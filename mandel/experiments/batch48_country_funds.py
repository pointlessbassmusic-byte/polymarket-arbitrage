"""Batch 48, 2026-12-28: T-1146 and T-1147, single-country funds after New York moved them while home was shut. Written before any number was read.

Yahoo days, opens and closes adjusted for dividends. Readings fixed here: the hedge beta uses the 250 sessions whose returns were complete at the close of
day t; a fund's day needs every price in it; a basket day needs all of its funds; the next home-index close is not on disk and is not reported; the 15:45
versions need intraday bars and are not run here, so T-1147 can only reach 'inconclusive' if its daily part passes. The two results are read as a family."""

from __future__ import annotations

import math

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import nw
from mandel.experiments.batch6_surf import _out

ASIA, AMER = ("EWA", "EWH", "EWJ", "EWM", "EWS", "EWT", "EWY"), ("EWC", "EWW")
CHEAP = {"EWJ", "EWT", "EWY"}
NEED = [f"daily-history-{s}" for s in ("SPY", *ASIA, *AMER)]
WIN, LAG, IBS, MOVE, DRAWS, SEED = 250, 10, 0.20, 0.0075, 2000, 48


def cost(fund) -> float:
    return (0.0002 if fund in CHEAP else 0.0006) + 0.0001                 # the fund's round trip and the SPY leg


def bars(archive) -> tuple[list, dict]:
    B = {}
    for n in NEED:
        B[n[14:]] = {r["observed_at"][:10]: r["value"] for r in archive.load(n) if r["value"].get("close") and r["value"].get("open") and r["value"].get("adjclose")}
    days = sorted(B["SPY"])
    X = {}
    for s, b in B.items():
        a = np.full((len(days), 5), np.nan)                               # adjusted open, adjusted close, raw open to close, range position, raw close and open equal
        for i, d in enumerate(days):
            v = b.get(d)
            if v:
                rng = v["high"] - v["low"]
                a[i] = v["open"] * v["adjclose"] / v["close"], v["adjclose"], v["close"] / v["open"] - 1, (v["close"] - v["low"]) / rng if rng > 0 else np.nan, v["open"]
        X[s] = a
    return days, X


def night(a) -> np.ndarray:
    """Close of day t to the next open, on row t."""
    r = np.full(len(a), np.nan)
    r[:-1] = a[1:, 0] / a[:-1, 1] - 1
    return r


def after(a) -> np.ndarray:
    """Close of day t to the next close, on row t."""
    r = np.full(len(a), np.nan)
    r[:-1] = a[1:, 1] / a[:-1, 1] - 1
    return r


def beta(y, x) -> np.ndarray:
    """Slope of y on x over the 250 rows before t: row t-1 ended by the close of day t for either return."""
    ok = np.isfinite(y) & np.isfinite(x)
    Y, Z = np.where(ok, y, 0), np.where(ok, x, 0)
    c = [np.concatenate([[0], np.cumsum(v)]) for v in (ok.astype(float), Y, Z, Y * Z, Z * Z)]
    out = np.full(len(y), np.nan)
    i = np.arange(WIN, len(y))
    n, sy, sx, sxy, sxx = (v[i] - v[i - WIN] for v in c)
    with np.errstate(divide="ignore", invalid="ignore"):
        out[i] = np.where(n >= 0.9 * WIN, (sxy - sx * sy / n) / (sxx - sx * sx / n), np.nan)
    return out


def hedged(X, f, kind) -> np.ndarray:
    y, x = kind(X[f]), kind(X["SPY"])
    return y - beta(y, x) * x


def slope(y, x) -> dict:
    """OLS slope with Newey-West errors, 10 lags."""
    k = np.isfinite(y) & np.isfinite(x)
    y, x = y[k], x[k]
    n = len(y)
    if n < 100:
        return {"n": n, "b": None, "t": 0.0}
    Z = np.column_stack([np.ones(n), x])
    A = np.linalg.inv(Z.T @ Z)
    c = A @ Z.T @ y
    u = Z * (y - Z @ c)[:, None]
    S = u.T @ u + sum((1 - j / (LAG + 1)) * (u[j:].T @ u[:-j] + u[:-j].T @ u[j:]) for j in range(1, LAG + 1))
    se = math.sqrt((A @ S @ A)[1, 1])
    return {"n": n, "b": float(c[1]), "t": float(c[1] / se), "se": se}


def p_low(t) -> float:
    return 0.5 * math.erfc(-t / math.sqrt(2))


def giveback(days, X) -> dict:
    d = np.array(days)
    H = {f: hedged(X, f, night) for f in ASIA + AMER}
    x = X["SPY"][:, 2]
    asia, amer = (np.mean([H[f] for f in g], 0) for g in (ASIA, AMER))
    era = lambda lo, hi: (d >= lo) & (d < hi)
    w = lambda y, m: slope(np.where(m, y, np.nan), x)
    main = era("2014", "2027")
    res = {"asia": w(asia, main), "americas": w(amer, main), "asia_less_americas": w(asia - amer, main), "2014_2019": w(asia, era("2014", "2020")), "2020_2026": w(asia, era("2020", "2027")),
           "replication_2010_2013": w(asia, era("2010", "2014")), "from_2026_12_07": w(asia, era("2026-12-07", "2027")), "unhedged": w(np.mean([night(X[f]) for f in ASIA], 0), main),
           "by_fund": {f: w(H[f], main) for f in ASIA + AMER}, "leave_one_out": {f: w(np.mean([H[g] for g in ASIA if g != f], 0), main) for f in ASIA}}
    stale = {f: np.append(X[f][1:, 0] == X[f][:-1, 1], False) for f in ASIA}
    res["opens_equal_to_close"] = {f: int(stale[f][main].sum()) for f in ASIA}
    res["without_those"] = w(np.mean([np.where(stale[f], np.nan, H[f]) for f in ASIA], 0), main)
    big = main & (np.abs(x) > MOVE)
    c = float(np.mean([cost(f) for f in ASIA]))
    g = -np.sign(x[big]) * asia[big]
    res["fade_rule"] = {"gross": nw(g), "net": nw(g - c), "net_double_cost": nw(g - 2 * c)}
    return res


def b48_country_giveback(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {miss} (rule 9)")
    r = giveback(*bars(archive))
    a, m, e, l, k = r["asia"], r["asia_less_americas"], r["2014_2019"], r["2020_2026"], r["fade_rule"]["net"]
    ok = a["b"] is not None and a["b"] <= -0.05 and a["t"] <= -2.5 and m["b"] < 0 and p_low(m["t"]) < 0.05 and max(e["b"], l["b"]) < 0
    return _out(r, a["n"], "inconclusive" if a["n"] < 2500 else "supported" if ok else "not_supported",
                f"night after a US session, seven Asia funds hedged with SPY: {a['b']:+.3f} per 1.00 of SPY's day (t {a['t']:.1f}, {a['n']} nights, 2014 to 2026), Canada and Mexico {r['americas']['b']:+.3f}, difference t {m['t']:.1f}; 2014 to 2019 {e['b']:+.3f}, 2020 on {l['b']:+.3f}; "
                f"fading SPY days over 0.75% nets {1e4 * k['mean']:+.1f} bp a night (t {k['t']:.1f}, {k['n']} nights); 2010 to 2013 {r['replication_2010_2013']['b']:+.3f}")


def low_close(days, X, funds, lo, hi, mult=1.0) -> dict:
    """date index -> mean hedged net return to the next close over the funds that closed in the bottom fifth of their range."""
    out: dict = {}
    d = np.array(days)
    for f in funds:
        r = hedged(X, f, after) - mult * cost(f)
        for i in np.flatnonzero((X[f][:, 3] < IBS) & np.isfinite(r) & (d >= lo) & (d < hi)):
            out.setdefault(int(i), []).append(float(r[i]))
    return {i: float(np.mean(v)) for i, v in sorted(out.items())}


def gap(a: dict, b: dict) -> dict:
    """Mean of a less mean of b, one-sided p from 2,000 draws of blocks of five sessions."""
    wk = sorted({i // 5 for i in (*a, *b)})
    pos = {w: k for k, w in enumerate(wk)}
    S = np.zeros((4, len(wk)))
    for j, s in enumerate((a, b)):
        for i, v in s.items():
            S[2 * j, pos[i // 5]] += v
            S[2 * j + 1, pos[i // 5]] += 1
    idx = np.random.default_rng(SEED).integers(len(wk), size=(DRAWS, len(wk)))
    T = S[:, idx].sum(2)
    dr = T[0] / T[1] - T[2] / T[3]
    m = S[0].sum() / S[1].sum() - S[2].sum() / S[3].sum()
    return {"mean": float(m), "p_one_sided": float(np.mean(dr <= 0))}


def b48_country_low_close(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {miss} (rule 9)")
    days, X = bars(archive)
    a, m = (low_close(days, X, g, "2020", "2027") for g in (ASIA, AMER))
    s = lambda q: nw(list(q.values()))
    pos = X["SPY"][:, 3]
    calm = {i: v for i, v in a.items() if pos[i] >= IBS}
    t332 = [(v, after(X["SPY"])[i]) for i, v in a.items() if pos[i] < IBS]
    r = {"asia": s(a), "americas": s(m), "difference": gap(a, m), "spy_not_low": s(calm), "spy_low": s({i: v for i, v in a.items() if pos[i] < IBS}), "double_cost": s(low_close(days, X, ASIA, "2020", "2027", 2.0)),
         "published_2010_2019": s(low_close(days, X, ASIA, "2010", "2020")), "by_fund": {f: s(low_close(days, X, (f,), "2020", "2027")) for f in ASIA + AMER}, "correlation_with_spy_rule": float(np.corrcoef(np.array(t332).T)[0, 1])}
    A, D, C = r["asia"], r["difference"], r["spy_not_low"]
    ok = A["mean"] > 0 and A["t"] >= 2 and D["mean"] > 0 and D["p_one_sided"] < 0.05 and C["mean"] > 0
    return _out(r, A["n"], "inconclusive" if A["n"] < 600 or ok else "not_supported",
                f"Asia funds bought after a close in the bottom fifth of the day's range, held to the next close, hedged with SPY, 2020 to 2026: {1e4 * A['mean']:+.1f} bp a date after costs (t {A['t']:.1f}, {A['n']} dates), Canada and Mexico {1e4 * r['americas']['mean']:+.1f}, difference p {D['p_one_sided']:.2f}; "
                f"when SPY itself closed higher in its range {1e4 * C['mean']:+.1f}; 2010 to 2019 {1e4 * r['published_2010_2019']['mean']:+.1f}{'; the 15:45 version is still owed' if ok else ''}")


HARNESSES = {"b48_country_giveback": b48_country_giveback, "b48_country_low_close": b48_country_low_close}
THEORY_MAP = {"T-1146": "b48_country_giveback", "T-1147": "b48_country_low_close"}
BUNDLES = {k: NEED for k in HARNESSES}
