"""Batch 60, 2026-12-31: T-1181, T-1190, T-1214, T-1215, T-1216 on one-second coin prices, T-1224 on SPY minutes, T-1230 on a SPAC fund. Written before any result.

The value at second s is the Binance close stamped s - 1, as in batch 54. A window that ends at T settles on the mean of the values T - 60 to T - 1; a tie is Up.
Settlement in T-1181, T-1190 and T-1215 is built from the same prices, a stand-in for the venue's index. No contract price anywhere. Readings fixed here: prices
in dollars for T-1181 and T-1215, logs for T-1216 and for T-1214's Binance-only chance; days are UTC days of the window's end; T-1216 weighs BTC and ETH alike by averaging
their two ratios; a claim whose interval straddles its bar is inconclusive."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np

from mandel.data.binance_second_days import bundle, months, unpack
from mandel.data.binance_seconds import BACK, NAME, SETTLED
from mandel.experiments import batch54_last_half_minute as L
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import nw
from mandel.experiments.batch6_surf import _out

PAIRS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT")
TWO, LASTDAY = ("BTCUSDT", "ETHUSDT"), "2026-12-28"
N26 = [bundle(p, m) for p in TWO for m in months("2026-01", "2026-12")]
N25 = [bundle(p, m) for p in PAIRS for m in months("2025-01", "2026-12")]
N23 = [bundle("BTCUSDT", m) for m in months("2023-01", "2026-12")]
SPY1, SPYD = "alpaca-1m-sessions-spy-2026-12-22", "daily-history-SPY"
SPAC = [f"daily-history-{s}" for s in ("SPAQ", "SPCK", "SGOV", "BIL", "SPY")]
Z90 = 1.645


def ndtr(x):
    from scipy.special import ndtr as f
    return f(x)


def series(archive, pair: str, a: str, b: str) -> tuple:
    """(first second, closes, absent mask) over whole days a to b; a day not published is all absent."""
    d0, n = date.fromisoformat(a), (date.fromisoformat(b) - date.fromisoformat(a)).days + 1
    P, G = np.full(n * 86400, np.nan), np.ones(n * 86400, bool)
    for m in months(a[:7], b[:7]):
        for r in archive.load(bundle(pair, m)):
            k = (date.fromisoformat(r["value"]["day"]) - d0).days
            if 0 <= k < n:
                P[k * 86400:(k + 1) * 86400], G[k * 86400:(k + 1) * 86400] = unpack(r["value"])
    return (d0 - date(1970, 1, 1)).days * 86400, P, G


class Tape:
    """Sums over closes and over 5-second changes, read at any index in one step."""
    def __init__(self, P, G, log: bool = False):
        self.P, x = P, np.log(P) if log else P
        self.x, y = x, np.nan_to_num(x)
        self.C, self.A = np.r_[0, np.cumsum(y - np.nanmean(x))], np.r_[0, np.cumsum(G)]
        self.m = np.nanmean(x)
        n = len(P) // 5 * 5
        q = np.r_[np.zeros(5), (y[5:] - y[:-5]) ** 2][:n]
        self.K = np.cumsum(q.reshape(-1, 5), axis=0).ravel()

    def mean(self, a, n: int):
        """Mean of the n closes stamped a to a + n - 1."""
        return (self.C[a + n] - self.C[a]) / n + self.m

    def gone(self, a, n: int):
        return self.A[a + n] - self.A[a]

    def squares(self, e, n: int):
        """Sum of n squared 5-second changes, the last one ending at the close stamped e."""
        return self.K[e] - self.K[e - 5 * n]


def day_draws(day, cols, seed: int, n: int = 4000) -> tuple:
    u, k = np.unique(day, return_inverse=True)
    M = np.zeros((len(u), cols.shape[1]))
    np.add.at(M, k, cols)
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=n).astype(float)
    return M.sum(0), w @ M


# ---- T-1215: are near-certain windows as certain as they look?

BANDS = {"0.90-0.95": (0.90, 0.95), "0.95-0.99": (0.95, 0.99), "0.99-0.998": (0.99, 0.998)}


def lead_rows(tp: Tape, left: int, step: int = 900, vol: int = 720) -> tuple:
    """(window end index, chance of the leading side, 1 if it lost) with ``left`` of the 60 values still to come."""
    T = np.arange(5400, len(tp.P) + 1, step)
    ok = (tp.gone(T - step - 61, 60) < 5) & (tp.gone(T - 61, 60) < 5) & np.isfinite(tp.P[T - 2]) & (tp.gone(T - 5000, 4900) < 4900)
    T = T[ok]
    t = T - 1 - left
    strike, settle, now = tp.mean(T - step - 61, 60), tp.mean(T - 61, 60), tp.P[t - 1]
    exp = (tp.mean(T - 61, 60 - left) * (60 - left) + left * now) / 60 if left < 60 else now
    sig = np.sqrt(tp.squares(t - 1, vol) / vol / 5)
    sd = sig * np.sqrt(left * (left + 1) * (2 * left + 1) / 6) / 60
    good = (sd > 0) & np.isfinite(exp - strike)
    p = ndtr((exp - strike)[good] / sd[good])
    up = settle[good] >= strike[good] - 1e-9 * strike[good]
    return T[good], np.maximum(p, 1 - p), np.where(p >= 0.5, ~up, up).astype(float)


def loss_ratio(day, p, lost, band, seed=1215) -> dict:
    k = (p >= band[0]) & (p <= band[1])
    if k.sum() < 50:
        return {"n": int(k.sum())}
    s, b = day_draws(day[k], np.column_stack([lost[k], 1 - p[k]]), seed)
    r = b[:, 0] / b[:, 1]
    return {"n": int(k.sum()), "losses": float(s[0]), "expected": float(s[1]), "ratio": float(s[0] / s[1]), "low": float(np.quantile(r, 0.025)), "high": float(np.quantile(r, 0.975)), "low90": float(np.quantile(r, 0.05)), "high90": float(np.quantile(r, 0.95))}


def walk_check(days: int = 4000, seed: int = 5) -> dict:
    r, rows = np.random.default_rng(seed), []
    for i in range(0, days, 200):
        tp = Tape(50000 + np.cumsum(r.standard_normal(200 * 86400, dtype=np.float32) * 3.0, dtype=float), np.zeros(200 * 86400, bool))
        T, p, y = lead_rows(tp, 30)
        rows.append((i + (T - 1) // 86400, p, y))
    d, p, y = (np.concatenate([x[j] for x in rows]) for j in range(3))
    return {q: loss_ratio(d, p, y, b) for q, b in BANDS.items()}


def b60_sure_windows(archive):
    if miss := _need(archive, N25):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    W = walk_check()
    if not (W["0.99-0.998"]["low"] <= 1 <= W["0.99-0.998"]["high"] and abs(W["0.95-0.99"]["ratio"] - 1) < 0.1):
        return _out({"walk": W}, 0, "inconclusive", "stopped at the registered check: a random walk does not give a ratio of 1, so nothing was read")
    looks, fast = {n: [] for n in (60, 45, 30, 20, 10)}, []
    for c, pair in enumerate(PAIRS):
        t0, P, G = series(archive, pair, "2025-01-01", LASTDAY)
        tp = Tape(P, G)
        for n in looks:
            T, p, y = lead_rows(tp, n)
            looks[n].append(np.column_stack([(t0 + T - 1) // 86400, p, y, np.full(len(T), c)]))
        T, p, y = lead_rows(tp, 30, vol=60)
        fast.append(np.column_stack([(t0 + T - 1) // 86400, p, y]))
        del tp, P, G
    R = {n: np.concatenate(v) for n, v in looks.items()}
    J, y26 = R[30], R[30][:, 0] >= 20454                                               # 2026-01-01
    f = lambda A, b: loss_ratio(A[:, 0], A[:, 1], A[:, 2], b)
    main = f(J, BANDS["0.99-0.998"])
    yr = {"2025": f(J[~y26], BANDS["0.99-0.998"]), "2026": f(J[y26], BANDS["0.99-0.998"])}
    res = {"walk": W, "bands_at_30s": {q: f(J, b) for q, b in BANDS.items()}, "years": yr, "coins": {p: {q: f(J[J[:, 3] == c], b) for q, b in BANDS.items()} for c, p in enumerate(PAIRS)},
           "other_looks": {n: {q: f(A, b) for q, b in BANDS.items()} for n, A in R.items() if n != 30}, "sigma_from_last_5_minutes": {q: f(np.concatenate(fast), b) for q, b in BANDS.items()}, "windows": len(J)}
    ok = main["ratio"] >= 1.5 and main["low"] > 1 and min(v.get("ratio", 0) for v in yr.values()) > 1
    enough = main["n"] >= 5000 and main["expected"] >= 25
    v = "inconclusive" if not enough else "supported" if ok else "not_supported" if main["high"] < 1.5 or main["ratio"] <= 1 else "inconclusive"
    b = res["bands_at_30s"]["0.95-0.99"]
    return _out(res, main["n"], v, f"windows that look 99% to 99.8% sure with 30 s left lost {main['losses']:.0f} times against {main['expected']:.0f} expected: ratio {main['ratio']:.2f} ({main['low']:.2f} to {main['high']:.2f}); 2025 {yr['2025']['ratio']:.2f}, 2026 {yr['2026']['ratio']:.2f}; "
                f"those at 95% to 99%: {b['ratio']:.2f} ({b['low']:.2f} to {b['high']:.2f}); with volatility from the last five minutes {res['sigma_from_last_5_minutes']['0.99-0.998']['ratio']:.2f}. No price")


# ---- T-1216: is the averaging minute calmer or wilder than the hour before?

def mark_sums(tp: Tape, off: int = 0) -> tuple:
    """(mark index, mean squared 5-second return in the last minute, the hour before it, the ten seconds after)."""
    T = np.arange(5400 + off, len(tp.P) - 100, 900)
    ok = (tp.gone(T - 3661, 3680) < 200) & np.isfinite(tp.P[T - 3662]) & np.isfinite(tp.P[T + 9])
    T = T[ok]
    return T, tp.squares(T - 1, 12) / 12, tp.squares(T - 61, 720) / 720, tp.squares(T + 9, 2) / 2


def b60_averaging_minute(archive):
    if miss := _need(archive, N26):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    X = {}
    for pair in TWO:
        t0, P, G = series(archive, pair, "2026-01-01", LASTDAY)
        tp = Tape(P, G, log=True)
        X[pair] = {"t0": t0, "real": mark_sums(tp), "off": mark_sums(tp, 420), "slices": [tp.squares(mark_sums(tp)[0] - 1 - 10 * k, 2) / 2 for k in range(6)]}
    def ratio(key, col, keep=lambda T: np.ones(len(T), bool), seed=1216):
        parts, meds = [], []
        for pair in TWO:
            T, *S = X[pair][key]
            k = keep(X[pair]["t0"] + T)
            d = (X[pair]["t0"] + T[k] - 1) // 86400
            s, b = day_draws(d, np.column_stack([S[col][k], S[1][k]]), seed)
            parts.append((s[0] / s[1], b[:, 0] / b[:, 1]))
            u, q = np.unique(d, return_inverse=True)
            meds.append(np.median(np.bincount(q, S[col][k]) / np.bincount(q, S[1][k])))
        r = np.mean([p[1] for p in parts], 0)
        return {"ratio": float(np.mean([p[0] for p in parts])), "low90": float(np.quantile(r, 0.05)), "high90": float(np.quantile(r, 0.95)), "low": float(np.quantile(r, 0.025)), "median_day": float(np.mean(meds)), "by_coin": [float(p[0]) for p in parts]}
    A, B, off = ratio("real", 0), ratio("real", 2), ratio("off", 0)
    hot = {}
    for pair in TWO:
        T, a, h, _ = X[pair]["real"]
        d = (X[pair]["t0"] + T - 1) // 86400
        u, q = np.unique(d, return_inverse=True)
        hot[pair] = set(u[np.argsort(-np.bincount(q, a))[:5]].tolist())
    drop = set().union(*hot.values())
    res = {"last_minute": A, "ten_seconds_after": B, "seven_minutes_off": off, "top_of_the_hour": ratio("real", 0, lambda t: t % 3600 == 0), "other_marks": ratio("real", 0, lambda t: t % 3600 != 0),
           "by_hour": {h: ratio("real", 0, lambda t, h=h: t // 3600 % 24 == h)["ratio"] for h in range(24)}, "without_the_wildest_days": ratio("real", 0, lambda t: ~np.isin((t - 1) // 86400, list(drop))),
           "ten_second_slices_last_first": [float(np.mean([X[p]["slices"][k].sum() / X[p]["real"][2].sum() for p in TWO])) for k in range(6)]}
    n = sum(len(X[p]["real"][0]) for p in TWO)
    inside = lambda x: 0.90 <= x <= 1.10
    if n < 30000 or B["low"] <= 1.10 or not inside(off["ratio"]):
        v = "inconclusive"
    elif inside(A["low90"]) and inside(A["high90"]):
        v = "supported" if inside(A["median_day"]) else "inconclusive"
    elif A["low90"] > 1.10 or A["high90"] < 0.90:
        v = "not_supported" if not inside(A["median_day"]) else "inconclusive"
    else:
        v = "inconclusive"
    return _out(res, n, v, f"price movement in the last minute before a quarter hour over the hour before: {A['ratio']:.2f} ({A['low90']:.2f} to {A['high90']:.2f}), median day {A['median_day']:.2f}; in the ten seconds after it {B['ratio']:.2f} (from {B['low']:.2f}); seven minutes off the mark {off['ratio']:.2f}; "
                f"top of the hour {res['top_of_the_hour']['ratio']:.2f}, other marks {res['other_marks']['ratio']:.2f}")


# ---- T-1181: the exact chance at the open

def probit(z, y, day) -> dict:
    """Up on z with a constant, errors by day."""
    X, b = np.column_stack([np.ones(len(z)), z]), np.array([0.0, 1.0])
    phi = lambda x: np.exp(-x * x / 2) / np.sqrt(2 * np.pi)
    for _ in range(30):
        e = X @ b
        p = np.clip(ndtr(e), 1e-9, 1 - 1e-9)
        w = phi(e) / (p * (1 - p))
        g, H = X.T @ (w * (y - p)), (X * (w * phi(e))[:, None]).T @ X
        s = np.linalg.solve(H, g)
        b = b + s
        if np.abs(s).max() < 1e-10:
            break
    _, k = np.unique(day, return_inverse=True)
    S = np.column_stack([np.bincount(k, (w * (y - p)) * X[:, j]) for j in range(2)])
    V = np.linalg.inv(H)
    se = np.sqrt(np.diag(V @ (S.T @ S) @ V))
    return {"n": len(z), "slope": float(b[1]), "se": float(se[1]), "low": float(b[1] - 1.96 * se[1]), "high": float(b[1] + 1.96 * se[1]), "intercept": float(b[0]), "intercept_t": float(b[0] / se[0])}


def open_rows(tp: Tape, step: int = 900, how: str = "exact") -> tuple:
    """(window start index, z, 1 if Up)."""
    B = np.arange(3700, len(tp.P) - step + 1, step)
    sh = 0 if how == "exact" else 1
    ok = (tp.gone(B - 61, 60) < 5) & (tp.gone(B + step - 61, 60) < 5) & np.isfinite(tp.P[B - 3606]) & np.isfinite(tp.P[B + step - 1]) & (tp.gone(B - 3601, 3600) < 1800)
    B = B[ok]
    K, F, spot = tp.mean(B - 61 + sh, 60), tp.mean(B + step - 61 + sh, 60), tp.P[B - 1]
    left = step - 40.5 + sh
    if how == "candle":
        four = lambda b: (lambda w: (w[:, 0] + w.max(1) + w.min(1) + w[:, -1]) / 4)(tp.P[(b - 60)[:, None] + np.arange(60)])
        K, F = four(B), four(B + step)
    sig = np.sqrt(tp.squares(B - 1, 720) / 720 / 5)
    if how == "same_quarter_hour":
        past = [np.where(B - 86400 * d >= 5, tp.squares(np.maximum(B - 86400 * d + step - 1, 5 * (step // 5)), step // 5), np.nan) for d in range(1, 8)]
        sig = np.sqrt(np.mean(past, 0) / (step // 5) / 5)
        K, F, left = tp.mean(B - 61, 60), tp.mean(B + step - 61, 60), step - 40.5
    if how == "shortcut":
        K, F, left = tp.mean(B - 61, 60), tp.mean(B + step - 61, 60), step
    good = np.isfinite(sig) & (sig > 0)
    return B[good], ((spot - K) / (np.where(good, sig, 1) * np.sqrt(left)))[good], (F >= K - 1e-9 * K)[good].astype(float)


def b60_chance_at_open(archive):
    if miss := _need(archive, N26):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    kinds = {"exact": (900, "exact"), "one_second_later": (900, "shift"), "shortcut_900": (900, "shortcut"), "candle": (900, "candle"), "five_minute": (300, "exact"), "sigma_same_quarter_hour": (900, "same_quarter_hour")}
    R = {k: [] for k in kinds}
    for pair in TWO:
        t0, P, G = series(archive, pair, "2026-01-01", "2026-12-27")
        tp = Tape(P, G)
        for k, (s, how) in kinds.items():
            B, z, y = open_rows(tp, s, how)
            R[k].append(((t0 + B) // 86400, z, y, np.full(len(B), pair)))
    def read(parts):
        d, z, y = (np.concatenate([p[i] for p in parts]) for i in range(3))
        g = 0.25 - (ndtr(z) - y) ** 2
        s, b = day_draws(d, np.column_stack([g, np.ones(len(g))]), 1181)
        r = b[:, 0] / b[:, 1]
        return {**probit(z, y, d), "brier_gain": float(s[0] / s[1]), "gain_low": float(np.quantile(r, 0.025)), "gain_high": float(np.quantile(r, 0.975))}
    out = {k: read(v) for k, v in R.items()}
    a = out["exact"]
    res = {**out, "by_coin": {p: read([v]) for p, v in zip(TWO, R["exact"])}}
    slope_ok = 0.85 <= a["slope"] <= 1.15 and a["low"] >= 0.75 and a["high"] <= 1.25
    gain_ok = a["brier_gain"] > 0.002 and a["gain_low"] > 0
    v = "inconclusive" if a["n"] < 60000 else "supported" if slope_ok and gain_ok else "not_supported" if a["low"] > 1.15 or a["high"] < 0.85 or a["gain_high"] < 0.002 else "inconclusive"
    return _out(res, a["n"], v, f"the chance at the open from spot, the averaged start value and past volatility: slope {a['slope']:.2f} ({a['low']:.2f} to {a['high']:.2f}), Brier {a['brier_gain']:+.4f} better than a coin ({a['gain_low']:+.4f} to {a['gain_high']:+.4f}; a random walk gives +0.0035); "
                f"five-minute windows slope {out['five_minute']['slope']:.2f}, gain {out['five_minute']['brier_gain']:+.4f}; volatility from the same quarter hour of seven days {out['sigma_same_quarter_hour']['slope']:.2f}. Settled on Binance's own means, no price")


# ---- T-1190: spot touches a level and the trimmed mean does not

def trimmed(w: np.ndarray) -> np.ndarray:
    """20% trimmed mean of each trailing 60 values."""
    return np.sort(np.lib.stride_tricks.sliding_window_view(w, 60), axis=1)[:, 12:48].mean(1)


def touches(t0: int, P: np.ndarray, grid: float = 2500.0) -> list:
    """[(second, level, up, seconds until the trimmed mean gets there or None, furthest it got short of the level within 300 s, volatility)]"""
    out = []
    day0 = date(1970, 1, 1) + timedelta(days=t0 // 86400)
    n = len(P) // 86400
    ds = [day0 + timedelta(days=i) for i in range(n)]
    starts = [i for i in range(n) if ds[i].day == 1] + [n]
    for a, b in zip(starts, starts[1:]):
        x = P[a * 86400:b * 86400]
        ok = np.flatnonzero(np.isfinite(x))
        if not len(ok):
            continue
        p0 = x[ok[0]]
        hi, lo = np.maximum.accumulate(np.where(np.isfinite(x), x, -np.inf)), np.minimum.accumulate(np.where(np.isfinite(x), x, np.inf))
        for up in (True, False):
            k = 1
            while (lev := p0 + (grid if up else -grid) * k) > 0 and (hi[-1] >= lev if up else lo[-1] <= lev):
                s = a * 86400 + int(np.searchsorted(hi, lev) if up else np.searchsorted(-lo, -lev))
                k += 1
                if s < 4000 or s + 901 > len(P) or not np.isfinite(P[s - 3700:s + 901]).all():
                    continue
                m = trimmed(P[s - 59:s + 901])
                g = m - lev if up else lev - m
                hit = np.flatnonzero(g >= 0)
                r = np.diff(np.log(P[s - 3600:s:5]))
                out.append((t0 + s, lev, up, int(hit[0]) if len(hit) else None, float(-min(g[:301].max(), 0)), float(r.std())))
    return sorted(out)


def b60_touch_without_average(archive):
    if miss := _need(archive, N23):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    t0, P, _ = series(archive, "BTCUSDT", "2023-01-01", LASTDAY)
    E = touches(t0, P)
    day, h = np.array([e[0] // 86400 for e in E]), np.array([np.inf if e[3] is None else e[3] for e in E])
    def share(k, sec):
        x = (h[k] > sec).astype(float)
        s, b = day_draws(day[k], np.column_stack([x, np.ones(len(x))]), 1190)
        r = b[:, 0] / b[:, 1]
        return {"n": len(x), "share": float(s[0] / s[1]), "low": float(np.quantile(r, 0.025)), "high": float(np.quantile(r, 0.975))}
    every = np.ones(len(E), bool)
    a = share(every, 300)
    vol, short = np.array([e[5] for e in E]), np.array([e[4] for e in E])
    third = np.searchsorted(np.quantile(vol, [1 / 3, 2 / 3]), vol)
    res = {"at_300s": a, "at_900s": share(every, 900), "first_level_of_each_day": share(np.r_[True, day[1:] != day[:-1]], 300), "up": share(np.array([e[2] for e in E]), 300), "down": share(np.array([not e[2] for e in E]), 300),
           "by_volatility_third": [share(third == q, 300) for q in range(3)], "dollars_short_median_when_missed": [float(np.median(short[(third == q) & (h > 300)])) if ((third == q) & (h > 300)).any() else None for q in range(3)], "random_walk": [0.205, 0.122]}
    v = "inconclusive" if a["n"] < 150 else "supported" if a["share"] >= 0.15 and a["low"] > 0.10 else "not_supported" if a["high"] < 0.15 else "inconclusive"
    return _out(res, a["n"], v, f"bitcoin's first touch of a 2,500 dollar level, {a['n']} touches since 2023: the 60-second trimmed mean did not get there within five minutes in {100 * a['share']:.0f}% ({100 * a['low']:.0f} to {100 * a['high']:.0f}), within fifteen in {100 * res['at_900s']['share']:.0f}%; a random walk gives 20% and 12%. No price")


# ---- T-1214: a public feed against the venue's own index

def public_only(close, end: int, n: int) -> float | None:
    """T-976's formula on Binance alone, with the look of batch 54: n values still to come at second end - 1 - n."""
    x = np.log(np.asarray(close, float))
    at = lambda s: s - 1 - (end - BACK)
    t = end - 1 - n
    r = x[at(t) - np.arange(0, 3601, 5)]
    s2 = float(np.mean(np.diff(r) ** 2)) / 5
    if s2 <= 0:
        return None
    c = np.asarray(close, float)
    k0, known = c[at(end - 960):at(end - 900)].mean(), c[at(end - 60):at(t) + 1]
    m = (known.sum() + n * c[at(t)]) / 60
    return float(ndtr(np.log(m / k0) / np.sqrt(s2 * n * (n + 1) * (2 * n + 1) / 6 / 3600 + 1e-8)))


