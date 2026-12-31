"""Batch 58, 2026-12-31: T-1200 to T-1206, streak bets on five coins that win and lose together. Written before any number was read.

Direction only, on Coinbase minutes: a boundary value is the four-price mean of the minute that ends at the quarter hour. A run is three or more windows one
way; a missing minute breaks it; no change counts as up. Readings fixed here: T-1200 counts coin windows against its smallest sample. T-1201 and T-1203 use windows for which all
five coins have values from three windows before to the end. T-1203's correlation is Pearson's for each pair on the 2025 windows in which both were on a run the
same way, averaged by count; a window belongs to the size of its larger side. T-1204 uses the exact expectation over all reshuffles in place of 5,000
drawn ones, and its interval draws whole days. T-1205 takes days until 500 bets are reached and keeps the last day whole; inside each of the ten blocks the
clean level is the block's own. The three tests of the Holm family (T-1200, T-1201, T-1206) must also reach p < 0.05/3, the strictest step."""

from __future__ import annotations

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch32_updown_horizons import BTC, COINS, EARLY, LATE
from mandel.experiments.batch6_surf import _out

EDGES = "coinbase-boundary-minutes-2023-2026"
T25, T26, END, LO22 = 1735689600, 1767225600, 1797897600, 1640995200
DAY, LEFT, DRAWS, HOLM = 96, 860.5, 5000, 0.05 / 3
FULL = [f"coinbase-1m-{c}-{m}" for c in COINS for m in LATE]
OLD = [f"coinbase-1m-{BTC}-{m}" for m in EARLY[:36]]


def grid(rows, t0: int, t1: int, coins=COINS, shift: int = 60) -> tuple:
    """Log four-price mean and log close by coin and boundary; ``shift`` 60 is the minute that ends at the boundary, 0 the one that starts there."""
    n = (t1 - t0) // 900 + 1
    V, S = np.full((len(coins), n), np.nan), np.full((len(coins), n), np.nan)
    at = {c: k for k, c in enumerate(coins)}
    for r in rows:
        if r["kind"] == "coverage":
            continue
        v = r["value"]
        i, rem = divmod(int(v["t"]) + shift - t0, 900)
        p = [v[k] for k in ("open", "high", "low", "close")]
        if rem == 0 and 0 <= i < n and min(p) > 0:
            V[at[v["symbol"]], i], S[at[v["symbol"]], i] = np.log(np.mean(p)), np.log(p[3])
    return V, S


def runs(d: np.ndarray) -> tuple:
    """(length, direction) of the run that ended just before each window, by row; 0 after a missing window."""
    L, U = np.zeros(d.shape, int), np.zeros(d.shape, bool)
    for c in range(len(d)):
        run, up0 = 0, False
        for i, x in enumerate(d[c].tolist()):
            L[c, i], U[c, i] = run, up0
            if x != x:
                run = 0
            else:
                u = x >= 0
                run, up0 = (run + 1 if run and u == up0 else 1), u
    return L, U


def bets(d: np.ndarray) -> tuple:
    """(on a run and scoreable, run direction, run length, 1 if the window turned)."""
    L, U = runs(d)
    return (L >= 3) & np.isfinite(d), U, L, ((d >= 0) != U).astype(float)


def whole(d: np.ndarray) -> np.ndarray:
    """Windows with every coin's value known from three windows before to the end."""
    ok = np.isfinite(d).all(0)
    return ok & np.r_[False, ok[:-1]] & np.r_[False, False, ok[:-2]] & np.r_[False, False, False, ok[:-3]]


def before(d: np.ndarray, L: np.ndarray) -> np.ndarray:
    """Root mean square of the 96 windows that ended before each run began; NaN where one is missing."""
    out = np.full(d.shape, np.nan)
    for c in range(len(d)):
        sq, bad = np.r_[0, np.cumsum(np.nan_to_num(d[c]) ** 2)], np.r_[0, np.cumsum(~np.isfinite(d[c]))]
        k = np.arange(d.shape[1]) - L[c]
        g = (k >= DAY)
        a = np.where(g, k, DAY)
        ok = g & (bad[a] == bad[a - DAY]) & (sq[a] > sq[a - DAY])
        out[c, ok] = np.sqrt((sq[a] - sq[a - DAY])[ok] / DAY)
    return out


