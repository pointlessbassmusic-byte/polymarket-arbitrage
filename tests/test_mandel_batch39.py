"""T-1091 / T-1092 / T-1094 (batch 39): made-up books only, no network, no archive."""
import math

import numpy as np

from mandel.data import updown5_sizes as D
from mandel.experiments import batch39_book_sizes as B

S = np.arange(0, 126)


def rec(mid=500, bid=100, ask=100, width=10):
    """Up token quoted at mid; its sizes at the bid and the ask; the Down token mirrors both."""
    m, b, a = (np.broadcast_to(np.asarray(x), S.shape) for x in (mid, bid, ask))
    lo, hi = m - width // 2, m + width // 2
    return S, np.column_stack([lo, hi, 1000 - hi, 1000 - lo]).astype(int), np.column_stack([b, a, a, b]).astype(np.int64)


def test_size_rows_keep_the_order_of_the_price_rows():
    r = list(D.rows_of("btc", [600, 300], np.array([0, 1, 0, 0]), np.array([602, 301, 601, 900]), np.array([[1, 2, 3, 4], [5, 6, 7, 8], [9, 9, 9, np.nan], [0, 0, 0, 0]])))
    assert [x["value"]["t"] for x in r] == [300, 600] and r[1]["value"]["s"] == [1, 2]
    assert r[1]["value"]["su"] == [900, 100] and r[1]["value"]["sad"] == [0, 400]


def test_a_missing_side_is_priced_at_its_worst_and_not_dropped():
    assert B.mark([990, 0, 0, 10], 1) == 99.5 and B.mark([990, 0, 0, 10], 0) == 0.5 and B.mark([0, 0, 0, 0], 1) is None


def test_imbalance_is_read_one_second_before_the_order():
    r = rec(bid=np.where(S < 6, 300, 100), ask=100 + (S % 2) * 0)
    o = B.order(r, 1)
    assert o["sec"] == 6 and o["I"] == 0.5 and B.order(r, 0)["I"] == -0.5


def test_an_order_is_refused_when_the_ask_has_come_and_filled_when_it_comes_later():
    sz = 100 + S
    gone = B.order(rec(np.where(S < 7, 500, 480), sz, 100), 1)
    assert not gone["accepted"] and gone["value"] is None
    late = B.order(rec(np.where(S < 20, 500, np.where(S < 60, 490, 470)), sz, 100), 1)
    assert late["accepted"] and late["filled"] and math.isclose(late["value"], -2.5) and math.isclose(late["fill"], -2.5)
    held = B.order(rec(np.where(S < 20, 500, 520), sz, 100), 1)
    assert held["accepted"] and not held["filled"] and math.isclose(held["value"], 2.5)


def test_a_window_that_stands_still_is_left_out():
    assert B.order(rec(), 1) is None
    assert B.order(rec(bid=100 + S), 1) is not None


def world(signal, days=40, coins=B.BIG):
    """Down moves follow a thin bid with weight `signal`; the seconds before the look are noise."""
    rng, out = np.random.default_rng(1), {}
    for c in coins:
        for i in range(days * 60):
            t = B.START + i * 1440
            bid = int(rng.integers(50, 500))
            up = rng.random() < 0.5 + signal * (bid - 275) / 450
            path = np.where(S < 62, 500, 500 + (20 if up else -20)) + (S % 2) * 0
            out[c, t - t % 300] = rec(path, bid + S % 3, 275)
    return out


def test_the_thin_side_test_finds_a_planted_effect_and_none_without_one():
    yes, no = B.thin_side(world(0.9)), B.thin_side(world(0.0))
    assert yes["held_out"]["mean_c"] < -0.5 and yes["held_out"]["t"] < -5 and yes["fit"]["mean_c"] < 0
    assert abs(no["held_out"]["t"]) < 3 and yes["orders"] == yes["accepted"]


def test_the_gap_clusters_by_window_time():
    lo, hi = [(1, 0.0), (1, 0.0), (2, 2.0), (2, 2.0)], [(3, 3.0), (3, 3.0), (4, 5.0), (4, 5.0)]
    g = B.gap(lo, hi)
    assert g["mean_c"] == -3.0 and math.isclose(g["t"], -3.0 / 1.0)


def test_area_counts_ties_half_and_matches_a_direct_count():
    x, y = np.array([1, 2, 2, 3, 0.5]), np.array([False, True, False, True, False])
    want = np.mean([1.0 if a > b else 0.5 if a == b else 0.0 for a in x[y] for b in x[~y]])
    assert math.isclose(B.auc(x, y), want)


def test_the_next_move_is_the_first_changed_mid_after_the_look():
    r = {}
    for i in range(300):
        up = i % 2 == 0
        r["btc", B.HOLD + i * 300] = rec(np.where(S < 61, 500, 510 if up else 490) + np.where(S % 7 == 6, 0, 0), 300 + S % 5 if up else 50 + S % 5, 150)
    rows, still, _ = B.looks(r)
    assert rows and still and all(x["up"] == (x["I"] > 0) for x in rows) and all(abs(x["move"]) == 1.0 for x in rows)


def test_run_size_uses_prices_closed_by_the_open_and_volatility_from_before_the_run():
    p = {i * 60: 100 * math.exp(0.001 * (-1) ** (i // 5)) for i in range(0, 5 * 400)}
    t = 5 * 60 * 350
    for i in range(16):
        p[t - 900 + i * 60] = p[t - 900] * math.exp(0.0002 * i)
    size, last = B.run_size(p, t, 3)
    assert math.isclose(size, 0.003 / (0.002 * math.sqrt(3)), rel_tol=1e-6) and math.isclose(last, 0.1, rel_tol=1e-6)
    p[t + 60] = 1e9
    assert B.run_size(p, t, 3)[0] == size
    del p[t - 60]
    assert B.run_size(p, t, 3) is None


def test_the_run_size_regression_recovers_a_planted_step():
    rng = np.random.default_rng(3)
    rows = [{"c": c, "t": B.START + i * 300, "n": 3 + i % 4, "won": None} for c in ("btc", "eth") for i in range(1500)]
    size = {(r["c"], r["t"]): (float(rng.random()), float(rng.normal())) for r in rows}
    for r in rows:
        r["mid"] = 50 + 2.0 * (size[r["c"], r["t"]][0] > 2 / 3) + 0.5 * size[r["c"], r["t"]][1] + float(rng.normal())
    old = B.run_size
    B.run_size = lambda p, t, n: size[p, t]
    try:
        f = B.size_effect(rows, {"btc": "btc", "eth": "eth"})
    finally:
        B.run_size = old
    assert 1.7 < f["judged"]["mean_c"] < 2.3 and f["judged"]["t"] > 20 and 0.4 < f["judged"]["last_minute_c_per_vol"] < 0.6
