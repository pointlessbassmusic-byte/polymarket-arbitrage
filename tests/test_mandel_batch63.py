"""Batch 63 on made-up funds: a planted effect is found, no effect is not, and the cost and the lag are as written."""
from datetime import date, timedelta

import numpy as np

from mandel.experiments import batch63_own_ideas as B

D = [x.isoformat() for x in (date(2007, 1, 1) + timedelta(days=i) for i in range(7300)) if x.weekday() < 5]


class Fake:
    def __init__(self, curve=0.0, drift=0.0):
        r, n, self.b = np.random.default_rng(1), len(D), {}
        for a, b in B.PAIRS.values():
            s = np.repeat(r.choice([-1, 1], n // 250 + 1), 250)[:n]            # one shape of the curve for about a year
            m = r.normal(0, 0.01, n)
            self.put(a, np.zeros(n), m + curve * s + r.normal(0, 0.001, n))
            self.put(b, np.zeros(n), m + r.normal(0, 0.001, n))
        g = np.where([date.fromisoformat(d).weekday() == 0 for d in D], r.choice([-0.05, 0, 0.05], n), 0)
        x = r.normal(0, 0.01, n)
        for k in (1, 2, 3):
            x[k:] += drift * np.sign(g[:-k])
        if drift or not curve:
            self.put("UNG", g, x)

    def put(self, s, night, session):
        c = 100 * np.cumprod((1 + night) * (1 + session))
        self.b[f"daily-history-{s}"] = [{"observed_at": d + "T14:30:00+00:00", "value": {"open": float(p / (1 + y)), "close": float(p), "adjclose": float(p), "volume": 1}} for d, p, y in zip(D, c, session)]

    def get(self, n):
        return n if n in self.b else None

    def load(self, n):
        return iter(self.b[n])


def test_curve_switch():
    a, z = B.b63_curve_switch(Fake(curve=0.001)), B.b63_curve_switch(Fake())
    assert a[2] == "supported" and 0.004 < a[0]["all"]["mean"] < 0.012 and z[2] == "not_supported"


def test_switch_starts_a_close_after_the_signal_and_pays_for_changes():
    P = Fake(curve=0.001)
    f, s = (B.days(P, x) for x in B.PAIRS["oil"])
    R = B.strip_switch(f, s)
    m = sorted(R)[40]
    i = next(k for k, d in enumerate(D) if d[:7] == m)
    j = next(k for k, d in enumerate(D) if d[:7] > m)
    gap = f[D[j]][1] / f[D[i]][1] - s[D[j]][1] / s[D[i]][1]
    assert np.isclose(R[m][1], gap) and np.isclose(min(abs(abs(R[m][0]) - abs(gap) / 2), abs(abs(R[m][0] + B.SWITCH) - abs(gap) / 2)), 0)


def test_gas_weekend():
    a, z = B.b63_gas_weekend(Fake(drift=0.004)), B.b63_gas_weekend(Fake())
    assert a[2] == "supported" and abs(a[0]["all"]["mean"] - 0.0105) < 0.002 and z[2] == "not_supported"
    assert all(date.fromisoformat(r[0]).weekday() == 0 for r in B.gaps(B.days(Fake(drift=0.004), "UNG")))
