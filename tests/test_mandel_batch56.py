"""T-1172 to T-1174 (batch 56): made-up prices and auctions only."""
from datetime import date, timedelta

import numpy as np
import pytest

from mandel.experiments import batch56_auctions as B


def sessions(n, start=date(2013, 1, 1)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(1)
    return out


def fake(drop, n=2600, seed=3):
    """Two funds, the leg 1.5 times the base plus noise, and one auction a month announced six sessions before; ``drop`` a session in the window."""
    rng, D = np.random.default_rng(seed), sessions(n)
    A = [(D[i], D[i + 6], "10-Year") for i in range(260, n - 30, 21)]
    rb = rng.normal(0, .004, n)
    ra = 1.5 * rb + rng.normal(0, .0008, n)
    for i in range(260, n - 30, 21):
        ra[i + 1:i + 6] -= drop
    p = lambda r: {d: (v, v, 1) for d, v in zip(D, 100 * np.cumprod(1 + r))}
    return B.series(p(ra), p(rb), last="9999"), A


def test_windows_run_from_the_announcement_to_the_eve_and_controls_stay_clear():
    S, A = fake(0)
    old = [("1999-01-04", "1999-01-12", "10-Year")]                     # before the funds traded: must not block anything
    ev, con = B.windows(S, old + A, [B.month_ends(S["D"])])
    assert ev[0] == (260, 265) and all(x - e == 5 for e, x in ev) and con
    held = {k for a in range(260, 2570, 21) for k in range(a + 1, a + 7)} | B.month_ends(S["D"])
    assert not any(k in held for e, x in con for k in range(e + 1, x + 1))
    assert S["beta"][400] == pytest.approx(1.5, abs=.05)


@pytest.mark.parametrize("drop, found", [(.0004, True), (0, False)])
def test_a_planted_concession_is_found_and_none_is_invented(drop, found):
    S, A = fake(drop)
    ev, con = B.windows(S, A, [])
    a = B.excess(B.rows(S, ev), B.rows(S, con), draws=800)
    assert abs(a["excess"] + 1e4 * 5 * drop) < 5 * a["se"] and (max(a["p_month"], a["p_place"]) < .01) == found
    assert B.rows(S, ev, {ev[5][0] + 1}, lo="2000")[5][2] != B.rows(S, ev, lo="2000")[5][2]


def test_the_surprise_uses_earlier_auctions_only():
    rng, D = np.random.default_rng(0), sessions(60)
    R = [(d, "7-Year", float(v)) for d, v in zip(D, rng.normal(2.5, .1, 60))]
    Z = B.surprises(R)
    assert len(Z) == 36 and Z[:5] == B.surprises(R[:29])
    assert B.surprises(R[:40] + [(D[40], "7-Year", 4.0)])[-1][2] > 5


def test_slope_finds_a_planted_one():
    rng = np.random.default_rng(2)
    x, wk = rng.normal(size=600), np.repeat(np.arange(300), 2)
    a, z = (B.slope(x, k * x + rng.normal(0, 30, 600), wk, draws=500) for k in (8, 0))
    assert a["slope"] == pytest.approx(8, abs=4) and a["p_wild"] < .01 and z["p_wild"] > .02
