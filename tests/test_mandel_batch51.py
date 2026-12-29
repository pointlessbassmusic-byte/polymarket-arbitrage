"""T-1165 (batch 51): made-up minutes only, no network, no archive."""
import numpy as np
import pytest

from mandel.experiments import batch51_which_streaks_turn as B


def minutes(days, seed, sd=3e-4):
    r = np.random.default_rng(seed)
    c = 30_000 * np.exp(np.cumsum(r.normal(0, sd, days * 1440)))
    o = np.concatenate([[30_000], c[:-1]])
    return np.column_stack([o, np.maximum(o, c), np.minimum(o, c), c, r.uniform(1, 3, len(c))])


def test_nothing_from_the_window_itself_is_used():
    a = minutes(12, 1)
    t0 = B.ts(2024, 3, 4)
    T, X, Y = B.features(t0, a)
    assert len(T) > 50 and X.shape[1] == len(B.NAMES) and np.isfinite(X).all() and (X[:, 1] >= 3).all() and (X[:, 0] > 0).all()
    k = len(T) // 2
    b = a.copy()
    b[(T[k] - t0) // 60:] *= 1.5                                        # everything from the open of that window on
    T2, X2, _ = B.features(t0, b)
    assert T2[k] == T[k] and X2[:k + 1] == pytest.approx(X[:k + 1])
    w = [i for i, x in enumerate(B.NAMES) if x == "weekend"][0]
    assert all(X[i, w] == (np.datetime64(int(T[i]), "s").astype(object).weekday() >= 5) for i in range(0, len(T), 7))


def test_a_hole_ends_the_run():
    a = minutes(12, 1)
    T, _, _ = B.features(0, a)
    b = a.copy()
    k = (int(T[60]) // 900) * 15 - 1                                    # the minute that gives the open its value
    b[k] = np.nan
    assert int(T[60]) not in B.features(0, b)[0]


def calls(n, seed, extra):
    r = np.random.default_rng(seed)
    X = r.normal(size=(n, len(B.NAMES)))
    X[:, 0] = np.abs(X[:, 0])
    q = 1 / (1 + np.exp(-(0.05 + 0.1 * X[:, 0] + extra * X[:, 5])))
    return X, (r.random(n) < q).astype(float)


def test_the_model_wins_only_when_something_else_matters():
    t26 = B.Y26 + 900 * np.sort(np.random.default_rng(0).integers(0, 35_000, 30_000))
    for extra, wins in ((0.25, True), (0.0, False)):
        X, y = calls(40_000, 2, extra)
        s = B.study((None, X, y), {"BTC-USD": (t26, *calls(30_000, 3, extra))})
        j = s["judged"]
        assert (j["difference"] > 0.02 and j["low95"] > 0) if wins else abs(j["difference"]) < 0.015
        assert abs(s["weights"]["volume"] - extra) < 0.04 and j["n_each"] == pytest.approx(10_000, abs=12)
