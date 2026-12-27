"""Batch 40, 2026-12-27: seven ideas of Mandel's own, asked for by the user, none of them in the registry before (T-1121..T-1127).
Rules, costs and bars were registered before any of these results was computed. One family of seven: the bar is t >= 2.5 with both
halves positive, except the one-trade-a-year test (t >= 2.0 and three years in five). Decisions use closes up to the day; fills are later."""

from __future__ import annotations

import json
import math

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.paths import MANDEL_ROOT

_IDX = json.loads((MANDEL_ROOT / "archive" / "INDEX.json").read_text())["bundles"]
_NAMES = sorted(e["name"] for e in (_IDX.values() if isinstance(_IDX, dict) else _IDX))
COINS = [n for n in _NAMES if n.startswith("coinbase-daily-") and n.endswith("-USD")]
FJA, WIKI = "fja-sp500-components", "wikipedia-sp500-changes"
GONE = {f"daily-history-{s}" for s in ("PL-F", "PA-F", "HG-F", "MGC-F", "SIL-F", "BZ-F", "AES", "MKTX", "OGN", "TECH", "KVUE", "PSKY")}     # Yahoo no longer serves them
STOCKS = [n for n in _NAMES if n.startswith("daily-history-") and n not in GONE] + [FJA, WIKI]


# ------------------------------------------------------------------ statistics

def nw(x, lag: int = 0) -> dict:
    """Mean and Newey-West t of a time-ordered series."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = x.size
    if n < 8:
        return {"n": int(n), "mean": float(x.mean()) if n else None, "t": 0.0}
    e = x - x.mean()
    v = e @ e / n + sum(2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n for k in range(1, lag + 1))
    return {"n": int(n), "mean": float(x.mean()), "t": float(x.mean() / math.sqrt(max(v, 1e-30) / n))}


def halves(x, lag: int = 0) -> list:
    x = np.asarray(x, float)
    return [nw(x[: x.size // 2], lag), nw(x[x.size // 2:], lag)]


def clustered(vals, keys) -> dict:
    """Mean over events with a standard error clustered on the key (month or day)."""
    v = np.asarray(vals, float)
    if v.size < 8:
        return {"n": int(v.size), "mean": float(v.mean()) if v.size else None, "t": 0.0, "clusters": len(set(keys))}
    _, k = np.unique(np.asarray(keys), return_inverse=True)
    g = np.bincount(k, v - v.mean())
    return {"n": int(v.size), "mean": float(v.mean()), "t": float(v.mean() / math.sqrt(max((g @ g), 1e-30)) * v.size),
            "median": float(np.median(v)), "clusters": int(k.max() + 1)}


def event_halves(rows) -> list:
    """rows (date, value) split at the middle date of the span, by rank of distinct dates."""
    ds = sorted({d for d, _ in rows})
    if not ds:
        return [clustered([], []), clustered([], [])]
    m = ds[len(ds) // 2]
    return [clustered([v for _, v in p], [d[:7] for d, _ in p]) for p in ([r for r in rows if r[0] < m], [r for r in rows if r[0] >= m])]


def late(ok: bool, mean, bar: float = 0.0) -> str:
    """The amendment made before the first read: a pass must also hold from 2015 on, when most members have prices."""
    return "not_supported" if not ok else "supported" if mean is not None and mean > 0 and mean >= bar else "inconclusive"


def passes(all_: dict, hs: list, t: float = 2.5) -> bool:
    return bool((all_["mean"] or 0) > 0 and all_["t"] >= t and all((h["mean"] or 0) > 0 for h in hs))


# ------------------------------------------------------------------ coins

def coin_panel(archive) -> dict:
    """Every Coinbase dollar coin, dead ones included, on one daily grid: raw open/close/dollar volume, and the last close carried."""
    from mandel.experiments.batch6c_cryptovenue import T424_STABLE, T424_WRAPPED
    by, days = {}, set()
    for n in COINS:
        c = n[len("coinbase-daily-"):-len("-USD")]
        rows = {r["observed_at"][:10]: r["value"] for r in archive.load(n)}
        if c in (T424_STABLE | T424_WRAPPED) - {"BTC"} or not rows:
            continue
        by[c] = rows
        days |= set(rows)
    first, last = np.datetime64(min(days)), np.datetime64(max(days))
    D = [str(d) for d in np.arange(first, last + 1)]
    pos = {d: i for i, d in enumerate(D)}
    names = sorted(by)
    O, C, V = (np.full((len(D), len(names)), np.nan) for _ in range(3))
    for j, c in enumerate(names):
        for d, v in by[c].items():
            i = pos[d]
            O[i, j], C[i, j], V[i, j] = v["open"], v["close"], v["volume"] * v["close"]
    return {"D": D, "names": names, "O": O, "C": C, "V": V, **derive(O, C, V)}


def derive(O, C, V) -> dict:
    F = C.copy()
    for i in range(1, len(F)):
        F[i] = np.where(np.isfinite(F[i]), F[i], F[i - 1])
    seen = np.isfinite(C)
    first = np.where(seen.any(0), seen.argmax(0), 10 ** 9)
    cv = np.cumsum(np.nan_to_num(V), axis=0)
    V30 = cv.copy()
    V30[30:] = cv[30:] - cv[:-30]
    return {"F": F, "first": first, "V30": V30, "seen": seen}


def ranked(P: dict, i: int, top: int, min_age: int, skip=()) -> np.ndarray:
    """Coins with the most dollar volume over the 30 days to close i, traded that day and listed at least min_age days."""
    ok = P["seen"][i] & (i - P["first"] >= min_age) & (P["V30"][i] > 0) & ~np.isin(P["names"], list(skip))
    j = np.flatnonzero(ok)
    return j[np.argsort(-P["V30"][i][j], kind="stable")][:top]


def alt_bleed(P: dict, start="2019-01", cost=0.006, funding=0.004, top=30, age=180) -> dict:
    """Monthly: long bitcoin, short an equal-weight basket of seasoned coins; weights set at the month's first close, not touched after."""
    D, F = P["D"], P["F"]
    ms = [i for i, d in enumerate(D) if d.endswith("-01") and d[:7] >= start]
    b = P["names"].index("BTC")
    out = []
    for i, k in zip(ms, ms[1:]):
        # membership is read one day before the trade
        j = ranked(P, i - 1, top, age, ("BTC", "ETH"))
        if j.size < 10:
            continue
        alt = float(np.mean(F[k, j] / F[i, j] - 1))
        btc = float(F[k, b] / F[i, b] - 1)
        out.append((D[i], btc - alt - cost - funding, btc, alt, int(j.size)))
    return {"rows": out}


