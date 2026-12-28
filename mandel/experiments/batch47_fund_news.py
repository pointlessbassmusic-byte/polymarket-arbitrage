"""Batch 47, 2026-12-28: two ideas of Mandel's own on US closed-end funds (T-1136, T-1137). Rules, costs and bars were registered before any result.

T-1136: a fund's net asset value jumps and its price does not follow that day; the value is published after the close, so buy the next open and hold five
sessions. T-1137: income buyers push a fund's price up against its value in the week before the shares go ex-dividend. Yahoo days, both series adjusted for
dividends; funds listed today only, so dead funds are missing. A move over 25 percent in a day in either series is treated as a bad print or a split."""

from __future__ import annotations

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import clustered, event_halves
from mandel.experiments.batch6_surf import _out

NEED = [f"{k}-cef-{w}-2026-12-27" for k in ("muni", "other") for w in ("prices", "navs")]
COST, HOLD, NAV_UP, LAG, DOLLARS, BAD, BEFORE = 0.0030, 5, 0.01, 0.5, 250_000, 0.25, 5


def panel(rows_p, rows_n) -> dict:
    """Date by fund arrays: adjusted open and close, raw close, adjusted value, dollar volume."""
    rows_n = [r for r in rows_n if "adjclose" in r["value"]]             # the bundles also hold dividend and split rows
    P = {}
    for r in rows_p:
        v = r["value"]
        if v.get("close") and v["open"] and v["adjclose"] and v["close"] > 0 and v["open"] > 0:
            P[(r["observed_at"][:10], r["key"])] = v
    N = {(r["observed_at"][:10], r["key"][1:-1]): r["value"]["adjclose"] for r in rows_n if r["value"]["adjclose"] and r["value"]["adjclose"] > 0}
    funds = sorted({k for _, k in P} & {k for _, k in N})
    pos = {f: i for i, f in enumerate(funds)}
    days = sorted({d for d, k in P if k in pos})
    at = {d: i for i, d in enumerate(days)}
    X = {k: np.full((len(days), len(funds)), np.nan) for k in ("open", "adj", "raw", "nav", "usd")}
    for (d, k), v in P.items():
        if k in pos:
            i, j = at[d], pos[k]
            X["open"][i, j], X["adj"][i, j] = v["open"] * v["adjclose"] / v["close"], v["adjclose"]
            X["raw"][i, j], X["usd"][i, j] = v["close"], v["close"] * (v["volume"] or 0)
    for (d, k), v in N.items():
        if k in pos and d in at:
            X["nav"][at[d], pos[k]] = v
    return {"days": days, "funds": funds, **X}


def ret(a) -> np.ndarray:
    r = np.full(a.shape, np.nan)
    r[1:] = a[1:] / a[:-1] - 1
    return np.where(np.abs(r) > BAD, np.nan, r)


def liquid(X) -> np.ndarray:
    """Mean dollar volume of the 60 sessions before the day at the floor or above; days without a print count as zero."""
    c = np.cumsum(np.vstack([np.zeros((1, X["usd"].shape[1])), np.nan_to_num(X["usd"])]), 0)
    m = np.zeros(X["usd"].shape)
    m[60:] = (c[60:-1] - c[:-61]) / 60
    return m >= DOLLARS


def clean(r, a, b) -> np.ndarray:
    """No missing day in r between a and b sessions ahead of the row."""
    ok = np.ones(r.shape, bool)
    for k in range(a, b + 1):
        s = np.zeros(r.shape, bool)
        if k >= 0:
            s[: len(r) - k] = np.isfinite(r[k:])
        else:
            s[-k:] = np.isfinite(r[:k])
        ok &= s
    return ok


def news_trades(X) -> list:
    """[(entry day, raw return, return less the mean of every liquid fund over the same sessions)], one open trade a fund."""
    rp, rn, T = ret(X["adj"]), ret(X["nav"]), len(X["days"])
    ok = liquid(X) & clean(rp, 0, HOLD)
    f = np.full(rp.shape, np.nan)
    f[: T - HOLD] = X["adj"][HOLD:] / X["open"][1: T - HOLD + 1] - 1
    f = np.where(ok, f, np.nan)
    sig = ok & np.isfinite(f) & (rn >= NAV_UP) & (rp <= LAG * rn)
    out, free = [], np.zeros(rp.shape[1], int)
    for i in np.flatnonzero(sig.any(1)):
        have = np.isfinite(f[i])
        if have.sum() < 20:
            continue
        mean = f[i][have].mean()
        for j in np.flatnonzero(sig[i] & (free <= i)):
            out.append((X["days"][i + 1], float(f[i, j]), float(f[i, j] - mean)))
            free[j] = i + HOLD
    return out


