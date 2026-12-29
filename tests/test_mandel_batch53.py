"""Batch 53: made-up prices only."""
import numpy as np
import pytest

from mandel.experiments import batch53_head_start as B


def test_a_random_walk_leaves_nothing_and_the_chance_is_calibrated():
    T, Q, Y = B.chances(0, B.walk(700))
    r = B.left(T, Q, Y)
    assert r["n"] > 12_000 and abs(r["mean"]) < 0.015 and Q.std() > 0.03
    assert B.slope(Q, Y, T // 86400)["slope"] == pytest.approx(1, abs=0.35)


def test_a_late_move_against_the_run_makes_a_turn_likelier_and_later_prices_do_not_matter():
    a = B.walk(5, 1)
    T, Q, _ = B.chances(0, a)
    j = len(T) // 2
    k = int(T[j]) // 60
    b = a.copy()
    b[k:, :4] *= 1.2
    T2, Q2, _ = B.chances(0, b)
    assert T2[j] == T[j] and Q2[:j + 1] == pytest.approx(Q[:j + 1])
    v, s = B.boundaries(a)
    i = k // 15
    up = v[i] > v[i - 1]
    assert (Q[j] > 0.5) == ((s[i] < v[i]) == up)


def test_the_slope_and_the_clocks():
    x = np.arange(200.0)
    assert B.slope(x, 3 - 0.2 * x + np.tile([1e-6, -1e-6], 100), np.arange(200) // 10)["slope"] == pytest.approx(-0.2, abs=1e-4)
    rows = {3600 * i: (i, i + 2, i - 1, i + 1) for i in range(100, 200)}
    r = B.clock_bars(rows, 5)
    assert r["days"][0] == "1970-01-05" and r["open"][0] == 101 and r["close"][0] == 125 and r["high"][0] == 126 and r["low"][0] == 100
    assert len(r["days"]) == 4