def b40_alt_bleed(archive):
    r = alt_bleed(coin_panel(archive))["rows"]
    x = [v[1] for v in r]
    a, h = nw(x, 2), halves(x, 2)
    eq = np.cumsum(x)
    s = {"monthly": a, "halves": h, "worst_months": sorted((v[1], v[0]) for v in r)[:5], "months_won": float(np.mean(np.array(x) > 0)), "median": float(np.median(x)),
         "alt_mean": float(np.mean([v[3] for v in r])), "btc_mean": float(np.mean([v[2] for v in r])), "worst_drawdown_sum": float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()),
         "by_year": {y: float(sum(v[1] for v in r if v[0][:4] == y)) for y in sorted({v[0][:4] for v in r})}}
    return _out(s, a["n"], "inconclusive" if a["n"] < 80 else "supported" if passes(a, h) else "not_supported",
                f"long BTC, short 30 seasoned coins: {a['mean']:+.2%} a month net (t {a['t']:.1f}, {a['n']} months), median {s['median']:+.2%}, won {s['months_won']:.0%}; halves {h[0]['mean']:+.2%} and {h[1]['mean']:+.2%}; "
                f"worst month {s['worst_months'][0][0]:+.0%} in {s['worst_months'][0][1][:7]}, worst drawdown {s['worst_drawdown_sum']:+.0%} of the stake")


