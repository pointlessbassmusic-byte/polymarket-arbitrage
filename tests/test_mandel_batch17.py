"""Batch 17: IBIT overnight (T-761) and TIP month-end (T-907) helpers."""
import numpy as np

from mandel.experiments import batch17_arms as b


def test_hours_between_is_dst_aware_and_counts_weekends():
    assert b._hours_between("2025-06-03", "2025-06-04") == 17.5
    assert b._hours_between("2025-06-06", "2025-06-09") == 65.5
    assert b._hours_between("2025-03-07", "2025-03-10") == 64.5          # the spring-forward weekend is an hour short


def test_per_hour_difference_pairs_night_and_session():
    nights = [("d", 0.0035, 17.5, 0.0), ("e", 0.0, 17.5, 0.0013)]
    p = b._per_hour(nights)
    assert p["n"] == 2 and abs(p["night_bp_per_hour"] - 1.0) < 1e-9 and abs(p["session_bp_per_hour"] - 1.0) < 1e-9
    assert abs(p["d_bp_per_hour"]) < 1e-9


def test_ibit_nights_use_prior_close_and_same_day_open():
    bars = {"2025-01-02": (10.0, 10.5, 9.5, 10.0, 10.0), "2025-01-03": (10.1, 10.6, 10.0, 10.2, 10.2)}
    n = b._ibit_nights(bars, "2025-01-02", "2025-12-31")
    assert len(n) == 1 and abs(n[0][1] - np.log(10.1 / 10.0)) < 1e-12 and abs(n[0][3] - np.log(10.2 / 10.1)) < 1e-12


def test_wired():
    from mandel.experiments.run import BATCH_HARNESSES, BATCH_THEORY
    assert BATCH_THEORY["b17_tip_month_end"] == "T-907" and "b17_ibit_overnight" in BATCH_HARNESSES
