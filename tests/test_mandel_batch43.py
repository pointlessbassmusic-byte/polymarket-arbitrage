"""Batch 43 on made-up funds: each rule finds a planted effect, stays near zero without one, and reads nothing from the future."""

from datetime import date, timedelta

import numpy as np

from mandel.data import muni_funds as F
from mandel.experiments import batch43_muni_funds as B


def world(seed=0, jan=0.0, lead=0.0, loser=0.0, revert=0.0, start=date(1999, 1, 4), end=date(2010, 3, 31), k=30):
    """Funds whose price follows NAV with a mean-reverting discount; `jan` adds that much log discount over January's first ten sessions."""
    rng = np.random.default_rng(seed)
    days, d = [], start
    while d <= end:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(1)
    T = len(days)
    nav = rng.normal(0, 0.002, (T, k)) + rng.normal(0, 0.002, (T, 1))
    disc = np.zeros((T, k))
    disc[0] = -0.05
    for t in range(1, T):
        disc[t] = disc[t - 1] + rng.normal(0, 0.004, k) - revert * (disc[t - 1] + 0.05) - (0.0 if lead == 0 else (1 - lead) * nav[t] - (1 - lead) * nav[t - 1])
        if days[t].month == 1 and days[t].day <= 14:
            disc[t] += jan / 10
    if loser:
        for y in range(2001, 2011):
            i = [t for t in range(T) if days[t].year == y - 1 and days[t].month <= 9]
            j = next(t for t in range(T) if days[t] >= date(y, 1, 8))
            r = nav[i].sum(0) + disc[i[-1]] - disc[i[0]]
            disc[j:] += loser * (r - r.mean())
    N = 15 * np.exp(np.cumsum(nav, axis=0))
    return B.clean({"days": np.array(days, dtype="datetime64[D]"), "syms": list(range(k)), "P": N * np.exp(disc), "N": N, "D": np.zeros((T, k)), "V": np.ones((T, k))})


def test_the_list_keeps_municipal_funds_and_drops_taxable_ones_and_etfs():
    head = "ACT Symbol|Security Name|Exchange|CQS Symbol|ETF|Round Lot Size|Test Issue|NASDAQ Symbol\n"
    row = lambda s, n, x="N", e="N": f"{s}|{n}|{x}|{s}|{e}|100|N|{s}\n"
    t = head + row("AAA", "Alpha Municipal Income Fund") + row("BBB", "Beta Taxable Municipal Income Fund") + row("CCC", "Gamma Muni ETF", "P", "Y") + row("DDD", "Delta Tax-Free Term Fund", "A") + row("EEE", "Echo Community Bank")
    assert [f["symbol"] for f in F.funds(t)] == ["AAA", "DDD"] and F.nav_symbol("NEA") == "XNEAX"


def test_a_january_gap_is_found_and_a_payout_is_not_one():
    y = range(2001, 2011)
    s, z = B.january(world(jan=0.02), y), B.january(world(jan=0.0), y)
    assert s["n"] == 10 and abs(s["mean"] - 2.0) < 0.5 and s["p"] < 0.01 and z["p"] > 0.05 and abs(z["mean"]) < 0.5
    p = world()
    i = int(np.flatnonzero(p["days"] >= np.datetime64("2004-01-15"))[0])
    before = B.gaps(p)[0]
    c = 0.10                                                       # both price and NAV fall by the payout: no gap opens beyond the discount's own share
    p["P"][i:] -= c
    p["N"][i:] -= c
    p["D"][i] = c
    assert np.nanmax(np.abs(B.gaps(B.clean(p))[0] - before)[p["months"] == np.datetime64("2004-01")]) < 1e-3


def test_a_fund_without_enough_prints_is_left_out_of_the_year():
    p = world(revert=0.01)              # a wandering discount would trip the bad-print rule
    a, b = (int(np.flatnonzero(p["days"] >= np.datetime64(x))[0]) for x in ("2004-04-01", "2004-06-01"))
    p["N"][a:b, 0] = np.nan
    s = B.january(p, range(2004, 2007))
    assert [s["years"][y][0] for y in (2004, 2005, 2006)] == [30, 29, 30]


def test_the_loser_slope_is_found_in_january_only():
    s = B.gradient(world(loser=-0.3), last="2010-01")
    assert s["slope"] < -0.2 and s["p"] < 0.02 and s["rank"] == 1 and s["n"] >= 9
    assert abs(B.gradient(world(), last="2010-01")["slope"]) < 0.05