def b60_public_feed(archive):
    if miss := _need(archive, [SETTLED, NAME]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived (rule 9)")
    W, _ = L.windows(archive)
    def rows(n, late=0, both=False, shift=0, w=W):
        out = []
        for c, e, u, b, A, S in w:
            x, y = L.chances(S, e, A, b, n + late, shift), public_only(S, e, n + late if both else n)
            if x and y is not None:
                out.append((e // 86400, u, (y, x[0])))
        return out
    f = lambda *a, **k: L.brier(rows(*a, **k), 0, 1)
    J = f(20)
    low = J["difference"] - 1.96 * J["se"]
    coins = {c: f(20, w=[x for x in W if x[0] == c])["difference"] for c in L.COINS}
    R = rows(20)
    from scipy.special import ndtri
    cal = probit(ndtri(np.clip([p[0] for _, _, p in R], 1e-6, 1 - 1e-6)), np.array([u for _, u, _ in R], float), np.array([d for d, _, _ in R]))
    gap = []
    for c, e, u, b, A, S in W:
        s, q = np.asarray(S, float), A.get(e - 1)
        if q:
            i = lambda x: x - 1 - (e - BACK)
            gap.append(1e4 * abs((s[i(e - 60):i(e)].mean() / s[i(e - 960):i(e - 900)].mean() - 1) - (q / b - 1)))
    res = {"judged_20s": {**J, "low95": low}, "by_coin": coins, "other_looks": {n: f(n) for n in (45, 30, 15, 10, 5)}, "both_late": {d: f(20, d, True) for d in (2, 5)}, "index_late_binance_on_time": {d: f(20, d) for d in (2, 5)},
           "index_chance_one_second_shift": {s: f(20, shift=s) for s in (-1, 1)}, "calibration_of_binance_only": cal, "median_feed_gap_bp": float(np.median(gap))}
    ok = J["difference"] >= 0.003 and low > 0
    v = "inconclusive" if J["n"] < 1500 else "supported" if ok and min(coins.values()) > 0 else "not_supported" if ok or J["high95"] < 0.003 else "inconclusive"
    l5 = res["index_late_binance_on_time"]
    return _out(res, J["n"], v, f"with 20 s left the chance from Binance alone scores {J['brier'][0]:.4f}, from the venue's index {J['brier'][1]:.4f}: {J['difference']:+.4f} worse ({low:+.4f} to {J['high95']:+.4f}); " + ", ".join(f"{c} {x:+.4f}" for c, x in coins.items())
                + f"; with the index read 2 s late {l5[2]['difference']:+.4f}, 5 s late {l5[5]['difference']:+.4f}; the feeds' moves differ by {res['median_feed_gap_bp']:.1f} bp at the median. No price")


# ---- T-1224: what the paper account's clock does to an overnight trade

def nights(S: list, off: dict) -> tuple:
    """([(day, paper night less official night, official night, paper night)], [(day, 15:44 price over the official close)] on weak days, skipped)."""
    cal = sorted(off)
    nxt = dict(zip(cal, cal[1:]))
    by = {s["day"]: np.array([b[:2] for b in s["bars"]], float) for s in S}
    N, K, bad = [], [], 0
    for d in sorted(by):
        b = by[d]
        if d not in off or len(b) != 390 or abs(b[-1, 1] / off[d][1] - 1) > 0.005:
            bad += 1
            continue
        lo, hi = b[:374].min(), b[:374].max()
        if hi > lo and (b[374, 0] - lo) / (hi - lo) < 0.2:
            K.append((d, 1e4 * (b[374, 0] / off[d][1] - 1)))
        e = nxt.get(d)
        if e in by and abs(by[e][-1, 1] / off[e][1] - 1) <= 0.005:
            p, o = by[e][3, 0] / b[374, 0] - 1, off[e][0] / off[d][1] - 1
            N.append((d, 1e4 * (p - o), 1e4 * o, 1e4 * p))
    return N, K, bad


def band(x) -> dict:
    r = nw(x, 5)
    se = abs(r["mean"] / r["t"]) if r["t"] else 0.0
    return {**r, "low90": r["mean"] - Z90 * se, "high90": r["mean"] + Z90 * se}


def b60_paper_clock(archive):
    if miss := _need(archive, [SPY1, SPYD]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived (rule 9)")
    off = {r["observed_at"][:10]: (r["value"]["open"], r["value"]["close"]) for r in archive.load(SPYD) if r["observed_at"][:10] >= "2016"}
    N, K, bad = nights([r["value"] for r in archive.load(SPY1)], off)
    old = lambda R, a, b: [r[1] for r in R if a <= r[0][:4] <= b]
    d1, d2 = band([r[1] for r in N]), band([r[1] for r in K])
    x = np.array([r[1:] for r in N])
    res = {"night": d1, "weak_close": d2, "night_2016_2020": band(old(N, "2016", "2020")), "night_2021_2026": band(old(N, "2021", "2026")), "weak_2016_2020": band(old(K, "2016", "2020")), "weak_2021_2026": band(old(K, "2021", "2026")), "days_skipped": bad,
           "sd_of_difference_over_official": float(x[:, 0].std() / x[:, 1].std()), "mean_official_night_bp": float(x[:, 1].mean())}
    ins, out = (lambda r, w: r["low90"] > -w and r["high90"] < w), (lambda r, w: r["low90"] > w or r["high90"] < -w)
    v = "inconclusive" if d1["n"] < 2500 else "supported" if ins(d1, 1.5) and ins(d2, 4) else "not_supported" if out(d1, 1.5) or out(d2, 4) else "inconclusive"
    return _out(res, d1["n"], v, f"SPY held overnight as the paper account trades it (15:44 to 09:33) less close to open: {d1['mean']:+.2f} bp a night ({d1['low90']:+.2f} to {d1['high90']:+.2f}), 2016 to 2020 {res['night_2016_2020']['mean']:+.2f}, since {res['night_2021_2026']['mean']:+.2f}; "
                f"on weak days the 15:44 price is {d2['mean']:+.1f} bp from the close ({d2['low90']:+.1f} to {d2['high90']:+.1f}, {d2['n']} days); the difference swings {res['sd_of_difference_over_official']:.2f} times as much as the night itself")


# ---- T-1230: does a SPAC fund move with shares?

def weekly(q: dict, start: str, end: str) -> dict:
    """{Monday: (last session, adjusted close, volume)}"""
    out = {}
    for d in sorted(q):
        if start <= d <= end:
            x = date.fromisoformat(d)
            out[x - timedelta(days=x.weekday())] = (d, *q[d])
    return out


def b60_spac_fund(archive):
    if miss := _need(archive, SPAC):
        return _out({"missing": miss}, 0, "inconclusive", "not archived (rule 9)")
    from mandel.experiments.batch59_late_funds import ols
    W = {s: weekly({r["observed_at"][:10]: (r["value"]["adjclose"], r["value"].get("volume") or 0) for r in archive.load(f"daily-history-{s}") if r["value"].get("adjclose")}, "2023-01-30", "2026-12-25") for s in ("SPAQ", "SPCK", "SGOV", "BIL", "SPY")}
    wk = sorted(set.intersection(*(set(W[s]) for s in ("SPAQ", "BIL", "SPY"))))
    ret = lambda s: np.array([W[s][b][1] / W[s][a][1] - 1 if a in W[s] and b in W[s] else np.nan for a, b in zip(wk, wk[1:])])
    r, wks = {s: ret(s) for s in W}, wk[1:]
    m = r["SPY"] - r["BIL"]
    def beta(s, k=None):
        y = r[s] - r["BIL"]
        X = np.column_stack([m, np.r_[np.nan, m[:-1]], np.ones(len(m))])
        k = np.ones(len(m), bool) if k is None else k
        a = ols(y[k], X[k], 4, [1, 1, 0])
        return {"n": a["n"], "sum": a["b"], "t": a["t"], "upper95": a["b"] + Z90 * a["se"], "lower95": a["b"] - Z90 * a["se"], "coef": a["coef"]}
    fall, i = [], 0
    while i < len(m):
        if r["SPY"][i] <= -0.02:
            j = min(i + 1, len(m) - 1)
            while j < len(m) - 1 and r["SPY"][j] <= -0.02:
                j += 1
            fall.append((i, j))
            i = j + 1
        else:
            i += 1
    drop = {s: [float(np.prod(1 + r[s][a:b + 1]) - np.prod(1 + r["BIL"][a:b + 1])) for a, b in fall] for s in ("SPAQ", "SPCK", "SGOV")}
    old = np.array([w.year < 2025 for w in wks])
    traded = np.array([W["SPAQ"][w][2] > 0 for w in wks])
    two = lambda s: np.array([np.prod(1 + r[s][i:i + 2]) - np.prod(1 + r["BIL"][i:i + 2]) for i in range(0, len(m) - 1, 2)])
    a, h1, h2 = beta("SPAQ"), beta("SPAQ", old), beta("SPAQ", ~old)
    x, y = two("SPY"), two("SPAQ")
    loss = float(np.mean(drop["SPAQ"]))
    res = {"all": a, "2023_2024": h1, "2025_2026": h2, "weeks_with_volume": {**beta("SPAQ", traded), "weeks_without": int((~traded).sum())}, "two_week_slope": float(np.cov(x, y)[0, 1] / x.var(ddof=1)), "SPCK": beta("SPCK") if np.isfinite(r["SPCK"]).sum() > 60 else None, "SGOV": beta("SGOV"),
           "fall_windows": len(fall), "mean_in_falls": {s: float(np.nanmean(v)) for s, v in drop.items()}, "worst_in_falls": float(min(drop["SPAQ"])), "mean_spy_in_falls": float(np.mean([np.prod(1 + r["SPY"][p:q + 1]) - 1 for p, q in fall]))}
    ok = a["upper95"] < 0.10 and max(h1["sum"], h2["sum"]) < 0.10 and loss > -0.0025
    v = "inconclusive" if a["n"] < 180 or len(fall) < 15 else "supported" if ok else "not_supported" if a["sum"] >= 0.10 or loss <= -0.0025 else "inconclusive"
    return _out(res, a["n"], v, f"the SPAC fund SPAQ, {a['n']} weeks: moves {a['sum']:+.3f} per unit of SPY with a week of lag (upper end {a['upper95']:.3f}), {h1['sum']:+.3f} in 2023 and 2024, {h2['sum']:+.3f} since; in {len(fall)} spells of falling shares it made {100 * loss:+.2f}% against bills while SPY made {100 * res['mean_spy_in_falls']:+.1f}%. One surviving fund, no claim about profit")


HARNESSES = {"b60_chance_at_open": b60_chance_at_open, "b60_touch_without_average": b60_touch_without_average, "b60_public_feed": b60_public_feed, "b60_sure_windows": b60_sure_windows, "b60_averaging_minute": b60_averaging_minute,
             "b60_paper_clock": b60_paper_clock, "b60_spac_fund": b60_spac_fund}
THEORY_MAP = dict(zip(("T-1181", "T-1190", "T-1214", "T-1215", "T-1216", "T-1224", "T-1230"), HARNESSES))
BUNDLES = {"b60_chance_at_open": N26, "b60_touch_without_average": N23, "b60_public_feed": [SETTLED, NAME], "b60_sure_windows": N25, "b60_averaging_minute": N26, "b60_paper_clock": [SPY1, SPYD], "b60_spac_fund": SPAC}
