import surge_paper as S

H = [(0, .16, .86), (60, .12, .90)]


def row(t, bid, ask, **k):
    return {"t": t, "asof": t - 1, "slug": "m", "lg": "x", "bid": bid, "ask": ask, "bsz": 50, "asz": 50, "score": "0-0", **k}


def go(w, rows):
    return [e for r in rows if not w.get("out") and (e := S.step(w, r))]


def test_classify_uses_the_last_row_two_minutes_before_the_start():
    assert S.classify(200, H + [(150, .30, .72)]) is None                      # surged before we looked: missed
    w = S.classify(200, H)
    assert w == {"long": True, "pre": .12, "goal": .18}
    assert S.classify(200, [(0, .90, .12)])["long"] is False
    assert S.classify(200, [(0, .25, .77)]) is None and S.classify(200, []) is None


def test_buys_the_opponent_a_minute_after_the_surge_once():
    w = S.classify(200, H)
    E = go(w, [row(300, .17, .18), row(310, .20, .22), row(340, .3, .31), row(372, .25, .26), row(400, .2, .21)])
    assert len(E) == 1 and E[0]["side"] == "short" and E[0]["price"] == .75 and E[0]["t"] == 372


def test_long_favourite_mirror():
    w = S.classify(200, [(0, .90, .12)])
    E = go(w, [row(300, .78, .80), row(365, .70, .72)])
    assert E[0]["side"] == "long" and E[0]["price"] == .72


def test_no_fill_when_thin_late_or_stale():
    for bad in (row(372, .25, .26, bsz=9), row(600, .25, .26)):
        w = S.classify(200, H)
        assert not go(w, [row(310, .20, .22), bad]) and w["out"]
    w = S.classify(200, H)
    assert not go(w, [row(310, .20, .22, asof=300)]) and "sig" not in w