def draws(days: np.ndarray, cols: np.ndarray, seed: int, n: int = DRAWS) -> tuple:
    """Column sums, and the same over ``n`` draws of whole days. cols: rows x columns."""
    u, k = np.unique(days, return_inverse=True)
    M = np.zeros((len(u), cols.shape[1]))
    np.add.at(M, k, cols)
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=n).astype(float)
    return M.sum(0), w @ M


def ci(x) -> list:
    return [float(q) for q in np.nanquantile(x, [0.025, 0.975])]


def share(M: np.ndarray, Y: np.ndarray, day: np.ndarray, seed: int = 58) -> dict:
    """Coins averaged within a window, windows averaged, errors by day."""
    n = M.sum(0)
    j = n > 0
    m = (Y * M).sum(0)[j] / n[j]
    tot, b = draws(day[j], np.column_stack([m, np.ones(j.sum())]), seed)
    b = b[:, 0] / b[:, 1]
    p = float(tot[0] / tot[1])
    half = day[j] < np.median(np.unique(day[j]))
    return {"windows": int(j.sum()), "coin_windows": int(n.sum()), "share": p, "t": float((p - 0.5) / b.std()), "low": ci(b)[0], "high": ci(b)[1], "halves": [float(m[half].mean()), float(m[~half].mean())]}


def own_part(d: np.ndarray) -> np.ndarray:
    """Each coin's move less the mean of the others; missing unless all are there."""
    return d - (d.sum(0) - d) / (len(d) - 1)


def linked_walk(n: int, noise: float, rho: float = 0.8, sd: float = 0.003, seed: int = 6, k: int = 5) -> np.ndarray:
    r = np.random.default_rng(seed)
    x = sd * (np.sqrt(rho) * r.normal(size=n) + np.sqrt(1 - rho) * r.normal(size=(k, n)))
    return np.cumsum(x, axis=1) + noise * r.normal(size=(k, n))


