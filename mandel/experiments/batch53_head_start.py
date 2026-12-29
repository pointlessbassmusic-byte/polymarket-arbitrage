"""Batch 53, 2026-12-29: T-1182, T-1186 and T-1179. Written before any result was read.

T-1182: a window's start value is the mean of the minute before it, so spot already stands away from it at the open. That gives an exact chance of a turn
with no forecast in it. Is anything left of the 15-minute reversal, and of T-1165's model, once that chance is taken off? T-1186: does spot give part of a
large head start back? T-1179: the bounce-short (T-556) on the 23 other hours a day can start at, at the fees really charged.
Settlement stand-in: the four-price mean of the minute that ends at the boundary. Candles are stamped by their open time. Readings fixed here: gap and
returns in logs; a call needs all 96 quarter hours before the run; T-1186 clusters by UTC day and uses every window, after a run or not."""

from __future__ import annotations

import numpy as np

from mandel.data.binance_minutes import name
from mandel.experiments import batch51_which_streaks_turn as S
from mandel.experiments import batch7_crypto as K
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch32_updown_horizons import BTC, COINS, EARLY, LATE, NEED
from mandel.experiments.batch40_own_ideas import clustered
from mandel.experiments.batch6_surf import _out

W, DAY, LEFT = 15, 96, 860.5
HOURLY = [f"coinbase-hourly-{c}" for c in K.T556_COINS]
B_YEARS = (2023, 2024, 2025)
NEED_86 = [name(y) for y in B_YEARS] + [f"coinbase-1m-{BTC}-{y}-{m:02d}" for y in B_YEARS for m in range(1, 13)]


def boundaries(a) -> tuple:
    """(log value, log spot) at quarter hour i, from the minute before it; a: minute by open, high, low, close, volume."""
    n = len(a) // W
    v, s = np.full(n + 1, np.nan), np.full(n + 1, np.nan)
    v[1:], s[1:] = np.log(a[W - 1::W, :4].mean(1)), np.log(a[W - 1::W, 3])
    return v, s


def chances(t0: int, a, scale: float = 1.0) -> tuple:
    """(stamps, chance of a turn from the head start alone, 1 if it turned) after runs of three or more."""
    from scipy.special import ndtr
    v, s = boundaries(a)
    d = np.diff(v)
    sq, bad = (np.concatenate([[0], np.cumsum(x)]) for x in (np.nan_to_num(d) ** 2, ~np.isfinite(d)))
    T, Q, Y, run, up0 = [], [], [], 0, None
    for i in range(len(d)):
        k = i - run
        if run >= 3 and np.isfinite(d[i]) and k >= DAY and bad[i] == bad[k - DAY] and sq[k] > sq[k - DAY]:
            sig = scale * np.sqrt((sq[k] - sq[k - DAY]) / DAY / 900)
            T.append(t0 + 900 * i)
            Q.append(ndtr((-1 if up0 else 1) * (s[i] - v[i]) / (sig * np.sqrt(LEFT))))
            Y.append(int((d[i] >= 0) != up0))
        if not np.isfinite(d[i]):
            run, up0 = 0, None
        else:
            u = bool(d[i] >= 0)
            run, up0 = run + 1 if u == up0 else 1, u
    return np.array(T, np.int64), np.array(Q), np.array(Y, float)


