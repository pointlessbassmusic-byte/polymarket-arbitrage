"""Batch 42: made-up prices only."""
import numpy as np

from mandel.experiments import batch42_run_size as B


def test_size_is_measured_from_the_start_of_the_run_with_older_volatility():
    r = [0.01 if i % 2 else -0.01 for i in range(100)] + [0.02, 0.02, 0.02, -0.01, 0.01]
    v = {i * 900: float(np.exp(x)) for i, x in enumerate(np.r_[0, np.cumsum(r)])}
    c = B.sized_calls(v, 0, 105 * 900)
    # the window before the big moves went up too, so the run is four long and starts one window earlier
    assert c == [(102 * 900, 3, c[0][2], 0), (103 * 900, 4, c[1][2], 1)]
    assert np.isclose(c[1][2], 0.07 / (0.01 * 2)) and np.isclose(c[0][2], 0.05 / (0.01 * 3 ** 0.5))
    v.pop(50 * 900)
    assert B.sized_calls(v, 0, 105 * 900) == []                             # a hole in the day before


def test_terciles_find_a_planted_gradient_and_not_a_missing_one():
    rng = np.random.default_rng(0)
    z = rng.random(30000)
    t = np.arange(30000) * 900
    y = (rng.random(30000) < 0.5 + 0.06 * (z > 2 / 3)).astype(int)
    r = B.terciles(list(zip(t, z, y)), [1 / 3, 2 / 3])
    assert abs(r["share"][2] - 0.56) < 0.02 and r["t"][2] > 4 and r["low95"] > 0
    y = (rng.random(30000) < 0.5).astype(int)
    r = B.terciles(list(zip(t, z, y)), [1 / 3, 2 / 3])
    assert r["low95"] < 0 < r["high95"] and sum(r["n_by_third"]) == 30000
