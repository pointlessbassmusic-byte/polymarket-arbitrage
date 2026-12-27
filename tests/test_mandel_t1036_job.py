"""T-1036 job on made-up windows with known answers: correlation, clustering, floors, and the stored-file route."""
import importlib
import math
import random
import sys
import types

import pytest

DAY = 86400


def _side_quote(q, yes):
    if not q or q[0] is None or q[1] is None or not (q[0] > 0 and q[1] < 1):
        return None
    return (q[0], q[1], q[2]) if yes else (1 - q[1], 1 - q[0], 1 - q[3])


@pytest.fixture
def J(monkeypatch):
    b, v = types.ModuleType("ps023_job"), types.ModuleType("ps024_job")
    b.SER = dict(btc="A", eth="B", sol="C", xrp="D", doge="E")
    b.T0, b.T1 = 0, DAY * 55
    v.side_quote, v.load = _side_quote, lambda dirs: {}
    monkeypatch.setitem(sys.modules, "ps023_job", b)
    monkeypatch.setitem(sys.modules, "ps024_job", v)
    name = "mandel.live.kalshi_jobs.t1036_streak_risk"
    sys.modules.pop(name, None)
    yield importlib.import_module(name)
    sys.modules.pop(name, None)


def world(coins, rho, windows=5200, seed=5):
    """Results from one shared draw a window: each coin copies it with a chance that makes the pair correlation rho."""
    r, W, keep = random.Random(seed), {}, math.sqrt(rho)
    for i in range(1, windows + 1):
        shared = r.random() < 0.5
        for c in coins:
            up = shared if r.random() < keep else r.random() < 0.5
            low = 0.48 if r.random() < 0.6 else 0.50
            q = {1: (0.49, 0.51, 0.50, 0.50), 2: (0.49, 0.51, low, 1 - low), 3: (0.49, 0.51, 0.50, 0.50)}
            W[(c, 900 * i)] = dict(up=up, q=q)
    return W


def test_a_bid_needs_three_settled_windows_in_a_row_and_takes_the_other_side(J):
    q = {1: (0.40, 0.42, 0.41, 0.41), 2: (0.40, 0.42, 0.41, 0.58), 3: None}
    W = {("btc", 900 * k): dict(up=u, q=q) for k, u in ((1, True), (2, True), (3, True), (4, False), (6, True))}
    (b,) = J.bids(W, ("btc",))
    assert (b["close"], b["yes"], b["win"]) == (3600, False, 1.0) and b["bid"] == pytest.approx(0.58)
    assert b["filled"]                                                  # NO ask low = 1 - 0.58 = 0.42, under the bid
    assert not J.bids({k: m for k, m in W.items() if k[1] != 1800}, ("btc",))          # a gap breaks the run


@pytest.mark.parametrize("rho, verdict", [(0.60, "supported"), (0.10, "refuted")])
def test_the_correlation_is_found_and_judged(J, rho, verdict):
    got = J.evaluate(world(J.TEN, rho, windows=7000), books=300, mix_books=100)
    p = got["T-1036"]
    assert p["judged"]["value"] == pytest.approx(rho, abs=0.06) and p["verdict"] == verdict
    assert p["all_windows"]["value"] == pytest.approx(rho, abs=0.04)
    assert p["judged"]["independent_bets_in_nine"] == pytest.approx(9 / (1 + 8 * p["judged"]["value"]), abs=0.02)
    assert got["T-1034"]["verdict"] == "supported"                       # windows drawn alone do not cluster


def test_clustered_results_are_not_called_calm(J):
    r, B, s = random.Random(3), [], 0
    for i in range(1, 5001):
        s = s if r.random() < 0.9 else r.choice((-0.35, 0.35))
        for c in ("btc", "eth"):
            B.append(dict(coin=c, close=900 * i, yes=True, win=float(r.random() < 0.5 + s), bid=0.5, filled=True))
    a = J.autocorr(B, random.Random(1))
    assert a["lo"] > 0.05 and a["t"] > 3 and a["pairs_lag1"] == 4999
    assert J.autocorr(B, random.Random(1), cross=True)["value"] > 0.05


def test_the_floors_on_a_hand_made_path(J):
    """One day whose bets always lose: the fixed floor stops at -50 or just past it, the others sooner."""
    B = [dict(coin="btc", close=900 * i, yes=True, win=float(i % 2), bid=0.5, filled=True) for i in range(1, 193)]
    J.EDGES = (-0.5,)
    J.START, J.SIZE = 47.0, 1.0
    got = J.floors(B, random.Random(1), 20)["edge_-50c"]
    #  every bet moves by +0.5 - 0.5 = 0 or -0.5 - 0.5 = -1
    assert got["fixed"]["mean_change"] == -97 and got["half_of_peak"]["mean_change"] == -74 and got["trail_50"]["mean_change"] == -50
    assert got["fixed"]["stopped"] == 1 and got["fixed"]["below_restart"] == 1


def test_the_registered_statements_have_the_right_sign(J):
    a = [47 - 60.0 + (i % 2) for i in range(100)]
    assert J.checks(-0.01, a, [x + 12 for x in a])["holds"] and not J.checks(-0.01, a, [x + 5 for x in a])["holds"]
    up = [47 + 60.0 + (i % 2) for i in range(100)]
    assert J.checks(0.01, up, [x - 8 for x in up])["holds"] and not J.checks(0.01, up, [x - 3 for x in up])["holds"]
    z = [(-20.0, 90.0)[i % 2] for i in range(100)]
    assert J.checks(0.0, z, [x + 0.1 for x in z])["holds"] and not J.checks(0.0, z, [x + 2 for x in z])["holds"]


def test_it_sends_nothing_and_says_when_the_files_are_missing(J, tmp_path):
    class Never:
        def __getattr__(self, k):
            raise AssertionError("a request")
    s = J.job(Never(), tmp_path)
    assert s["status"] == "stopped" and s["calls_this_run"] == 0 and (tmp_path / "summary" / "t1036.json").exists()
    assert J.base.SER == dict(btc="A", eth="B", sol="C", xrp="D", doge="E")             # put back for the next job


def test_the_imposed_edge_holds_in_the_live_bet_mix_too(J):
    """Cheap bids buy more contracts for the same dollars; the edge is still per contract."""
    r = random.Random(4)
    B = [dict(coin=("btc", "zec")[i % 2], close=900 * i, yes=True, win=float(r.random() < 0.5), bid=(0.3, 0.7)[i % 3 == 0], filled=True) for i in range(1, 4001)]
    J.STOP = 1e9
    got = J.floors(B, random.Random(1), 400, mix=True)
    a = got["edge_+0c"]["trail_50"]
    assert abs(a["mean_change"]) < 0.1 * a["contracts"] / 10
    assert got["edge_+1c"]["trail_50"]["mean_change"] - a["mean_change"] == pytest.approx(0.01 * a["contracts"], rel=0.02)