def load(archive) -> dict:
    V, S = grid(archive.load(EDGES), T25, END)
    d = np.diff(V, axis=1)
    t = T25 + 900 * np.arange(d.shape[1])
    return {"V": V, "S": S, "d": d, "t": t, "day": t // 86400, "y26": t >= T26}


def b58_own_part_turns(archive):
    if miss := _need(archive, [EDGES, *FULL]):
        return _out({"missing": miss[:5]}, 0, "inconclusive", "not archived")
    sim = {}
    for lab, nz in (("no_noise", 0.0), ("two_bp_noise", 2e-4)):
        o = own_part(np.diff(linked_walk(300000, nz), axis=1))
        M, _, _, Y = bets(o)
        sim[lab] = share(M, Y, np.arange(o.shape[1]) // DAY)
    if abs(sim["no_noise"]["t"]) > 3:
        return _out({"walk": sim}, 0, "inconclusive", "the code finds a turn on a random walk, so nothing was read")
    X = load(archive)
    o = own_part(X["d"])
    M, U, _, Y = bets(o)
    a, b = (share(M & y, Y, X["day"]) for y in (~X["y26"], X["y26"]))
    F, _ = grid((r for n in FULL for r in archive.load(n)), T25, END, shift=0)
    fresh = own_part(X["V"][:, 1:] - F[:, :-1])
    f = share(M & X["y26"] & np.isfinite(fresh), ((fresh >= 0) != U).astype(float), X["day"])
    c = X["d"].mean(0)[None]
    Mc, _, _, Yc = bets(c)
    Mw, _, _, Yw = bets(X["d"])
    z = ~X["y26"]
    res = {"walk": sim, "2025": a, "2026": b, "2026_fresh_start": f, "common_part_2025": share(Mc & z, Yc, X["day"]), "common_part_2026": share(Mc & ~z, Yc, X["day"]), "whole_move_2025": share(Mw & z, Yw, X["day"]),
           "whole_move_2026": share(Mw & ~z, Yw, X["day"]), "by_coin_2025": {k: share((M & z)[i:i + 1], Y[i:i + 1], X["day"])["share"] for i, k in enumerate(COINS)}}
    ok = a["share"] >= 0.515 and a["t"] >= 3 and min(a["halves"]) > 0.5 and f["low"] > 0.5
    v = "inconclusive" if a["coin_windows"] < 20000 else "supported" if ok else "not_supported" if a["high"] < 0.515 else "inconclusive"
    return _out(res, a["coin_windows"], v, f"a coin's own part after three windows its own way, 2025: turns {100 * a['share']:.2f}% ({100 * a['low']:.2f} to {100 * a['high']:.2f}, t {a['t']:.1f}); 2026 {100 * b['share']:.2f}%, with a fresh start value {100 * f['share']:.2f}% "
                f"(from {100 * f['low']:.2f}); the part all coins share turns {100 * res['common_part_2025']['share']:.2f}% in 2025 and {100 * res['common_part_2026']['share']:.2f}% in 2026; 2 bp of noise alone gives {100 * sim['two_bp_noise']['share']:.2f}%. Direction only")


def head_start(X: dict, U: np.ndarray, vol: np.ndarray) -> np.ndarray:
    """T-1182's chance of a turn from the head start alone."""
    from scipy.special import ndtr
    return ndtr(np.where(U, -1, 1) * (X["S"] - X["V"])[:, :-1] / (vol / 30 * np.sqrt(LEFT)))


def contrast(A: np.ndarray, B: np.ndarray, day: np.ndarray, seed: int = 1201) -> dict:
    """Mean of A less mean of B; both by window with NaN where a window is in neither."""
    a, b = np.isfinite(A), np.isfinite(B)
    j = a | b
    s, w = draws(day[j], np.column_stack([np.nan_to_num(A), a, np.nan_to_num(B), b])[j], seed)
    g = lambda q: q[..., 0] / q[..., 1] - q[..., 2] / q[..., 3]
    x = g(w)
    return {"diff": float(g(s)), "low": ci(x)[0], "high": ci(x)[1], "se": float(np.nanstd(x)), "p": float(np.mean(x <= 0)), "n": [int(a.sum()), int(b.sum())], "means": [float(s[0] / s[1]), float(s[2] / s[3])]}


def per_window(M: np.ndarray, Z: np.ndarray) -> np.ndarray:
    n = M.sum(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n > 0, np.where(M, Z, 0).sum(0) / n, np.nan)


def b58_alone_or_together(archive):
    if miss := _need(archive, [EDGES]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived")
    X = load(archive)
    M, U, L, Y = bets(X["d"])
    vol = before(X["d"], L)
    net = Y - head_start(X, U, vol)
    ok = whole(X["d"])
    on, up, dn = M.sum(0), (M & U).sum(0), (M & ~U).sum(0)
    good = M & np.isfinite(net)
    same = np.where(up >= dn, M & U, M & ~U)
    size = np.abs(X["V"][:, :-1] - np.take_along_axis(X["V"], np.maximum(np.arange(X["d"].shape[1]) - L, 0), 1)) / (vol * np.sqrt(np.maximum(L, 1)))
    cuts = np.nanquantile(size[good & ~X["y26"]], [1 / 3, 2 / 3])
    third = np.searchsorted(cuts, np.nan_to_num(size))
    def run(Z, keep=None, coins=slice(None), win=None):
        k = ok if win is None else ok & win
        g = good if keep is None else good & keep
        sel = np.zeros_like(g)
        sel[coins] = g[coins]
        return contrast(per_window(sel & k & (on == 1), Z), per_window(sel & same & k & (np.maximum(up, dn) >= 4), Z), X["day"])
    a = run(net)
    y5, y6 = run(net, win=~X["y26"]), run(net, win=X["y26"])
    lone = per_window(good & ok & (on == 1), net)
    res = {"judged": a, "smallest_gap_found_with_80_percent_power": 2.8 * a["se"], "2025": y5, "2026": y6, "raw_turns": run(Y), "by_size_third": [run(net, third == q) for q in range(3)], "without_bitcoin": run(net, coins=slice(1, None)),
           "two_on_a_run": contrast(lone, per_window(good & ok & (on == 2), net), X["day"]), "three_on_a_run": contrast(lone, per_window(good & ok & (on == 3), net), X["day"])}
    n = sum(a["n"])
    passed = a["diff"] >= 0.01 and a["low"] > 0 and a["p"] < HOLM and min(y5["diff"], y6["diff"]) > 0
    v = "inconclusive" if n < 18000 else "supported" if passed else "not_supported" if a["high"] < 0.01 else "inconclusive"
    return _out(res, n, v, f"turns beyond the head start, one coin on a run {100 * a['means'][0]:+.2f} points, four or five together {100 * a['means'][1]:+.2f}: difference {100 * a['diff']:+.2f} ({100 * a['low']:+.2f} to {100 * a['high']:+.2f}); 2025 {100 * y5['diff']:+.2f}, "
                f"2026 {100 * y6['diff']:+.2f}; gaps under {100 * 2.8 * a['se']:.1f} points cannot be seen reliably; {a['n'][0]} and {a['n'][1]} windows. Direction only" + ("; the reverse holds" if a["high"] < 0 else ""))


def b58_window_cap(archive):
    if miss := _need(archive, [EDGES]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived")
    X = load(archive)
    M, _, L, Y = bets(X["d"])
    n, w = M.sum(0), np.where(M, 2 * Y - 1, 0).sum(0)
    vol = before(X["d"], L)
    size = np.nan_to_num(np.abs(X["V"][:, :-1] - np.take_along_axis(X["V"], np.maximum(np.arange(len(n)) - L, 0), 1)) / (vol * np.sqrt(np.maximum(L, 1))))
    pick = np.argmax(np.where(M, size + 1, 0), axis=0)
    top = np.where(n > 0, 2 * Y[pick, np.arange(len(n))] - 1, 0)
    P = {"none": w, **{f"cap_{c}": w * np.minimum(1, c / np.maximum(n, 1)) for c in (1, 2, 3)}, "largest_run_only": top}
    _, k = np.unique(X["day"], return_inverse=True)
    D = {q: np.bincount(k, x) for q, x in P.items()}
    N = len(D["none"])
    ix = np.random.default_rng(1202).integers(N, size=(DRAWS, N))
    r = lambda x: x.mean(-1) / x.std(-1, ddof=1)
    base = r(D["none"][ix])
    gain = {q: {"gain": float(r(x) / r(D["none"]) - 1), "low": ci(r(x[ix]) / base - 1)[0], "high": ci(r(x[ix]) / base - 1)[1]} for q, x in D.items() if q != "none"}
    a = gain["cap_2"]
    t0 = float(r(D["none"]) * N ** 0.5)
    rho = loss_facts(M, bets(X["d"])[1], Y, np.ones(len(n), bool))[1]
    kelly = {f"five coins at {f} Kelly each": {"share of best window stake": f * (1 + 4 * rho), "share of best growth": f * (1 + 4 * rho) * (2 - f * (1 + 4 * rho))} for f in (0.5, 0.25)}
    res = {"gains": gain, "daily_t_without_cap": t0, "ratio_without_cap": float(r(D["none"])), "worst_window": {q: float(x.min()) for q, x in P.items()}, "worst_day": {q: float(x.min()) for q, x in D.items()},
           "stakes_kept_by_cap_2": float(np.minimum(n, 2).sum() / n.sum()), "days": N, "pair_correlation": rho, "arithmetic": kelly}
    v = "inconclusive" if N < 700 or t0 < 2 else "supported" if a["high"] < 0.15 else "not_supported" if a["low"] > 0.15 else "inconclusive"
    return _out(res, N, v, f"flat stakes on five coins, {N} days: a cap of two stakes a window changes daily result over spread by {100 * a['gain']:+.1f}% ({100 * a['low']:+.1f} to {100 * a['high']:+.1f}) and keeps {100 * res['stakes_kept_by_cap_2']:.0f}% of the stakes; "
                f"worst day {res['worst_day']['none']:+.0f} stakes without and {res['worst_day']['cap_2']:+.0f} with; one stake a window {100 * gain['cap_1']['gain']:+.1f}%; daily t without a cap {t0:.1f}. Direction only, even odds, no price")


def loss_facts(M, U, Y, win) -> tuple:
    """(loss share of bets in windows with two or more on the same side, pair correlation of results averaged by count)."""
    a = b = 0
    num, den = 0.0, 0
    for side in (M & U, M & ~U):
        S = side & win & (side.sum(0) >= 2)
        a, b = a + float((S * (1 - Y)).sum()), b + int(S.sum())
    for i in range(len(M)):
        for j in range(i):
            k = M[i] & M[j] & (U[i] == U[j]) & win
            if k.sum() > 50:
                num, den = num + k.sum() * np.corrcoef(Y[i, k], Y[j, k])[0, 1], den + int(k.sum())
    return a / b, float(num / den)


def beta_all(p: float, rho: float, n: int) -> float:
    a, b = p * (1 - rho) / rho, (1 - p) * (1 - rho) / rho
    return float(np.prod([(a + j) / (a + b + j) for j in range(n)]))


def probit_all(p: float, rho: float, n: int) -> float:
    """The same from one shared normal factor, its weight set so that two bets have correlation rho."""
    from scipy.special import ndtr, ndtri
    z, w = np.polynomial.hermite_e.hermegauss(80)
    w = w / w.sum()
    f = lambda r, m: float(w @ ndtr((ndtri(p) + np.sqrt(r) * z) / np.sqrt(1 - r)) ** m)
    lo, hi = 1e-6, 0.99
    for _ in range(60):
        r = (lo + hi) / 2
        lo, hi = (r, hi) if (f(r, 2) - p * p) / (p * (1 - p)) < rho else (lo, r)
    return f(r, n)


def b58_all_lose_share(archive):
    if miss := _need(archive, [EDGES]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived")
    X = load(archive)
    M, U, _, Y = bets(X["d"])
    ok = whole(X["d"])
    p, rho = loss_facts(M, U, Y, ok & ~X["y26"])
    up, dn = (M & U).sum(0), (M & ~U).sum(0)
    side = np.where(up >= dn, M & U, M & ~U)
    k = side.sum(0)
    lose, win = (side & (Y > 0)).sum(0) == 0, (side & (Y == 0)).sum(0) == 0
    rows, tot = {}, 0
    for n in (3, 4, 5):
        q = ok & X["y26"] & (k == n)
        s, b = draws(X["day"][q], np.column_stack([lose[q], np.ones(q.sum())]), 1203)
        e = b[:, 0] / b[:, 1] - beta_all(p, rho, n)
        old = ok & ~X["y26"] & (k == n)
        rows[n] = {"windows": int(q.sum()), "observed": float(s[0] / s[1]), "predicted": beta_all(p, rho, n), "error": float(s[0] / s[1]) - beta_all(p, rho, n), "low": ci(e)[0], "high": ci(e)[1], "independent": p ** n, "probit": probit_all(p, rho, n),
                   "raw_2025": float(lose[old].mean()), "all_win": float(win[q].mean()), "all_win_predicted": beta_all(1 - p, rho, n), "after_up_runs": float(lose[q & (up >= dn)].mean()), "after_down_runs": float(lose[q & (up < dn)].mean())}
        tot += int(q.sum())
    res = {"loss_share_2025": p, "pair_correlation_2025": rho, "by_coins": rows, "seven_and_nine_coins_at_0.56": [beta_all(p, 0.56, 7), beta_all(p, 0.56, 9)]}
    R = rows.values()
    ok_ = all(abs(r["error"]) <= 0.04 and r["low"] > -0.06 and r["high"] < 0.06 for r in R)
    bad = any(abs(r["error"]) > 0.04 and (r["low"] > 0.04 or r["high"] < -0.04) for r in R)
    v = "inconclusive" if tot < 5000 else "supported" if ok_ else "not_supported" if bad else "inconclusive"
    return _out(res, tot, v, f"2025 gives a loss share of {100 * p:.1f}% and a pair correlation of {rho:.2f}; every bet lost in 2026, seen against predicted: " + "; ".join(f"{n} coins {100 * r['observed']:.1f}% against {100 * r['predicted']:.1f}% (separate bets {100 * r['independent']:.1f}%)" for n, r in rows.items())
                + f"; {tot} windows")


def expected_square(W: np.ndarray, group: np.ndarray, size: int = 48) -> float:
    """Mean over all reshuffles inside the groups of a block total's square; W is windows x copies or windows."""
    n = np.bincount(group)
    s, q = np.bincount(group, W), np.bincount(group, W * W)
    m, var = s / n, (q - s * s / n) / (n - 1)
    return float(np.sum(n / size * (size * var * (1 - size / n) + (size * m) ** 2)) / (n.sum() / size))


def spread_ratio(W: np.ndarray, group: np.ndarray, seed: int = 1204, size: int = 48) -> dict:
    """Variance of block totals over its expectation under reshuffles; interval from draws of whole days (two blocks each)."""
    T = W.reshape(-1, size).sum(1)
    den = expected_square(W, group, size) - T.mean() ** 2
    P = T.reshape(-1, 96 // size)
    ix = np.random.default_rng(seed).integers(len(P), size=(DRAWS, len(P)))
    b = P[ix].reshape(DRAWS, -1).var(1) / den
    return {"blocks": len(T), "ratio": float(T.var() / den), "low": ci(b)[0], "high": ci(b)[1]}


def month_half(t: np.ndarray) -> np.ndarray:
    m = t.astype("datetime64[s]").astype("datetime64[M]").astype(int)
    return np.unique((m - m.min()) * 2 + (t % 86400 >= 43200), return_inverse=True)[1]


def healthy(n: int, k: int, rho: float, p: float, group: np.ndarray, copies: int = 1000, seed: int = 4) -> tuple:
    """(mean ratio, block totals) of walks whose only link is between coins: after a run each coin turns with chance p, nothing else carries over."""
    from scipy.special import ndtri
    r, c = np.random.default_rng(seed), float(ndtri(p))
    run, up = np.zeros((copies, k), np.int32), np.zeros((copies, k), bool)
    G = group.max() + 1
    s, q, T, cur = np.zeros((G, copies)), np.zeros((G, copies)), np.zeros((n // 48, copies), np.float32), np.zeros(copies)
    for i in range(n):
        x = np.sqrt(rho) * r.standard_normal((copies, 1), np.float32) + np.sqrt(1 - rho) * r.standard_normal((copies, k), np.float32)
        on = run >= 3
        u = x > np.where(on, np.where(up, c, -c), 0)
        w = (on & (u != up)).sum(1) - p * on.sum(1)
        g = group[i]
        s[g] += w
        q[g] += w * w
        cur += w
        if i % 48 == 47:
            T[i // 48] = cur
            cur = np.zeros(copies)
        run, up = np.where(u == up, run, 0) + 1, u
    m = np.bincount(group)[:, None]
    var = (q - s * s / m) / (m - 1)
    den = (m / 48 * (48 * var * (1 - 48 / m) + (48 * s / m) ** 2)).sum(0) / (n / 48) - T.mean(0) ** 2
    return float((T.var(0) / den).mean()), T


def nights(V: np.ndarray, t0: int, copies: int) -> dict:
    d = np.diff(V, axis=1)
    n = d.shape[1] // 96 * 96
    d, t = d[:, :n], t0 + 900 * np.arange(n)
    M, _, _, Y = bets(d)
    p, group = float(Y[M].mean()), month_half(t)
    W = ((Y - p) * M).sum(0)
    rho = 0.0
    if len(d) > 1:
        g = [np.mean((d[i, k] >= 0) == (d[j, k] >= 0)) for i in range(len(d)) for j in range(i) if (k := np.isfinite(d[i]) & np.isfinite(d[j])).any()]
        rho = float(np.sin(np.pi / 2 * (2 * np.mean(g) - 1)))
    h, T = healthy(n, len(d), rho, p, group, copies)
    lines = np.quantile(T, [0.05, 0.01])
    B = W.reshape(-1, 48).sum(1)
    move = np.nan_to_num(d).mean(0).reshape(-1, 48).sum(1)
    worst = np.argsort(B)[:10]
    day = W.reshape(-1, 96).sum(1)
    return {**spread_ratio(W, group), "turn_share": p, "bets": int(M.sum()), "move_correlation": rho, "healthy_walk_ratio": h, "healthy_5_and_1_percent_lines": [float(x) for x in lines], "real_blocks_below": [float((B < x).mean()) for x in lines],
            "whole_day_variance_over_two_halves": float(day.var() / (2 * B.var())), "ten_worst": [{"from": str(np.datetime64(int(t[i * 48]), "h")), "total": float(B[i]), "market_move": float(move[i])} for i in worst]}


def b58_bad_nights(archive, copies: int = 1000):
    if miss := _need(archive, [EDGES, *OLD]):
        return _out({"missing": miss[:5]}, 0, "inconclusive", "not archived")
    B, _ = grid((r for n in OLD for r in archive.load(n)), LO22, T25, coins=(BTC,))
    res = {"bitcoin_2022_2024": nights(B, LO22, copies), "five_coins_2025_2026": nights(load(archive)["V"], T25, copies)}
    a, b = res.values()
    n = min(a["blocks"], b["blocks"])
    if max(abs(x["healthy_walk_ratio"] - 1) for x in (a, b)) > 0.03:
        return _out({k: v["healthy_walk_ratio"] for k, v in res.items()}, 0, "inconclusive", "stopped at the registered check: the healthy walk's ratio is not 1.00 within 0.03, so nothing was read")
    v = "inconclusive" if n < 1400 else "supported" if min(a["low"], b["low"]) > 0.85 and max(a["high"], b["high"]) < 1.15 else "not_supported" if max(a["low"], b["low"]) > 1.15 else "inconclusive"
    return _out(res, n, v, f"spread of 12-hour results over what chance alone gives: bitcoin 2022 to 2024 {a['ratio']:.2f} ({a['low']:.2f} to {a['high']:.2f}), five coins 2025 and 2026 {b['ratio']:.2f} ({b['low']:.2f} to {b['high']:.2f}); blocks worse than a healthy "
                f"rule's worst 5%: {100 * a['real_blocks_below'][0]:.1f}% and {100 * b['real_blocks_below'][0]:.1f}%, worst 1%: {100 * a['real_blocks_below'][1]:.1f}% and {100 * b['real_blocks_below'][1]:.1f}%. Direction only")


def day_sums(n: np.ndarray, s: np.ndarray, k: np.ndarray) -> np.ndarray:
    """By day: bets, turns, and the squares a window-clustered error needs."""
    return np.column_stack([np.bincount(k, x) for x in (n, s, s * s, s * n, n * n)])


def books(D: np.ndarray, level: float, targets=(500,), draws_: int = 10000, seed: int = 1205) -> dict:
    """Whole days drawn until each number of bets is reached. Share of books in which each alarm says the turn share fell below ``level``."""
    r = np.random.default_rng(seed)
    need = int(max(targets) / D[:, 0].mean() * 1.6) + 6
    C = np.cumsum(D[r.integers(len(D), size=(draws_, need))], axis=1)
    out = {}
    n, s, ss, sn, nn = (C[:, :, i] for i in range(5))
    m = s / n
    se = np.sqrt(np.maximum(ss - 2 * m * sn + m * m * nn, 1e-9)) / n
    sig2 = se ** 2 * n
    tau, a = 1 / 500, 0.10
    rad = np.sqrt(sig2 * (n * tau + 1) / (n * n * tau) * np.log((n * tau + 1) / a ** 2))
    ever = np.cumsum((n >= 100) & (level - m > rad), axis=1) > 0
    row = np.arange(draws_)
    for t in targets:
        j = np.argmax(n >= t, axis=1)
        z = m[row, j] - level
        out[t] = {"each_bet_separate": float(np.mean(z / np.sqrt(level * (1 - level) / n[row, j]) < -1.645)), "by_window": float(np.mean(z / se[row, j] < -1.645)), "looked_at_every_day": float(ever[row, j].mean()), "mean_bets": float(n[row, j].mean())}
    return out


def b58_alarm(archive):
    if miss := _need(archive, [EDGES]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived")
    X = load(archive)
    M, _, _, Y = bets(X["d"])
    n, s = M.sum(0).astype(float), (M * Y).sum(0)
    u, k = np.unique(X["day"], return_inverse=True)
    D, N = day_sums(n, s, k), int(n.sum())
    keep = D[:, 0] > 0
    p = float(s.sum() / n.sum())
    clean = books(D[keep], p, (500, 1000, 2000))
    r, flips = np.random.default_rng(12), []
    for _ in range(20):
        f = r.random(len(n)) < 0.5
        flips.append(day_sums(n, np.where(f, n - s, s), k)[keep])
    dead = books(np.concatenate(flips), p, (500, 1000, 2000), seed=13)
    parts = [books(b, float(b[:, 1].sum() / b[:, 0].sum()), draws_=4000, seed=i)[500] for i, b in enumerate(np.array_split(D[keep], 10))]
    def band(q):
        x = np.array([z[q] for z in parts])
        c, e = clean[500][q], 1.96 * x.std(ddof=1) / 10 ** 0.5
        return {"share": c, "simulation": 1.96 * float(np.sqrt(c * (1 - c) / 10000)), "blocks_mean": float(x.mean()), "blocks_low": float(x.mean() - e), "blocks_high": float(x.mean() + e)}
    a, b = band("each_bet_separate"), band("by_window")
    res = {"turn_share": p, "false_alarms": clean, "rule_really_dead": dead, "separate": a, "window": b, "bets": N}
    good = a["share"] - a["simulation"] >= 0.10 and a["blocks_low"] >= 0.10 and b["share"] + b["simulation"] <= 0.07 and b["blocks_high"] <= 0.07
    bad = a["share"] + a["simulation"] < 0.10 or b["share"] - b["simulation"] > 0.07
    v = "inconclusive" if N < 30000 else "supported" if good else "not_supported" if bad else "inconclusive"
    return _out(res, N, v, f"500 streak bets with nothing wrong: an alarm that counts every bet as separate goes off {100 * a['share']:.1f}% of the time (ten blocks {100 * a['blocks_low']:.1f} to {100 * a['blocks_high']:.1f}), one that counts windows {100 * b['share']:.1f}% "
                f"({100 * b['blocks_low']:.1f} to {100 * b['blocks_high']:.1f}); 5% is meant. A rule that has died (turns 50% in place of {100 * p:.1f}%) is caught by the window alarm {100 * dead[500]['by_window']:.0f}% of the time after 500 bets, "
                f"{100 * dead[1000]['by_window']:.0f}% after 1,000 and {100 * dead[2000]['by_window']:.0f}% after 2,000")


def pair_corr(s: np.ndarray) -> np.ndarray:
    """Pearson from sums (n, a, b, ab) of two 0/1 results on the last axis."""
    n, a, b, ab = (s[..., i] for i in range(4))
    with np.errstate(invalid="ignore", divide="ignore"):
        return (ab / n - a * b / n ** 2) / np.sqrt(a / n * (1 - a / n) * b / n * (1 - b / n))


def b58_big_runs_together(archive):
    if miss := _need(archive, [EDGES]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived")
    X = load(archive)
    d, N = X["d"], X["d"].shape[1]
    M, U, L, Y = bets(d)
    size = np.abs(X["V"][:, :-1] - np.take_along_axis(X["V"], np.maximum(np.arange(N) - L, 0), 1)) / (before(d, L) * np.sqrt(np.maximum(L, 1)))
    P = [(i, j) for i in range(5) for j in range(i)]
    Z, used = {}, np.zeros(N, bool)
    big = np.abs(d) > np.nanmedian(np.abs(d), axis=1)[:, None]
    def table(extra):
        cols = np.zeros((N, 10, 3, 4))
        for q, (i, j) in enumerate(P):
            z = (size[i] + size[j]) / 2
            k = M[i] & M[j] & (U[i] == U[j]) & np.isfinite(z)
            cut = np.quantile(z[k & ~X["y26"]], [1 / 3, 2 / 3])
            g = np.searchsorted(cut, np.nan_to_num(z), side="right")
            h = k & extra(i, j)
            used[k & X["y26"]] = True
            cols[h, q, g[h]] = np.column_stack([np.ones(h.sum()), Y[i, h], Y[j, h], Y[i, h] * Y[j, h]])
        return cols.reshape(N, -1)
    def read(cols, win):
        s, b = draws(X["day"][win], cols[win], 1206, 3000)
        def avg(v):
            v = v.reshape(*v.shape[:-1], 10, 3, 4)
            c, n = pair_corr(v), v[..., 0]
            return (np.nan_to_num(c) * n).sum(-2) / n.sum(-2)
        a, x = avg(s), avg(b)
        e = x[:, 2] - x[:, 0]
        return {"by_third": [float(q) for q in a], "diff": float(a[2] - a[0]), "low": ci(e)[0], "high": ci(e)[1], "se": float(e.std()), "p": float((e <= 0).mean())}
    allc = table(lambda i, j: np.ones(N, bool))
    a, o = read(allc, X["y26"]), read(allc, ~X["y26"])
    n = int(used.sum())
    res = {"2026": a, "2025": o, "smallest_gap_found_with_80_percent_power": 2.8 * a["se"], "after_up_runs": read(table(lambda i, j: U[i]), X["y26"]), "after_down_runs": read(table(lambda i, j: ~U[i]), X["y26"]),
           "only_large_outcome_moves": read(table(lambda i, j: big[i] & big[j]), X["y26"]), "windows": n}
    good = a["diff"] >= 0.05 and a["low"] > 0 and a["p"] < HOLM and o["diff"] > 0
    v = "inconclusive" if n < 6000 else "supported" if good else "not_supported" if a["high"] < 0.05 else "inconclusive"
    return _out(res, n, v, f"pair correlation of streak-bet results in 2026 by the size of the shared run, small, middle, large: {a['by_third'][0]:.2f}, {a['by_third'][1]:.2f}, {a['by_third'][2]:.2f}; large less small {a['diff']:+.3f} ({a['low']:+.3f} to {a['high']:+.3f}); "
                f"2025 {o['diff']:+.3f}; gaps under {2.8 * a['se']:.2f} cannot be seen reliably; {n} windows")


HARNESSES = {"b58_own_part_turns": b58_own_part_turns, "b58_alone_or_together": b58_alone_or_together, "b58_window_cap": b58_window_cap, "b58_all_lose_share": b58_all_lose_share, "b58_bad_nights": b58_bad_nights, "b58_alarm": b58_alarm,
             "b58_big_runs_together": b58_big_runs_together}
THEORY_MAP = dict(zip([f"T-{n}" for n in range(1200, 1207)], HARNESSES))
BUNDLES = {h: [EDGES] for h in HARNESSES} | {"b58_own_part_turns": [EDGES, *FULL], "b58_bad_nights": [EDGES, *OLD]}
