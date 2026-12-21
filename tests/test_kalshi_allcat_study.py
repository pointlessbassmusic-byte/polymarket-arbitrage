from cryptobot import kalshi_allcat_study as K

SER = {"KXA": {"ticker": "KXA", "category": "Economics", "frequency": "daily", "fee_mult": 1.0}}


def _m(i, k, result, strike="greater", vol=500.0, early=False):
    close = K.SINCE + 86400 * (i + 1)
    return {"ticker": f"KXA-{i}-{k}", "event": f"KXA-{i}", "series": "KXA", "strike_type": strike, "open_ts": close - 5 * 86400,
            "close_ts": close, "result": result, "volume": vol, "early": early}


def _bars(m, bid, ask):
    return [[m["close_ts"] - 3600 * h, bid, ask, 1.0] for h in range(26, 0, -1)]


def test_favourite_trade_fee_and_filters():
    m = _m(0, 0, "yes")
    t = K.favourite_trade(m, _bars(m, 0.89, 0.90), 2 * 3600, 1.0)
    f = 0.07 * 0.9 * 0.1
    assert t["win"] and abs(t["net"] - (1 - 0.9 - f) / (0.9 + f)) < 1e-12
    no = K.favourite_trade(_m(0, 1, "no"), _bars(m, 0.08, 0.10), 2 * 3600, 1.0)       # the no side at 0.92
    assert no["win"] and abs(no["p"] - 0.92) < 1e-12
    assert K.favourite_trade(dict(m, early=True), _bars(m, 0.89, 0.90), 7200, 1.0) is not None      # the flag is set on nearly every market
    off = dict(m, close_ts=m["close_ts"] + 37)                                                   # stopped at an odd second
    assert K.favourite_trade(off, [[b[0] + 37] + b[1:] for b in _bars(m, 0.89, 0.90)], 7200, 1.0) is None
    assert K.favourite_trade(dict(m, volume=10.0), _bars(m, 0.89, 0.90), 7200, 1.0) is None
    assert K.favourite_trade(m, _bars(m, 0.80, 0.90), 7200, 1.0) is None             # 10 cent spread
    assert K.favourite_trade(m, _bars(m, 0.49, 0.50), 7200, 1.0) is None             # no favourite


def test_favourite_verdict_and_buckets():
    ms, bars = [], {}
    for i in range(45):
        for k in range(30):                                # 30 events a day, 97% right at 0.90
            m = _m(i, k, "no" if (i * 30 + k) % 33 == 0 else "yes")
            m["event"] = f"KXA-{i}-{k}"
            ms.append(m); bars[m["ticker"]] = _bars(m, 0.89, 0.90)
    res = K.favourite(ms, bars, SER)
    assert res["2h"]["ALL"]["events"] == 1350 and res["2h"]["ALL"]["dates"] == 45
    assert K.favourite_verdict(res)[0] == "CANDIDATE (pooled)"
    # a range event priced at 0.30 + 0.30 + 0.30: buying all three costs 0.90 + fees, under the $1 payout
    ev = [_m(50, k, "yes" if k == 1 else "no", strike="between", vol=5.0) for k in range(3)]
    eb = {m["ticker"]: _bars(m, 0.28, 0.30) for m in ev}
    assert {m["ticker"] for m in K.wanted(ev)} == {m["ticker"] for m in ev}
    b = K.buckets(ev, eb, SER)
    assert b["quoted"] == 1 and b["arb_events"] == 1 and b["persist_events"] == 1 and 0.05 < b["median_edge"] < 0.06
    fair = {m["ticker"]: _bars(m, 0.32, 0.35) for m in ev}
    assert K.buckets(ev, fair, SER)["arb_events"] == 0
    assert K.bucket_verdict(dict(b, quoted=200, persist_events=0)) == "KILLED"
