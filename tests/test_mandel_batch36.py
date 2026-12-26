"""T-1058 / T-1072 (batch 36): made-up books only, no network, no archive."""
import numpy as np

from mandel.data import updown5_books as D
from mandel.experiments import batch36_five_minute_books as B

S = np.arange(0, 126)


def rec(up, mid=500, width=10):
    m = np.broadcast_to(np.asarray(mid), S.shape)
    b, a = m - width // 2, m + width // 2
    return up, S, np.column_stack([b, a, 1000 - a, 1000 - b]).astype(int)


def test_rows_are_cut_to_the_first_seconds_and_kept_in_order():
    r = list(D.rows_of("btc", [600, 300], ["Up", None], ["x", "y"], np.array([0, 1, 0, 0]), np.array([602, 301, 601, 900]), np.array([[.5, .51, .49, .5]] * 3 + [[.9, .91, np.nan, .1]])))
    assert [x["value"]["t"] for x in r] == [300, 600] and r[1]["value"]["s"] == [1, 2] and r[1]["value"]["bu"] == [500, 500]


def test_a_run_ends_at_a_gap_and_an_unknown_one_is_not_called_short():
    w = {("btc", i * 300): (o,) for i, o in enumerate([1, 1, 1, 1, None, 0, 0, 0, 0])}
    r = B.runs(w)
    assert r["btc", 900] == (3, 1) and r["btc", 1200][0] == 4
    assert r["btc", 1800][0] is None and r["btc", 2400] == (3, 0) and r["btc", 0][0] is None


def test_the_open_lean_is_read_on_the_reversal_side():
    w = {("btc", i * 300): rec(1, 480) for i in range(4)}
    L = B.leans(w, B.runs(w), set())["rows"]
    assert len(L) == 1 and L[0]["mid"] == 52.0 and L[0]["ask"] == 52.5 and L[0]["won"] == 0.0


def world(coin_mid, outcome, prior=(0, 1, 0)):
    w = {}
    for c in ("btc", "eth", "sol", "xrp"):
        for i, o in enumerate(prior):
            w[c, i * 300] = rec(o)
        w[c, 900] = rec(outcome, coin_mid if c == "xrp" else 500)
    return w


def test_the_signal_takes_the_side_it_broke_to_at_the_first_look_and_fills_only_when_the_ask_comes():
    path = np.where(S < 50, 600, 720)                                # 22c away from the anchor from second 50 on
    w = world(path, 1)
    sig = [x for x in B.signals(w, B.runs(w), set())[0] if x["t"] == 900]
    assert [(x["c"], x["look"], x["mid"], x["won"], x["accepted"], x["worst"]) for x in sig] == [("xrp", 60, 72.0, 100.0, True, False)]
    path = np.where(S < 90, 280, 260)                                # broke down, and then further: Down's ask only rises
    x = [x for x in B.signals(world(path, 1), B.runs(w), set())[0] if x["t"] == 900][0]
    assert x["mid"] == 72.0 and x["won"] == 0.0 and x["price"] == 71.5 and not x["worst"]
    path = np.where(S < 70, 280, 300)                                # and back up: the ask falls to our bid
    x = [x for x in B.signals(world(path, 0), B.runs(w), set())[0] if x["t"] == 900][0]
    assert x["look"] == 40 and x["worst"]


def test_a_big_coin_is_measured_against_the_other_two_and_a_wide_book_is_no_signal():
    w = world(500, 1)
    w["btc", 900] = rec(1, 720)
    sig = [x for x in B.signals(w, B.runs(w), set())[0] if x["t"] == 900]
    assert [x["c"] for x in sig] == ["btc"] and sig[0]["gap"] == 22.0
    w["eth", 900] = rec(1, 500, 40)
    assert not [x for x in B.signals(w, B.runs(w), set())[0] if x["t"] == 900]


def test_fair_prices_give_no_lean_and_a_planted_one_is_found():
    r = np.random.default_rng(3)
    for edge in (0.0, 0.04):
        w, cb = {}, {}
        for i in range(2500):
            for c in ("btc", "eth", "sol", "xrp"):
                p = 0.5 if c != "xrp" else float(r.choice([0.25, 0.75]))
                q = p + (edge if p > 0.5 else -edge if p < 0.5 else 0)
                o = int(r.random() < q)
                w[c, i * 300], cb[c, i * 300] = rec(o, int(p * 1000)), o
        chk, _, b = B.tables(w, cb)
        assert chk["agree_with_coinbase"] == 1.0 and abs(b["judged"]["mean_c"] - 100 * edge) < 3 * abs(b["judged"]["mean_c"] / b["judged"]["t"])
        assert (b["judged"]["t"] > 2.5) == (edge > 0)


def test_days_that_disagree_with_coinbase_are_dropped():
    w = {("btc", i * 300): rec(i % 2) for i in range(576)}
    cb = {k: (v[0] if k[1] < 86400 else 1 - v[0]) for k, v in w.items()}
    drop, share, n = B.agreement(w, cb)
    assert drop == {("btc", 1)} and share == 0.5 and n == 2
