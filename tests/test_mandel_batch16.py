import math

import numpy as np

from mandel.experiments import batch16_discovery as b


def test_overnight_adds_dividend_back():
    # day 2 goes ex a 1.00 dividend: Yahoo scales the earlier adjclose down, so f rises on the ex-date
    bars = {"2020-01-02": (100.0, 100.0, 99.0), "2020-01-03": (99.5, 99.0, 99.0)}
    r = b.overnight(bars)["2020-01-03"]
    raw = math.log(99.5 / 100.0)
    assert r > raw
    assert abs(r - (raw + math.log(1.0 / 0.99))) < 1e-12


def test_reg_recovers_event_shift():
    rng = np.random.default_rng(1)
    n = 2000
    ev = np.zeros(n)
    ev[::20] = 1
    other = (rng.random(n) < 0.1).astype(float)
    y = 0.001 * ev + 0.0005 * other + rng.normal(0, 0.0001, n)
    out = b._reg(y, np.column_stack([ev, other]))
    assert abs(out["coef_bp"] - 10.0) < 0.5
    assert out["n_event"] == 100
    assert out["p"] < 0.001


def test_nw_t_sign():
    x = np.full(500, 0.001) + np.random.default_rng(0).normal(0, 0.001, 500)
    assert b._nw_t(x) > 2
    assert b._nw_t(-x) < -2


def test_registered_ids():
    assert set(b.THEORY_MAP) == {"T-866", "T-863", "T-891", "T-911", "T-908", "T-909", "T-918", "T-919", "T-929", "T-912", "T-910", "T-906", "T-925", "T-934", "T-935", "T-920", "T-932", "T-955", "T-933"}
    assert set(b.THEORY_MAP.values()) == set(b.HARNESSES)


def test_month_excess_and_last_flags():
    days = [f"2020-01-{d:02d}" for d in range(1, 21)] + ["2020-02-03"]
    r = {d: 0.0 for d in days}
    r["2020-01-20"] = 0.01
    ex = b.month_excess(r, "2020-01-01", "2020-01-31")
    assert abs(ex["2020-01"] - 0.01) < 1e-12
    assert b._last_flags(days)[19] and not b._last_flags(days)[18] and b._last_flags(days)[20]


def test_on_simple_and_flat_days():
    bars = {"2020-01-02": (10.0, 10.5, 9.5, 10.0, 10.0), "2020-01-03": (10.2, 10.4, 10.0, 10.2, 10.2)}
    on, intra, flat = b.on_simple(bars)
    assert abs(on["2020-01-03"] - 0.02) < 1e-12
    assert intra["2020-01-03"] == 0.0
    assert flat == {"2020-01-03"}


def test_corwin_schultz_non_negative():
    bars = {f"2015-01-{d:02d}": (10.0, 10.1 + 0.01 * d, 9.9, 10.0, 10.0) for d in range(2, 12)}
    s = b.corwin_schultz(bars, "2015-01-01", "2015-12-31")
    assert s >= 0 and s < 0.05
