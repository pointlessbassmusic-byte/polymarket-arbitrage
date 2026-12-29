"""Batch 51, 2026-12-29: T-1165, do other things known at the open tell which 15-minute runs turn, beyond the run's size? Written before any share was read.

One model, no tuning: a logistic fit with a small fixed ridge on BTC 2022 to 2025, read once on five coins in 2026. Everything it uses ended at or before
the open. Values at a quarter hour are the mean of the four prices of the minute before it, as in T-1054. Both rankings are cut the same way, the top third
of all calls of a calendar month, so they pick equally many; that is a comparison and not a live rule, and the thirds by cuts frozen on 2022 to 2025 stand
beside it. Size is T-1054's. Direction only: no price, no fill."""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch32_updown_horizons import BTC, COINS, EARLY, LATE, NEED
from mandel.experiments.batch6_surf import _out

W, DAY, WEEK, RUN, RIDGE, DRAWS, SEED = 15, 96, 672, 3, 1e-3, 2000, 51
NAMES = ("size", "length", "last window", "last 5 minutes", "last minute", "volume", "4 hours before", "day before", "day against week", "hour sin", "hour cos", "weekend")
ts = lambda *a: int(datetime(*a, tzinfo=timezone.utc).timestamp())
Y22, Y26 = ts(2022, 1, 1), ts(2026, 1, 1)


