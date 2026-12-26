"""T-1066: the smoothing, the calendar, the slope against numpy, the bootstrap's size and power on made-up months."""
import numpy as np
import pytest

from mandel.experiments import batch35_smoothed_overnight as B


def cal(n, y=1993):
    return [(y + i // 12) * 100 + i % 12 + 1 for i in range(n)]


def test_smoothing_starts_at_the_mean_of_48_months():
    x = np.arange(60, dtype=float)
    s = B.smooth(x, None)
    assert np.isnan(s[46]) and s[47] == x[:48].mean() and s[48] == pytest.approx(s[47] + (48 - s[47]) / 121)
    assert B.smooth(np.stack([x, x]), None)[1, 59] == s[59]
    assert B.smooth(np.ones(60), start=0.0)[59] == pytest.approx(1 - (120 / 121) ** 60)


def test_the_signal_never_sees_the_quarter_it_forecasts():
    ks = cal(372)
    q = B.quarters(ks, 202312)
    assert (ks[q[0] + 1], ks[q[-1] + 3], len(q)) == (199701, 202312, 108)
    on = np.zeros(372)
    a = B.smooth(on)[q[5]]
    on[q[5] + 1] = 9.0                                    # the first month of the forecast quarter
    assert B.smooth(on)[q[5]] == a


def test_slope_is_the_regression_slope_with_a_newey_west_error():
    r = np.random.default_rng(1)
    x, z, e = r.normal(size=(3, 80))
    y = 0.5 * x - 0.3 * z + e
    Z = (x - x.mean()) / x.std()
    X = np.column_stack([np.ones(80), Z, z])
    c = np.linalg.lstsq(X, y, rcond=None)[0]
    u = X * (y - X @ c)[:, None]
    M = u.T @ u
    for k in range(1, 5):
        G = u[k:].T @ u[:-k]
        M = M + (1 - k / 5) * (G + G.T)
    I = np.linalg.inv(X.T @ X)
    se = np.sqrt((I @ M @ I)[1, 1])
    b, t = B.slope(y, x, z)
    assert b == pytest.approx(c[1]) and t == pytest.approx(c[1] / se)


def test_the_bootstrap_has_the_right_size_and_finds_a_real_forecast(monkeypatch):
    monkeypatch.setattr(B, "DRAWS", 400)
    r = np.random.default_rng(2)
    ks, p, hit = cal(372), [], []
    for i in range(60):
        on, day = r.normal(0.004, 0.03, 372), r.normal(0.002, 0.03, 372)
        p.append(B.study(ks, on, day, np.zeros(372), 202312, r)["p"])
        s = B.smooth(on)
        s = (s - np.nanmean(s)) / np.nanstd(s)
        day2 = day.copy()
        day2[48:] -= 0.03 * s[47:-1]
        hit.append(B.study(ks, on, day2, np.zeros(372), 202312, r)["p"])
    assert np.mean(np.array(p) < 0.05) <= 0.15 and 0.3 < np.mean(p) < 0.7
    assert np.mean(np.array(hit) < 0.05) > 0.8
