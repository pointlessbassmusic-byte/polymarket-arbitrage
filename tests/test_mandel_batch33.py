from mandel.data.night_open_check import FUNDS, row
from mandel.experiments.batch33_night_opens import read


def test_the_signature_is_yahoos_open_sitting_on_the_night_trade():
    y = {"open": 101.0, "high": 102.0, "low": 99.0}
    bad = row("SPY", "2026-12-08", y, 100.0, 101.0, (102.0, 100.0))
    good = row("SPY", "2026-12-09", {**y, "open": 100.0, "low": 100.0}, 100.0, 101.0, (102.0, 100.0))
    before = row("SPY", "2026-12-04", {**y, "open": 100.0}, 100.0, None, None)
    v = read([bad, good, before])
    assert (v["informative"], v["signature"], v["n_new"], v["n_old"]) == (2, 1, 2, 1)
    assert v["open_off_5bp_new_pct"] == 50 and v["range_off_5bp_new_pct"] == 50 and len(FUNDS) == 17
