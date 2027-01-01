"""Batch 65 on made-up yields: an eve effect is found, a pure Fed-eve effect is not credited to it, and the page reader keeps year and quarter together."""
from datetime import date, timedelta

import numpy as np

from mandel.data.refunding_dates import listed, release_day
from mandel.experiments import batch65_refunding_eve as B

D = [x.isoformat() for x in (date(2010, 1, 4) + timedelta(days=i) for i in range(6200)) if x.weekday() < 5]
EV = [next(d for d in D if d >= f"{y}-{m:02d}-03") for y in range(2010, 2027) for m in (2, 5, 8, 11)]
FED = [next(d for d in D if d >= f"{y}-{m:02d}-{k}") for y in range(2010, 2027) for m, k in ((1, 28), (3, 18), (5, "04"), (6, 17), (8, "04"), (9, 20), (12, 14))]


class Fake:
    def __init__(self, eve=0.0, fed=0.0):
        r = np.random.default_rng(4)
        dy = r.normal(0, 0.04, len(D)) - eve * B.eves(D, EV) - fed * B.eves(D, FED)
        y = 3 + np.cumsum(dy) * 0.3
        self.b = {"fred-DGS10": [{"value": {"day": d, "value": float(v)}} for d, v in zip(D, y)], B.REF: [{"value": {"day": e}} for e in EV], B.FED: [{"value": {"decision_day": d, "scheduled": True}} for d in FED],
                  "daily-history-IEF": [{"observed_at": d, "value": {"open": 100.0, "close": 100.0, "adjclose": 100.0, "volume": 1}} for d in D]}

        self.b["fred-DGS30"] = self.b["fred-DGS10"]

    def get(self, n):
        return n if n in self.b else None

    def load(self, n):
        return iter(self.b[n])


def test_verdicts():
    a, z = B.b65_refunding_eve(Fake(eve=0.06)), B.b65_refunding_eve(Fake(fed=0.06))
    assert a[2] == "supported" and a[1] >= 60 and z[2] == "not_supported" and abs(z[0]["all"]["t"]) < 2.5


def test_eve_is_the_session_before():
    f = B.eves(["2026-07-31", "2026-08-03", "2026-08-04", "2026-08-05"], ["2026-08-03", "2026-08-05"])
    assert f.tolist() == [1, 0, 1, 0]


def test_archive_table():
    p = '<th colspan=4 scope=colgroup><p>2026</p></th><a href=/news/press-releases/sb0678>4th Quarter</a><a href=/x>About</a><th colspan=4><p>2025</p></th><a href="/news/press-releases/sb0010">1st Quarter</a>'
    assert listed(p) == [(2026, 4, "/news/press-releases/sb0678"), (2025, 1, "/news/press-releases/sb0010")]
    assert release_day('<time datetime=2026-11-04T08:30:00-05:00>') == "2026-11-04"
