import datetime as dt

from cryptobot import hourly_favourite_read as H


def _market(i, result, price, span=3600):
    close = int(H.SINCE.timestamp()) + 3600 * (i + 1)
    tk = f"KXBTCD-H{i}-T1"
    bars = [[close - 60 * k, price - 0.01, price, price, 5.0] for k in range(45, 0, -1)]
    return {"ticker": tk, "event": f"KXBTCD-H{i:05d}", "series": "KXBTCD", "open_ts": close - span, "close_ts": close,
            "result": result, "volume": 10.0}, bars


def _set(n, lose_every):
    ms, bars = [], {}
    for i in range(n):
        m, b = _market(i, "no" if i % lose_every == 0 else "yes", 0.90)
        ms.append(m); bars[m["ticker"]] = b
    return ms, bars


def test_rule_and_window():
    ms, bars = _set(1300, 25)                 # 96% hit at 0.90: a clear edge
    res = H.read(ms, bars)
    assert res["hours"] == 1300 and res["verdict"] == "CANDIDATE", res["by_minute"][30]
    assert H.read(*_set(1300, 5))["verdict"] == "KILLED"           # 80% hit at 0.90
    assert H.read(*_set(400, 25))["verdict"] == "inconclusive"     # too few hours
    # a daily contract (25 h open) and one outside the window are not in the read
    daily, b = _market(5, "yes", 0.9, span=25 * 3600)
    late, b2 = _market(24 * 70, "yes", 0.9)
    assert H.window([daily, late]) == []
    assert "verdict by the registered rule: CANDIDATE" in H.render(res)


def test_status_before_start(tmp_path):
    assert "not started" in H.status(tmp_path)


def test_maker_variant_needs_a_fill_and_pays_no_fee():
    ms, bars = _set(1300, 25)
    assert all(not H.read(ms, bars, "maker")["by_minute"][m].get("n") for m in (30, 15))   # price never trades through the bid
    for m in ms:                                           # the last trade dips two cents under the ask after the decision bar
        for b in bars[m["ticker"]][-10:]:
            b[3] = 0.88
    res = H.read(ms, bars, "maker")
    f = res["by_minute"][30]
    assert f["n"] == 1300 and abs(f["net"] - (0.96 - 0.89) / 0.89) < 1e-9 and "resting bid" in H.render(res)