def listing_fade(P: dict, start="2019-07-01", enter=5, hold=60, cost=0.02) -> list:
    """(entry date, long BTC minus the newly listed coin over 60 days from its sixth close, net)."""
    b, out = P["names"].index("BTC"), []
    for j, c in enumerate(P["names"]):
        i = int(P["first"][j]) + enter
        if c in ("BTC", "ETH") or i + hold >= len(P["D"]) or P["D"][int(P["first"][j])] < start:
            continue
        r = lambda q: P["F"][i + hold, q] / P["F"][i, q] - 1
        out.append((P["D"][i], float(r(b) - r(j) - cost)))
    return sorted(out)


def b40_listing_fade(archive):
    P = coin_panel(archive)
    e = listing_fade(P)
    a, h = clustered([v for _, v in e], [d[:7] for d, _ in e]), event_halves(e)
    s = {"events": a, "halves": h, "worst": sorted((v, d) for d, v in e)[:5], "won": float(np.mean([v > 0 for _, v in e])),
         "by_year": {y: clustered([v for d, v in e if d[:4] == y], [d[:7] for d, v in e if d[:4] == y]) for y in sorted({d[:4] for d, _ in e})}}
    ok = passes(a, h) and a["median"] > 0
    return _out(s, a["n"], "inconclusive" if a["n"] < 150 else "supported" if ok else "not_supported",
                f"short a coin five days after its Coinbase listing against BTC, 60 days: {a['mean']:+.1%} net a trade (t {a['t']:.1f} by month, {a['n']} listings), median {a['median']:+.1%}, won {s['won']:.0%}; "
                f"halves {h[0]['mean']:+.1%} and {h[1]['mean']:+.1%}; worst {s['worst'][0][0]:+.0%}. A borrow or a perp must exist for the coin")


LOOKS = (10, 20, 30, 60, 90)


def trend_positions(F: np.ndarray, L: int) -> np.ndarray:
    """1 after a close at its L-day high, until a close at or under a stop that only rises: the middle of the L-day range of closes."""
    T, N = F.shape
    pos, stop, on = np.zeros((T, N)), np.full(N, -np.inf), np.zeros(N, bool)
    for i in range(L - 1, T):
        w = F[i - L + 1:i + 1]
        whole = np.isfinite(w).all(0)
        hi, mid = w.max(0), (w.max(0) + w.min(0)) / 2
        stop = np.where(on & whole, np.fmax(stop, mid), stop)
        exit_ = on & (~whole | (F[i] <= stop))
        enter = ~on & whole & (F[i] >= hi)
        on = (on & ~exit_) | enter
        stop = np.where(enter, mid, np.where(on, stop, -np.inf))
        pos[i] = on
    return pos


def coin_trend(P: dict, start="2019-01-01", top=20, cost=0.003, vol=0.25) -> dict:
    """Daily: the 20 busiest coins (monthly list), each held in proportion to how many of five breakout rules are on, sized to 25% yearly
    volatility over the list; at most fully invested, never short. Decided at close i, traded at close i + 1."""
    F, D = P["F"], P["D"]
    R = np.vstack([np.zeros(F.shape[1]), F[1:] / F[:-1] - 1])
    R = np.nan_to_num(R)
    sig = sum(trend_positions(F, L) for L in LOOKS) / len(LOOKS)
    lr = np.where(np.isfinite(R), R, 0.0)
    c1, c2 = np.cumsum(lr, 0), np.cumsum(lr ** 2, 0)
    m1, m2 = c1.copy(), c2.copy()
    m1[90:], m2[90:] = c1[90:] - c1[:-90], c2[90:] - c2[:-90]
    sd = np.sqrt(np.maximum(m2 / 90 - (m1 / 90) ** 2, 1e-8)) * math.sqrt(365)
    s0 = next(i for i, d in enumerate(D) if d >= start)
    W = np.zeros_like(F)
    mem = np.array([], int)
    EW = np.zeros(len(D))
    for i in range(s0 - 2, len(D)):
        if mem.size == 0 or D[i].endswith("-01"):
            mem = ranked(P, i, top, 90)
        w = np.zeros(F.shape[1])
        w[mem] = sig[i, mem] * np.minimum(vol / sd[i, mem], 2.0) / max(mem.size, 1)
        W[i] = w / max(1.0, w.sum())
        if i + 2 < len(D):
            EW[i + 2] = R[i + 2, mem].mean()
    net, gross = np.zeros(len(D)), np.zeros(len(D))
    prev = np.zeros(F.shape[1])
    for i in range(s0, len(D)):
        w = W[i - 2]
        net[i] = w @ R[i] - cost * np.abs(w - prev).sum()
        gross[i] = w.sum()
        g = 1 + w @ R[i]
        prev = w * (1 + R[i]) / g if g > 0 else w
    b = R[:, P["names"].index("BTC")]
    return {"day": D[s0:], "net": net[s0:], "btc": b[s0:], "ew": EW[s0:], "invested": gross[s0:]}


