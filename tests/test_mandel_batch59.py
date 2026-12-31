"""Batch 59 on made-up funds: late values are seen, a stale trend pays, timing rules hold, a plain walk gives nothing."""
from datetime import date, timedelta

import numpy as np

from mandel.data import ssga_nav_history as N
from mandel.experiments import batch59_late_funds as B


def days(n, start=date(2000, 8, 31)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


class Fake:
    """Funds whose value follows the twin over several days (``late``) and pay a month's income on the last session."""
    def __init__(self, late=(0.4, 0.2, 0.15, 0.1, 0.1, 0.05), n=6880, seed=0, drift=0.0):
        r, D, self.b = np.random.default_rng(seed), days(n), {}
        spy, ief = r.normal(3e-4, 0.01, n), r.normal(1e-4, 0.004, n)
        self.px("SPY", D, spy, 100), self.px("IEF", D, ief, 100)
        self.px("VFINX", D, spy + r.normal(0, 1e-4, n), 100, events=[])
        end = [i for i in range(n - 1) if D[i][:7] != D[i + 1][:7]]
        for c, names in B.FUNDS.items():
            tw = drift + 0.1 * spy + r.normal(1e-4, 0.004, n)
            self.px(B.TWIN[c], D, tw, 100)
            v = sum(w * np.r_[np.zeros(k), tw[:n - k]] for k, w in enumerate(late))
            for s in names:
                self.px(s, D, v + r.normal(0, 3e-4, n) - 2e-4, 10, events=[(D[i], 0.004) for i in end])
        self.b["fred-DTB3"] = [{"value": {"day": d, "value": 2.0}} for d in D]

    def px(self, s, D, r, p, events=None):
        c = p * np.exp(np.cumsum(r))
        f = np.ones(len(D))
        if events is not None:
            pay = dict(events)
            f = np.exp(np.cumsum([pay.get(d, 0) for d in D]))
            self.b[B.E_(s)] = [{"kind": "dividend", "value": {"ex_date": d, "amount": a * c[D.index(d)]}} for d, a in events]
        self.b[B.P_(s)] = [{"observed_at": d + "T14:30:00+00:00", "value": {"open": x, "close": x, "adjclose": x * k}} for d, x, k in zip(D, c.tolist(), f.tolist())]

    def get(self, name):
        return name if name in self.b else None

    def load(self, name):
        return iter(self.b[name])


def test_late_values_pass_the_audit_and_show_up_at_lags_two_to_five():
    a = Fake()
    out = B.b59_value_audit(a)
    assert out[0]["opens"] and out[2] == "inconclusive"
    d = B.b59_day_finished_later(a)
    assert d[2] == "supported" and abs(d[0]["loan"]["all"]["late_sum"] - 0.4) < 0.03 and abs(d[0]["loan"]["all"]["after_day_share"] - 0.6) < 0.05
    w = B.b59_wait_to_buy(a)
    assert w[0]["saving_bp"]["b"] > 3 and w[0]["less_twin_bp"]["t"] > 3 and abs(w[0]["sp500_fund"]["b"]) < 6


def test_values_that_know_tomorrow_stop_every_fund_test():
    a = Fake()
    for s in B.ALL:
        q = a.b[B.P_(s)]
        for i in range(len(q) - 3):
            q[i]["value"] = dict(q[i + 3]["value"])
    assert B.b59_value_audit(a)[2] == "not_supported" and "nothing was read" in B.b59_trend_31_days(a)[3]


def test_no_lateness_no_result():
    a = Fake(late=(1.0,))
    d = B.b59_day_finished_later(a)
    assert d[2] == "not_supported" and abs(d[0]["junk"]["all"]["late_sum"]) < 0.05
    for h in (B.b59_trend_31_days, B.b59_fund_less_twin, B.b59_junk_leads_loans):
        assert h(a)[2] != "supported" and h(a)[1] == 131


def test_trades_wait_31_days_and_take_the_first_session():
    D = days(400)
    M = sorted({d[:7] for d in D})
    W = {"D": D, "M": M, "month": np.array([M.index(d[:7]) for d in D]), "bill": np.zeros(400), "gap": np.ones(400)}
    sig = np.array([i % 2 for i in range(len(M))], float)
    r = np.zeros(400)
    _, P, n = B.hold(W, sig, r)
    ch = [i - 1 for i in range(1, 400) if P[i] != P[i - 1]]
    o = [date.fromisoformat(D[i]) for i in ch]
    assert min((b - a).days for a, b in zip(o, o[1:])) >= 31 and D[ch[0]] == next(d for d in D if d[:7] == M[2])
    _, P1, _ = B.hold(W, sig, r, wait=1, skip=1)
    c1 = next(i - 1 for i in range(1, 400) if P1[i] != P1[i - 1])
    assert D[c1] == [d for d in D if d[:7] == M[2]][1]


def test_total_return_spreads_small_payments_and_books_large_ones():
    v, div = np.array([10, 10, 10, 9.0, 9]), np.array([0, 0, 0.03, 1.0, 0])
    t = B.total_returns(v, div, np.array([0, 0, 0, 1, 1]))
    assert np.allclose(t["tot"][1:], [0.001, 0.001, 0, 0]) and np.allclose(t["est"][3], 0.001) and t["big"].tolist() == [False, False, False, True, False]


def test_nav_rows():
    r = N.rows("X", [("2026-01-02", 10.5)])[0]
    assert r["value"] == {"symbol": "X", "day": "2026-01-02", "nav": 10.5} and r["available_at"].startswith("2026-01-03")


def test_own_etf_panel_sees_a_price_that_leads():
    r = np.random.default_rng(3)
    a = Fake()
    D = days(6880)
    for s in B.OWN:
        step = r.normal(0, 0.003, len(D))
        price = np.cumsum(step)
        nav = np.cumsum(0.5 * step + 0.5 * np.r_[0, step[:-1]]) + r.normal(0, 0.001, len(D))          # half the move is in the value a day late
        a.b[B.P_(s)] = [{"observed_at": d + "T14:30:00+00:00", "value": {"open": float(np.exp(x)), "close": float(np.exp(x)), "adjclose": float(np.exp(x))}} for d, x in zip(D, price)]
        a.b[B.E_(s)] = []
        a.b[B.NAV(s)] = [{"value": {"day": d, "nav": float(np.exp(x))}} for d, x in zip(D, nav)]
    out = B.b59_value_leads_own_etf(a)
    assert out[2] == "supported" and out[0]["price_to_value"]["t"] > 3
