import math
import random
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from mandel.experiments import batch21_fomc_split as b

ET = ZoneInfo("America/New_York")


def _bar(day, hhmm, px):
    return {"t": int(datetime.fromisoformat(f"{day}T{hhmm}").replace(tzinfo=ET).timestamp()), "open": px}


def test_the_1330_bar_is_found_in_summer_and_winter_and_early_closes_are_dropped():
    rows = [_bar("2026-01-28", "13:30", 10.0), _bar("2026-01-28", "15:30", 1), _bar("2026-07-29", "13:30", 11.0), _bar("2026-07-29", "15:30", 1),
            _bar("2026-11-27", "13:30", 12.0)]
    assert b.noon_opens(rows) == {"2026-01-28": 10.0, "2026-07-29": 11.0}


def test_windows_add_to_the_adjusted_day_and_a_dividend_is_put_back():
    daily = {"d1": (100.0, 99.0), "d2": (98.0, 98.0)}                 # 1.00 paid on d2: the adjusted close of d1 is 99
    pre, post = b.leg_returns({"d2": 97.0}, daily)["d2"]
    assert pre + post == pytest.approx(math.log(98.0 / 99.0)) and post == pytest.approx(math.log(98.0 / 97.0))


def test_a_day_without_all_eight_legs_is_not_a_basket_day():
    legs = {s: {"d1": (0.01, 0.0), "d2": (0.01, 0.0)} for s in b.LEGS}
    legs["SPY"].pop("d2")
    assert list(b.basket(legs)) == ["d1"]


def _days(n):
    return [f"{i:04d}" for i in range(n)]


def _made(pre, post, seed=1):
    rng = random.Random(seed)
    ev = set(_days(600)[10::30])
    return {d: (rng.gauss(pre if d in ev else 0, 0.002), rng.gauss(post if d in ev else 0, 0.002)) for d in _days(600)}, ev


def test_verdicts_on_made_up_worlds():
    assert b.verdict(b.split(*_made(0.004, 0.0)))[0] == "supported"
    v, why = b.verdict(b.split(*_made(-0.001, 0.004)))
    assert v == "not_supported" and "statement response" in why
    assert b.verdict(b.split(*_made(0.004, 0.004)))[0] == "not_supported"          # both windows: not "before, not after"
    assert b.verdict(b.split(*_made(0.0, 0.0)))[0] == "not_supported"


def test_neighbours_leave_the_comparison_and_too_few_events_is_inconclusive():
    m, ev = _made(0.004, 0.0)
    s = b.split(m, ev)
    assert s["n"] == 20 and s["n_other"] == 600 - 60
    assert b.verdict(b.split(m, set(sorted(ev)[:15])))[0] == "inconclusive"
