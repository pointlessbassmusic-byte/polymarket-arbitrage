"""Closed-end fund news and ex-dividend week: made-up funds with a known answer."""

import datetime as dt

import numpy as np

from mandel.experiments import batch47_fund_news as B

DAYS = [(dt.date(2015, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(400)]


def world(seed=1, funds=30, lag=False, div=False):
    r = np.random.default_rng(seed)
    n = r.normal(0, 0.008, (400, funds))
    p = n + r.normal(0, 0.001, n.shape)
    if lag:                                       # in five funds of thirty the price follows a value jump two days later
        for j in range(5):
            for i in range(70 + j % 10, 390, 20):
                n[i, j], p[i, j] = 0.02, 0.0
                p[i + 2, j] += 0.02
    nav, px = 10 * np.cumprod(1 + n, 0), 9 * np.cumprod(1 + p, 0)
    raw = px.copy()
    if div:
        for i in range(80, 400, 21):
            raw[i:] *= 0.995
    rows = lambda key, a, w=None: [{"key": key(j), "observed_at": DAYS[i] + "T14:30:00+00:00",
                                    "value": {"open": (w if w is not None else a)[max(i - 1, 0), j], "close": (w if w is not None else a)[i, j], "adjclose": a[i, j], "volume": 1e6}} for j in range(funds) for i in range(400)]
    other = [{"key": "F0", "observed_at": DAYS[5] + "T14:30:00+00:00", "value": {"amount": 0.1, "type": "dividend"}}]
    return B.panel(rows(lambda j: f"F{j}", px, raw) + other, rows(lambda j: f"XF{j}X", nav) + [{**other[0], "key": "XF0X"}])


def test_a_price_that_follows_late_is_caught_and_a_prompt_one_is_not():
    X = world(lag=True)
    s = B.score([(d, e) for d, _, e in B.news_trades(X)], B.COST)
    assert s["n"] > 60 and 0.012 < s["mean"] < 0.020 and s["t"] > 2.5
    X = world()
    assert abs(np.mean([e for _, _, e in B.news_trades(X)] or [0])) < 0.004
    a = B.aligned(X)
    assert a["same"] > 0.9 > 0.2 > abs(a["price_day_after"])


def test_nothing_after_the_signal_day_changes_the_signal():
    X = world(lag=True)
    days = {d for d, _, _ in B.news_trades(X)}
    Y = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in X.items()}
    Y["adj"][300:] *= 1.01
    Y["open"][300:] *= 1.01
    assert {d for d in days if d < DAYS[290]} == {d for d, _, _ in B.news_trades(Y) if d < DAYS[290]}


def test_ex_days_are_found_and_a_planted_runup_is_measured():
    X = world(div=True)
    ex = B.ex_days(X)
    assert ex[80].all() and ex[101].all() and not ex[90].any()
    assert abs(np.mean([a for _, a, _ in B.runup(X)])) < 0.001
    for i in range(80, 390, 21):
        X["adj"][i - 3:] *= 1.006
        X["raw"][i - 3:] *= 1.006
        X["adj"][i:] /= 1.006
        X["raw"][i:] /= 1.006
    ev = B.runup(X)
    assert 0.005 < np.mean([a for _, a, _ in ev]) < 0.007 and -0.007 < np.mean([b for _, _, b in ev]) < -0.005


def test_small_funds_and_bad_prints_stay_out():
    X = world(lag=True)
    X["usd"][:, 0] = 1000
    X["nav"][200, 1] *= 3
    assert not B.liquid(X)[:, 0].any() and B.liquid(X)[100, 1] and not B.liquid(X)[59, 1]
    assert np.isnan(B.ret(X["nav"])[200, 1]) and np.isnan(B.ret(X["nav"])[201, 1])