def alpha(y, X, lag: int = 10) -> dict:
    """Intercept of y on the columns of X with a Newey-West t."""
    A = np.column_stack([np.ones(len(y)), *X])
    inv = np.linalg.inv(A.T @ A)
    b = inv @ A.T @ y
    u = A * (y - A @ b)[:, None]
    S = u.T @ u
    for k in range(1, lag + 1):
        G = u[k:].T @ u[:-k]
        S = S + (1 - k / (lag + 1)) * (G + G.T)
    V = inv @ S @ inv
    return {"mean": float(b[0]), "t": float(b[0] / math.sqrt(V[0, 0])), "betas": [float(v) for v in b[1:]], "n": int(len(y))}


def perf(x, per: int) -> dict:
    x = np.asarray(x, float)
    eq = np.cumprod(1 + x)
    return {"yearly": float(eq[-1] ** (per / len(x)) - 1), "sharpe": float(x.mean() / x.std(ddof=1) * math.sqrt(per)), "worst_drawdown": float((eq / np.maximum.accumulate(np.r_[1.0, eq])[1:] - 1).min())}


def b40_coin_trend(archive):
    t = coin_trend(coin_panel(archive))
    y, X, k = t["net"], [t["btc"], t["ew"]], len(t["net"]) // 2
    a, h = alpha(y, X), [alpha(y[:k], [v[:k] for v in X]), alpha(y[k:], [v[k:] for v in X])]
    p = {n: perf(t[n], 365) for n in ("net", "btc", "ew")}
    s = {"alpha_day": a, "halves": h, "perf": p, "perf_halves": [{n: perf(t[n][q], 365) for n in ("net", "btc", "ew")} for q in (slice(0, k), slice(k, None))], "invested": float(t["invested"].mean()),
         "by_year": {yr: float(np.prod(1 + np.array([v for d, v in zip(t["day"], y) if d[:4] == yr])) - 1) for yr in sorted({d[:4] for d in t["day"]})}, "last_day": t["day"][-1]}
    ok = passes(a, h) and p["net"]["sharpe"] > p["btc"]["sharpe"]
    return _out(s, a["n"], "inconclusive" if a["n"] < 1500 else "supported" if ok else "not_supported",
                f"coin breakouts, long or cash: {p['net']['yearly']:+.1%} a year, Sharpe {p['net']['sharpe']:.2f}, worst drawdown {p['net']['worst_drawdown']:.0%}, against BTC {p['btc']['yearly']:+.1%}, {p['btc']['sharpe']:.2f}, {p['btc']['worst_drawdown']:.0%}; "
                f"left after BTC and the basket {a['mean'] * 365:+.1%} a year (t {a['t']:.1f}); halves {h[0]['mean'] * 365:+.1%} and {h[1]['mean'] * 365:+.1%}; {s['invested']:.0%} invested on average")


# ------------------------------------------------------------------ stocks

class _Kept:
    """The archive without the files that can no longer be fetched, for the shared panel loader."""

    def __init__(self, archive):
        self.a = archive

    def entries(self):
        return [e for e in self.a.entries() if e.name not in GONE]

    def __getattr__(self, k):
        return getattr(self.a, k)


