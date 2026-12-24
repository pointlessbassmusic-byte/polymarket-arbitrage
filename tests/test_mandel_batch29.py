import numpy as np

from mandel.experiments import batch29_holiday_net as b


def test_the_window_is_the_last_four_and_first_three_sessions():
    ds = [f"2026-{m:02d}-{d:02d}" for m in (3, 4, 5) for d in range(1, 21)]
    w = b.month_window(ds)
    assert [d for d, x in zip(ds, w) if x and d[:7] == "2026-04"] == [f"2026-04-{d:02d}" for d in (1, 2, 3, 17, 18, 19, 20)]
    assert w[40:].sum() == 3                                         # the last month is unfinished: only its first three count


def test_the_series_mean_is_the_regression_coefficient_and_overlap_is_removed():
    rng = np.random.default_rng(3)
    w = rng.random(6000) < 0.33
    h = np.where(w, rng.random(6000) < 0.2, rng.random(6000) < 0.02)
    r = 0.004 * w + 0.002 * h + rng.normal(0, 0.001, 6000)
    c, s = b.coefficient(r, h, w[:, None])
    assert abs(s.mean() - c) < 1e-12 and abs(c - 0.002) < 0.0003
    assert r[h].mean() - r[~h].mean() > 0.003                         # the raw gap also carries the window
