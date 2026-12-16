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


def test_sizing_compare_constant_arm_and_caps():
    from mandel.experiments.batch15_discovery import sizing_compare
    x = np.array([0.05] * 30 + [-1.0] + [0.05] * 30)
    vix = np.array([10.0] * 61)                      # 20/10 = 2, capped at 1.5 (scaled) and 1.0 (scale-down-only)
    exits = [f"{2000 + k // 12}-{1 + k % 12:02d}-20" for k in range(61)]
    r = sizing_compare(x, vix, exits, years=61 / 12, draws=50)
    assert abs(r["scaled"]["max_f"] - 0.03) < 1e-12 and abs(r["scale_down_only"]["max_f"] - 0.02) < 1e-12
    assert abs(r["constant"]["max_dd"] - 0.02) < 1e-9 and abs(r["scaled"]["max_dd"] - 0.03) < 1e-9
    assert r["scale_down_only"]["ratio"] == r["constant"]["ratio"]


def test_decay_table_removes_beta_and_skips_2020():
    from mandel.experiments.batch15_discovery import decay_table
    months = [f"{y}-{m:02d}" for y in range(2010, 2026) for m in range(1, 13)]
    rng = np.random.default_rng(0)
    mkt = {m: float(rng.normal(0, 0.04)) for m in months}
    a = {m: (0.01 if m < "2020" else 0.002) for m in months}
    s = {m: 0.5 * mkt[m] + a[m] for m in months}
    s["2020-03"] = -0.5                                   # a 2020 crash month never enters either era
    t = decay_table({"X": s}, mkt, months, eras=(("2010-01", "2019-12"), ("2021-01", "2025-12")))["X"]
    assert abs(t["pre"] - 0.01) < 2e-3 and abs(t["post"] - 0.002) < 2e-3 and t["p"] < 0.05