def year(t):
    return 1970 + (np.asarray(t) // 86400 / 365.2425).astype(int)


def left(T, Q, Y) -> dict:
    r = clustered(Y - Q, T // 86400)
    r["se"] = abs(r["mean"] / r["t"]) if r["t"] else None
    return {**r, "turned": float(Y.mean()), "chance": float(Q.mean())}


def slope(x, y, day) -> dict:
    """y on x with a constant, errors by day."""
    X = np.column_stack([np.ones(len(x)), x])
    V = np.linalg.inv(X.T @ X)
    b = V @ (X.T @ y)
    _, k = np.unique(day, return_inverse=True)
    e = y - X @ b
    G = np.column_stack([np.bincount(k, e * X[:, j]) for j in range(2)])
    se = float(np.sqrt((V @ (G.T @ G) @ V)[1, 1]))
    return {"n": len(x), "slope": float(b[1]), "se": se, "t": float(b[1] / se), "low95": float(b[1] - 1.96 * se)}


def walk(days: int, seed: int = 53) -> np.ndarray:
    """Minute bars of a random walk with twelve steps a minute."""
    r = np.random.default_rng(seed)
    x = np.cumsum(r.normal(0, 2e-4, (days * 1440, 12)).astype(np.float32).ravel().astype(float)).reshape(-1, 12)
    o = np.concatenate([[0], x[:-1, -1]])
    return np.exp(np.column_stack([o, np.maximum(o, x.max(1)), np.minimum(o, x.min(1)), x[:, -1], np.zeros(len(x))]))


def model_part(archive) -> tuple:
    """T-1165's picks: stamps, turned, model mask, size mask, head-start chance; five coins, 2026."""
    F = {}
    for c in COINS:
        t0, a = S.load(archive, c, EARLY + LATE if c == BTC else LATE)
        F[c] = (S.features(t0, a), dict(zip(*[x.tolist() for x in chances(t0, a)[:2]])))
    T, X, Y = F[BTC][0]
    tr = (T >= S.Y22) & (T < S.Y26)
    Z, k = S.squash(X[tr])
    w = S.fit(Z, Y[tr])
    P = [(f[0][f[0] >= S.Y26], f[1][f[0] >= S.Y26], f[2][f[0] >= S.Y26], q) for f, q in F.values()]
    T, X, Y = (np.concatenate([p[i] for p in P]) for i in range(3))
    Q = np.concatenate([[p[3].get(int(t), np.nan) for t in p[0]] for p in P])
    return T, Y, S.month_top(T, S.chance(w, S.squash(X, *k)[0])), S.month_top(T, X[:, 0]), Q


def b53_net_of_head_start(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    sim = left(*chances(0, walk(3000)))
    if abs(sim["mean"]) > 0.003 and abs(sim["t"]) > 2:
        return _out({"walk": sim}, 0, "inconclusive", f"the code gives {100 * sim['mean']:+.2f} points on a random walk, so nothing was read")
    t0, a = S.load(archive, BTC, EARLY)
    T, Q, Y = chances(t0, a)
    A = left(T, Q, Y)
    yr = {int(y): left(T[year(T) == y], Q[year(T) == y], Y[year(T) == y]) for y in np.unique(year(T)) if (year(T) == y).sum() > 500}
    other = {f"sigma x {k}": left(*chances(t0, a, k)) for k in (0.5, 2.0)}
    cal = slope(Q, Y, T // 86400)
    T, Y, M, Z, q = model_part(archive)
    ok = np.isfinite(q)
    B, gross = (S.compare(T[ok], y[ok], M[ok], Z[ok]) for y in (Y - np.nan_to_num(q), Y))
    a_ok = A["mean"] >= 0.02 and A["t"] >= 3 and all(v["mean"] > 0 for v in yr.values())
    b_ok = B["high95"] < 0.01
    res = {"walk": sim, "A": A, "A_by_year": yr, "A_other_sigma": other, "slope_of_turn_on_chance": cal, "B_net": B, "B_gross": gross, "A_reads": "pass" if a_ok else "refuted" if A["mean"] + 1.96 * (A["se"] or 0) < 0.02 else "open", "B_reads": "pass" if b_ok else "refuted" if B["low95"] > 0.01 else "open"}
    v = "supported" if a_ok and b_ok else "not_supported" if "refuted" in (res["A_reads"], res["B_reads"]) else "inconclusive"
    return _out(res, A["n"], v, f"BTC 2022 to 2025 after runs: turned {100 * A['turned']:.2f}%, head-start chance {100 * A['chance']:.2f}%, left {100 * A['mean']:+.2f} points (t {A['t']:.1f}), by year " + ", ".join(f"{y} {100 * x['mean']:+.1f}" for y, x in yr.items())
                + f" ({res['A_reads']}); the model's gain over size in 2026 is {100 * gross['difference']:+.2f} points before and {100 * B['difference']:+.2f} ({100 * B['low95']:+.2f} to {100 * B['high95']:+.2f}) after ({res['B_reads']}). Direction only")


def b53_give_back(archive):
    if miss := _need(archive, NEED_86):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    t0, a = S.load(archive, BTC, [f"{y}-{m:02d}" for y in B_YEARS for m in range(1, 13)])
    v, s = boundaries(a)
    C = np.full(len(a) + 1440, np.nan)
    for y in B_YEARS:
        for r in archive.load(name(y)):
            i = (r["value"]["day"] * 86400 - t0) // 60
            if 0 <= i < len(a):
                C[i:i + 1440] = [np.nan if x is None else x for x in r["value"]["close"]]
    C = np.log(C[:len(a)])
    q = np.arange(1, len(a) // W - 1)
    h, k = (s - v)[q], q * W                                              # minute k is the first of the window
    R = {m: C[k + m - 1] - C[k - 1] for m in (1, 5, 15)} | {"15, one minute late": C[k + 14] - C[k]}
    good = np.isfinite(h) & np.all([np.isfinite(x) for x in R.values()], 0)
    T = t0 + 900 * q
    mo = T.astype("datetime64[s]").astype("datetime64[M]").astype(int)
    top = np.zeros(len(q), bool)
    for m in np.unique(mo[good]):
        i = np.flatnonzero(good & (mo == m))
        top[i[np.argsort(-np.abs(h[i]), kind="stable")[:len(i) // 10]]] = True
    f = lambda m, y: slope(h[m], y[m], T[m] // 86400)
    J, yr = f(top, R[15]), {int(y): f(top & (year(T) == y), R[15])["slope"] for y in B_YEARS}
    res = {"judged": J, "by_year": yr, "to_minute": {str(m): f(top, x) for m, x in R.items()}, "other_nine_tenths": f(good & ~top, R[15]), "mean_absolute_head_start_bp": float(1e4 * np.abs(h[top]).mean())}
    ok = J["slope"] <= -0.10 and J["t"] <= -2.5 and max(yr.values()) < 0
    return _out(res, J["n"], "supported" if ok else "not_supported" if J["low95"] > -0.10 else "inconclusive",
                f"BTC 2023 to 2025, the tenth of windows with the largest head start ({res['mean_absolute_head_start_bp']:.1f} bp on average): spot's later move is {J['slope']:+.3f} of the head start (se {J['se']:.3f}, t {J['t']:.1f}); by year " + ", ".join(f"{y} {x:+.2f}" for y, x in yr.items()))


def clock_bars(rows: dict, h: int) -> dict:
    """Bars from hour h to hour h, named by the day they begin on; rows {hour stamp: (open, high, low, close)}."""
    by: dict = {}
    for t in sorted(rows):
        by.setdefault((t - 3600 * h) // 86400, []).append(rows[t])
    keep = [(d, x) for d, x in sorted(by.items()) if len(x) >= 20]
    A = np.array([(x[0][0], max(y[1] for y in x), min(y[2] for y in x), x[-1][3]) for _, x in keep], float).reshape(-1, 4)
    return {"days": [str(np.datetime64(int(d), "D")) for d, _ in keep], "open": A[:, 0], "high": A[:, 1], "low": A[:, 2], "close": A[:, 3]}


def b53_bounce_clocks(archive):
    if miss := _need(archive, HOURLY):
        return _out({"missing": miss}, 0, "inconclusive", "not archived: hourly candles (rule 9)")
    raw = {c: {int(r["value"]["t"]): tuple(r["value"][k] for k in ("open", "high", "low", "close")) for r in archive.load(n)} for c, n in zip(K.T556_COINS, HOURLY)}
    by = {}
    for h in range(24):
        coins = {c: clock_bars(x, h) for c, x in raw.items()}
        by[h] = K.short_trades(coins, K.child_signals(coins), last="2027", cost=0.0030)
    m = {h: float(np.mean([t["net"] for t in v])) for h, v in by.items()}
    rest = [h for h in range(24) if h]
    months = sorted({t["entry_day"][:7] for h in rest for t in by[h]})
    n, s = (np.array([[f([t["net"] for t in by[h] if t["entry_day"][:7] == k]) for k in months] for h in rest], float) for f in (len, sum))
    rng = np.random.default_rng(53)
    boot = [float(np.nanmean(s[:, i].sum(1) / np.where(n[:, i].sum(1), n[:, i].sum(1), np.nan))) for i in (rng.integers(len(months), size=len(months)) for _ in range(4000))]
    avg, (lo, hi), pos, N = float(np.mean([m[h] for h in rest])), np.quantile(boot, [0.025, 0.975]), sum(m[h] > 0 for h in rest), int(n.sum())
    res = {"average": avg, "low95": float(lo), "high95": float(hi), "positive_clocks": pos, "by_clock": m, "trades_by_clock": {h: len(v) for h, v in by.items()}, "midnight": m[0], "rank_of_midnight": 1 + sum(x > m[0] for x in m.values()), "new_york_midnight_utc5": m[5], "months": len(months), "midnight_was_a_lucky_cut": bool(avg < m[0] / 2)}
    ok = avg > 0 and lo > 0 and pos >= 18
    return _out(res, N, "inconclusive" if N < 1500 else "supported" if ok else "not_supported" if avg <= 0 else "inconclusive",
                f"bounce-short on DOGE and SHIB at 30 bp a round trip and funding paid, 23 other day starts: {100 * avg:+.2f}% a trade ({100 * lo:+.2f} to {100 * hi:+.2f}), {pos} of 23 above zero; midnight UTC {100 * m[0]:+.2f}%, rank {res['rank_of_midnight']} of 24; about {N // 23} trades a clock")


HARNESSES = {"b53_net_of_head_start": b53_net_of_head_start, "b53_give_back": b53_give_back, "b53_bounce_clocks": b53_bounce_clocks}
THEORY_MAP = {"T-1182": "b53_net_of_head_start", "T-1186": "b53_give_back", "T-1179": "b53_bounce_clocks"}
BUNDLES = {"b53_net_of_head_start": NEED, "b53_give_back": NEED_86, "b53_bounce_clocks": HOURLY}
