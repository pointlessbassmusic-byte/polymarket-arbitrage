"""T-1132's record: the same names as the back-test, only before the entry close, and lost months stay lost."""

import sys
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_mandel_batch43 import world

from mandel.data.dolt_options import is_trading_day
from mandel.experiments import batch43_muni_funds as B, muni_forward as M

DAYS = np.array([d for d in (date(2026, 11, 2).toordinal() + i for i in range(130)) if is_trading_day(date.fromordinal(d))])
DAYS = np.array([date.fromordinal(d) for d in DAYS], dtype="datetime64[D]")


def at(text, until):
    return str(DAYS[M.due(datetime.fromisoformat(text).replace(tzinfo=timezone.utc), DAYS[DAYS <= np.datetime64(until)])])


def test_a_month_is_formed_on_its_last_session_and_only_before_the_next_close():
    assert at("2027-01-01T02:30", "2026-12-31") == "2026-12-31"              # the evening of 31 December in New York
    assert at("2027-01-04T15:00", "2027-01-04") == "2026-12-31"              # the entry day, before the close
    assert at("2027-02-01T02:30", "2027-01-29") == "2027-01-29"              # a month that ends on a Sunday
    assert at("2027-01-30T20:00", "2027-01-29") == "2027-01-29"
    for now, until in (("2027-01-01T02:30", "2026-12-30"), ("2027-01-04T21:30", "2027-01-04"), ("2027-01-06T15:00", "2027-01-05"), ("2027-01-15T02:30", "2027-01-14")):
        with pytest.raises(ValueError):
            at(now, until)


def test_the_record_scores_what_the_back_test_scores_and_skips_a_lost_month():
    p = world(revert=0.03)
    ks = [k for k in range(len(p["ends"]) - 1) if "2004-01" <= str(p["months"][k]) <= "2006-02"]
    rows = [M.picks(p, p["ends"][k]) for k in ks]
    s = M.score(p, rows)
    b = B.monthly(p, "2004-01", "2006-01")
    assert len(s) == b["n"] == 25 and len(rows[0]["names"]) == 6 and len(rows[0]["panel"]) == 30
    assert abs(12 * np.mean([r["excess_pct"] for r in s]) - b["gross"]) < 0.02 and abs(12 * np.mean([r["net_pct"] for r in s]) - b["net"]) < 0.02
    assert all(r["net_wide_pct"] <= r["net_pct"] <= r["excess_pct"] for r in s) and s[0]["net_wide_pct"] < s[0]["net_pct"]   # the reported, higher cost
    t = M.score(p, rows[:5] + rows[6:])
    assert len(t) == 23 and rows[4]["formed"] not in [r["formed"] for r in t]


def test_picks_do_not_see_the_next_session():
    p = world(revert=0.03)
    a = M.picks(p, 1500)
    p["P"][1501:] = 1.0
    p["N"][1500:] = 99.0
    assert M.picks(p, 1500) == a
