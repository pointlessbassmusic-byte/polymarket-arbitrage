import datetime as dt

import numpy as np

from mandel.experiments import batch28_put_exit as b


def _days(a, z):
    d, out = dt.date.fromisoformat(a), []
    while d <= dt.date.fromisoformat(z):
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def test_roll_day_steps_back_when_the_third_friday_is_closed():
    days = _days("2019-04-01", "2019-04-30")
    assert b.roll_days(days) == ["2019-04-19"]
    assert b.roll_days([d for d in days if d != "2019-04-19"]) == ["2019-04-18"]


def test_a_planted_late_premium_is_found_and_the_roll_day_kept_out():
    days = _days("2015-07-01", "2026-12-15")
    rng = np.random.default_rng(1)
    m = dict(zip(days, rng.normal(0, 0.01, len(days))))
    rolls = b.roll_days(days)
    ix, sp, idx, spx = 100.0, 100.0, {}, {}
    pos = {d: i for i, d in enumerate(days)}
    ahead = {}
    for r in rolls:
        for k in range(0, 11):
            if pos[r] - k >= 0:
                ahead[days[pos[r] - k]] = k
    for d in days:
        sp *= 1 + m[d]
        ix *= 1 + 0.5 * m[d] + (0.0010 if 1 <= ahead.get(d, 99) <= 10 else 0) + (0.05 if ahead.get(d) == 0 else 0)
        idx[d], spx[d] = ix, sp
    rows = b.cycle_rows(idx, spx, {"2015-01-01": 0.0}, "2015-09-01", "2026-12-31")
    assert 9 < 1e4 * b.late_minus_early(rows) < 11
    assert 1e4 * b.late_minus_early(rows, True) > 40          # 5% on one day in eleven
    assert b.block_p(rows, draws=200)[0] < 0.01


def test_limits_hold_for_a_convex_curve_and_are_exact_when_listed():
    q = {float(k): (0.001 * (k - 80) ** 2, 0.001 * (k - 80) ** 2 + 0.05) for k in (85, 90, 95, 105, 110)}
    lo, up = b.limits(q, 100.0, 0)
    assert lo <= 0.4 <= up and lo < up
    assert b.limits(q, 95.0, 1) == (q[95.0][1],) * 2
    assert b.limits(q, 120.0, 0) is None and b.convex_breaks(q) == 0


def test_the_exit_uses_the_first_day_in_the_window():
    e = dt.date(2026, 6, 19)
    c = {90.0: (0.4, 0.5), 95.0: (1.0, 1.1)}
    chain = {dt.date(2026, 6, d): {e: c} for d in (1, 3, 5)}          # 18, 16 and 14 days before expiry
    x = {"q": dt.date(2026, 5, 20), "e": e, "short": 95.0, "long": 90.0}
    got = b.closing_band(chain, sorted(chain), x)
    assert got["day"] == dt.date(2026, 6, 3) and got["exact"] and abs(got["worst"] - 0.7) < 1e-9 and got["worst"] == got["best"]
