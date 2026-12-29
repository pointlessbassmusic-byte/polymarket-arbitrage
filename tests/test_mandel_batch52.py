"""T-1167 and T-1168 (batch 52): made-up prices only."""
import numpy as np
import pytest

from mandel.experiments import batch52_own_ideas as B


def test_the_weekend_move_ends_before_the_open_and_the_trade_follows_it():
    fri, mon, tue = "2024-03-01", "2024-03-04", "2024-03-05"
    btc = {B.stamp(fri, 15, 59): 100.0, B.stamp(mon, 9, 28): 97.0, B.stamp(mon, 9, 30): 500.0, B.stamp(mon, 15, 59): 100.0, B.stamp(tue, 9, 28): 103.0}
    G = B.gaps(btc, [fri, mon, tue])
    assert [(d, n) for d, n, _ in G] == [(mon, 3), (tue, 1)] and G[0][2] == pytest.approx(-.03) and G[1][2] == pytest.approx(.03)
    P = {s: {mon: (10, 9.0, 1), tue: (10, 10.5, 1)} for s in "abc"}
    spy = {mon: (100, 99.0, 1), tue: (100, 100.0, 1)}
    (d, net, less, m), = B.follow(G, P, spy, True)
    assert d == mon and net == pytest.approx(.1 - B.W_COST) and less == pytest.approx(.09 - B.W_COST) and m < 0
    assert B.follow(G, P, spy, False)[0][1] == pytest.approx(.05 - B.W_COST)
    assert not B.follow([(mon, 3, .01)], P, spy, True)                   # too small a move


def days(n):
    return [str(np.datetime64("2023-01-01") + i) for i in range(n)]


def test_a_lagging_trust_is_bought_at_the_next_open_once():
    D = days(200)
    coin = {d: 100.0 for d in D}
    T = {d: (10.0, 10.0, 1e6) for d in D}
    for i in range(150, 200):                                           # 20% behind from day 150, back by day 160
        p = 8.0 if i < 160 else 10.0
        T[D[i]] = (p, p, 1e6)
    (a, x, own, lag), = B.trust_trades(T, coin)
    assert a == D[151] and own == pytest.approx(.25 - B.T_COST) and x == pytest.approx(own) and lag == pytest.approx(np.log(.8))
    assert not B.trust_trades(T, coin, D[150]) and not B.trust_trades({d: (*v[:2], 10.0) for d, v in T.items()}, coin)
    up = {d: 100.0 * 1.01 ** max(0, i - 150) for i, d in enumerate(D)}
    assert B.trust_trades(T, up)[0][1] == pytest.approx(.25 - B.T_COST - (1.01 ** 20 - 1))
