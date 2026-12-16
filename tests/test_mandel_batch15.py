import numpy as np

from mandel.experiments.batch15_discovery import _boot_p_greater, vrp_windows


def _days(n):
    return [f"2020-{1 + k // 28:02d}-{1 + k % 28:02d}" for k in range(n)]


def test_windows_do_not_overlap_and_use_only_later_sessions():
    days = _days(100)
    adj = np.exp(np.cumsum(np.r_[0.0, np.full(99, 0.01)]))   # constant 1% daily log return
    ws = vrp_windows(days, adj, days, np.full(100, 20.0), start=days[0], h=21)
    assert [w["day"] for w in ws] == [days[0], days[21], days[42], days[63]]
    assert abs(ws[0]["rv"] - 0.01 ** 2 * 252) < 1e-12
    assert abs(ws[0]["iv2"] - 0.04) < 1e-12
    assert abs(ws[0]["gap"] - (0.04 - 0.0252)) < 1e-12


def test_index_print_is_never_taken_from_after_the_entry_day():
    days = _days(60)
    adj = np.ones(60)
    vdays = [days[0], days[22]]                  # no Cboe print on days[21]
    ws = vrp_windows(days, adj, vdays, np.array([10.0, 50.0]), start=days[0], h=21)
    assert ws[1]["day"] == days[21] and abs(ws[1]["iv2"] - 0.01) < 1e-12 and ws[1]["stale_iv"]


def test_block_bootstrap_p_is_small_for_a_clear_positive_mean_and_large_for_zero():
    rng = np.random.default_rng(1)
    assert _boot_p_greater(rng.normal(1.0, 1.0, 200), 6, 2000) < 0.01
    assert _boot_p_greater(rng.normal(0.0, 1.0, 200) - 0.5, 6, 2000) > 0.5