def stock_panel(archive) -> dict:
    """S&P 500 members as of each day on SPY's sessions, with the share of members that have a price."""
    from mandel.experiments.batch6c_stockxs import _member_sets, ysym
    from mandel.experiments.panel_cache import daily_panel
    p = daily_panel(_Kept(archive))
    keep = np.isfinite(p.col("SPY", "close"))
    D = [str(d) for d in p.days[keep]]
    snaps, _ = _member_sets(archive)
    pos = {s: j for j, s in enumerate(p.symbols)}
    M, cover, k = np.zeros((len(D), len(p.symbols)), bool), np.full(len(D), np.nan), -1
    for i, d in enumerate(D):
        while k + 1 < len(snaps) and snaps[k + 1][0] <= d:
            k += 1
        if k >= 0:
            j = [pos[ysym(t)] for t in snaps[k][1] if ysym(t) in pos]
            M[i, j] = True
            cover[i] = np.isfinite(p.close[keep][i, j]).sum() / len(snaps[k][1]) if i % 21 == 0 else np.nan
    A = p.adjclose[keep]
    return {"D": D, "A": A, "O": p.open[keep] * A / p.close[keep], "H": p.high[keep], "L": p.low[keep], "C": p.close[keep], "V": p.volume[keep], "M": M, "cover": cover, "sym": list(p.symbols)}


def carried(A: np.ndarray, i: int, k: int) -> np.ndarray:
    """Last price at or before session k, no older than session i."""
    out = A[i].copy()
    for q in range(i + 1, k + 1):
        out = np.where(np.isfinite(A[q]), A[q], out)
    return out


