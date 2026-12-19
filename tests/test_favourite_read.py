import datetime as dt

from cryptobot import favourite_read as F


def _t(day, net):
    ts = dt.datetime(2026, 10, 14, 21, tzinfo=dt.timezone.utc).timestamp() + day * 86400
    return {"event": f"E{day}", "close_ts": ts, "span_h": 25, "net": net, "win": 1.0 if net > 0 else 0.0, "implied": 0.92}


def test_rule():
    good = [_t(d, 0.03 if d % 7 else -0.02) for d in range(61)] * 2
    st = F.read(good, at=60)
    assert st["events"] == 61 and st["n1"] + st["n2"] == len(good)
    assert st["verdict"] == "CANDIDATE", st
    assert F.read([_t(d, 0.02 if d < 30 else -0.05) for d in range(61)], at=60)["verdict"] == "KILLED"
    assert F.read([_t(d, 0.03 if d >= 30 else -0.01) for d in range(61)], at=60)["verdict"].startswith("inconclusive")
    assert F.read([_t(d, 0.03 if d % 7 else -0.02) for d in range(40)] * 2, at=60)["verdict"].startswith("inconclusive")   # under 60 days
    assert "verdict by the registered rule (60-day read): CANDIDATE" in F.render(st)


def test_last_read_at_120_days():
    # halves split at 2026-12-14: day 61 (2026-12-14) is the first day the 60-day read did not see
    assert F.read([_t(d, 0.01) for d in range(120)])["n1"] == 61
    good = [_t(d, 0.03 if d % 7 else -0.02) for d in range(120)] * 2
    st = F.read(good)
    assert st["at"] == 120 and st["verdict"] == "CANDIDATE", st
    assert st["upper90"] > st["net"] > 0 and st["t2_needs"] == 2.0 * st["se"]
    weak = F.read([_t(d, 0.10 if d % 10 else -0.88) for d in range(120)])   # about +1% a day, noisy
    assert weak["net"] > 0 and weak["t"] < 2.0
    assert weak["verdict"] == "CLOSED, inconclusive (120 days is the last read)"
    assert F.read([_t(d, 0.03 if d < 61 else -0.01) for d in range(120)])["verdict"].startswith("CLOSED")   # new half negative
    assert F.read([_t(d, 0.02 if d < 61 else -0.06) for d in range(120)])["verdict"] == "KILLED"
    out = F.render(st)
    assert "split 2026-12-14" in out and "one-sided 90% upper bound" in out
    assert "verdict by the registered rule (120-day read): CANDIDATE" in out
