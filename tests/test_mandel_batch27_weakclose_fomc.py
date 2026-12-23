import datetime as dt

import numpy as np
import pytest

from mandel.experiments import batch27_weakclose_fomc as b
from mandel.experiments.batch18_weakclose import fund_arrays


def _days(n):
    d, out = dt.date(2017, 1, 2), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(str(d))
        d += dt.timedelta(1)
    return out


def _bars(at_1530, vol=10.0):
    bars = [[100, 102, 98, 100, vol] for _ in range(39)]
    bars[36][0] = at_1530
    bars[38][0] = at_1530
    return bars


def _fund(days, closes):
    c = np.array(closes, dtype=float)
    return fund_arrays(days, c, c + 1, c - 1.0, c, c)


def test_the_read_never_sees_the_bar_it_enters_on():
    bars = _bars(98.4)
    bars[36][2] = 50                                      # the low made after 15:30 must not matter
    assert b.read_at(bars, 36) == (98.4, pytest.approx(0.1))


def test_volume_is_compared_with_the_twenty_sessions_before():
    days = _days(30)
    bars = {d: _bars(100.0) for d in days}
    sig = days[22]
    bars[sig] = _bars(98.4, 15.0)
    t = b.trades_1530(_fund(days, [100.0] * 30), bars, "SPY")
    assert [x["day"] for x in t] == [sig] and t[0]["ratio"] == pytest.approx(1.5)
    assert t[0]["gross"] == pytest.approx(100 / 98.4 - 1)  # the closes never read above one half: out on the fifth session


def test_expiry_and_reconstitution_days_are_left_out():
    assert b._third_friday("2026-12-18") and not b._third_friday("2026-12-11")
    assert b._russell_day("2026-06-26") and b._russell_day("2026-11-13") and not b._russell_day("2025-11-14")


def _spy(days, sell):
    rng = np.random.default_rng(1)
    rows = []
    for d in days:
        r = rng.normal(0, 1e-4, 390)
        if d in sell:
            r[320:380] -= 3e-4
        c = 100 * np.exp(np.cumsum(r))
        rows.append({"value": {"day": d, "bars": [[100.0 if i == 0 else c[i - 1], x, 5.0] for i, x in enumerate(c)]}})
    return rows


@pytest.mark.parametrize("effect", [0.004, 0.0])
def test_heavy_selling_is_found_only_where_it_matters(effect):
    days = _days(1300)
    rng = np.random.default_rng(2)
    sell = set(rng.choice(days, 390, replace=False).tolist())
    share = b.signed_share(_spy(days, sell), 320, 380)
    nights = [{"sym": s, "day": d, "gross": rng.normal(0, 0.005) + effect * (d in sell), "ibs": rng.random() * 0.3, "hour_ret": rng.normal(0, 0.002), "day_ret": rng.normal(0, 0.01)} for d in days for s in b.FUNDS]
    r = b.signed_family(nights, share)
    assert r["passed"] is (effect > 0)
    assert np.mean([b.lowest_third(share)[d] for d in sell if d in b.lowest_third(share)]) > 0.9


def test_volume_family_needs_the_high_group_to_pay():
    rng = np.random.default_rng(4)
    mk = lambda e: [{"sym": s, "day": d, "gross": rng.normal(e * (i % 3 == 0), 0.008), "ratio": 1.5 if i % 3 == 0 else 1.0, "abs_ret": rng.random() / 100, "vol20": 0.01 + rng.random() / 100} for i, d in enumerate(_days(1900)) for s in b.FUNDS]
    assert b.volume_family(mk(0.004))["passed"] and not b.volume_family(mk(0.0))["passed"]


def test_event_gap_and_block_p():
    rng = np.random.default_rng(3)
    days = _days(2000)
    ev = set(days[::18])
    ret = {d: rng.normal(0.003 if d in ev else 0, 0.008) for d in days}
    assert b.event_gap(ret, ev)["p_one"] < 0.01 and b.block_p(ret, ev, 500) < 0.02
    assert b.block_p({d: rng.normal(0, 0.008) for d in days}, ev, 500) > 0.02
