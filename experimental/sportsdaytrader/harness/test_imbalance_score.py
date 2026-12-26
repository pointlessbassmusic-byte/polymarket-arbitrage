from imbalance_score import T0, bet


def m(bs, as_, px=1.0, start=T0 + 1, bid=.40, ask=.42, age=60):
    return {"start": start, "pre_t": start, "px": px, "l": {"t": start - age, "bid": bid, "ask": ask, "bid_sz": bs, "ask_sz": as_}}


def test_sides():
    p, mid, w = bet(m(300, 5))
    assert (round(p, 2), round(mid, 2), w) == (.42, .41, 1.0)
    p, mid, w = bet(m(5, 300))
    assert (round(p, 2), round(mid, 2), w) == (.60, .59, 0.0)


def test_left_out():
    assert bet(m(300, 31)) is None and bet(m(199, 1)) is None and bet(m(300, .5)) is None
    assert bet(m(300, 5, start=T0)) is None and bet(m(300, 5, ask=.46)) is None and bet(m(300, 5, age=1201)) is None
    assert bet(m(300, 5, px=.5)) == "void"