def january(P: dict, years=range(2001, 2027), cost=0.002) -> list:
    """Buy the tenth of members with the worst year to mid-December at the third-last close of December, sell at January's tenth close."""
    D, A, M = P["D"], P["A"], P["M"]
    out = []
    for y in years:
        dec = [i for i, d in enumerate(D) if d[:7] == f"{y - 1}-12"]
        jan = [i for i, d in enumerate(D) if d[:7] == f"{y}-01"]
        prior = [i for i, d in enumerate(D) if d[:4] == str(y - 2)]
        if len(dec) < 15 or len(jan) < 10 or not prior:
            continue
        r0, i, k = max(q for q in dec if D[q][8:] <= "15"), dec[-3], jan[9]
        ok = M[r0] & np.isfinite(A[r0]) & np.isfinite(A[prior[-1]]) & np.isfinite(A[i]) & (P["C"][i] >= 5)
        j = np.flatnonzero(ok)
        if j.size < 200:
            continue
        ytd = A[r0, j] / A[prior[-1], j] - 1
        los = j[np.argsort(ytd, kind="stable")[: j.size // 10]]
        ret = carried(A, i, k) / A[i] - 1
        out.append((y, float(ret[los].mean() - ret[j].mean() - cost), float(ret[los].mean()), float(ret[j].mean()), int(los.size), int(j.size)))
    return out


def b40_january_losers(archive):
    r = january(stock_panel(archive))
    x = [v[1] for v in r]
    a, h, won = nw(x), halves(x), float(np.mean(np.array(x) > 0))
    s = {"yearly": a, "halves": h, "won": won, "rows": r, "last_ten": nw(x[-10:]), "from_2015": nw([v[1] for v in r if v[0] >= 2016])}
    ok = passes(a, h, 2.0) and won >= 0.6
    return _out(s, a["n"], "inconclusive" if a["n"] < 20 else late(ok, s["from_2015"]["mean"]),
                f"last year's worst tenth of the S&P 500 beat the average member by {a['mean']:+.2%} net from the third-last December close to the tenth January close (t {a['t']:.1f}, {a['n']} years, won {won:.0%}); "
                f"halves {h[0]['mean']:+.2%} and {h[1]['mean']:+.2%}; last ten years {s['last_ten']['mean']:+.2%}")


def shocks(P: dict, kind: str, start="2005-01-01", hold=5, cost=0.002) -> list:
    """(day, net return over the average member from the next open to the close `hold` sessions after the event, quiet volume?)."""
    D, A, O, M, V = P["D"], P["A"], P["O"], P["M"], P["V"]
    out, busy = [], {}
    for i in range(61, len(D) - hold):
        if D[i] < start:
            continue
        r = A[i] / A[i - 1] - 1
        m = M[i] & np.isfinite(r) & np.isfinite(O[i + 1])
        if m.sum() < 200:
            continue
        x = r - np.mean(r[m])
        ev = m & ((x <= -0.08) if kind == "down" else (x >= 0.08)) & (P["C"][i] >= 5)
        if not ev.any():
            continue
        vr = V[i] / np.nanmedian(np.where(V[i - 60:i] > 0, V[i - 60:i], np.nan), axis=0)
        if kind == "up":
            rng = P["H"][i] - P["L"][i]
            ev &= (vr >= 3) & (P["C"][i] >= P["L"][i] + 0.75 * rng) & (rng > 0)
        ev &= np.isfinite(vr)
        f = carried(A, i + 1, i + hold) / O[i + 1] - 1
        base = float(np.nanmean(f[m]))
        for j in np.flatnonzero(ev):
            if busy.get(j, -1) >= i or not np.isfinite(f[j]):
                continue
            busy[j] = i + hold
            out.append((D[i], float(f[j] - base - cost), bool(vr[j] < 2)))
    return out


def _shock_out(rows, bar: float, what: str):
    e = [(d, v) for d, v, _ in rows]
    a, h = clustered([v for _, v in e], [d for d, _ in e]), event_halves(e)
    s = {"events": a, "halves": h, "won": float(np.mean([v > 0 for _, v in e])) if e else None, "from_2015": clustered(*zip(*[(v, d) for d, v in e if d >= "2015"])) if any(d >= "2015" for d, _ in e) else {"mean": None}, "without_2008_2009_2020": clustered(*zip(*[(v, d) for d, v in e if d[:4] not in ("2008", "2009", "2020")])) if e else None}
    ok = passes(a, h) and a["mean"] >= bar
    return s, a, h, ok, f"{what}: {a['mean']:+.2%} net a trade over the average member (t {a['t']:.1f} by day, {a['n']} trades on {a['clusters']} days), median {a.get('median', 0):+.2%}; halves {h[0]['mean']:+.2%} and {h[1]['mean']:+.2%}"


def b40_quiet_drop(archive):
    r = shocks(stock_panel(archive), "down")
    s, a, h, ok, txt = _shock_out([x for x in r if x[2]], 0.005, "S&P 500 stocks down 8% against the market on ordinary volume, next open, five sessions")
    s["loud"] = clustered([v for _, v, q in r if not q], [d for d, _, q in r if not q])
    return _out(s, a["n"], "inconclusive" if a["n"] < 200 else late(ok, s["from_2015"]["mean"], 0.005), f"{txt}; on heavy volume {s['loud']['mean']:+.2%} (t {s['loud']['t']:.1f}, {s['loud']['n']})")


def b40_loud_jump(archive):
    r = shocks(stock_panel(archive), "up", hold=40)
    s, a, h, ok, txt = _shock_out(r, 0.005, "S&P 500 stocks up 8% against the market on triple volume and a strong close, next open, 40 sessions")
    s["events"]["t_by_month"] = clustered([v for _, v, _ in r], [d[:7] for d, _, _ in r])["t"]
    ok = ok and s["events"]["t_by_month"] >= 2.5
    return _out(s, a["n"], "inconclusive" if a["n"] < 400 else late(ok, s["from_2015"]["mean"], 0.005), f"{txt}; t by month {s['events']['t_by_month']:.1f}")


# ------------------------------------------------------------------ the balanced book

def balanced(px: dict, bill: dict, look: int = 60, cost: float = 0.0002) -> dict:
    """Month-end weights on SPY, IEF and GLD in inverse proportion to 60-session volatility; daily returns above bills."""
    days = sorted(set.intersection(*(set(v) for v in px.values())))
    names = sorted(px)
    X = np.array([[px[n][d] for n in names] for d in days])
    R = X[1:] / X[:-1] - 1
    b, last, bk = [], 0.0, sorted(bill)
    q = 0
    for d in days[1:]:
        while q < len(bk) and bk[q] < d:
            last, q = bill[bk[q]], q + 1
        b.append(last / 100 / 252)
    E = R - np.array(b)[:, None]
    w, out, inv = None, [], []
    for i in range(look, len(R)):
        if w is None or days[i][:7] != days[i + 1][:7]:
            sd = R[i - look:i].std(0, ddof=1)
            t = (1 / sd) / (1 / sd).sum()
            c = cost * np.abs(t - (w if w is not None else 0)).sum()
            w = t
        else:
            c = 0.0
        out.append(w @ E[i] - c)
        w = w * (1 + R[i]) / (1 + w @ R[i])
        inv.append(w)
    return {"day": days[look + 1:], "book": np.array(out), "spy": E[look:, names.index("SPY")], "bill": np.array(b)[look:], "mean_weights": dict(zip(names, np.mean(inv, 0).tolist()))}


def sharpe_gap(a, b, block: int = 63, draws: int = 5000, seed: int = 1127) -> dict:
    a, b = np.asarray(a), np.asarray(b)
    f = lambda x: x.mean(-1) / x.std(-1) * math.sqrt(252)
    rng, n = np.random.default_rng(seed), len(a)
    g = np.empty(draws)
    for q in range(draws):
        i = ((rng.integers(0, n, n // block + 1)[:, None] + np.arange(block)) % n).ravel()[:n]
        g[q] = f(a[i]) - f(b[i])
    return {"gap": float(f(a) - f(b)), "p": float((g <= 0).mean()), "lo": float(np.quantile(g, 0.05)), "a": float(f(a)), "b": float(f(b))}


def b40_balanced(archive):
    px = {}
    for s in ("SPY", "IEF", "GLD"):
        px[s] = {r["observed_at"][:10]: float(r["value"]["adjclose"]) for r in archive.load(f"daily-history-{s}") if r["value"].get("adjclose")}
    bill = {}
    for r in archive.load("fred-DTB3"):
        try:
            bill[r["observed_at"][:10]] = float(r["value"]["value"] if isinstance(r["value"], dict) else r["value"])
        except (TypeError, ValueError, KeyError):
            pass
    t = balanced(px, bill)
    k = len(t["book"]) // 2
    g, h = sharpe_gap(t["book"], t["spy"]), [sharpe_gap(t["book"][:k], t["spy"][:k]), sharpe_gap(t["book"][k:], t["spy"][k:])]
    lev = min(2.0, float(t["spy"].std() / t["book"].std()))
    lv = t["book"] * lev - (lev - 1) * 0.01 / 252 + t["bill"]
    s = {"sharpe": g, "halves": h, "weights": t["mean_weights"], "book": perf(t["book"] + t["bill"], 252), "spy": perf(t["spy"] + t["bill"], 252), "levered": {"times": lev, **perf(lv, 252)}, "from": t["day"][0], "to": t["day"][-1]}
    ok = g["p"] < 0.05 and all(x["gap"] > 0 for x in h)
    return _out(s, len(t["book"]), "supported" if ok else "not_supported",
                f"stocks, Treasuries and gold in equal risk: Sharpe {g['a']:.2f} against SPY's {g['b']:.2f} (p {g['p']:.3f}); halves {h[0]['a']:.2f} v {h[0]['b']:.2f} and {h[1]['a']:.2f} v {h[1]['b']:.2f}; "
                f"{s['book']['yearly']:.1%} a year, worst drawdown {s['book']['worst_drawdown']:.0%}, against {s['spy']['yearly']:.1%} and {s['spy']['worst_drawdown']:.0%}; at {lev:.1f} times, {s['levered']['yearly']:.1%} and {s['levered']['worst_drawdown']:.0%}")


HARNESSES = {f.__name__: f for f in (b40_alt_bleed, b40_listing_fade, b40_coin_trend, b40_january_losers, b40_quiet_drop, b40_loud_jump, b40_balanced)}
THEORY_MAP = dict(zip(("T-1121", "T-1122", "T-1123", "T-1124", "T-1125", "T-1126", "T-1127"), HARNESSES))
BUNDLES = {**{h: COINS for h in ("b40_alt_bleed", "b40_listing_fade", "b40_coin_trend")}, **{h: STOCKS for h in ("b40_january_losers", "b40_quiet_drop", "b40_loud_jump")},
           "b40_balanced": ["daily-history-SPY", "daily-history-IEF", "daily-history-GLD", "fred-DTB3"]}
