"""T-1121..T-1127 (batch 40): made-up prices only."""
import numpy as np

from mandel.experiments import batch40_own_ideas as B


def coins(F, names, V=None, first="2019-01-01"):
    F = np.asarray(F, float)
    V = np.where(np.isfinite(F), 1.0, np.nan) if V is None else V
    D = [str(d) for d in np.arange(np.datetime64(first), np.datetime64(first) + np.timedelta64(len(F), "D"))]
    return {"D": D, "names": names, "O": F, "C": F, "V": V, **B.derive(F, F, V)}


def test_alt_bleed_shorts_seasoned_coins_and_keeps_a_dead_coin_at_its_last_price():
    T = 400
    F = np.ones((T, 14)) * 100.0
    F[:, 1] = np.nan
    F[230:, 1] = 100.0                             # too young to be shorted before July 2020
    F[300:, 2] = 50.0
    F[320:, 2] = np.nan                            # dies at 50
    r = B.alt_bleed(coins(F, ["BTC"] + [f"A{i}" for i in range(13)]), cost=0, funding=0)["rows"]
    assert all(v[4] == 12 for v in r if v[0] < "2019-10")
    hit = [v for v in r if abs(v[1]) > 1e-12]
    assert len(hit) == 1 and hit[0][0] == "2019-10-01" and np.isclose(hit[0][1], 0.5 / 12)


def test_listing_fade_enters_on_the_sixth_close():
    F = np.full((120, 2), 100.0)
    F[:20, 1] = np.nan
    F[20:25, 1] = 300.0
    F[85:, 1] = 40.0
    e = B.listing_fade(coins(F, ["BTC", "NEW"]), start="2019-01-01", cost=0)
    assert e == [("2019-01-26", 0.6)]


def test_trend_enters_at_a_high_and_leaves_at_the_rising_stop():
    up = np.r_[np.arange(1, 21), 19, 18, 17, 14, 13].astype(float)[:, None]
    p = B.trend_positions(up, 10)[:, 0]
    assert p[8] == 0 and p[9] == 1 and p[21] == 1 and p[22] == 0          # the close of 17 meets the middle of 14 to 20
    assert (B.trend_positions(up[:15], 10)[:, 0] == p[:15]).all()          # nothing later is read


def test_trend_trades_two_closes_after_the_decision():
    T = 140
    F = np.full((T, 2), 100.0) * np.exp(np.random.default_rng(0).normal(0, .02, (T, 2)).cumsum(0))
    P = coins(F, ["BTC", "X"])
    G = F.copy()
    G[-1] *= 5
    a, b = B.coin_trend(P, start="2019-04-15", cost=0), B.coin_trend(coins(G, ["BTC", "X"]), start="2019-04-15", cost=0)
    assert np.allclose(a["net"][:-1], b["net"][:-1]) and np.allclose(a["invested"], b["invested"])


def stocks(A, **kw):
    n = A.shape
    D = [str(d) for d in np.arange(np.datetime64("2004-12-01"), np.datetime64("2004-12-01") + np.timedelta64(2 * n[0], "D")) if np.is_busday(d)][: n[0]]
    return {"D": D, "A": A, "O": A.copy(), "H": A * 1.01, "L": A * 0.9, "C": A, "V": np.ones(n), "M": np.ones(n, bool), **kw}


def test_quiet_and_loud_drops_are_told_apart_and_priced_from_the_next_open():
    A = np.full((120, 300), 100.0)
    A[80:, 0], A[80:, 1] = 80.0, 80.0
    A[84:, 0] = 88.0
    V = np.ones(A.shape)
    V[80, 1] = 9
    r = B.shocks(stocks(A, V=V), "down", start="2004-01-01", cost=0)
    assert len(r) == 2 and [q for *_, q in r] == [True, False]
    assert np.isclose(r[0][1], 0.1 - 0.1 / 300) and np.isclose(r[1][1], -0.1 / 300)


def test_january_ranks_on_mid_december_and_buys_the_third_last_close():
    D = [str(d) for d in np.arange(np.datetime64("2003-12-01"), np.datetime64("2005-02-15")) if np.is_busday(d)]
    A = np.full((len(D), 300), 100.0)
    ds = np.array(D)
    A[ds >= "2004-06-01", :30] = 50.0
    A[ds >= "2004-12-30", :30] = 55.0
    A[ds >= "2004-12-20", 40] = 1.0                                      # falls after the ranking day: not a loser
    r = B.january({"D": D, "A": A, "C": np.full(A.shape, 100.0), "M": np.ones(A.shape, bool)}, cost=0)
    assert len(r) == 1 and r[0][0] == 2005 and np.isclose(r[0][2], 0.1) and r[0][4] == 30


def test_balanced_weights_use_only_the_past_and_sum_to_one():
    rng = np.random.default_rng(1)
    d = [str(x) for x in np.arange(np.datetime64("2010-01-01"), np.datetime64("2011-06-01"))]
    px = {s: dict(zip(d, 100 * np.exp(rng.normal(0, v, len(d)).cumsum()))) for s, v in (("SPY", .01), ("IEF", .004), ("GLD", .01))}
    a = B.balanced(px, {"2009-12-31": 0.0})
    px["GLD"][d[-1]] *= 9
    b = B.balanced(px, {"2009-12-31": 0.0})
    assert np.allclose(a["book"][:-1], b["book"][:-1]) and abs(sum(a["mean_weights"].values()) - 1) < 1e-9 and a["mean_weights"]["IEF"] > 0.45


def test_a_pass_needs_both_halves():
    good = {"mean": 1.0, "t": 3.0}
    assert B.passes(good, [good, good]) and not B.passes(good, [good, {"mean": -.1, "t": 0}]) and not B.passes({"mean": 1.0, "t": 2.4}, [good, good])

def test_a_pass_that_fades_after_2015_is_not_supported():
    assert [B.late(True, 0.01, 0.005), B.late(True, 0.001, 0.005), B.late(False, 1.0)] == ["supported", "inconclusive", "not_supported"]
