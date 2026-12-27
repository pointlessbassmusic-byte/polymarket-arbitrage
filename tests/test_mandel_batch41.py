"""Batch 41: made-up books and prices only."""
import numpy as np

from mandel.experiments import batch41_rest_and_bonds as B


def book(quotes, sizes=None):
    """quotes: {second: (bid, ask)} in tenths of a cent, held until the next one; the Down side mirrors it."""
    s = np.arange(0, 126)
    q, z, cur, cz = [], [], None, (10, 10)
    for k in s:
        cur, cz = quotes.get(int(k), cur), (sizes or {}).get(int(k), cz)
        q.append((cur[0], cur[1], 1000 - cur[1], 1000 - cur[0]))
        z.append((cz[0], cz[1], cz[1], cz[0]))
    return s, np.array(q), np.array(z)


def test_the_trigger_comes_before_the_fill_or_not_at_all():
    o = {"sec": 6, "price": 49.0}
    rec = book({0: (490, 500), 30: (470, 480)}, {20: (1, 9)})
    assert B.thin_trigger(rec, 1, o) == (23, 13)
    assert B.thin_trigger(book({0: (490, 500), 15: (470, 480)}, {20: (1, 9)}), 1, o) == (8, None)
    assert B.thin_trigger(book({0: (490, 500), 10: (495, 500)}, {20: (1, 9)}), 1, o) == (None, None)      # book left our price
    assert B.thin_trigger(rec, 0, {"sec": 6, "price": 50.0}) == (None, None)                                # the other side got thick


def test_a_cancel_that_dodges_only_losers_beats_the_same_cancels_at_random():
    rows = [{"c": "btc", "t": i * 300, "fill": 20, "trig": 5 if i % 2 else None, "v": -4.0 if i % 2 else 1.0} for i in range(2000)]
    g = B.cancel_gain(rows, 2, np.random.default_rng(0))
    assert np.isclose(np.mean([x[1] for x in g]), 0.5) and np.isclose(np.mean([x[3] for x in g]), -1.5)
    assert abs(np.mean([x[2] for x in g]) + 0.75) < 0.05
    late = B.cancel_gain([dict(r, fill=7) for r in rows], 2, np.random.default_rng(0))
    assert np.isclose(np.mean([x[1] for x in late]), -1.5)                    # a fill in the second the cancel lands stands


def test_rest_fills_when_the_ask_comes_down_and_marks_a_minute_later():
    s, q, _ = book({0: (490, 530), 20: (460, 490), 60: (500, 520)})
    assert B.rest(s, q, 1, 5) == {"bid": 490, "width": 40, "filled": True, "v": 2.0}
    assert B.rest(s, q, 0, 5) == {"bid": 470, "width": 40, "filled": False, "v": 0.0}
    s, q, _ = book({0: (490, 530), 6: (460, 490)})
    assert B.rest(s, q, 1, 5) is None                                        # no longer a maker when it goes live


def test_within_compares_inside_the_strata_only():
    rng = np.random.default_rng(1)
    rows = [{"t": i * 900, "g": g, "x": bool(rng.random() < (0.9 if g else 0.1)), "y": 10.0 * g} for i in range(400) for g in (0, 1)]
    for r in rows:
        r["y"] += -2.0 * r["x"]
    assert np.isclose(B.within(rows, lambda r: r["g"], 900)["mean_c"], -2.0)


def test_a_narrowed_window_is_matched_to_windows_that_were_never_wide():
    a = B.START
    px = {("sol", a): (1, *book({0: (460, 530), 10: (490, 510)})[:2]), ("sol", a + 300): (1, *book({0: (490, 510)})[:2]), ("sol", a + 600): (1, *book({0: (490, 510), 7: (460, 530), 8: (490, 510)})[:2]),
          ("sol", a + 86400): (1, *book({0: (490, 510)})[:2]), ("sol", a + 900): (1, *book({0: (460, 530)})[:2])}
    r = B.narrowed_test(px)
    assert r["cases"] == 1 and r["no_control"] == 0 and r["median_controls"] == 1 and r["median_join_second"] == 12
    assert r["never_narrowed_pct"]["sol"] == 50.0


def fake(n=1200, seed=0):
    rng = np.random.default_rng(seed)
    days = [str(d) for d in np.arange(np.datetime64("2010-01-01"), np.datetime64("2016-01-01")) if np.is_busday(d)][:n]
    last = [a[:7] != b[:7] for a, b in zip(days, days[1:])] + [False]
    ief, spy = rng.normal(0, 0.004, n), rng.normal(0, 0.01, n)
    return days, last, ief, spy


def test_the_window_and_the_first_session_are_the_right_sessions():
    D, last, ief, spy = fake()
    y = 0.8 * ief + 0.1 * spy
    ends = [i for i, z in enumerate(last) if z]
    for T in ends:
        if T + 5 < len(y):
            y[T + 1] += 0.0010
            y[T - 3] += 0.0005
            y[T - 4] -= 0.0100                                               # outside the window: 8 bp off the other sessions
    p = {"D": D, "last": last, "C": {"V": y, "IEF": ief, "SPY": spy}}
    c = B.credit(p, "V", "2011-06", "2014-06")
    w = np.array([r[1] for r in c["rows"]])
    assert len(w) > 30 and abs(w.mean() - 15) < 3
    assert abs(B.first_test(c)["gap_bp"] - 18) < 3 and c["per"][1] > 5 > abs(c["per"][3])
    assert (c["lab"] == 1).sum() == len(c["rows"])


def test_day_and_night_legs_are_split_with_the_dividend_in_the_night():
    D, last, *_ = fake(600)
    L = np.array(last)
    p = {"D": D, "last": last, "C": {"F": np.where(L, 0.0012, 0.0002)}, "DAY": {"F": np.where(L, 0.0010, 0.0)}, "O": {"F": np.ones(600)}, "RAW": {"F": np.ones(600)}}
    r = B.leg_test(B.legs(p, ("F",), "2010-01", "2012-03"))
    assert np.isclose(r["day_bp"], 10) and np.isclose(r["night_bp"], 0) and np.isclose(r["gap_bp"], 10)


def test_bootstrap_finds_a_planted_mean_and_not_a_missing_one():
    x = np.random.default_rng(3).normal(0, 1, 300)
    x -= x.mean()
    assert B.boot(x + 0.3) < 0.01 and 0.3 < B.boot(x) < 0.7
    lab = (np.arange(300) % 20 == 0).astype(int)
    assert B.boot_gap(x + 2.0 * lab, lab, draws=500) < 0.02
