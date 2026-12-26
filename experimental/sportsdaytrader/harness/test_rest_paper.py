import rest_paper as R


def bk(t, bid, ask, bq=50, aq=50, v=0, n=0):
    return {"t": t, "bid": bid, "ask": ask, "B": {bid: bq}, "A": {ask: aq}, "v": v, "n": n}


M = {"sport": "tt", "lg": "x", "start": 9999, "title": ""}


def test_place_long_and_short():
    o = R.place("m", M, bk(0, .60, .62))
    assert o["long"] and o["px"] == .60 and o["ahead"] == 50
    o = R.place("m", M, bk(0, .30, .32, aq=7))
    assert not o["long"] and o["px"] == .68 and o["ahead"] == 7
    assert R.place("m", M, bk(0, .60, .70)) is None


def test_fills_only_after_the_queue():
    o = R.place("m", M, bk(0, .60, .62))
    R.step(o, bk(60, .60, .62, v=40, n=40 * .60))
    assert o["filled"] == 0 and abs(o["ahead"] - 10) < 1e-6
    R.step(o, bk(120, .60, .62, v=54, n=54 * .60))
    assert abs(o["filled"] - 4) < 1e-6
    R.step(o, bk(180, .60, .62, v=100, n=100 * .60))
    assert o["filled"] == 10 and o["how"] == "traded"


def test_buys_at_the_ask_do_not_fill_us():
    o = R.place("m", M, bk(0, .60, .62))
    R.step(o, bk(60, .60, .62, v=500, n=500 * .62))
    assert o["filled"] == 0


def test_short_side_and_crossing():
    o = R.place("m", M, bk(0, .30, .32))                      # our buy of the other side rests at the long ask .32
    R.step(o, bk(60, .30, .32, v=70, n=70 * .32))             # long buyers lift .32: they trade against us
    assert o["filled"] == 10
    o = R.place("m", M, bk(0, .60, .62))
    R.step(o, bk(60, .57, .59))
    assert o["filled"] == 10 and o["how"] == "crossed" and o["mid"] == .58


def test_trades_above_our_price_are_not_ours():
    o = R.place("m", M, bk(0, .60, .62))
    R.step(o, bk(60, .63, .65))
    R.step(o, bk(120, .63, .65, v=500, n=500 * .63))
    assert o["filled"] == 0


def test_two_minute_line_keeps_what_was_filled_before():
    o = {"start": 1000.0, "filled": 0.0, "px": 0.6, "mid": 0.61, "long": True, "ahead": 0.0, "how": None, "t_fill": None,
         "last": {"bid": 0.6, "ask": 0.62, "at": {0.6: 5.0}, "v": 0.0, "n": 0.0}}
    b = lambda t, bid, ask: {"t": t, "bid": bid, "ask": ask, "B": {bid: 5.0}, "A": {ask: 5.0}, "v": 0.0, "n": 0.0}
    R.step(o, b(870.0, 0.6, 0.62))
    assert "f2" not in o
    R.step(o, b(890.0, 0.55, 0.58))
    assert o["f2"] == 0.0 and o["C2"] == 0.01 and o["filled"] == R.QTY
