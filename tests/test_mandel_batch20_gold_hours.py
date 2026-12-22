"""Batch 20 (T-893, T-938, T-892): made-up bars only. No network, no stored bundle is read."""

import datetime as dt
import math
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from mandel.experiments import batch16_discovery as b16
from mandel.experiments import batch20_gold_hours as b

NY = ZoneInfo("America/New_York")
GOLD = b.roll_zones(b.GOLD_MONTHS)
SILVER = b.roll_zones(b.SILVER_MONTHS)


def _t(day, hhmm):
    d = dt.date.fromisoformat(day)
    return int(dt.datetime(d.year, d.month, d.day, hhmm // 100, hhmm % 100, tzinfo=NY).timestamp())


def bar(day, hhmm, o, c=None, vol=100):
    """One stored hourly value, stamped at its start in New York time."""
    c = o if c is None else c
    return {"symbol": "X", "t": _t(day, hhmm), "open": float(o), "high": float(max(o, c)) + 0.5, "low": float(min(o, c)) - 0.5,
            "close": float(c), "volume": vol}


# ------------------------------------------------------------------------------------------------ calendars ----

def _observed(d):
    return d + dt.timedelta(days={5: -1, 6: 1}.get(d.weekday(), 0))


def _nth(y, m, weekday, n):
    d = dt.date(y, m, 1)
    d += dt.timedelta(days=(weekday - d.weekday()) % 7)
    return d + dt.timedelta(days=7 * (n - 1))


def _last_monday(y, m):
    d = dt.date(y, m + 1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=d.weekday())


def _us_holidays(y):
    return {_observed(dt.date(y, 1, 1)), _nth(y, 1, 0, 3), _nth(y, 2, 0, 3), b16._easter(y) - dt.timedelta(days=2),
            _last_monday(y, 5), _observed(dt.date(y, 6, 19)), _observed(dt.date(y, 7, 4)), _nth(y, 9, 0, 1), _nth(y, 11, 3, 4),
            _observed(dt.date(y, 12, 25))}


def test_the_cme_list_is_the_ten_us_holidays_of_each_year_by_the_weekday_rules():
    for y in (2025, 2026, 2027):
        assert {d for d in b.CME_CLOSED if d.startswith(str(y))} == {d.isoformat() for d in _us_holidays(y)}, y
    assert {d for d in b.CME_CLOSED if d.startswith("2024")} == {d.isoformat() for d in _us_holidays(2024) if d >= dt.date(2024, 7, 1)}
    assert all(dt.date.fromisoformat(d).weekday() < 5 for d in b.CME_CLOSED | b.CME_EARLY | b.NYSE_HALF | b.UK_BANK_HOLIDAYS)
    assert b.NYSE_CLOSED - b.CME_CLOSED == {"2025-01-09"}                      # the day of mourning: NYSE shut, COMEX open
    assert not b.NYSE_HALF & b.NYSE_CLOSED and not b.CME_EARLY & b.CME_CLOSED


def test_early_closes_follow_thanksgiving_christmas_eve_and_the_third_of_july():
    early, half = set(), set()
    for y in (2024, 2025, 2026, 2027):
        friday = _nth(y, 11, 3, 4) + dt.timedelta(days=1)
        eve, third = dt.date(y, 12, 24), dt.date(y, 7, 3)
        days = {friday} | ({eve} if eve.weekday() < 5 and eve.isoformat() not in b.CME_CLOSED else set())
        early |= days
        half |= days | ({third} if third.weekday() < 5 and dt.date(y, 7, 4).weekday() < 5 and third.isoformat() not in b.CME_CLOSED else set())
    assert b.CME_EARLY == {d.isoformat() for d in early}
    assert b.NYSE_HALF == {d.isoformat() for d in half}


def test_the_uk_list_is_the_england_and_wales_rule():
    for y in (2025, 2026, 2027):
        assert {d for d in b.UK_BANK_HOLIDAYS if d.startswith(str(y))} == b16.uk_bank_holidays(y), y
    assert {d for d in b.UK_BANK_HOLIDAYS if d.startswith("2024")} == {d for d in b16.uk_bank_holidays(2024) if d >= "2024-07-01"}
    assert "2025-12-24" not in b.UK_BANK_HOLIDAYS and "2025-12-31" not in b.UK_BANK_HOLIDAYS   # the morning auction is held


def test_first_notice_and_last_trading_days():
    assert b.first_notice_day(2026, 12).isoformat() == "2026-11-30"
    assert b.first_notice_day(2024, 12).isoformat() == "2024-11-29"            # the Friday after Thanksgiving is a business day
    assert b.first_notice_day(2025, 2).isoformat() == "2025-01-31"
    assert b.first_notice_day(2025, 6).isoformat() == "2025-05-30"
    assert b.first_notice_day(2024, 9).isoformat() == "2024-08-30"             # 31 August 2024 is a Saturday
    assert b.last_trading_day(2024, 12).isoformat() == "2024-12-27"
    assert b.last_trading_day(2025, 2).isoformat() == "2025-02-26"
    assert b.last_trading_day(2026, 6).isoformat() == "2026-06-26"
    assert b.shift_business_days(dt.date(2024, 11, 29), -3).isoformat() == "2024-11-25"   # Thanksgiving is stepped over
    assert b.shift_business_days(dt.date(2025, 4, 17), 1).isoformat() == "2025-04-21"     # so is Good Friday


def test_roll_zones_run_from_three_business_days_before_first_notice_to_the_last_trading_day():
    assert GOLD[:3] == [("2024-07-26", "2024-08-28"), ("2024-11-25", "2024-12-27"), ("2025-01-28", "2025-02-26")]
    assert ("2026-11-24", "2026-12-29") in GOLD and ("2025-08-26", "2025-09-26") in SILVER
    assert len(GOLD) == 17 and len(SILVER) == 17                               # five a year from 2024-08 to 2027-12
    assert not any(z[0][5:7] in ("09", "10") for z in GOLD)                    # no October gold contract in the cycle
    assert b.in_zone(GOLD, "2025-01-28", "2025-01-28") and not b.in_zone(GOLD, "2025-01-27", "2025-01-27")
    assert b.in_zone(GOLD, "2025-02-26", "2025-02-26") and not b.in_zone(GOLD, "2025-02-27", "2025-02-27")
    assert b.in_zone(GOLD, "2025-01-27", "2025-01-28") and b.in_zone(GOLD, "2025-02-26", "2025-02-27")


def test_the_auction_bar_follows_the_london_clock():
    assert [b.auction_hour_et(d) for d in ("2025-03-07", "2025-03-10", "2025-03-28", "2025-03-31")] == [5, 6, 6, 5]
    assert [b.auction_hour_et(d) for d in ("2025-10-24", "2025-10-27", "2025-10-31", "2025-11-03")] == [5, 6, 6, 5]
    assert b.auction_hour_et("2025-01-15") == 5 and b.auction_hour_et("2025-07-15") == 5


# ----------------------------------------------------------------------------------------------------- bars ----

def test_bars_are_keyed_by_new_york_time_in_winter_and_summer():
    winter = int(dt.datetime(2025, 1, 15, 21, 0, tzinfo=dt.timezone.utc).timestamp())     # 16:00 EST
    summer = int(dt.datetime(2025, 7, 15, 20, 0, tzinfo=dt.timezone.utc).timestamp())     # 16:00 EDT
    vals = [{"t": winter, "open": 10.0, "high": 11.0, "low": 9.0, "close": 10.5, "volume": 5},
            {"t": summer, "open": 20.0, "high": 21.0, "low": 19.0, "close": 20.5, "volume": 5}]
    assert b.et_bars(vals) == {("2025-01-15", 1600): (10.0, 10.5), ("2025-07-15", 1600): (20.0, 20.5)}


def test_a_flat_zero_volume_bar_is_a_fill_in_and_a_zero_volume_bar_with_a_range_is_a_bar():
    flat = {"t": _t("2024-09-10", 1700), "open": 5.0, "high": 5.0, "low": 5.0, "close": 5.0, "volume": 0}
    reopen = bar("2024-09-10", 1800, 5.0, 5.2, vol=0)                          # Yahoo's 18:00 bars carry volume 0
    null = {"t": _t("2024-09-10", 1900), "open": None, "high": None, "low": None, "close": None, "volume": 0}
    assert list(b.et_bars([flat, reopen, null])) == [("2024-09-10", 1800)]


def _grid(first, last, px=lambda day, hhmm: 2500.0, shift_h=0):
    """Hourly bars on the Globex grid: Sunday 18:00 to Friday 16:00, nothing at 17:00. shift_h=1 stamps bar ends."""
    out = []
    d, e = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    while d <= e:
        day = d.isoformat()
        hours = {6: range(18, 24), 4: range(0, 17), 5: range(0)}.get(d.weekday(), [h for h in range(24) if h != 17])
        for h in hours:
            o = px(day, h * 100)
            v = bar(day, h * 100, o, o * (1 + 2e-5))
            v["t"] += 3600 * shift_h
            out.append(v)
        d += dt.timedelta(days=1)
    return out


def test_the_stamp_check_tells_bar_starts_from_bar_ends():
    ok = b.stamp_check(b.et_bars(_grid("2024-09-08", "2024-09-20")))
    assert ok["start_stamped"] and ok["bars_at_1700"] == 0 and ok["bars_at_1800"] == ok["bars_at_1600"]
    late = b.stamp_check(b.et_bars(_grid("2024-09-08", "2024-09-20", shift_h=1)))
    assert not late["start_stamped"] and late["bars_at_1700"] > 0              # end stamps put a bar at 17:00
    assert not b.stamp_check({})["start_stamped"]


def test_the_seam_check_counts_cross_contract_opens_inside_and_outside_the_zones():
    vals = [bar("2024-09-10", 900, 2500, 2500), bar("2024-09-10", 1000, 2520, 2520),          # +80 bp seam, clean month
            bar("2024-09-10", 1100, 2521, 2521),                                              # +4 bp: an ordinary seam
            bar("2024-12-04", 900, 2670, 2670), bar("2024-12-04", 1000, 2650, 2650),          # -75 bp seam in a roll zone
            bar("2024-09-11", 900, 2500, 2500), bar("2024-09-11", 1100, 2600, 2600)]          # two hours apart: not a seam
    s = b.seam_check(vals, GOLD)
    assert (s["seams_checked"], s["in_roll_zone"], s["outside_roll_zone"], s["outside_days"]) == (3, 1, 1, ["2024-09-10"])
    evening = [bar("2025-01-27", 1800, 2700, 2700), bar("2025-01-27", 1900, 2730, 2730)]      # Monday evening = Tuesday's trade date
    assert b.seam_check(evening, GOLD)["in_roll_zone"] == 1                                   # 2025-01-28 opens the zone


# ----------------------------------------------------------------------------------------------- statistics ----

def test_newey_west_t_on_a_worked_example():
    # x = 1..5: mean 3, variance 2, first autocovariance 0.8; one lag has Bartlett weight 1/2: s = 2 + 2 * 0.5 * 0.8 = 2.8
    assert b.nw_t([1, 2, 3, 4, 5], lags=1) == pytest.approx(3 / math.sqrt(2.8 / 5))
    assert b.nw_t([1, 2, 3, 4, 5], lags=0) == pytest.approx(3 / math.sqrt(2.0 / 5))
    assert math.isnan(b.nw_t([2.0, 2.0, 2.0])) and math.isnan(b.nw_t([1.0]))
    assert b.p_upper(0.0) == pytest.approx(0.5) and b.p_upper(1.6448536) == pytest.approx(0.05, abs=1e-6)


def test_block_bootstrap_interval():
    assert b.block_ci([0.5] * 40) == pytest.approx((0.5, 0.5))
    x = np.random.default_rng(3).normal(1.0, 1.0, 400)
    lo, hi = b.block_ci(x, block=5, draws=4000, seed=0)
    assert lo < x.mean() < hi and 0.10 < hi - lo < 0.25                        # about +-1.645 / sqrt(400)
    assert b.block_ci(x, block=5, draws=4000, seed=0) == (lo, hi)              # a fixed seed gives the same interval
    wide = b.block_ci(x, block=5, draws=4000, seed=0, level=0.99)
    assert wide[0] < lo and wide[1] > hi
    # the default level is the registered 90% (5th and 95th percentiles): on independent draws the half width is
    # 1.645 standard errors, not the 1.96 of a 95% interval
    lo1, hi1 = b.block_ci(x, block=1, draws=10000, seed=0)
    se = x.std() / math.sqrt(len(x))
    assert (hi1 - lo1) / (2 * se) == pytest.approx(1.645, abs=0.08)
    assert b.block_ci(x, block=1, draws=10000, seed=0, level=0.90) == (lo1, hi1)


def test_holm_over_two_tests():
    assert b.holm2(0.01, 0.04) == pytest.approx([0.02, 0.04])
    assert b.holm2(0.04, 0.03) == pytest.approx([0.06, 0.06])
    assert b.holm2(0.6, 0.9) == pytest.approx([1.0, 1.0])


# ------------------------------------------------------------------------------------------ T-893: the night ----

def _night_bars(pairs):
    """pairs: [(day a, 16:00 open, day b, 09:00 open)]. Closes are far from the opens on purpose."""
    out = []
    for a, pa, bb, pb in pairs:
        out += [bar(a, 1500, 1.0), bar(a, 1600, pa, 9999.0), bar(bb, 800, 7.0), bar(bb, 900, pb, 1.0)]
    return out


def test_the_night_is_open_of_the_1600_bar_to_open_of_the_next_0900_bar_against_close_to_open():
    vals = _night_bars([("2024-09-10", 2500, "2024-09-11", 2510), ("2024-09-11", 2520, "2024-09-12", 2515),
                        ("2024-09-12", 2530, "2024-09-13", 2530)]) + [bar("2024-09-11", 1000, 2535.1)]
    etf = {"2024-09-10": (230.0, 231.0), "2024-09-11": (232.0, 233.0), "2024-09-12": (233.5, 234.0), "2024-09-13": (234.0, 235.0)}
    rows, drop = b.night_rows(b.et_bars(vals), etf, GOLD)
    assert [r["day"] for r in rows] == ["2024-09-11", "2024-09-12", "2024-09-13"] and not +drop
    assert [r["fut"] for r in rows] == pytest.approx([math.log(2510 / 2500), math.log(2515 / 2520), 0.0])
    assert [r["etf"] for r in rows] == pytest.approx([math.log(232 / 231), math.log(233.5 / 233), 0.0])
    assert rows[0]["gap"] == pytest.approx(math.log(2535.1 / 2510)) and rows[1]["gap"] is None
    s = b.overnight_stat(rows, draws=500)
    f = np.array([math.log(2510 / 2500), math.log(2515 / 2520), 0.0])
    e = np.array([math.log(232 / 231), math.log(233.5 / 233), 0.0])
    assert s["n"] == 3 and s["m_fut_bp"] == pytest.approx(f.mean() * 1e4) and s["m_fund_bp"] == pytest.approx(e.mean() * 1e4)
    assert s["d_bp"] == pytest.approx((e - f).mean() * 1e4)
    assert s["m_fut_ci90_bp"][0] <= s["m_fut_bp"] <= s["m_fut_ci90_bp"][1]
    assert s["fut_0900_to_1000_n"] == 1


def test_no_price_is_carried_to_a_missing_bar():
    vals = [bar("2024-09-10", 1600, 2500), bar("2024-09-11", 800, 2507), bar("2024-09-11", 1000, 2511)]   # no 09:00 bar
    etf = {"2024-09-10": (230.0, 231.0), "2024-09-11": (232.0, 233.0)}
    rows, drop = b.night_rows(b.et_bars(vals + [bar("2024-09-11", 1100, 2512)]), etf, GOLD)
    assert rows == [] and drop["no_futures_bar"] == 1
    half = [bar("2024-09-10", 1600, 2500), bar("2024-09-11", 930, 2507), bar("2024-09-11", 1030, 2511)]   # bars on the half hour
    assert b.night_rows(b.et_bars(half), etf, GOLD)[0] == []


def test_a_night_that_is_not_over_in_the_stored_bars_is_not_counted():
    vals = [bar("2024-09-10", 1600, 2500), bar("2024-09-10", 1800, 2501), bar("2024-09-11", 100, 2502)]   # stored up to 01:00
    rows, drop = b.night_rows(b.et_bars(vals), {"2024-09-10": (230.0, 231.0), "2024-09-11": (232.0, 233.0)}, GOLD)
    assert rows == [] and not +drop


@pytest.mark.parametrize("a, bb, bucket", [
    ("2024-08-30", "2024-09-03", "cme_holiday"),            # Labor Day lies between the two sessions
    ("2025-07-02", "2025-07-03", "nyse_half_day"),          # the night ends on a 13:00 close day
    ("2025-12-23", "2025-12-24", "cme_holiday"),            # Christmas Eve: early close on both exchanges
    ("2025-01-27", "2025-01-28", "roll_zone"),              # ends on the first day of a zone
    ("2025-02-26", "2025-02-27", "roll_zone"),              # starts on the old contract's last trading day
    ("2024-12-10", "2024-12-11", "roll_zone"),              # the delivery month itself
])
def test_night_exclusions(a, bb, bucket):
    rows, drop = b.night_rows(b.et_bars(_night_bars([(a, 2500, bb, 2510)])), {a: (230.0, 231.0), bb: (232.0, 233.0)}, GOLD)
    assert rows == [] and dict(+drop) == {bucket: 1}


@pytest.mark.parametrize("a, bb", [("2025-01-24", "2025-01-27"), ("2025-02-27", "2025-02-28"), ("2025-01-08", "2025-01-10")])
def test_nights_next_to_a_zone_and_across_the_day_of_mourning_are_kept(a, bb):
    rows, drop = b.night_rows(b.et_bars(_night_bars([(a, 2500, bb, 2510)])), {a: (230.0, 231.0), bb: (232.0, 233.0)}, GOLD)
    assert [r["day"] for r in rows] == [bb] and not +drop


def test_a_night_without_a_fund_bar_is_dropped_and_silver_has_its_own_zones():
    vals = _night_bars([("2024-09-10", 2500, "2024-09-11", 2510)])
    assert dict(+b.night_rows(b.et_bars(vals), {"2024-09-10": (230.0, 231.0)}, GOLD)[1]) == {"no_fund_bar": 1}
    etf = {"2024-09-10": (30.0, 31.0), "2024-09-11": (32.0, 33.0)}
    assert dict(+b.night_rows(b.et_bars(vals), etf, SILVER)[1]) == {"roll_zone": 1}     # September is silver's delivery month
    assert len(b.night_rows(b.et_bars(vals), etf, GOLD)[0]) == 1


def _g893(**kw):
    g = {"n": 550, "m_fut_bp": 3.0, "m_fut_ci90_bp": [0.5, 5.5], "d_bp": -0.5, "d_ci90_bp": [-2.0, 1.0]}
    g.update(kw)
    return g


def test_verdict_893_at_its_bars():
    assert b.verdict_893(_g893())[0] == "supported"
    assert b.verdict_893(_g893(n=549)) == ("inconclusive", {"n_at_least_min_n": False})
    assert b.verdict_893(_g893(m_fut_ci90_bp=[0.0, 5.5]))[0] == "not_supported"          # the lower bound must be above 0
    assert b.verdict_893(_g893(m_fut_bp=-0.1, m_fut_ci90_bp=[-2.0, 1.5]))[0] == "not_supported"
    assert b.verdict_893(_g893(d_bp=2.0, d_ci90_bp=[-0.5, 3.9]))[0] == "not_supported"   # under 2 bp, not 2 bp
    assert b.verdict_893(_g893(d_bp=1.99, d_ci90_bp=[-0.5, 3.9]))[0] == "supported"
    assert b.verdict_893(_g893(d_ci90_bp=[-2.0, 4.0]))[0] == "not_supported"             # strictly inside +-4 bp
    assert b.verdict_893(_g893(d_ci90_bp=[-4.0, 1.0]))[0] == "not_supported"
    assert b.verdict_893(_g893(d_ci90_bp=[-3.99, 3.99]))[0] == "supported"
    v, crit = b.verdict_893(_g893(d_bp=1.5, d_ci90_bp=[0.2, 3.0]))                       # small, but above zero at 90%
    assert v == "inconclusive" and crit["wrapper_reading_d_and_lower_bound_above_0"]
    assert b.verdict_893(_g893(n=20), min_n=20)[0] == "supported"


# ----------------------------------------------------------------------------------- T-938: the auction hour ----

def _auction_bars(day, opens, first_hour=4):
    """Four bars in a row from first_hour; closes are far from the opens on purpose."""
    return [bar(day, (first_hour + i) * 100, o, 9000.0 + i) for i, o in enumerate(opens)]


def test_the_auction_bar_return_is_open_to_next_open_with_its_two_neighbours():
    vals = _auction_bars("2024-09-10", [100.0, 101.0, 100.0, 102.0]) + _auction_bars("2025-03-10", [200.0, 202.0, 201.0, 204.0], 5)
    rows, placebo, drop = b.auction_rows(b.et_bars(vals), GOLD)
    r0, r1 = [r for r in rows if r["day"] in ("2024-09-10", "2025-03-10")]
    assert (r0["hour"], r0["mismatch"]) == (5, False) and (r1["hour"], r1["mismatch"]) == (6, True)
    assert (r0["before"], r0["auc"], r0["after"]) == pytest.approx((math.log(1.01), math.log(100 / 101), math.log(1.02)))
    assert (r1["before"], r1["auc"], r1["after"]) == pytest.approx((math.log(202 / 200), math.log(201 / 202), math.log(204 / 201)))
    assert placebo == [] and len(rows) == 2


def test_in_a_mismatch_week_the_0500_bar_is_a_neighbour_not_the_auction():
    normal_clock = _auction_bars("2025-03-10", [200.0, 202.0, 201.0, 204.0], 4)          # 04:00 to 07:00: no 08:00 bar
    rows, _, drop = b.auction_rows(b.et_bars(normal_clock + [bar("2025-03-10", 900, 205.0)]), GOLD)
    assert rows == [] and drop["no_bar"] == 1
    shifted = _auction_bars("2025-03-10", [200.0, 202.0, 201.0, 204.0], 5)
    assert b.auction_rows(b.et_bars(shifted), GOLD)[0][0]["auc"] == pytest.approx(math.log(201 / 202))


@pytest.mark.parametrize("day, bucket", [("2025-01-20", "cme_holiday"), ("2025-02-03", "roll_zone"), ("2025-01-28", "roll_zone"),
                                         ("2025-02-26", "roll_zone"), ("2024-11-29", "cme_holiday")])
def test_auction_exclusions(day, bucket):
    rows, placebo, drop = b.auction_rows(b.et_bars(_auction_bars(day, [100.0, 101.0, 100.0, 102.0])), GOLD)
    assert rows == [] and placebo == [] and dict(+drop) == {bucket: 1}


def test_uk_bank_holidays_are_the_placebo_and_weekends_and_gaps_are_not_sessions():
    vals = (_auction_bars("2025-05-05", [100.0, 101.0, 100.0, 102.0]) + _auction_bars("2025-05-06", [100.0, 101.0, 100.0, 102.0])
            + [bar("2025-05-07", 400, 100.0), bar("2025-05-07", 500, 101.0), bar("2025-05-07", 700, 102.0)])   # no 06:00 bar
    rows, placebo, drop = b.auction_rows(b.et_bars(vals), GOLD)
    assert [r["day"] for r in rows] == ["2025-05-06"] and [r["day"] for r in placebo] == ["2025-05-05"]
    assert dict(+drop) == {"uk_bank_holiday": 1, "no_bar": 1}
    unfinished = vals[:8] + [bar("2025-05-07", 400, 100.0), bar("2025-05-07", 500, 101.0), bar("2025-05-07", 600, 100.0)]
    assert dict(+b.auction_rows(b.et_bars(unfinished), GOLD)[2]) == {"uk_bank_holiday": 1}   # 05-07 is not over: its 07:00 bar is to come
    sat = _auction_bars("2025-05-10", [100.0, 101.0, 100.0, 102.0]) + _auction_bars("2025-05-12", [100.0, 101.0, 100.0, 102.0])
    assert [r["day"] for r in b.auction_rows(b.et_bars(sat), GOLD)[0]] == ["2025-05-12"]


def test_auction_statistic_halves_and_the_mismatch_shift():
    rows = [{"day": f"2024-09-{10 + i}", "hour": 6 if i % 2 else 5, "mismatch": bool(i % 2), "before": 0.0, "auc": a, "after": 0.002}
            for i, a in enumerate([-0.001, -0.002, -0.003, -0.004])]
    s = b.auction_stat(rows)
    assert s["n"] == 4 and s["m_auc_bp"] == pytest.approx(-25.0) and s["d_bp"] == pytest.approx(-35.0)
    assert [h["m_auc_bp"] for h in s["halves"]] == pytest.approx([-15.0, -35.0])
    assert [h["d_bp"] for h in s["halves"]] == pytest.approx([-25.0, -45.0])
    assert s["neighbours"]["before_bp"] == pytest.approx(0.0) and s["neighbours"]["after_bp"] == pytest.approx(20.0)
    assert s["mismatch_weeks"] == {"n": 2, "bar_0600_minus_0500_bp": pytest.approx(-30.0)}   # auction bar minus the bar before
    assert s["other_weeks"] == {"n": 2, "bar_0600_minus_0500_bp": pytest.approx(40.0)}       # the bar after minus the auction bar
    assert s["nw_t_auc"] == pytest.approx(b.nw_t([-0.001, -0.002, -0.003, -0.004]))
    assert s["p_one_sided"] == pytest.approx(1 - b.p_upper(s["nw_t_auc"])) and s["p_one_sided"] < 0.05


def _s938(**kw):
    s = {"n": 550, "m_auc_bp": -1.0, "nw_t_auc": -2.0, "d_bp": -0.5,
         "halves": [{"n": 275, "m_auc_bp": -0.8, "d_bp": -0.3}, {"n": 275, "m_auc_bp": -1.2, "d_bp": -0.7}]}
    s.update(kw)
    return s


def test_verdict_938_at_its_bars():
    assert b.verdict_938(_s938())[0] == "supported"                            # t of exactly -2.0 passes
    assert b.verdict_938(_s938(nw_t_auc=-1.99))[0] == "not_supported"
    assert b.verdict_938(_s938(n=549))[0] == "inconclusive"
    assert b.verdict_938(_s938(d_bp=0.0))[0] == "not_supported"
    assert b.verdict_938(_s938(m_auc_bp=0.1, nw_t_auc=0.2))[0] == "not_supported"
    assert b.verdict_938(_s938(nw_t_auc=float("nan")))[0] == "not_supported"
    one_half_up = [{"n": 275, "m_auc_bp": 0.2, "d_bp": -0.3}, {"n": 275, "m_auc_bp": -2.2, "d_bp": -0.7}]
    assert b.verdict_938(_s938(halves=one_half_up))[0] == "not_supported"
    d_half_up = [{"n": 275, "m_auc_bp": -0.8, "d_bp": 0.1}, {"n": 275, "m_auc_bp": -1.2, "d_bp": -1.1}]
    assert b.verdict_938(_s938(halves=d_half_up))[0] == "not_supported"       # both the bar and the gap, in both halves


# ----------------------------------------------------------------------------------- T-892: the Asian window ----

def _session_bars(e, p18, p02, c16):
    t = (dt.date.fromisoformat(e) + dt.timedelta(days=1)).isoformat()
    return [bar(e, 1800, p18, 1.0, vol=0), bar(t, 100, 3.0, 4.0), bar(t, 200, p02, 9999.0), bar(t, 1600, 5.0, c16)]


def test_the_session_statistic_uses_bar_opens_and_the_close_of_the_1600_bar_for_1700():
    rows, drop = b.session_rows(b.et_bars(_session_bars("2024-09-10", 2500.0, 2510.0, 2508.0)), GOLD, b.COST_GOLD)
    assert len(rows) == 1 and not +drop
    r = rows[0]
    assert r["start"] == "2024-09-10" and r["asia"] == pytest.approx(math.log(2510 / 2500))
    assert r["rest"] == pytest.approx(math.log(2508 / 2510))
    assert r["d"] == pytest.approx(math.log(2510 / 2500) / 8 - math.log(2508 / 2510) / 15)
    assert r["net"] == pytest.approx(math.log(2510 / 2500) - 0.15 / 2500)      # one tick plus 5 USD on 100 oz
    assert b.COST_GOLD == pytest.approx(0.15) and b.COST_SILVER == pytest.approx(0.006)


@pytest.mark.parametrize("e, bucket", [
    ("2024-09-08", "sunday_reopen"),                        # Sunday evening
    ("2025-09-01", "cme_holiday"),                          # the reopen on Labor Day evening
    ("2025-01-27", "roll_zone"),                            # ends on the first trade date of a zone
    ("2025-02-25", "roll_zone"),                            # ends on the old contract's last trading day
])
def test_session_exclusions(e, bucket):
    rows, drop = b.session_rows(b.et_bars(_session_bars(e, 2500.0, 2510.0, 2508.0)), GOLD, b.COST_GOLD)
    assert rows == [] and dict(+drop) == {bucket: 1}


def test_a_holiday_on_either_date_of_the_session_drops_it():
    # Thursday 2025-07-03 is a full CME day and outside every roll zone; the session it starts ends on the Fourth
    assert "2025-07-03" not in b.CME_HOLIDAY_DATES and "2025-07-04" in b.CME_HOLIDAY_DATES
    assert not b.in_zone(GOLD, "2025-07-04", "2025-07-04")
    rows, drop = b.session_rows(b.et_bars(_session_bars("2025-07-03", 2500.0, 2510.0, 2508.0)), GOLD, b.COST_GOLD)
    assert rows == [] and dict(+drop) == {"cme_holiday": 1}
    # Monday 2025-01-20 (Martin Luther King Day) starts a session that ends on a full day: the start date decides
    assert "2025-01-20" in b.CME_HOLIDAY_DATES and "2025-01-21" not in b.CME_HOLIDAY_DATES
    assert not b.in_zone(GOLD, "2025-01-21", "2025-01-21")
    rows, drop = b.session_rows(b.et_bars(_session_bars("2025-01-20", 2500.0, 2510.0, 2508.0)), GOLD, b.COST_GOLD)
    assert rows == [] and dict(+drop) == {"cme_holiday": 1}


def test_sessions_next_to_a_zone_are_kept_and_friday_evening_is_not_a_session():
    for e in ("2025-01-23", "2025-02-26", "2025-01-16"):
        rows, drop = b.session_rows(b.et_bars(_session_bars(e, 2500.0, 2510.0, 2508.0)), GOLD, b.COST_GOLD)
        assert [r["start"] for r in rows] == [e] and not +drop
    fri = _session_bars("2024-09-13", 2500.0, 2510.0, 2508.0)                  # made-up bars on a Friday evening and a Saturday
    assert b.session_rows(b.et_bars(fri), GOLD, b.COST_GOLD) == ([], {"beyond_calendar": 0})


def test_a_session_with_a_missing_bar_or_not_yet_over_is_not_a_row():
    vals = [v for v in _session_bars("2024-09-10", 2500.0, 2510.0, 2508.0) if v["t"] != _t("2024-09-11", 200)]
    rows, drop = b.session_rows(b.et_bars(vals), GOLD, b.COST_GOLD)
    assert rows == [] and dict(+drop) == {"no_bar": 1}
    open_session = [bar("2024-09-10", 1800, 2500.0), bar("2024-09-11", 200, 2510.0), bar("2024-09-11", 1500, 2509.0)]
    rows, drop = b.session_rows(b.et_bars(open_session), GOLD, b.COST_GOLD)
    assert rows == [] and not +drop                                            # the 16:00 bar is still to come


def test_asia_statistic_and_the_forward_split():
    rows = [{"start": s, "asia": a, "rest": r, "d": a / 8 - r / 15, "net": a - 0.0001}
            for s, a, r in (("2026-12-16", 0.0016, 0.0015), ("2026-12-17", 0.0008, -0.0030), ("2026-12-21", 0.0024, 0.0),
                            ("2026-12-22", -0.0008, 0.0015), ("2026-12-23", 0.0, 0.0))]
    hist, fwd, seen = b.split_forward(rows, "2026-12-18", 2)
    assert [r["start"] for r in hist] == ["2026-12-16", "2026-12-17"] and seen == 3
    assert [r["start"] for r in fwd] == ["2026-12-21", "2026-12-22"]           # the first two only
    # a session that starts on the boundary date itself is historical: the forward leg is strictly after it
    edge = [dict(rows[0], start="2026-12-18"), dict(rows[0], start="2026-12-19")]
    h2, f2, seen2 = b.split_forward(edge, "2026-12-18", 250)
    assert [r["start"] for r in h2] == ["2026-12-18"] and [r["start"] for r in f2] == ["2026-12-19"] and seen2 == 1
    assert b.FORWARD_AFTER_892 == "2026-12-18" and b.split_forward(edge)[2] == 1
    s = b.asia_stat(hist)
    assert s["n"] == 2 and s["d_bp_per_hour"] == pytest.approx((0.0016 / 8 - 0.0015 / 15 + 0.0008 / 8 + 0.0030 / 15) / 2 * 1e4)
    assert s["asia_bp_per_hour"] == pytest.approx(0.0012 / 8 * 1e4) and s["rest_bp_per_hour"] == pytest.approx(-0.00075 / 15 * 1e4)
    assert s["asia_long_gross_bp"] == pytest.approx(12.0) and s["asia_long_net_bp"] == pytest.approx(11.0)
    assert b.asia_stat([]) == {"n": 0}


def _g892(**kw):
    g = {"n": 600, "d_bp_per_hour": 0.10, "nw_t": 2.0, "p_one_sided": 0.0228}
    g.update(kw)
    return g


def test_verdict_892_needs_both_legs_and_never_passes_on_the_historical_leg_alone():
    sil, none = {"n": 580, "d_bp_per_hour": 0.05}, {"n": 0}
    v, crit = b.verdict_892(_g892(), sil, none, none)
    assert v == "inconclusive" and crit["historical_gold_d_above_0_with_nw_t_2"] and crit["historical_silver_same_sign"]
    assert crit["forward_250_sessions_gold_p_under_0.10_and_silver_same_sign"] is None
    assert b.verdict_892(_g892(n=599), sil, none, none) == ("inconclusive", {"n_at_least_min_n": False})
    assert b.verdict_892(_g892(nw_t=1.99), sil, none, none)[0] == "not_supported"
    assert b.verdict_892(_g892(d_bp_per_hour=-0.1, nw_t=-2.5), sil, none, none)[0] == "not_supported"
    assert b.verdict_892(_g892(), {"n": 580, "d_bp_per_hour": -0.01}, none, none)[0] == "not_supported"
    assert b.verdict_892(_g892(), none, none, none)[0] == "not_supported"      # no silver reading is not a same sign
    f_ok, sf_ok = {"n": 250, "d_bp_per_hour": 0.2, "p_one_sided": 0.099}, {"n": 240, "d_bp_per_hour": 0.1}
    assert b.verdict_892(_g892(), sil, f_ok, sf_ok)[0] == "supported"
    assert b.verdict_892(_g892(), sil, dict(f_ok, n=249), sf_ok)[0] == "inconclusive"      # 249 forward sessions is not the leg
    assert b.verdict_892(_g892(), sil, dict(f_ok, p_one_sided=0.10), sf_ok)[0] == "not_supported"
    assert b.verdict_892(_g892(), sil, dict(f_ok, p_one_sided=0.105), sf_ok)[0] == "not_supported"
    assert b.verdict_892(_g892(), sil, dict(f_ok, p_one_sided=0.0999), sf_ok)[0] == "supported"
    assert b.verdict_892(_g892(), sil, f_ok, {"n": 240, "d_bp_per_hour": -0.1})[0] == "not_supported"
    assert b.verdict_892(_g892(nw_t=1.5), sil, f_ok, sf_ok)[0] == "not_supported"          # a forward pass cannot rescue the history


# ------------------------------------------------------------------------------------------------ harnesses ----

class _Arch:
    """A stand-in archive: {bundle name: rows}; `stored` is the time every bundle was written."""

    def __init__(self, bundles, stored="2099-01-01T00:00:00+00:00"):
        self.bundles, self.stored = bundles, stored

    def get(self, name):
        if name not in self.bundles:
            raise KeyError(name)
        return SimpleNamespace(name=name, created_at=self.stored)

    def load(self, name):
        return iter(self.bundles[name])


def _hourly_rows(values):
    return [{"source": "made-up", "kind": "bar1h", "value": v} for v in values]


def _daily_rows(days, px):
    out = []
    for i, d in enumerate(days):
        t = _t(d, 930)
        out.append({"source": "made-up", "kind": "price", "available_at": dt.datetime.fromtimestamp(t + 86400, dt.timezone.utc).isoformat(),
                    "value": {"t": t, "open": px(i)[0], "close": px(i)[1]}})
    return out


FIRST, LAST = "2024-09-03", "2024-10-18"                                       # a clean stretch for gold: no zone, no holiday, no clock mismatch


def _trade_index(day, hhmm):
    """Weekdays from 2024-09-02 to the bar's trade date (a bar from 18:00 belongs to the next weekday)."""
    d = dt.date.fromisoformat(day) + dt.timedelta(days=1 if hhmm >= 1800 else 0)
    while d.weekday() > 4:
        d += dt.timedelta(days=1)
    return sum(1 for k in range((d - dt.date(2024, 9, 2)).days) if (dt.date(2024, 9, 2) + dt.timedelta(days=k)).weekday() < 5)


def _path(night_bp, auction_bp, scale=1.0):
    """A price for every hourly stamp. Trade date s sits at D_s = 2500 exp(s night_bp) from 09:00 to 16:00, so every
    16:00 to next 09:00 return is night_bp. Overnight: 18:00 to 01:00 is 2 to 5 bp under the 02:00 level (the Asia
    move), 02:00 to 05:00 is flat, the 05:00 bar moves auction_bp plus 0, 1 or 2 bp, 06:00 to 08:00 is flat."""
    def px(day, hhmm):
        s = _trade_index(day, hhmm)
        d_prev = 2500.0 * scale * math.exp((s - 1) * night_bp / 1e4)
        if 900 <= hhmm < 1800:
            return 2500.0 * scale * math.exp(s * night_bp / 1e4)
        n = d_prev * math.exp(night_bp / 2e4)
        if hhmm >= 1800 or hhmm < 200:
            return n * math.exp(-(2 + s % 4) / 1e4)
        return n * (math.exp((auction_bp + s % 3) / 1e4) if hhmm >= 600 else 1.0)
    return px


def _archive(night_bp=6.0, auction_bp=-8.0, extra=(), fund_gap_bp=0.0):
    gold = _grid(FIRST, LAST, _path(night_bp, auction_bp)) + list(extra)
    silver = _grid(FIRST, LAST, _path(night_bp, auction_bp, 1 / 80))
    days = b.nyse_sessions(FIRST, LAST)
    px = _path(night_bp, auction_bp, 0.1)
    fund = _daily_rows(days, lambda i: (px(days[i], 900) * math.exp(fund_gap_bp * (1 + i % 2) / 1e4), px(days[i], 1600)))
    return _Arch({"hourly-GC-F": _hourly_rows(gold), "hourly-SI-F": _hourly_rows(silver), "hourly-GLD": [],
                  "daily-history-GLD": fund, "daily-history-SLV": fund})


def test_a_missing_bundle_is_inconclusive_and_names_it():
    arch = _archive()
    del arch.bundles["hourly-SI-F"]
    for fn in (b.b20_gold_fut_vs_gld_night, b.b20_gold_asia_window):
        stat, n, verdict, reason = fn(arch)
        assert (n, verdict) == (0, "inconclusive") and stat == {"missing": ["hourly-SI-F"]} and "not archived: hourly-SI-F" in reason
    assert b.b20_gold_am_auction_hour(arch)[2] == "inconclusive"               # that one reads gold only and still runs

    class _Gone(_Arch):
        def load(self, name):
            raise FileNotFoundError(name)                                      # listed in the INDEX, not on this disk
    assert b.b20_gold_am_auction_hour(_Gone({"hourly-GC-F": []}))[0] == {"missing": ["hourly-GC-F"]}


def test_below_min_n_every_harness_is_inconclusive_with_the_count_and_its_choices():
    arch = _archive()
    for fn, unit in ((b.b20_gold_fut_vs_gld_night, "clean gold nights"), (b.b20_gold_am_auction_hour, "clean sessions"),
                     (b.b20_gold_asia_window, "historical sessions")):
        stat, n, verdict, reason = fn(arch)
        assert verdict == "inconclusive" and 0 < n < 100 and reason.startswith(f"{n} {unit} < min_n")
        assert "The stored bars start 2024-09-03" in reason and "\u2014" not in reason and "\u2013" not in reason
        assert len(stat["choices"]) >= 8 and stat["choices"][0].startswith("Roll rule: calendar rule")
        assert stat["not_done"] and stat["stamp_check"]["start_stamped"] and stat["mixing_check"]["gold"]["outside_roll_zone"] == 0


def test_end_stamped_bars_stop_the_harness_before_any_return():
    arch = _archive()
    arch.bundles["hourly-GC-F"] = _hourly_rows(_grid(FIRST, LAST, _path(6.0, -8.0), shift_h=1))
    for fn in (b.b20_gold_fut_vs_gld_night, b.b20_gold_am_auction_hour, b.b20_gold_asia_window):
        stat, n, verdict, reason = fn(arch)
        assert (n, verdict) == (0, "inconclusive") and reason.startswith("stamp check failed")
        assert not {"gold", "auction", "criteria"} & set(stat)                 # nothing was measured


def test_the_night_harness_through_to_a_verdict(monkeypatch):
    monkeypatch.setattr(b, "MIN_N_893", 20)
    stat, n, verdict, reason = b.b20_gold_fut_vs_gld_night(_archive(night_bp=6.0))
    g = stat["gold"]
    assert n == g["n"] >= 20 and g["m_fut_bp"] == pytest.approx(6.0, abs=1e-6) and g["d_bp"] == pytest.approx(0.0, abs=1e-6)
    assert verdict == "supported" and "Every reading of the claim holds" in reason
    assert g["dropped"] == {"beyond_calendar": 0}                              # a clean stretch: nothing to drop
    stat, n, verdict, reason = b.b20_gold_fut_vs_gld_night(_archive(night_bp=-6.0))
    assert verdict == "not_supported" and "metal drift" in reason
    stat, n, verdict, reason = b.b20_gold_fut_vs_gld_night(_archive(night_bp=6.0, fund_gap_bp=4.0))   # the fund adds 4 to 8 bp
    assert verdict == "not_supported" and stat["gold"]["d_bp"] == pytest.approx(6.0, abs=0.3) and "fund adds under 2bp" in reason


def test_a_fund_bar_stored_while_its_session_was_open_is_not_read(monkeypatch):
    monkeypatch.setattr(b, "MIN_N_893", 20)
    whole = b.b20_gold_fut_vs_gld_night(_archive())[1]
    arch = _archive()
    last = b.nyse_sessions(FIRST, LAST)[-1]
    arch.stored = dt.datetime.fromtimestamp(_t(last, 1000), dt.timezone.utc).isoformat()   # stored at 10:00 on the last session
    stat, n, _, _ = b.b20_gold_fut_vs_gld_night(arch)
    assert n == whole - 1 and stat["gold"]["dropped"]["no_fund_bar"] == 1 and stat["gold"]["last_night"] < last


def test_the_auction_harness_through_to_a_verdict_and_the_mixing_cap(monkeypatch):
    monkeypatch.setattr(b, "MIN_N_938", 20)
    stat, n, verdict, reason = b.b20_gold_am_auction_hour(_archive(auction_bp=-8.0))
    a = stat["auction"]
    assert verdict == "supported" and n == a["n"] >= 20 and a["m_auc_bp"] < -6 and a["nw_t_auc"] <= -2.0
    assert a["neighbours"]["before_bp"] == pytest.approx(0.0, abs=1e-6) and stat["criteria"]["both_halves_negative"]
    assert a["mismatch_weeks"]["n"] == 0 and stat["uk_holiday_placebo"]["n"] == 0
    assert b.b20_gold_am_auction_hour(_archive(auction_bp=+8.0))[2] == "not_supported"
    lvl = _path(6.0, -8.0)("2024-09-10", 1600)
    stray = [bar("2024-09-10", 1700, lvl * 0.99, lvl)]                         # a print 100 bp off the bar before it
    stat, n, verdict, reason = b.b20_gold_am_auction_hour(_archive(auction_bp=-8.0, extra=stray))
    assert verdict == "inconclusive" and stat["mixing_check"]["gold"]["outside_days"] == ["2024-09-10"]
    assert reason.startswith("Contract mixing outside the roll zones on 2024-09-10")


def test_the_asia_harness_counts_the_forward_leg_and_cannot_be_supported_without_it(monkeypatch):
    monkeypatch.setattr(b, "MIN_N_892", 10)
    stat, n, verdict, reason = b.b20_gold_asia_window(_archive())
    g = stat["gold"]
    assert n == g["n"] == 27 and g["d_bp_per_hour"] > 0 and g["nw_t"] >= 2.0 and stat["silver"]["d_bp_per_hour"] > 0
    assert g["dropped"]["sunday_reopen"] == 6 and stat["forward"]["sessions_so_far"] == 0
    assert stat["criteria"]["historical_gold_d_above_0_with_nw_t_2"] is True
    assert stat["criteria"]["forward_250_sessions_gold_p_under_0.10_and_silver_same_sign"] is None
    assert verdict == "inconclusive" and "forward leg has 0 of 250 sessions" in reason and "cannot be supported yet" in reason
    # the same bars with the forward leg placed inside them: both legs read, and only then a verdict
    monkeypatch.setattr(b, "FORWARD_AFTER_892", "2024-09-27")
    monkeypatch.setattr(b, "FORWARD_N_892", 8)
    stat, n, verdict, reason = b.b20_gold_asia_window(_archive())
    assert n == 15 and stat["forward"]["sessions_so_far"] == 12 and stat["forward"]["gold"]["n"] == 8
    assert stat["forward"]["gold"]["first_session"] == "2024-09-30" and stat["gold"]["last_session"] == "2024-09-26"
    assert verdict == "supported" and "Both legs pass" in reason
    stat, n, verdict, reason = b.b20_gold_asia_window(_archive(night_bp=60.0))             # the day outruns the Asian window
    assert verdict == "not_supported" and stat["gold"]["d_bp_per_hour"] < 0


def test_mixing_outside_the_zones_caps_the_night_and_asia_harnesses_too(monkeypatch):
    monkeypatch.setattr(b, "MIN_N_893", 20)
    monkeypatch.setattr(b, "MIN_N_892", 10)
    monkeypatch.setattr(b, "FORWARD_AFTER_892", "2024-09-27")
    monkeypatch.setattr(b, "FORWARD_N_892", 8)
    lvl = _path(6.0, -8.0)("2024-09-10", 1600)
    stray = [bar("2024-09-10", 1700, lvl * 0.99, lvl)]                         # a print 100 bp off the bar before it
    for fn in (b.b20_gold_fut_vs_gld_night, b.b20_gold_asia_window):
        assert fn(_archive())[2] == "supported"
        stat, n, verdict, reason = fn(_archive(extra=stray))
        assert verdict == "inconclusive" and reason.startswith("Contract mixing outside the roll zones on 2024-09-10")
        assert "The data are mixed outside the roll zones: no verdict." in reason
        assert "legs pass" not in reason and "leg passes" not in reason and "Every reading" not in reason
    # a failing run on mixed data is not a clean failure either, and its reason does not claim a pass
    lvl = _path(60.0, -8.0)("2024-09-10", 1600)
    stat, n, verdict, reason = b.b20_gold_asia_window(_archive(night_bp=60.0, extra=[bar("2024-09-10", 1700, lvl * 0.99, lvl)]))
    assert verdict == "inconclusive" and stat["criteria"]["historical_gold_d_above_0_with_nw_t_2"] is False
    assert "leg passes" not in reason and "The data are mixed outside the roll zones: no verdict." in reason


def test_wiring_names():
    assert set(b.THEORY_MAP) == {"T-893", "T-938", "T-892"}
    assert set(b.THEORY_MAP.values()) == set(b.HARNESSES) == set(b.BUNDLES)
    assert all(v == sorted(set(v)) and v for v in b.BUNDLES.values())
    assert (b.MIN_N_893, b.MIN_N_938, b.MIN_N_892, b.FORWARD_N_892, b.FORWARD_AFTER_892) == (550, 550, 600, 250, "2026-12-18")
    src = Path(b.__file__).read_text(encoding="utf-8")
    assert "\u2014" not in src and "\u2013" not in src