def test_the_z_rule_earns_when_discounts_revert_and_pays_its_turnover():
    r, n = B.monthly(world(revert=0.03), "2001-01", "2010-01"), B.monthly(world(revert=0.0), "2001-01", "2010-01")
    assert r["net"] > 3 and r["p"] < 0.01 and r["gross"] > r["net"] > r["net_20bp"]
    assert abs(n["gross"]) < 2.5 and 0 < r["turnover_a_month"] <= 1


def test_the_signal_does_not_change_when_later_prices_do():
    p = world(revert=0.03)
    q = np.log(p["P"][1:] / p["N"][:-1])
    z = B.zscore(q, 1000)
    q[1001:] = 9
    assert np.array_equal(z, B.zscore(q, 1000))
    a = B.monthly(p, "2001-01", "2005-01")
    i = int(np.flatnonzero(p["days"] >= np.datetime64("2005-04-01"))[0])
    p["P"][i:] *= 1.2
    assert B.monthly(B.clean(p), "2001-01", "2005-01") == a


def test_a_nav_that_leads_the_price_shows_and_one_that_does_not_shows_nothing():
    w = world(lead=0.6, start=date(2015, 6, 1), end=date(2020, 12, 31))
    rng = np.random.default_rng(3)
    mub = {d: v for d, v in zip(w["days"].tolist(), 100 * np.exp(np.cumsum(rng.normal(0, 0.002, len(w["days"])))))}
    s = B.nav_lead(w, mub)
    assert s["coef"] > 0.1 and s["t"] > 5
    assert abs(B.nav_lead(world(start=date(2015, 6, 1), end=date(2020, 12, 31)), mub)["t"]) < 3


def test_regular_payments_skip_specials_and_cuts_are_scored_after_the_ex_date():
    d0 = date(2005, 1, 14)
    pays = [(i, d0 + timedelta(30 * i), 0.05) for i in range(6)] + [(6, d0 + timedelta(185), 0.20), (7, d0 + timedelta(190), 0.05), (8, d0 + timedelta(210), 0.04)]
    r = B.regular(pays)
    assert [x[0] for x in r] == [0, 1, 2, 3, 4, 5, 7, 8]
    p = world()
    ex = np.flatnonzero([d.day <= 7 and d.weekday() == 2 for d in p["days"].tolist()])
    rng = np.random.default_rng(1)
    amt = np.full(30, 0.06)
    for i in ex:
        for j in range(30):
            if rng.random() < 0.02 and i > 300:
                amt[j] *= 0.8
                p["P"][i + 5:, j] *= 0.98                           # two points wider within a week of the ex-date
        p["D"][i] = amt
    s = B.cuts(p)
    assert s["n"] >= 30 and abs(s["widening"] - 2.0) < 1.0 and s["p"] < 0.01 and B.cuts(p, up=True)["events"] == 0


def test_holm_and_the_replica():
    h = B.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert h["a"] == 0.03 and abs(h["c"] - 0.06) < 1e-12 and abs(h["b"] - 0.06) < 1e-12
    rng = np.random.default_rng(5)
    days = [d for d in (date(2010, 1, 4) + timedelta(i) for i in range(2500)) if d.weekday() < 5]
    r = rng.normal(0, 0.01, (len(days), 3))
    px = lambda v: dict(zip(days, 100 * np.exp(np.cumsum(v))))
    bs = [px(r[:, i]) for i in range(3)]
    a = px(r @ [0.5, 0.3, 0.2] + 0.0008 * np.array([d.month == 1 for d in days]))
    w, fit = B.replica(a, bs, date(2013, 11, 29))
    assert np.allclose(w, [0.5, 0.3, 0.2], atol=0.03) and fit > 0.99
    s = B.pcef_study(a, bs, range(2011, 2017))
    assert s["n"] == 6 and s["mean"] > 1.0 and s["p"] < 0.01


def test_bad_prints_are_left_out_and_block_p_is_sane():
    p = world()
    p["N"][500, 3] *= 10
    assert B.clean(p)["bad"] == 1 and np.isnan(p["N"][500, 3])
    rng = np.random.default_rng(0)
    assert B.block_p(rng.normal(0.5, 1, 200), 6) < 0.01 and 0.05 < B.block_p(rng.normal(0, 1, 200) - 0.0, 6) < 0.999