def ex_days(X) -> np.ndarray:
    """A day whose dividend-adjusted return beats the raw one by 0.05 to 5 percent is an ex-dividend day."""
    raw, adj = ret(X["raw"]), ret(X["adj"])
    return (adj - raw > 0.0005) & (adj - raw < 0.05)


def runup(X) -> list:
    """[(ex day, price return less value return over the five sessions that end the day before, the same over the ex day and the four after)]."""
    rp, rn = ret(X["adj"]), ret(X["nav"])
    g = np.where(np.isfinite(rp) & np.isfinite(rn), rp - rn, np.nan)
    ex, liq, out = ex_days(X), liquid(X), []
    for i, j in zip(*np.nonzero(ex)):
        if i > BEFORE and i + BEFORE <= len(g) and liq[i - BEFORE, j]:
            a, b = g[i - BEFORE: i, j], g[i: i + BEFORE, j]
            if np.isfinite(a).all() and np.isfinite(b).all() and not ex[i - BEFORE: i, j].any():
                out.append((X["days"][i], float(a.sum()), float(b.sum())))
    return out


def _load(archive):
    return panel([r for n in NEED[::2] for r in archive.load(n)], [r for n in NEED[1::2] for r in archive.load(n)])


def aligned(X) -> dict:
    """Correlation of the value's day with the price's same, previous and next day; the same day must lead."""
    p, n, o = ret(X["adj"]), ret(X["nav"]), {}
    for name, a, b in (("same", n, p), ("price_day_before", n[1:], p[:-1]), ("price_day_after", n[:-1], p[1:])):
        k = np.isfinite(a) & np.isfinite(b)
        o[name] = float(np.corrcoef(a[k], b[k])[0, 1])
    return o


def score(rows, cost) -> dict:
    """rows (date, value): net mean clustered by month, with both halves."""
    r = [(d, v - cost) for d, v in rows]
    return {**clustered([v for _, v in r], [d[:7] for d, _ in r]), "halves": event_halves(r)}


def b47_nav_news(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {miss} (rule 9)")
    X = _load(archive)
    al, tr = aligned(X), news_trades(X)
    s, raw = score([(d, e) for d, _, e in tr], COST), score([(d, r) for d, r, _ in tr], COST)
    res = {"aligned": al, "net_excess": s, "net_raw": raw, "funds": len(X["funds"])}
    good = al["same"] > max(al["price_day_before"], al["price_day_after"])
    ok = s["mean"] is not None and s["mean"] > 0 and s["t"] >= 2.5 and min(h["mean"] or -1 for h in s["halves"]) > 0
    v = "inconclusive" if s["n"] < 1000 or not good else "supported" if ok else "not_supported"
    return _out(res, s["n"], v, f"fund value up 1% or more and price up less than half of it, bought next open, held five sessions: {1e4 * (s['mean'] or 0):+.1f} bp a trade over the other funds after 30 bp of cost (t {s['t']:.1f}, {s['n']} trades, {s.get('clusters')} months); "
                f"halves {' / '.join(f'{1e4 * (h['mean'] or 0):+.1f}' for h in s['halves'])}; without the comparison {1e4 * (raw['mean'] or 0):+.1f} bp. Dead funds are missing")


def b47_exdiv_runup(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {miss} (rule 9)")
    ev = runup(_load(archive))
    s, g, a = score([(d, x) for d, x, _ in ev], COST), score([(d, x) for d, x, _ in ev], 0.0), score([(d, y) for d, _, y in ev], 0.0)
    ok = s["mean"] is not None and s["mean"] > 0 and s["t"] >= 2.5 and min(h["mean"] or -1 for h in s["halves"]) > 0
    return _out({"net": s, "gross": g, "after": a}, s["n"], "inconclusive" if s["n"] < 2000 else "supported" if ok else "not_supported",
                f"price against value over the five sessions before a fund goes ex-dividend: {1e4 * (g['mean'] or 0):+.1f} bp (t {g['t']:.1f}), {1e4 * (s['mean'] or 0):+.1f} bp after 30 bp of cost, {s['n']} events in {s.get('clusters')} months; "
                f"halves net {' / '.join(f'{1e4 * (h['mean'] or 0):+.1f}' for h in s['halves'])}; the five sessions from the ex day {1e4 * (a['mean'] or 0):+.1f} bp. Dead funds are missing")


HARNESSES = {"b47_nav_news": b47_nav_news, "b47_exdiv_runup": b47_exdiv_runup}
THEORY_MAP = {"T-1136": "b47_nav_news", "T-1137": "b47_exdiv_runup"}
BUNDLES = {k: NEED for k in HARNESSES}
