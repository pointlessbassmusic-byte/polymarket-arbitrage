"""T-990 job on made-up books: the arithmetic of leaving and switching, the clocks, and two worlds with known answers."""
import importlib
import json
import random
import sys
import types
from collections import defaultdict
from pathlib import Path

import pytest


def _siblings():
    """Stand-ins for the two approved jobs the file imports, with the functions it uses (same arithmetic)."""
    import math
    b = types.ModuleType("ps023_job")
    b.SER = dict(btc="A", eth="B", sol="C", xrp="D", doge="E")
    b.T0 = 0
    b.kfee = lambda p: math.ceil(7 * 100 * p * (1 - p) - 1e-9) / 10000

    def stat(v):
        n = len(v)
        if not n:
            return dict(n=0)
        m = sum(x for x, _ in v) / n
        cl = defaultdict(float)
        for x, g in v:
            cl[g] += x - m
        G = len(cl)
        se = math.sqrt(sum(e * e for e in cl.values()) * G / max(G - 1, 1)) / n
        return dict(n=n, close_times=G, mean_c=100 * m, se_c=100 * se, t=m / se if se else None)
    b.stat = stat
    v = types.ModuleType("ps024_job")
    v.SPLIT, v.END, v.load = 900 * 3000, 900 * 6000, lambda dirs: {}
    return b, v


@pytest.fixture
def J(monkeypatch):
    b, v = _siblings()
    monkeypatch.setitem(sys.modules, "ps023_job", b)
    monkeypatch.setitem(sys.modules, "ps024_job", v)
    sys.modules.pop("mandel.live.kalshi_jobs.t990_exit_flip", None)
    yield importlib.import_module("mandel.live.kalshi_jobs.t990_exit_flip")
    sys.modules.pop("mandel.live.kalshi_jobs.t990_exit_flip", None)


def _pos(q, yes=True, win=1.0, held=2):
    return dict(coin="btc", close=900, yes=yes, win=win, q=q, filled=True, held=held)


def _flat(bid, ask, minutes=range(1, 16)):
    return {k: (bid, ask) for k in minutes}


def test_stop_sells_at_the_next_minutes_bid_and_pays_the_fee(J):
    q = {**_flat(0.50, 0.52), 5: (0.30, 0.32), 6: (0.27, 0.29)}
    kf = J.base.kfee
    assert J.gain({}, _pos(q, win=0.0), ("stop", 0.35, "exit", "any")) == pytest.approx(0.27 - kf(0.27))
    assert J.gain({}, _pos(q, win=1.0), ("stop", 0.35, "exit", "any")) == pytest.approx(0.27 - kf(0.27) - 1)


def test_flip_adds_the_other_side_at_one_minus_our_bid(J):
    q = {**_flat(0.50, 0.52), 5: (0.30, 0.32), 6: (0.27, 0.29)}
    kf = J.base.kfee
    lost = J.gain({}, _pos(q, win=0.0), ("stop", 0.35, "flip", "any"))
    assert lost == pytest.approx(0.27 - kf(0.27) + 1 - 0.73 - kf(0.73))


def test_no_side_is_mirrored(J):
    q = {**_flat(0.48, 0.50), 5: (0.68, 0.70), 6: (0.71, 0.73)}
    assert J.gain({}, _pos(q, yes=False, win=0.0), ("stop", 0.35, "exit", "any")) == pytest.approx(0.27 - J.base.kfee(0.27))


def test_a_rule_never_acts_before_the_fill_and_holds_without_a_quote(J):
    q = {**_flat(0.50, 0.52), 2: (0.20, 0.22)}
    assert J.gain({}, _pos(q, held=3), ("stop", 0.25, "exit", "any")) == 0.0
    tally = dict(traded=0, no_quote=0)
    q = {**_flat(0.50, 0.52), 5: (0.20, 0.22), 6: (None, None)}
    assert J.gain({}, _pos(q), ("stop", 0.25, "exit", "any"), tally) == 0.0 and tally["no_quote"] == 1


def test_broad_needs_three_other_coins_against(J):
    q = {**_flat(0.50, 0.52), 5: (0.30, 0.32), 6: (0.27, 0.29)}
    W = {(c, 900): dict(q=_flat(0.40, 0.42)) for c in ("eth", "sol")}
    r = ("stop", 0.35, "exit", "broad")
    assert J.gain(W, _pos(q), r) == 0.0
    W[("xrp", 900)] = dict(q=_flat(0.40, 0.42))
    assert J.gain(W, _pos(q), r) != 0.0


def _world(J, trend, n=6000, seed=5):
    """Each window's fair price is a random walk; with `trend` the outcome follows the late price more than the book says."""
    rng, W = random.Random(seed), {}
    for i in range(1, n):
        for c in ("btc", "eth"):
            p, q = 0.5, {}
            for k in range(1, 16):
                q[k] = (round(max(0.01, p - 0.01), 2), round(min(0.99, p + 0.01), 2))
                p = min(0.97, max(0.03, p + rng.choice((-0.07, 0.07))))
            m = sum(q[13]) / 2
            up = rng.random() < (m if not trend else (0.97 if m > 0.5 else 0.03))
            W[(c, 900 * i)] = dict(up=up, q=q)
    return W


def test_fair_world_selects_nothing_and_never_opens_the_second_half(J):
    r = J.evaluate(_world(J, trend=False))
    assert r["positions"]["fit"] > 500 and r["selected"] == [] and r["holdout"] == {} and "not read" in r["verdict"]


def test_a_world_where_switching_pays_is_found_and_confirmed(J):
    r = J.evaluate(_world(J, trend=True))
    assert r["selected"] and any("flip" in x for x in r["selected"]) and r["passed"] and len(r["selected"]) <= 3


def test_thirty_rules_and_no_request(J, tmp_path):
    assert len(J.rules()) == len(set(J.rules())) == 30
    s = J.job(object(), tmp_path)                        # a reader with no methods: any call would raise
    assert s["status"] == "stopped" and s["calls_this_run"] == 0
    assert json.loads((tmp_path / "summary" / "t990.json").read_text())["rows"]["verdict"].startswith("not run")
