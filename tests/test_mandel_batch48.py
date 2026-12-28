"""Country funds: a planted give-back and a planted rebound are measured, and nothing is found without them."""

import datetime as dt

import numpy as np

from mandel.experiments import batch48_country_funds as B

N = 4200
DAYS = [(dt.date(2009, 1, 1) + dt.timedelta(days=int(i * 1.55))).isoformat() for i in range(N)]


def world(give=0.0, low=0.0, seed=3):
    r = np.random.default_rng(seed)
    on, oc = r.normal(0, 0.006, N), r.normal(0, 0.008, N)
    X = {}
    for f in ("SPY", *B.ASIA, *B.AMER):
        k = 0 if f == "SPY" else 1
        ibs = r.random(N)
        nt, dy = on * (1 + 0.2 * k) + k * r.normal(0, 0.002, N), oc * (1 - 0.2 * k) + k * r.normal(0, 0.003, N)
        if f in B.ASIA:
            nt[1:] -= give * oc[:-1]
            dy[1:] += low * (ibs[:-1] < 0.2)
        c = np.cumsum(nt + dy)
        X[f] = np.column_stack([np.exp(c - dy), np.exp(c), np.expm1(dy), ibs, np.exp(c - dy)])
    return X


def test_a_planted_giveback_is_measured_and_placebo_is_clean():
    r = B.giveback(DAYS, world(give=0.15))
    assert abs(r["asia"]["b"] + 0.15) < 0.02 and r["asia"]["t"] < -10 and abs(r["americas"]["b"]) < 0.03 and r["asia_less_americas"]["t"] < -5
    assert r["fade_rule"]["net"]["mean"] > 0.0008
    z = B.giveback(DAYS, world())
    assert abs(z["asia"]["b"]) < 0.02 and z["fade_rule"]["net"]["mean"] < 0


def test_a_planted_rebound_is_seen_only_in_asia():
    X = world(low=0.002)
    a, m = (B.low_close(DAYS, X, g, "2020", "2027") for g in (B.ASIA, B.AMER))
    assert 0.0012 < np.mean(list(a.values())) < 0.0019 and np.mean(list(m.values())) < 0.0003
    assert B.gap(a, m)["p_one_sided"] < 0.01
    X = world()
    assert np.mean(list(B.low_close(DAYS, X, B.ASIA, "2020", "2027").values())) < 0


def test_the_hedge_uses_only_the_past():
    X = world()
    y, x = B.night(X["EWJ"]), B.night(X["SPY"])
    b = B.beta(y, x)
    assert np.isnan(b[: B.WIN]).all()
    want = np.polyfit(x[1000 - B.WIN:1000], y[1000 - B.WIN:1000], 1)[0]
    assert abs(b[1000] - want) < 1e-9
    y2 = y.copy()
    y2[1000:] = 9
    assert abs(B.beta(y2, x)[1000] - b[1000]) < 1e-12
