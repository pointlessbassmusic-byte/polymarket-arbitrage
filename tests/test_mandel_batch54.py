"""Batch 54: made-up prices only, no network."""
import numpy as np
import pytest

from mandel.data import binance_seconds as D
from mandel.experiments import batch54_last_half_minute as B

END = 1_800_000_000


def world(seed, basis=3.0):
    """(Binance closes, venue index candles, strike, settled Up): one random walk, the index a fixed step below it."""
    r = np.random.default_rng(seed)
    x = 1000 + np.cumsum(r.normal(0, .1, D.BACK))                          # value at second s is x[s-1-(END-BACK)]
    v = lambda s: x[s - 1 - (END - D.BACK)] - basis
    A = {t: float(np.mean([v(s) for s in range(t - 59, t + 1)])) for t in range(END - 65, END)}
    strike = v(END - 61) + r.normal(0, .5)
    return x.tolist(), A, strike, int(A[END - 1] >= strike)


def test_the_expected_settlement_is_exact_when_the_price_stands_still():
    x, A, _, _ = world(1)
    k = D.BACK - 31                                                      # the candle that ends at END-31, the look with 30 left
    x[k:] = [x[k - 1]] * 31
    v = lambda s: x[s - 1 - (END - D.BACK)] - 3
    A = {t: float(np.mean([v(s) for s in range(t - 59, t + 1)])) for t in range(END - 65, END)}
    for edge in (-1e-6, 1e-6):
        assert (B.chances(x, END, A, A[END - 1] + edge, 30)[0] > .5) == (edge < 0)


def test_calibrated_and_better_than_the_shortcut():
    rows = []
    for s in range(1500):
        x, A, k, u = world(s)
        rows.append((s // 50, u, B.chances(x, END, A, k, 30)))
    r = B.brier(rows, 0, 1)
    assert r["difference"] < -0.002
    p = np.array([q[0] for _, _, q in rows])
    assert np.mean([u for _, u, _ in rows]) == pytest.approx(p.mean(), abs=.03)


def test_nothing_after_the_look_is_used():
    x, A, k, _ = world(3)
    for n in B.LOOKS:
        t = END - 1 - n
        y = [a if i < t - (END - D.BACK) else a * 2 for i, a in enumerate(x)]
        assert B.chances(y, END, {s: a if s <= t else 0 for s, a in A.items()}, k, n) == B.chances(x, END, A, k, n)
        assert B.chances(x, END, A, k, n, 1) and B.chances(x, END, A, k, n, -1)


def test_cut_carries_the_last_close():
    c = {END - D.BACK + i: float(i) for i in range(5, D.BACK) if i != 100}
    v = D.cut(c, END)
    assert len(v) == D.BACK and v[0] == 5 and v[100] == 99 and v[-1] == D.BACK - 1 and D.cut({END - 1: 1.0}, END) is None
    assert D.parse("1800000000000000,1,2,0,1.5,9\n1700000000000,1,2,0,2.5,9") == {1_800_000_000: 1.5, 1_700_000_000: 2.5}
