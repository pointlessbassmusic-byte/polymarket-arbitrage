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
