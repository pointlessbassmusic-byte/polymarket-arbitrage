"""Batch 58 on made-up prices: run logic against T-1054's and T-1182's code, exact reshuffle mean, alarms, all-lose shares."""
import numpy as np

from mandel.experiments import batch42_run_size as R
from mandel.experiments import batch53_head_start as H
from mandel.experiments import batch58_joint_losses as B


class Fake:
    """An archive with one bundle of boundary minutes."""
    def __init__(self, V):
        self.rows = [{"kind": "bar1m", "value": {"symbol": c, "t": B.T25 + 900 * i - 60, **dict.fromkeys(("open", "high", "low", "close"), float(np.exp(x)))}} for c, v in zip(B.COINS, V) for i, x in enumerate(v)]

    def get(self, name):
        return name

    def load(self, name):
        return iter(self.rows)


def test_runs_sizes_and_head_start_match_the_older_code():
    a = H.walk(60, 3)
    v, s = H.boundaries(a)
    T, Q, Y = H.chances(0, a)
    X = {"V": v[None], "S": s[None]}
    d = np.diff(X["V"], axis=1)
    M, U, L, y = B.bets(d)
    vol = B.before(d, L)
    q = B.head_start(X, U, vol)[0]
    k = M[0] & np.isfinite(vol[0])
    assert (np.flatnonzero(k) * 900).tolist() == T.tolist() and np.allclose(q[k], Q) and y[0, k].tolist() == Y.tolist()
    old = R.sized_calls({900 * i: float(np.exp(x)) for i, x in enumerate(v) if np.isfinite(x)}, 0, 900 * len(d[0]))
    size = np.abs(v[:-1] - v[np.maximum(np.arange(len(d[0])) - L[0], 0)]) / (vol[0] * np.sqrt(np.maximum(L[0], 1)))
    assert [t for t, *_ in old] == T.tolist() and np.allclose([z for _, _, z, _ in old], size[k])


def test_a_missing_minute_breaks_a_run():
    d = np.array([[1, 1, 1, np.nan, 1, 1, 1, -1.0]])
    M, U, L, Y = B.bets(d)
    assert L[0].tolist() == [0, 1, 2, 3, 0, 1, 2, 3] and M[0].tolist() == [False] * 7 + [True] and Y[0, 7] == 1


def test_the_reshuffle_mean_is_exact_and_a_link_shows():
    r = np.random.default_rng(0)
    g = np.repeat(np.arange(4), 480)
    W = r.normal(size=1920) + g
    sim = []
    for _ in range(4000):
        x = np.concatenate([r.permutation(W[g == q]) for q in range(4)])
        sim.append(np.mean(x.reshape(-1, 48).sum(1) ** 2))
    assert abs(np.mean(sim) / B.expected_square(W, g) - 1) < 0.01
    t = 900 * np.arange(96 * 600)
    z = r.normal(size=len(t))
    assert 0.85 < B.spread_ratio(z, B.month_half(t))["ratio"] < 1.15
    assert B.spread_ratio(z + np.repeat(r.normal(0, 0.2, 1200), 48), B.month_half(t))["low"] > 1.5
    ratio, T = B.healthy(96 * 60, 5, 0.7, 0.54, B.month_half(t[:96 * 60]), copies=300)
    assert abs(ratio - 1) < 0.03 and T.shape == (120, 300)


def test_all_lose_chance():
    assert abs(B.beta_all(0.46, 0.59, 3) - 0.31) < 0.01 and abs(B.beta_all(0.46, 0.59, 5) - 0.26) < 0.01
    assert abs(B.beta_all(0.46, 1e-9, 4) - 0.46 ** 4) < 1e-6 and abs(B.probit_all(0.46, 0.59, 2) - B.beta_all(0.46, 0.59, 2)) < 1e-3


def test_harnesses_run_on_a_walk_and_claim_no_turn():
    V = B.linked_walk(96 * 720, 0.0, seed=1)
    f = Fake(V)
    out = {h: B.HARNESSES[h](f) for h in ("b58_alone_or_together", "b58_window_cap", "b58_all_lose_share", "b58_alarm", "b58_big_runs_together")}
    assert out["b58_window_cap"][2] == "inconclusive"                                 # no edge, so the ratio means nothing
    assert out["b58_all_lose_share"][2] == "supported" or out["b58_all_lose_share"][0]["pair_correlation_2025"] > 0.4
    a = out["b58_alarm"][0]["false_alarms"]["500"]
    assert a["each_bet_separate"] > 0.08 and a["by_window"] < 0.09
    assert abs(out["b58_alone_or_together"][0]["judged"]["diff"]) < 0.03
