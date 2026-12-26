"""T-1074 (batch 37): made-up prices only."""
from datetime import date, timedelta

import numpy as np

from mandel.experiments import batch37_muni_january as B


def world(jan=0.0, seed=0):
    r = np.random.default_rng(seed)
    a, b, pa, pb = {}, {}, 50.0, 100.0
    d = date(2009, 7, 13)
    while d < date(2026, 3, 1):
        if d.weekday() < 5:
            m = r.normal(0, 0.003)
            pb *= 1 + m
            pa *= 1 + 1.5 * m + r.normal(0, 0.002) + (jan / 21 if d.month == 1 else 0) + 0.0001
            a[d], b[d] = pa, pb
        d += timedelta(days=1)
    return a, b


def test_beta_uses_only_weeks_to_november_and_needs_enough_of_them():
    a, b = world()
    x = B.beta(a, b, date(2015, 11, 30))
    assert 1.3 < x < 1.7
    cut = {d: (p if d <= date(2015, 11, 30) else 1.0) for d, p in a.items()}
    assert B.beta(cut, b, date(2015, 11, 30)) == x
    assert np.isnan(B.beta(a, b, date(2009, 9, 30)))


def test_january_runs_from_the_last_december_close_and_pays_the_round_trip():
    a = {date(2019, 12, 30): 9.0, date(2019, 12, 31): 10.0, date(2020, 1, 31): 11.0, date(2020, 2, 3): 99.0}
    b = {d: 100.0 for d in a}
    assert abs(B.excess(a, b, B.month_ends(a), 2020, 1, 1.0) - (0.10 - 0.0020)) < 1e-12
    assert B.excess(a, b, B.month_ends(a), 2021, 1, 1.0) is None


def test_no_january_effect_is_not_called_one_and_a_planted_one_is_found():
    p = [B.study(*world(0.0, s))["p"] for s in range(12)]
    assert np.mean(np.array(p) < 0.05) <= 0.25 and 0.25 < np.mean(p) < 0.75
    s = B.study(*world(0.03, 1))
    assert s["n"] == 15 and s["mean"] > 2 and s["p"] < 0.01 and s["positive_years"] >= 13