def load(archive, coin: str, months: list) -> tuple:
    """(first minute's stamp, five columns: open, high, low, close, volume); a missing minute is NaN."""
    t, v = [], []
    for m in months:
        for r in archive.load(f"coinbase-1m-{coin}-{m}"):
            x = r["value"]
            if x.get("close"):
                t.append(int(x["t"]))
                v.append((x["open"], x["high"], x["low"], x["close"], x["volume"]))
    t = np.array(t)
    t0 = int(t.min()) // 900 * 900
    a = np.full(((int(t.max()) - t0) // 60 // W * W + W, 5), np.nan)
    a[(t - t0) // 60] = v
    return t0, a


def features(t0: int, a: np.ndarray) -> tuple:
    """(stamps, features, 1 if the window went against the run) for every window that opens after a run of three or more."""
    n = len(a) // W
    p = np.full(n + 1, np.nan)
    p[1:] = np.log(a[W - 1::W, :4].mean(1))                             # p[i]: value at quarter hour i, from the minute before it
    c, vol15 = np.log(a[:, 3]), np.nan_to_num(a[:, 4]).reshape(n, W).sum(1)
    d = np.diff(p)                                                      # d[i]: move of window i
    s2 = np.concatenate([[0], np.cumsum(np.nan_to_num(d) ** 2)])
    bad = np.concatenate([[0], np.cumsum(~np.isfinite(d))])
    cv = np.concatenate([[0], np.cumsum(vol15)])
    T, X, Y = [], [], []
    run, up0 = 0, None
    for i in range(n):                                                  # window i opens at quarter hour i
        if run >= RUN and np.isfinite(d[i]):
            s, sg = i - run, 1.0 if up0 else -1.0
            if s >= WEEK and bad[i] == bad[s - DAY] and bad[s] - bad[s - WEEK] <= 20:
                v = np.sqrt((s2[s] - s2[s - DAY]) / DAY)
                wk = np.sqrt((s2[s] - s2[s - WEEK]) / WEEK)
                k = i * W
                m5, m1, base = c[k - 1] - c[k - 6], c[k - 1] - c[k - 2], (cv[i] - cv[i - DAY]) / DAY
                if v > 0 and wk > 0 and base > 0 and vol15[i - 1] > 0 and np.isfinite(m5 + m1):
                    t = t0 + i * 900
                    h = 2 * np.pi * (t % 86400) / 86400
                    X.append((abs(p[i] - p[s]) / (v * run ** 0.5), run, sg * d[i - 1] / v, sg * m5 / (v * (1 / 3) ** 0.5), sg * m1 / (v * (1 / 15) ** 0.5), np.log(vol15[i - 1] / base),
                              sg * (p[s] - p[s - 16]) / (4 * v), sg * (p[s] - p[s - DAY]) / (DAY ** 0.5 * v), np.log(v / wk), np.sin(h), np.cos(h), float((t // 86400 + 3) % 7 >= 5)))
                    T.append(t)
                    Y.append(int((d[i] >= 0) != up0))
        if not np.isfinite(d[i]):
            run, up0 = 0, None
        else:
            u = bool(d[i] >= 0)
            run = run + 1 if u == up0 else 1
            up0 = u
    return np.array(T, dtype=np.int64), np.array(X, float).reshape(-1, len(NAMES)), np.array(Y, float)


def squash(X, lo=None, hi=None, m=None, s=None) -> tuple:
    """Clip at the training 1% and 99%, then scale."""
    if lo is None:
        lo, hi = np.quantile(X, [0.01, 0.99], axis=0)
        Z = np.clip(X, lo, hi)
        m, s = Z.mean(0), Z.std(0)
        s[s == 0] = 1
    return (np.clip(X, lo, hi) - m) / s, (lo, hi, m, s)


def fit(Z, y) -> np.ndarray:
    """Logistic regression, Newton steps, ridge on all but the constant."""
    A = np.column_stack([np.ones(len(Z)), Z])
    w, R = np.zeros(A.shape[1]), RIDGE * len(Z) * np.eye(A.shape[1])
    R[0, 0] = 0
    for _ in range(30):
        q = 1 / (1 + np.exp(-A @ w))
        step = np.linalg.solve((A * (q * (1 - q))[:, None]).T @ A + R, A.T @ (y - q) - R @ w)
        w += step
        if np.abs(step).max() < 1e-9:
            break
    return w


chance = lambda w, Z: 1 / (1 + np.exp(-(w[0] + Z @ w[1:])))


def month_top(t, score) -> np.ndarray:
    """True for the top third of each calendar month's calls."""
    mo = np.array([datetime.fromtimestamp(x, timezone.utc).month for x in t])
    out = np.zeros(len(t), bool)
    for m in np.unique(mo):
        i = np.flatnonzero(mo == m)
        out[i[np.argsort(-score[i], kind="stable")[:len(i) // 3]]] = True
    return out


def compare(t, y, a, b) -> dict:
    """Share of y in a and in b, and the difference with whole-day draws."""
    _, d = np.unique(t // 86400, return_inverse=True)
    S = np.array([np.bincount(d, x, d.max() + 1) for x in (a * y, a, b * y, b)], float)
    g = lambda s: (s[0] / s[1], s[2] / s[3])
    rng = np.random.default_rng(SEED)
    D = S[:, rng.integers(S.shape[1], size=(DRAWS, S.shape[1]))].sum(2)
    x, z = g(D)
    p, q = g(S.sum(1))
    return {"model": float(p), "size": float(q), "difference": float(p - q), "low95": float(np.quantile(x - z, 0.025)), "high95": float(np.quantile(x - z, 0.975)), "model_low95": float(np.quantile(x, 0.025)), "n_each": int(a.sum()), "picked_by_both": float((a & b).sum() / a.sum())}


def study(train: tuple, test: dict) -> dict:
    """train: features() of BTC 2022 to 2025; test: {coin: features() in 2026}."""
    _, X, y = train
    Z, k = squash(X)
    w, w1 = fit(Z, y), fit(Z[:, :1], y)
    T = np.concatenate([v[0] for v in test.values()])
    XX, Y = np.concatenate([v[1] for v in test.values()]), np.concatenate([v[2] for v in test.values()])
    who = np.concatenate([[c] * len(v[0]) for c, v in test.items()])
    ZZ = squash(XX, *k)[0]
    q, q1 = chance(w, ZZ), chance(w1, ZZ[:, :1])
    A, B = month_top(T, q), month_top(T, XX[:, 0])
    half = ts(2026, 7, 1)
    on = lambda m: compare(T[m], Y[m], A[m], B[m])
    cuts, sz = np.quantile(chance(w, Z), [1 / 3, 2 / 3]), np.quantile(X[:, 0], [1 / 3, 2 / 3])
    thirds = lambda s, c: [float(Y[np.searchsorted(c, s, side="right") == j].mean()) for j in range(3)]
    ll = lambda r: float(-np.mean(Y * np.log(r) + (1 - Y) * np.log(1 - r)))
    low = month_top(T, -q)
    return {"n": len(Y), "n_train": len(y), "all_calls": float(Y.mean()), "judged": on(np.ones(len(Y), bool)), "first_half": on(T < half), "second_half": on(T >= half), "by_coin": {str(c): on(who == c) for c in np.unique(who)},
            "model_bottom_third": float(Y[low].mean()), "weights": dict(zip(NAMES, w[1:].round(4).tolist())), "thirds_by_training_cuts": {"model": thirds(q, cuts), "size": thirds(XX[:, 0], sz)}, "log_loss": {"model": ll(q), "size": ll(q1)}, "mean_chance_given": float(q.mean())}


def b51_which_streaks_turn(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    cut = lambda f, lo, hi: tuple(x[(f[0] >= lo) & (f[0] < hi)] for x in f)
    btc = features(*load(archive, BTC, EARLY + LATE))
    s = study(cut(btc, Y22, Y26), {c: cut(btc if c == BTC else features(*load(archive, c, LATE)), Y26, 1 << 40) for c in COINS})
    j, a, b = s["judged"], s["first_half"], s["second_half"]
    ok = j["difference"] >= 0.01 and j["low95"] > 0 and min(a["difference"], b["difference"]) > 0
    v = "inconclusive" if s["n"] < 20_000 else "supported" if ok else "not_supported" if j["high95"] < 0.01 or j["difference"] <= 0 else "inconclusive"
    pc = lambda x: f"{100 * x:.1f}%"
    return _out(s, s["n"], v, f"15-minute windows after a run, five coins in 2026: the model's top third turned {pc(j['model'])} of the time, the biggest third by size {pc(j['size'])}, all {pc(s['all_calls'])}, the model's bottom third {pc(s['model_bottom_third'])}; "
                f"difference {100 * j['difference']:+.2f} points ({100 * j['low95']:+.2f} to {100 * j['high95']:+.2f}), halves {100 * a['difference']:+.2f} and {100 * b['difference']:+.2f}. Direction only")


HARNESSES = {"b51_which_streaks_turn": b51_which_streaks_turn}
THEORY_MAP = {"T-1165": "b51_which_streaks_turn"}
BUNDLES = {"b51_which_streaks_turn": NEED}
