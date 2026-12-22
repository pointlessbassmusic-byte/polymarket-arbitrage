from experimental.sportsdaytrader.rec_ttpre.__main__ import cells, every, long_won, trade


def q(t, bid, ask, **kw):
    return {"t": t, "bid": bid, "ask": ask, **kw}


def test_result():
    assert long_won("11-5, 9-11, 11-7, 11-9") is True
    assert long_won("7-11, 8-11, 12-14") is False
    assert long_won("11-5, 2-4") is None


def test_cadence():
    assert (every(20000), every(7200), every(1800), every(600)) == (1800, 600, 180, 60)


def test_trade_against_favourite():
    m = {"lg": "x", "o": q(0, 0.69, 0.71), "l": q(20000, 0.54, 0.56, ask_sz=5, bid_sz=40), "live_t": 20300, "long_won": False}
    tr = trade(m)                                   # long opened favourite at 0.70, drifted to 0.55
    assert tr["cell"] == "against" and abs(tr["d"] + 0.15) < 1e-9
    assert abs(tr["ask"] - 0.46) < 1e-9 and tr["size"] == 40            # underdog bought at 1 - bid
    assert abs(tr["ret"]["0.11"] - (1 - 0.46 - 0.11 * 0.46 * 0.54)) < 1e-4
    assert cells([tr])["against_12"]["n"] == 1 and cells([tr])["against_20"]["n"] == 0


def test_trade_rejects():
    base = {"lg": "x", "o": q(0, 0.69, 0.71), "l": q(20000, 0.54, 0.56), "long_won": True}
    assert trade({**base, "live_t": 20000 + 601}) is None                # last quote too old
    assert trade({**base, "live_t": 20300, "o": q(0, 0.49, 0.51)}) is None   # no opening favourite
    assert trade({**base, "live_t": 20300, "l": None}) is None
    ctl = trade({"lg": "x", "o": q(0, 0.29, 0.31), "l": q(20000, 0.14, 0.16), "live_t": 20100, "long_won": False})
    assert ctl["cell"] == "toward" and abs(ctl["ask"] - 0.86) < 1e-9     # favourite is the short side
