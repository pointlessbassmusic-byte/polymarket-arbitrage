"""Batch 67 on made-up prices: planted effects are found, nothing is found without them, and no price after the exit is used."""
from datetime import date, timedelta

import numpy as np

from mandel.data.stock_splits import splits
from mandel.experiments import batch67_own_ideas as B

D = [x.isoformat() for x in (date(2008, 1, 1) + timedelta(days=i) for i in range(6900)) if x.weekday() < 5]


def panel(push, seed=1):
    r = np.random.default_rng(seed)
    x = r.normal(0.0003, 0.015, (len(D), 120))
    ex = [(f"S{int(r.integers(1, 120))}", D[int(i)]) for i in r.choice(np.arange(200, len(D) - 80), 300, replace=False)]
    for s, d in ex:
        i = D.index(d)
        x[i + 1:i + 21, int(s[1:])] += push
    A = 50 * np.exp(np.cumsum(x, 0))
    return {"D": D, "A": A, "M": np.ones(A.shape, bool), "sym": ["SPY"] + [f"S{k}" for k in range(1, 120)]}, ex


def run(monkeypatch, push):
    P, ex = panel(push)
    monkeypatch.setattr(B, "stock_panel", lambda a: P)
    monkeypatch.setattr(B, "_need", lambda a, n: [])
    class F:
        def load(self, n):
            return iter([{"value": {"symbol": s, "ex_date": d, "ratio": 2.0}} for s, d in ex] + [{"value": {"symbol": "S5", "ex_date": D[400], "ratio": 0.1}}])
    return B.b67_split_drift(F())


def test_split_drift(monkeypatch):
    a, z = run(monkeypatch, 0.002), run(monkeypatch, 0.0)
    assert a[2] == "supported" and abs(a[0]["all"]["mean"] - 0.038) < 0.012 and a[1] > 250 and z[2] == "not_supported"


def test_split_trade_by_hand():
    P, ex = panel(0.0)
    s, d = ex[0]
    i, j = D.index(d), int(s[1:])
    Q = {**P, "A": P["A"].copy()}
    Q["A"][i + 21:] = 1.0
    one, two = (B.split_trades(q, [(s, d)])[0] for q in (P, Q))
    assert one[1] == two[1] and np.isclose(one[2], P["A"][i + 20, j] / P["A"][i, j] - P["A"][i + 20, 0] / P["A"][i, 0])


def funds(back, seed=4):
    r = np.random.default_rng(seed)
    n, m = len(D), {"SPY": r.normal(0, 0.01, len(D)), "IEF": r.normal(0, 0.004, len(D))}
    H = {}
    for f in (*B.FUNDS, "SPY", "IEF"):
        e = r.normal(0, 0.003, n) if f in B.FUNDS else 0
        x = m[f] if f in m else 0.4 * m["SPY"] + 0.3 * m["IEF"] + e
        o = np.zeros(n)
        if f in B.FUNDS:
            for i in np.flatnonzero(e < -0.0055):
                x[i + 2:i + 6] += back / 4
        C = 100 * np.cumprod(1 + x)
        H[f] = {d: (c / (1 + y), c, 1.0) for d, c, y in zip(D, C, x)}                  # opens at the last close
    return H


def test_bond_rebound(monkeypatch):
    monkeypatch.setattr(B, "_need", lambda a, n: [])
    out = []
    for back in (0.008, 0.0):
        H = funds(back)
        monkeypatch.setattr(B, "days", lambda a, s, H=H: H[s])
        out.append(B.b67_bond_fund_rebound(None))
    a, z = out
    assert a[2] == "supported" and 0.004 < a[0]["all"]["mean"] < 0.008 and z[2] == "not_supported" and abs(z[0]["all"]["mean"] + 0.001) < 0.0006


def test_split_reader():
    b = {"chart": {"result": [{"events": {"splits": {"1": {"date": 1598880600, "numerator": 4.0, "denominator": 1.0}}}}]}}
    assert splits(b) == [("2020-08-31", 4.0)] and splits({"chart": {"result": None}}) == []
