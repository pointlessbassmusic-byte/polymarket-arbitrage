import numpy as np

from mandel.experiments import batch18_weakclose as b


def _fund(closes, highs, lows, opens=None):
    c = np.array(closes, dtype=float)
    days = [f"2020-01-{i + 1:02d}" for i in range(len(c))]
    o = np.array(opens if opens is not None else closes, dtype=float)
    return b.fund_arrays(days, o, np.array(highs, dtype=float), np.array(lows, dtype=float), c, c.copy())


def test_base_rule_enters_on_a_weak_close_and_exits_on_the_first_strong_one():
    #            0     1(weak) 2(weak) 3(strong) 4      5
    closes = [100, 99.1, 98.2, 100.0, 100.0, 100.0] + [100.0] * 25
    highs = [101, 101.0, 100.0, 100.2, 100.5, 100.5] + [100.5] * 25
    lows = [99, 99.0, 98.0, 98.0, 99.5, 99.5] + [99.5] * 25
    f = _fund(closes, highs, lows)
    t = b.base_trades(f, cost_bp=2.0)
    assert t[0]["i"] == 1 and t[0]["j"] == 3 and t[0]["hold"] == 2
    assert abs(t[0]["gross"] - (100.0 / 99.1 - 1)) < 1e-12 and abs(t[0]["net"] - t[0]["gross"] + 2e-4) < 1e-12
    assert all(x["i"] > 3 for x in t[1:])                                     # one open trade at a time


def test_base_rule_forces_the_exit_at_five_sessions():
    n = 40
    f = _fund([100 - 0.1 * i for i in range(n)], [100.9 - 0.1 * i for i in range(n)], [99.9 - 0.1 * i for i in range(n)])
    t = b.base_trades(f)
    assert t and all(x["hold"] == 5 for x in t)


def test_clock_puts_the_dividend_in_the_night():
    days = ["2020-01-01", "2020-01-02", "2020-01-03"]
    c = np.array([100.0, 99.0, 99.0]); o = np.array([100.0, 99.0, 99.0])
    a = np.array([99.0, 99.0, 99.0])                                         # a 1.00 dividend goes ex on day 2
    f = b.fund_arrays(days, o, c + 1, c - 1, c, a)
    night = f["adj_open"][1] / f["adj"][0] - 1
    assert abs(night) < 1e-12                                                # the price drop is the dividend, not a loss
