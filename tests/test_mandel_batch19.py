from mandel.experiments import batch19_pmus as b


def _pts(quotes):
    return [[60 * i, ask, 1.0 - bid] for i, (bid, ask) in enumerate(quotes)]


def test_a_buy_fills_only_when_the_next_ask_reaches_our_bid_and_is_marked_six_minutes_on():
    q = [(0.50, 0.52), (0.44, 0.46)] + [(0.44, 0.46)] * 10                    # the book drops through our 0.50 bid
    r = b.replay(_pts(q), 0, 10_000, 1.0)
    assert r["fills"] == 100.0 and abs(r["pnl_6min"] - 100 * (0.45 - 0.50)) < 1e-9
    assert abs(r["pnl_settlement"] - 100 * (0.0 - 0.50)) < 1e-9
    assert b.replay(_pts([(0.50, 0.52)] * 12), 0, 10_000, 1.0)["fills"] == 0.0  # an unchanged book fills nothing


def test_the_volume_cap_and_the_tick_back_reduce_fills():
    q = [(0.50, 0.52), (0.44, 0.46)] + [(0.44, 0.46)] * 10
    assert b.replay(_pts(q), 0, 500, 0.10)["fills"] == 50.0                    # 10% of 500 contracts traded
    q2 = [(0.50, 0.52), (0.495, 0.50)] + [(0.49, 0.50)] * 10                   # the ask only touches 0.50
    assert b.replay(_pts(q2), 0, 10_000, 1.0)["fills"] == 100.0
    assert b.replay(_pts(q2), 0, 10_000, 1.0, back=1)["fills"] == 0.0


def test_wide_books_and_gaps_are_skipped():
    q = [(0.40, 0.60), (0.30, 0.35)] + [(0.30, 0.35)] * 10                    # a 20c spread is not quoted into
    assert b.replay(_pts(q), 0, 10_000, 1.0)["fills"] == 0.0
