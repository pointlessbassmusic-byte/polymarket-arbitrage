"""Batch 64 on made-up members: planted tax selling is found in both windows, nothing is found without it, and no price after a window is used."""
from datetime import date, timedelta

import numpy as np

from mandel.experiments import batch64_tax_losers as B

D = [x.isoformat() for x in (date(1999, 12, 1) + timedelta(days=i) for i in range(9700)) if x.weekday() < 5]
NOV = {y: max(i for i, d in enumerate(D) if d[:7] == f"{y}-11") for y in range(2000, 2026)}


def fake(push=0.0, seed=2):
    r = np.random.default_rng(seed)
    x = r.normal(0, 0.01, (len(D), 300))
    for y, n in NOV.items():
        e = max(i for i, d in enumerate(D) if d[:4] == str(y - 1))
        o = np.argsort(x[e + 1:n + 1].sum(0))
        for m, lo, hi in ((-push, n + 1, n + 14), (push, n + 15, n + 27)):
            x[lo:hi, o[:30]] += m
    A = 50 * np.cumprod(1 + x, axis=0)
    return {"D": D, "A": A, "M": np.ones(A.shape, bool), "cover": np.ones(len(D))}


def run(monkeypatch, P):
    monkeypatch.setattr(B, "stock_panel", lambda a: P)
    monkeypatch.setattr(B, "_need", lambda a, n: [])
    return B.b64_tax_losers(None)


def test_verdicts(monkeypatch):
    a, z = run(monkeypatch, fake(0.004)), run(monkeypatch, fake())
    assert a[2] == "supported" and a[1] == 26 and a[0]["december"]["mean"] > 0.03 and abs(a[0]["june_december"]["mean"]) < 0.01
    assert z[2] == "not_supported"


def test_windows_and_no_look_ahead():
    P = fake(0.004)
    R = {r[0]: r for r in B.years(P)}
    n = NOV[2010]
    a = max(i for i, d in enumerate(D) if d <= "2010-12-20")
    b = [i for i, d in enumerate(D) if d[:7] == "2011-01"][5]
    Q = {**P, "A": P["A"].copy()}
    Q["A"][a + 1:] *= np.random.default_rng(0).uniform(0.5, 2, (len(D) - a - 1, 300))
    assert np.isclose(B.years(Q)[10][1], R[2010][1]) and not np.isclose(B.years(Q)[10][2], R[2010][2])
    Q["A"] = P["A"].copy()
    Q["A"][b + 1:] = 1.0
    assert np.isclose(B.spread(Q, max(i for i, d in enumerate(D) if d[:4] == "2009"), n, a, b)[1], R[2010][2])
