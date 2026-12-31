"""Batch 62 on made-up funds: planted overshoot is found, the split hour follows both clocks, home pairs never look ahead."""
from datetime import date, timedelta

import numpy as np

from mandel.experiments import batch62_country_funds_two as B

D = [x.isoformat() for x in (date(2008, 1, 2) + timedelta(days=i) for i in range(6930)) if x.weekday() < 5]


class Fake:
    """Home repeats 0.5 of New York's session next day; the fund's session holds that plus noise that reverses overnight by ``back``."""
    def __init__(self, back=0.2, late=0.0):
        r, n, self.b = np.random.default_rng(0), len(D), {}
        o, a, b = r.normal(0, 0.005, n), r.normal(0, 0.006, n), r.normal(0, 0.006, n)
        s = (1 + a) * (1 + b) - 1
        self.day(  "SPY", o, s)
        for f in (*B.HOME, *B.EUROPE):
            x = r.normal(0, 0.006, n)
            night = 0.8 * o + r.normal(0, 0.003, n) - back * np.r_[0, x[:-1]] - late * np.r_[0, b[:-1]]
            self.day(f, night, 0.5 * s + x)
        for h in B.HOME.values():
            q = 0.5 * np.r_[0, s[:-1]] + 0.3 * np.r_[0, o[:-1]] + r.normal(0, 0.005, n)
            self.b[B.P(h)] = [{"observed_at": d + "T01:00:00+00:00", "value": {"close": c}} for d, c in zip(D, (1000 * np.cumprod(1 + q)).tolist())]
        for m in B.MONEY.values():
            self.day(m, r.normal(0, 0.002, n), r.normal(0, 0.002, n))
        rows = []
        for i, d in enumerate(D):
            if d >= "2016":
                e = B.split_edge(d)
                p = np.r_[np.linspace(1, 1 + a[i], e + 1)[1:], (1 + a[i]) * np.linspace(1, 1 + b[i], 40 - e)[1:]]
                rows.append({"value": {"sym": "SPY", "day": d, "bars": [[1.0, 0, 0, float(x), 0] for x in p]}})
        self.b[B.TEN] = rows
        self.b[B.FED] = [{"value": {"decision_day": d, "scheduled": True}} for d in D[::30]]

    def day(self, s, night, session):
        c = 100 * np.cumprod((1 + night) * (1 + session))
        self.b[B.P(s)] = [{"observed_at": d + "T14:30:00+00:00", "value": {"open": float(x / (1 + y)), "close": float(x), "adjclose": float(x), "high": float(x) * 1.01, "low": float(x) * 0.98}} for d, x, y in zip(D, c, session)]

    def get(self, n):
        return n if n in self.b else None

    def load(self, n):
        return iter(self.b[n])


def test_overshoot():
    a, z = B.b62_overshoot(Fake()), B.b62_overshoot(Fake(back=0.0))
    assert a[2] == "inconclusive" and "still to be read" in a[3] and abs(a[0]["all"]["slope"] + 0.2) < 0.03
    assert z[2] == "not_supported" and abs(z[0]["all"]["t"]) < 3


def test_late_move():
    a, z = B.b62_after_europe_closes(Fake(back=0, late=0.15)), B.b62_after_europe_closes(Fake(back=0))
    assert a[2] == "supported" and abs(a[0]["all"]["difference"]["b"] + 0.15) < 0.04 and z[2] == "not_supported"


def test_split_hour():
    assert B.split_edge("2026-01-15") == 15 and B.split_edge("2026-07-15") == 15      # 11:35, so noon
    assert B.split_edge("2026-03-16") == 21                                           # New York already on summer time: 12:35, so one o'clock


def test_pass_through_ends_with_the_home_close_of_the_same_date():
    f = Fake()
    d, X = B.panel(f, ("SPY",))
    s = X["SPY"]
    o = np.r_[np.nan, s[1:, 0] / s[:-1, 1] - 1]
    h = B.home_closes(f, "-HSI")
    a = B.pass_through(d, s[:, 2], o, h)
    t = 1500
    cut = [x for x in h if x[0] <= d[t]]
    assert np.isclose(a[t], B.pass_through(d, s[:, 2], o, cut)[t]) and abs(np.nanmean(a) - 0.5) < 0.05
