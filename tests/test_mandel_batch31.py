from datetime import date, timedelta

import numpy as np

from mandel.experiments import batch31_holiday_parts as b
from mandel.experiments.batch6c_cal import scheduled_holidays


def sessions(a="2015-01-02", z="2019-12-31"):
    hol = {h.isoformat() if hasattr(h, "isoformat") else h for h, _ in scheduled_holidays(a, z)}
    d, out = date.fromisoformat(a), []
    while d.isoformat() <= z:
        if d.weekday() < 5 and d.isoformat() not in hol:
            out.append(d.isoformat())
        d += timedelta(1)
    return out


def test_a_planted_holiday_jump_in_vix_is_recovered_and_the_market_move_is_removed():
    ds, rng = sessions(), np.random.default_rng(1)
    pre = b.pre_holiday_sessions(ds[0], ds[-1])
    r = rng.normal(0, 0.01, len(ds) - 1)
    jump = np.array([0.03 if d in pre else 0.0 for d in ds[:-1]])
    vix = 20 * np.exp(np.concatenate([[0], np.cumsum(-4 * r + jump + rng.normal(0, 0.002, len(r)))]))
    ev = b.closure_residuals(ds, vix, 100 * np.exp(np.concatenate([[0], np.cumsum(r)])), pre)
    assert len(ev) > 35 and abs(np.mean([e[1] for e in ev]) - 0.03) < 0.002
    assert all(e[2] > 1 for e in ev)


def test_the_day_leg_is_told_from_the_night_leg():
    ds, rng = sessions(), np.random.default_rng(2)
    pre = b.pre_holiday_sessions(ds[0], ds[-1])
    h = np.array([d in pre for d in ds])
    a = b.legs(ds, 0.002 * h + rng.normal(0, 1e-4, len(ds)), rng.normal(0, 1e-4, len(ds)))
    assert abs(a["day"] - 0.002) < 1e-4 and abs(a["night"]) < 1e-4 and abs(a["near"]["next"][0]) < 2e-4


def test_size_read_holds_the_new_year_apart():
    ds = sessions()
    pre = b.pre_holiday_sessions(ds[0], ds[-1])
    r = np.array([0.01 if "new year" in pre.get(d, "").lower() else 0.001 if d in pre else 0.0 for d in ds])
    a = b.size_read(ds, r, False)
    assert abs(a["bp"] - 10) < 1e-6 and a["with_new_year_bp"] > 12
