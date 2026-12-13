import datetime as dt

from cryptobot import favourite_read as F


def _t(day, net):
    ts = dt.datetime(2026, 10, 14, 21, tzinfo=dt.timezone.utc).timestamp() + day * 86400
    return {"event": f"E{day}", "close_ts": ts, "span_h": 25, "net": net, "win": 1.0 if net > 0 else 0.0, "implied": 0.92}


def test_rule():
    good = [_t(d, 0.03 if d % 7 else -0.02) for d in range(61)] * 2
    st = F.read(good)
    assert st["events"] == 61 and st["n1"] + st["n2"] == len(good)
    assert st["verdict"] == "CANDIDATE", st
    assert F.read([_t(d, 0.02 if d < 30 else -0.05) for d in range(61)])["verdict"] == "KILLED"
    assert F.read([_t(d, 0.03 if d >= 30 else -0.01) for d in range(61)])["verdict"].startswith("inconclusive")
    assert F.read([_t(d, 0.03 if d % 7 else -0.02) for d in range(40)] * 2)["verdict"].startswith("inconclusive")   # under 60 days
    assert "verdict by the registered rule: CANDIDATE" in F.render(st)
