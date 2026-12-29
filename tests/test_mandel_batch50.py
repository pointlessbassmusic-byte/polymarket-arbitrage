"""T-1051 (batch 50): made-up minutes only, no network, no archive."""
import numpy as np
import pytest

from mandel.data.binance_minutes import parse
from mandel.experiments import batch50_streak_two_exchanges as B


def test_milliseconds_and_microseconds_read_the_same_and_a_dead_minute_is_missing():
    d = 19723
    a = parse("\n".join(f"{(d * 86400 + 60 * i) * 1000},1,1,1,{100 + i},{0 if i == 2 else 5},0" for i in range(4)))
    b = parse("\n".join(f"{(d * 86400 + 60 * i) * 1000000},1,1,1,{100 + i},{0 if i == 2 else 5},0" for i in range(4)))
    assert a == b and a[d][:5] == [100, 101, None, 103, None] and len(a[d]) == 1440


def test_a_run_and_its_result_use_the_right_minutes():
    p = np.full(60, 100.0)
    for i, x in ((4, 100), (9, 101), (14, 102), (19, 103), (20, 104), (24, 103.5)):      # marks at 5, 10, 15, 20, 21 and 25 minutes
        p[i] = x
    p[25:] = 103.5
    r = B.cells(p, p, 5)
    assert r["windows_after_a_run"] == 2                                                 # the ones at 20 and, after a fourth rise, at 25 minutes
    assert r["coinbase_from_open"]["n"] == 1 and r["coinbase_from_open"]["unchanged"] == 1    # nothing moves in the second
    q = B.cells(np.concatenate([p, p]), np.concatenate([p, p]), 5)                       # twice, so that a share exists
    assert q["windows_after_a_run"] == 4 and q["coinbase_from_open"]["n"] == 2 and q["coinbase_from_open"]["reversed_pct"] == 0 and q["coinbase_from_1min"]["reversed_pct"] == 100


def walk(n, seed, sd=1e-4):
    return 30_000 * np.exp(np.cumsum(np.random.default_rng(seed).normal(0, sd, n)))


def test_bounce_on_one_exchange_shows_there_only():
    n = 1440 * 250
    true = walk(n, 1)
    C = true * (1 + 1.2e-4 * np.random.default_rng(2).choice([-1, 1], n))
    r = B.cells(C, true, 5)
    assert r["coinbase_from_open"]["reversed_pct"] > 55 and r["coinbase_from_open"]["t"] > 5
    assert abs(r["coinbase_from_1min"]["reversed_pct"] - 50) < 1.5 and abs(r["binance_from_1min"]["reversed_pct"] - 50) < 1.5


def test_a_missing_minute_drops_the_window_on_both():
    n = 1440 * 30
    C = walk(n, 3)
    b = C.copy()
    b[::7] = np.nan
    r = B.cells(C, b, 5)
    assert 0 < r["missing_minute"] < r["windows_after_a_run"] and r["coinbase_from_open"]["n"] + r["coinbase_from_open"]["unchanged"] == r["windows_after_a_run"] - r["missing_minute"]


def test_day_zero_is_new_year_2023():
    assert np.datetime64("1970-01-01") + B.DAY0 == np.datetime64("2023-01-01")
    assert B.share(np.array([1.0, 0, 1, 1]), np.array([1, 1, 2, 2]))["reversed_pct"] == pytest.approx(75)
