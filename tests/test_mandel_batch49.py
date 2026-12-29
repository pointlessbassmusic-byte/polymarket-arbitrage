"""T-1145, T-1154, T-1156, T-1160 (batch 49): made-up books and prices only, no network, no archive."""
from datetime import date, timedelta

import numpy as np
import pytest

from mandel.data import updown5_books as D
from mandel.experiments import batch49_preferreds_late_gap as B

S = np.arange(195, 246)


def rec(up, mid=500, width=10):
    m = np.broadcast_to(np.asarray(mid), S.shape)
    b, a = m - width // 2, m + width // 2
    return up, S, np.column_stack([b, a, 1000 - a, 1000 - b]).astype(int)


def test_the_late_cut_keeps_its_own_seconds():
    r = list(D.rows_of("xrp", [300], ["Up"], ["x"], np.zeros(4, int), np.array([494, 495, 545, 546]), np.full((4, 4), .5), *D.LATE_S))
    assert r[0]["value"]["s"] == [195, 245]


def test_a_late_gap_is_read_once_on_its_own_side_and_blanks_come_from_the_spot():
    w = {(c, 900): rec(1) for c in B.BIG}
    w["xrp", 900] = rec(None, np.where(S < 210, 700, 780))              # 20c away at 200 s, 28c from 210 s on; no outcome in the file
    w["doge", 900] = rec(0, 200)                                         # 30c below: the Down side, and it won
    w["hype", 900] = rec(1, 780, 40)                                     # too wide
    w["bnb", 900] = rec(1, 505)
    sig, calm = B.late_gaps(w, {("xrp", 900): 0}, set())
    assert [(r["c"], r["look"], r["mid"], r["won"], r["file"]) for r in sig] == [("doge", 200, 80.0, 100.0, 100.0), ("xrp", 220, 78.0, 0.0, None)]
    assert {r["c"] for r in calm} == {"bnb"} and len(calm) == 3
    assert B.late_gaps(w, {}, {("doge", 0), ("xrp", 0)})[0] == []
    w["btc", 900] = rec(1, 500, 40)
    assert B.late_gaps(w, {}, set()) == ([], [])                          # one big book too wide: no anchor


def test_weights_are_never_negative_and_find_the_mix():
    X = np.random.default_rng(1).normal(size=(104, 4))
    w, fit = B.long_only(0.6 * X[:, 0] + 0.2 * X[:, 2] - 0.3 * X[:, 3], X)
    assert w[3] == 0 and w[0] == pytest.approx(0.6, abs=.1) and (w >= 0).all() and 0 < fit < 1
    assert B.long_only(X @ [.5, 0, .2, .1], X)[0] == pytest.approx([.5, 0, .2, .1], abs=1e-9)


def sessions(a, b):
    return [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]


def path(days, r, s):
    return dict(zip(days, 100 * np.exp(np.cumsum(np.random.default_rng(s).normal(0, .004, len(days)) + r))))


def test_january_finds_a_planted_month_and_only_there():
    ds = sessions(date(2008, 1, 1), date(2026, 3, 1))
    bs = [path(ds, 0, k) for k in range(4)]
    lift = np.array([0.0006 if d.month == 1 else 0 for d in ds])
    mix = {d: float(np.exp(.5 * np.log(bs[0][d]) + .3 * np.log(bs[2][d]) + x)) for d, x in zip(ds, np.cumsum(lift))}
    young = {d: v for d, v in mix.items() if d >= date(2009, 9, 16)}
    r = B.january({"PGX": mix, "PSK": young}, bs)
    assert r["n"] == 17 and r["funds"][2010] == "PGX" and r["funds"][2011] == "PGX+PSK"
    assert 0.9 < r["mean"] < 1.3 and r["p"] < 0.01 and r["positive"] == 17 and abs(r["other_months"] + 0.2) < 0.1
    flat = {d: float(np.exp(.5 * np.log(bs[0][d]) + .3 * np.log(bs[2][d]))) for d in ds}
    z = B.january({"PGX": flat}, bs)
    assert z["mean"] == pytest.approx(-0.2, abs=.05) and z["p"] > .2


def test_the_premium_trade_starts_a_day_late_and_counts_events_first():
    ds = sessions(date(2015, 1, 1), date(2020, 1, 1))
    nav = {d: 40.0 for d in ds}
    psk, pgx = ({d: [p, p, 1e6, 0.0] for d in ds} for p in (40.0, 15.0))
    for i in range(100, len(ds) - 10, 20):                                # rich by 1% for three sessions, back by the fourth
        for j in range(3):
            psk[ds[i + j]] = [40.4, 40.4, 1e6, 0.0]
    r = B.premium(psk, pgx, nav)
    assert r["events"] == r["rich"] >= 55
    if r["events"] >= 60:
        assert r["net"]["mean"] == pytest.approx(0.4 / 40.4 - 0.002, abs=1e-6) and r["one_session_later"]["mean"] == pytest.approx(0.4 / 40.4 - 0.002, abs=1e-6)
    few = B.premium({d: v for d, v in psk.items() if d < date(2016, 1, 1)}, pgx, nav)
    assert few["events"] < 60 and "net" not in few
    psk = {d: [v[0], v[1], 100, 0.0] for d, v in psk.items()}
    assert B.premium(psk, pgx, nav)["events"] == 0


def test_the_ex_day_adds_the_distribution_back():
    ds = sessions(date(2008, 1, 1), date(2026, 1, 1))
    h = [path(ds, 0, k) for k in (5, 6, 7)]
    a, p = {}, 15.0
    noise = np.random.default_rng(9).normal(0, .001, len(ds))
    for k, d in enumerate(ds):
        ex = d - timedelta(days=3) == B.third_friday(d)
        r = noise[k] + (0.0010 if ex else 0) + (0.4 * (h[0][d] / h[0][ds[k - 1]] - 1) if k else 0)
        p = p * (1 + r) - (0.07 if ex else 0) + (0.07 if d.day == 1 else 0)
        a[d] = [p, p, 1e6, 0.07 if ex else 0.0]
    r = B.exday(a, h)
    assert r["n"] >= 200 and r["controls"] > 500 and r["ex_days_that_open_a_week"] == r["n"] and r["other_mondays_after_expiry"] == 0
    assert 7 < r["difference_bp"] < 13 and r["p"] < .01 and r["halves_bp"][0] > 5 and r["trade_net_bp"] == pytest.approx(1, abs=4)
    assert B.third_friday(date(2026, 12, 21)) == date(2026, 12, 18)
