"""T-983 (batch 20): the streak reversal on a 60-second average against minute closes. Made-up data only, no network."""
import json
import math

import numpy as np

from mandel.data import coinbase_boundary_minutes as cbm
from mandel.experiments import batch20_streak_avg as b

G0 = 86_400 * 20_834                     # a made-up grid origin on a UTC midnight
U = b.UNSCORED


def _bar(coin, boundary, close, avg=None, volume=1.0, stamp=None):
    """A candle that ENDS at ``boundary`` (stamped 60 s earlier) with the given close and (o + h + l + c) / 4."""
    avg = close if avg is None else avg
    o = 2 * avg - close                                                      # (o + c) / 2 = avg, high and low are o and c
    return {"kind": "bar1m", "key": coin, "value": {"symbol": coin, "t": boundary - 60 if stamp is None else stamp, "open": o,
                                                    "high": max(o, close), "low": min(o, close), "close": close, "volume": volume}}


def _grid(series, n=None):
    """series: {coin: [(close, avg) or None for each boundary]} -> the harness grid on the made-up origin."""
    n = n or max(len(v) for v in series.values())
    rows = [_bar(c, G0 + 900 * k, *x) for c, vals in series.items() for k, x in enumerate(vals) if x is not None]
    return b.boundary_grid(rows, coins=tuple(series), grid0=G0, grid_end=G0 + 900 * (n - 1))


def _path(dirs, start=100.0, step=1.0):
    out = [start]
    for d in dirs:
        out.append(out[-1] + step * d)
    return out


# ------------------------------------------------------------------------------------------- the benchmark, first

def test_the_overlap_benchmark_is_the_registered_arithmetic():
    bench = b.overlap_benchmark()
    assert abs(bench["neighbour_correlation"] - 0.0114) < 1e-4               # registered: +0.011 (the verifier wrote 0.0114)
    assert abs(bench["continuation_points"] - 0.36) < 0.005                  # registered: +0.36 points


def test_the_overlap_formula_agrees_with_weights_written_out_step_by_step():
    w, m = 12, 4                                                             # small case: 12 s windows, 4 s means

    def weights(boundary):                                                   # mean of prices at boundary-m .. boundary-1 as weights on steps
        v = np.zeros(4 * w)
        for j in range(1, m + 1):
            v[:boundary - j + 1] += 1.0 / m                                  # price at second s is the sum of steps up to s
        return v
    r1 = weights(2 * w) - weights(w)
    r2 = weights(3 * w) - weights(2 * w)
    rho = float(r1 @ r2 / math.sqrt((r1 @ r1) * (r2 @ r2)))
    assert abs(b.overlap_benchmark(window_s=w, mean_s=m)["neighbour_correlation"] - rho) < 1e-12
    assert b.overlap_benchmark(window_s=w, mean_s=1)["neighbour_correlation"] == 0.0      # a one-second "mean" is a close: no overlap


def test_the_standin_leans_further_than_a_true_mean():
    s, a = b.standin_benchmark(), b.overlap_benchmark()
    assert abs(s["neighbour_correlation"] - 0.0162) < 2e-4 and abs(s["continuation_points"] - 0.52) < 0.01
    assert 1.3 < s["neighbour_correlation"] / a["neighbour_correlation"] < 1.5
    # the midpoint of open and close alone (no high or low) would give 15 / 870; the stand-in must sit below that
    assert a["neighbour_correlation"] < s["neighbour_correlation"] < 15 / 870


def test_the_ceiling_of_the_standin_is_made_up_data_and_sits_near_the_bar():
    c = b.standin_ceiling(100_000)
    assert c["windows"] == 100_000 and 0.976 < c["share"] < 0.981           # the same walk scored two ways: about 97.9%
    assert b.standin_ceiling(100_000) == c                                   # seeded: the same number every run
    assert b.standin_ceiling(5_000, mean_s=1)["share"] == 1.0                # a one-second "minute": both scorings are the price itself


# ------------------------------------------------------------------------------------- time order: which minute

def test_only_the_minute_that_ends_at_the_boundary_is_read():
    t = G0 + 900
    rows = [_bar("BTC-USD", t, 100.0, 101.0),                                # stamped t - 60: ends at the boundary
            _bar("BTC-USD", t, 555.0, stamp=t),                              # stamped AT the boundary: the next window's first minute
            _bar("BTC-USD", t, 444.0, stamp=t - 120)]                        # ends a minute early
    got = b.read_candles(rows, coins=("BTC-USD",), grid0=G0, grid_end=G0 + 1800)
    g = got["grid"]["BTC-USD"]
    assert g["ok"].tolist() == [False, True, False]
    assert g["close"][1] == round(100.0 * b.SCALE) and g["avg4"][1] == round(4 * 101.0 * b.SCALE)
    assert got["dropped"]["not_boundary_minute"] == 2
    assert cbm.is_boundary_minute(t - 60) and not cbm.is_boundary_minute(t) and not cbm.is_boundary_minute(t - 120)


def test_filled_malformed_and_foreign_rows_are_dropped():
    t = G0 + 900
    bad_low = _bar("BTC-USD", t, 100.0)
    bad_low["value"]["low"] = 100.5                                          # a low above the close
    rows = [_bar("BTC-USD", t, 100.0, volume=0.0), bad_low, _bar("LTC-USD", t, 50.0), _bar("BTC-USD", G0 + 900 * 50, 100.0),
            {"kind": "coverage", "key": "BTC-USD", "value": {"month": "2023-01"}}, {"kind": "bar1m", "key": "BTC-USD", "value": {"t": t - 60}}]
    got = b.read_candles(rows, coins=("BTC-USD",), grid0=G0, grid_end=G0 + 1800)
    assert not got["grid"]["BTC-USD"]["ok"].any()
    assert got["dropped"] == {"not_boundary_minute": 0, "zero_volume": 1, "malformed": 2, "outside_sample": 1, "other_coin": 1}
    assert len(got["coverage_rows"]) == 1


# -------------------------------------------------------------------------------------------- directions, streaks

def test_directions_mark_ties_and_missing_boundaries():
    g = _grid({"BTC-USD": [(100, 100), (101, 101), (101, 101), None, (99, 99), (98, 98)]})["BTC-USD"]
    assert b.directions(g["close"], g["ok"]).tolist() == [1, 0, U, U, -1]


def test_a_tie_is_exact_and_not_a_rounding_accident():
    a, c = 0.1 + 0.2, 0.3                                                    # equal prices that differ in floating point
    assert a != c
    g = _grid({"DOGE-USD": [(a, a), (c, c), (0.30001, 0.30001)]})["DOGE-USD"]
    assert b.directions(g["close"], g["ok"]).tolist() == [0, 1]


def test_streak_windows_on_a_sequence_with_a_known_answer():
    #    k:  0  1  2  3   4  5  6  7  8   9  10 11 12 13 14  15 16 17 18
    d = [1, 1, 1, -1, 1, 1, 1, 1, 1, 0, -1, -1, -1, U, -1, -1, 0, -1, -1]
    streak, rev = b.streak_windows(np.array(d, np.int8))
    assert np.flatnonzero(streak).tolist() == [3, 7, 8]                      # 3 after three ups; 7 and 8 inside a run of five
    assert np.flatnonzero(rev).tolist() == [3]                               # only window 3 reversed
    # window 9 is a tie after a streak: no outcome, dropped; 13 is unscored after three downs: dropped; 12 follows a tie
    assert not streak[9] and not streak[13] and not streak[12]
    # a tie and an unscored window both break the streak: 16..18 never see three same-direction windows in a row
    assert not streak[14:].any()


def test_whether_a_window_counts_never_depends_on_later_windows():
    rng = np.random.default_rng(5)
    d = rng.choice(np.array([-1, 1, 0, U], np.int8), size=400, p=[0.45, 0.45, 0.05, 0.05])
    streak, rev = b.streak_windows(d)
    for k in (50, 137, 399):
        e = d.copy()
        e[k + 1:] = -e[k + 1:] * (np.abs(e[k + 1:]) == 1) + e[k + 1:] * (np.abs(e[k + 1:]) != 1)   # flip everything after k
        s2, r2 = b.streak_windows(e)
        assert (s2[:k + 1] == streak[:k + 1]).all() and (r2[:k + 1] == rev[:k + 1]).all()
    # and the streak condition itself reads only the three windows BEFORE k: changing d[k] can drop k, never add an earlier window
    cond_before = [bool(abs(d[k - 1]) == 1 and d[k - 2] == d[k - 1] and d[k - 3] == d[k - 1]) for k in range(3, 400)]
    assert all(not streak[k] or cond_before[k - 3] for k in range(3, 400))


# ------------------------------------------------------------------------------------------ the paired difference

def test_the_difference_on_a_case_worked_by_hand():
    # one day, two coins. Closes: three ups then a down (a reversal). Averages: three ups then an up (a continuation).
    closes = _path([1, 1, 1, -1])
    avgs = [x + 0.25 for x in _path([1, 1, 1, 1])]
    btc = list(zip(closes, avgs))
    eth = list(zip(closes, closes))                                          # ETH: both scorings see the reversal
    res = b.reversal_difference(_grid({"BTC-USD": btc, "ETH-USD": eth}), coins=("BTC-USD", "ETH-USD"), draws=200, grid0=G0)
    assert res["streak_window_times"] == {"average": 1, "close": 1, "both": 1}
    assert res["rate_close"] == 1.0 and res["rate_average"] == 0.5           # the share of streak coins, within the window time
    assert abs(res["difference_points"] - (-50.0)) < 1e-9
    assert res["per_coin"]["BTC-USD"]["difference_points"] == -100.0 and res["per_coin"]["ETH-USD"]["difference_points"] == 0.0
    assert res["coins_below_zero"] == 1 and res["coins_with_a_difference"] == 2
    assert res["scorings_disagree_share"] == 1 / 8                           # one of eight scored coin-windows differs


def test_each_rate_is_taken_on_its_own_streak_windows():
    # closes: up up up down. averages: up up DOWN up up up down -> no average streak at window 3, one at window 6
    closes = _path([1, 1, 1, -1, 1, 1, -1])
    avgs = _path([1, 1, -1, 1, 1, 1, -1], start=200.0)
    res = b.reversal_difference(_grid({"BTC-USD": list(zip(closes, avgs))}), coins=("BTC-USD",), draws=50, grid0=G0)
    assert res["streak_window_times"] == {"average": 1, "close": 1, "both": 0}
    assert res["rate_close"] == 1.0 and res["rate_average"] == 1.0 and res["difference_points"] == 0.0


def test_window_times_weigh_equally_whatever_the_number_of_streak_coins():
    up4, rev = _path([1, 1, 1, 1]), _path([1, 1, 1, -1])
    flat = [None] * 5
    first = {"BTC-USD": rev, "ETH-USD": up4, "SOL-USD": up4}                 # time A: one of three streak coins reverses
    later = {"BTC-USD": rev, "ETH-USD": flat, "SOL-USD": flat}               # time B, a day later: the only streak coin reverses
    series = {c: [(x, x) if x is not None else None for x in first[c]] + [None] * 91 + [(x, x) if x is not None else None for x in later[c]]
              for c in first}
    res = b.reversal_difference(_grid(series), coins=tuple(series), draws=50, grid0=G0)
    assert res["streak_window_times"]["close"] == 2 and res["days"] == 2
    assert abs(res["rate_close"] - (1 / 3 + 1.0) / 2) < 1e-12                # mean over times, not 2 reversals / 4 coin-windows


def test_the_vectorised_rates_equal_a_window_by_window_count():
    rng = np.random.default_rng(11)
    coins = ("BTC-USD", "ETH-USD", "SOL-USD")
    series = {}
    for c in coins:
        close = np.cumsum(rng.choice([-1, 0, 1], size=3 * 96, p=[0.47, 0.06, 0.47])) + 500.0      # ties now and then
        avg = close + rng.choice([-0.75, 0.0, 0.75], size=3 * 96)                                 # (o+h+l+c)/4 off the close by three quarters
        series[c] = [None if rng.random() < 0.04 else (float(close[i]), float(avg[i])) for i in range(3 * 96)]
    res = b.reversal_difference(_grid(series, n=3 * 96), coins=coins, draws=50, grid0=G0)

    def by_hand(which):
        flags_at, per_coin = {}, {}
        for c, vals in series.items():
            for k in range(3, len(vals) - 1):                                # window k runs from boundary k to boundary k + 1
                need = vals[k - 3:k + 2]
                if any(v is None for v in need):
                    continue
                p = [v[which] for v in need]
                d = [(p[i + 1] > p[i]) - (p[i + 1] < p[i]) for i in range(4)] # windows k-3, k-2, k-1 and k
                if d[0] == d[1] == d[2] != 0 and d[3] != 0:
                    flags_at.setdefault(k, []).append(d[3] == -d[2])
                    per_coin.setdefault(c, []).append(d[3] == -d[2])
        return float(np.mean([np.mean(f) for f in flags_at.values()])), len(flags_at), per_coin
    rc, nc, pc = by_hand(0)
    ra, na, pa = by_hand(1)
    assert nc > 20 and na > 20
    assert res["streak_window_times"]["close"] == nc and res["streak_window_times"]["average"] == na
    assert abs(res["rate_close"] - rc) < 1e-12 and abs(res["rate_average"] - ra) < 1e-12
    assert abs(res["difference_points"] - 100 * (ra - rc)) < 1e-9
    for c in coins:
        assert res["per_coin"][c]["close"]["streak_windows"] == len(pc[c]) and res["per_coin"][c]["average"]["streak_windows"] == len(pa[c])
        assert abs(res["per_coin"][c]["difference_points"] - 100 * (np.mean(pa[c]) - np.mean(pc[c]))) < 1e-9


def _random_grid(days, seed, lean=0.0, coins=("BTC-USD", "ETH-USD")):
    """Made-up closes; the average-scored path follows them except that after two same moves it repeats with chance ``lean``."""
    rng = np.random.default_rng(seed)
    series = {}
    for c in coins:
        dc = rng.choice([-1, 1], size=96 * days)
        da = dc.copy()
        for k in range(2, len(da)):
            if da[k - 1] == da[k - 2] and rng.random() < lean:
                da[k] = da[k - 1]
        series[c] = list(zip(_path(dc.tolist(), 5000.0), _path(da.tolist(), 9000.0)))
    return _grid(series)


def _days(close_moves, avg_moves_by_day):
    """Whole days of 96 boundaries whose first boundary is missing, so no streak crosses midnight and equal days are equal."""
    series, c, a = [], 1000.0, 5000.0
    for avg_moves in avg_moves_by_day:
        for i in range(96):
            series.append(None if i == 0 else (c, a))
            c, a = c + close_moves[i], a + avg_moves[i]
    return _grid({"BTC-USD": series})


def test_the_bootstrap_resamples_whole_days():
    close = [1, 1, 1, -1, 1, 1, 1, 1] * 12                                   # reverses after half of its streaks
    avg = [1, 1, 1, 1, 1, 1, 1, -1] * 12
    same = b.reversal_difference(_days(close, [avg] * 8), coins=("BTC-USD",), draws=300, grid0=G0)
    assert same["days"] == 8 and 0 < same["rate_close"] < 1 and 0 < same["rate_average"] < 1 and same["difference_points"] != 0
    # eight identical days: any resample of whole days gives the same rates, so the interval has no width. A resample of
    # single windows would not have this property.
    assert same["standard_error_points"] < 1e-9
    assert abs(same["ci95_points"][0] - same["difference_points"]) < 1e-9 and abs(same["ci95_points"][1] - same["difference_points"]) < 1e-9
    always = [1, 1, 1, -1] * 24                                              # a day whose every streak reverses
    mixed = b.reversal_difference(_days(close, [avg, always] * 4), coins=("BTC-USD",), draws=300, grid0=G0)
    assert mixed["standard_error_points"] > 1.0                              # days that differ: the interval opens
    assert mixed["ci95_points"][0] <= mixed["difference_points"] <= mixed["ci95_points"][1]


def test_the_minimum_detectable_difference_is_2_80_standard_errors_and_does_not_use_the_estimate():
    a = b.reversal_difference(_random_grid(40, seed=1, lean=0.0), coins=("BTC-USD", "ETH-USD"), draws=400, grid0=G0)
    assert abs(a["minimum_detectable_difference_points"] - 2.801585 * a["standard_error_points"]) < 1e-9
    keys = list(a)
    assert keys.index("minimum_detectable_difference_points") < keys.index("difference_points")     # printed before the result
    lean = b.reversal_difference(_random_grid(40, seed=1, lean=0.5), coins=("BTC-USD", "ETH-USD"), draws=400, grid0=G0)
    assert lean["difference_points"] < a["difference_points"] and lean["difference_points"] < -5     # continuation lowers the average rate
    same = b.reversal_difference(_random_grid(40, seed=1, lean=0.5), coins=("BTC-USD", "ETH-USD"), draws=400, grid0=G0)
    assert same["ci95_points"] == lean["ci95_points"]                        # fixed seed: the interval is reproducible


# -------------------------------------------------------------------------------------------- the registered bars

def test_the_verdict_at_each_edge_of_the_bar():
    assert b.verdict(0.98, 20_000, -0.2, -0.001, 4) == ("supported", "pass")             # every bar exactly met
    assert b.verdict(0.9799, 90_000, -0.9, -0.5, 5) == ("inconclusive", "stopped")       # the stop rule comes first
    assert b.verdict(None, 90_000, -0.9, -0.5, 5) == ("inconclusive", "stopped")
    assert b.verdict(0.99, 19_999, -0.9, -0.5, 5) == ("inconclusive", "min_n")           # never a verdict under min_n
    assert b.verdict(0.99, 20_000, -0.199, -0.05, 5) == ("not_supported", "bar_not_met") # not 0.2 points
    assert b.verdict(0.99, 20_000, -0.3, 0.0, 5) == ("not_supported", "bar_not_met")     # upper bound must be BELOW zero
    assert b.verdict(0.99, 20_000, -0.3, -0.1, 3) == ("not_supported", "bar_not_met")    # four of five coins
    assert b.verdict(0.99, 20_000, 0.4, 0.6, 0) == ("not_supported", "bar_not_met")
    assert b.verdict(0.99, 20_000, None, None, 0) == ("inconclusive", "no_estimate")


# ------------------------------------------------------------------------------------------------- the stop rule

def _candle(boundary, close, ticks=60, **kw):
    return dict({"kind": "candle", "asset": "btc", "boundary": boundary, "stamp": boundary - 1, "close": f"{close:.2f}", "tick_count": ticks}, **kw)


def test_agreement_is_counted_over_every_window_the_index_scores():
    lo = b.VAL_LO
    idx_vals = [100.00, 101.00, 100.50, 100.50, 102.00, 103.00, 104.00]      # index: up, down, tie, up, up, up
    index_rows = [_candle(lo + 900 * i, v) for i, v in enumerate(idx_vals)]
    index_rows[6]["tick_count"] = 31                                         # fewer than 60 ticks: still the venue's value, still counted
    index_rows.append(_candle(lo + 900 * 7, 105.00, ticks=0))                # no tick at all: nothing was published, window 6 is not counted
    #                  boundary: 0      1      2      3      4      5      6
    standin = [(50, 50.0), (50, 50.5), (50, 50.2), (50, 50.4), None, (50, 51.0), (50, 52.0)]     # up, down, UP (index tied), unscored x2, up
    k0 = (lo - b.GRID0) // 900
    rows = [_bar("BTC-USD", lo + 900 * i, *x) for i, x in enumerate(standin) if x is not None]
    grid = b.boundary_grid(rows, coins=("BTC-USD",))
    assert grid["BTC-USD"]["ok"][k0:k0 + 7].tolist() == [True, True, True, True, False, True, True]
    got = b.standin_agreement(grid["BTC-USD"], index_rows, lo, lo + 900 * 8)
    assert got["index_windows"] == 6 and got["standin_scored"] == 4 and got["standin_unscored"] == 2
    assert got["agree"] == 3 and got["share"] == 3 / 6 and got["share_where_both_scored"] == 3 / 4
    assert got["index_ties"] == 1 and got["index_boundaries_with_60_ticks"] == 6 and got["index_boundaries_stored"] == 8
    assert got["index_boundaries_with_a_candle"] == 7 and got["index_windows_touching_a_candle_under_60_ticks"] == 1


def test_a_tie_on_one_side_only_is_a_disagreement():
    lo = b.VAL_LO
    index_rows = [_candle(lo + 900 * i, v) for i, v in enumerate([100.00, 100.00, 101.00, 102.00])]      # tie, up, up
    rows = [_bar("BTC-USD", lo + 900 * i, 50, a) for i, a in enumerate([50.0, 50.5, 50.5, 51.0])]         # up, tie, up
    got = b.standin_agreement(b.boundary_grid(rows, coins=("BTC-USD",))["BTC-USD"], index_rows, lo, lo + 900 * 3)
    assert got["index_windows"] == 3 and got["standin_scored"] == 3 and got["agree"] == 1
    assert got["index_ties"] == 1 and got["standin_ties"] == 1


def test_the_index_value_is_the_candle_stamped_one_second_before_the_boundary():
    t = b.VAL_LO + 900
    rows = [_candle(t, 44795.22), dict(_candle(t + 900, 1.0), stamp=t + 900), _candle(t + 1800, 5.0, ticks=0),
            {"kind": "candle", "boundary": t + 2700, "stamp": t + 2699, "close": None, "tick_count": None}, _candle(t + 3600, 7.5, ticks=31)]
    ticks = {}
    assert b.index_values(rows, ticks=ticks) == {t: 4479522, t + 3600: 750}  # a candle stamped AT the boundary is never read
    assert ticks == {t: 60, t + 3600: 31}


def test_the_index_window_keeps_its_two_end_boundaries_and_nothing_outside():
    lo, hi = b.VAL_LO, b.VAL_LO + 900 * 4
    rows = [_candle(lo - 900, 1.0), _candle(lo, 2.0), _candle(hi, 3.0), _candle(hi + 900, 4.0)]
    assert b.index_values(rows, lo, hi) == {lo: 200, hi: 300}                # the last window ends AT hi; a later boundary is never read
    assert b.VAL_HI in b.index_values([_candle(b.VAL_HI, 5.0), _candle(b.VAL_HI + 900, 6.0)])
    assert b.VAL_HI + 900 not in b.index_values([_candle(b.VAL_HI, 5.0), _candle(b.VAL_HI + 900, 6.0)])


def test_the_stamp_check_compares_strike_and_settlement_with_the_candles():
    t = b.VAL_LO + 9000
    rows = [_candle(t, 44795.22, prev_close="44795.60", next_close="44794.69"), _candle(t + 900, 44772.88),
            {"kind": "event", "window_start": t, "strike": "44795.22", "settle": "44772.88"},
            {"kind": "event", "window_start": t + 900, "strike": "44772.88", "settle": None},
            {"kind": "event", "window_start": t + 90000, "strike": "1.00", "settle": "2.00"}]           # no candle stored: not checked
    got = b.stamp_check(rows)
    assert got["events"] == 3 and got["strike_checked"] == 2 and got["strike_is_candle_T_minus_1"] == 2
    assert got["settlement_checked"] == 1 and got["settlement_is_candle_T_plus_899"] == 1
    assert got["strike_is_candle_T"] == 0 and got["strike_is_candle_T_minus_2"] == 0


def test_the_settled_rate_uses_the_venue_tie_rule():
    lo = b.VAL_LO
    vals = [100, 101, 102, 102, 101, 100, 99, 98, 99]                        # up, up, tie (settles Up), down, down, down, down, up
    got = b.settled_rate([_candle(lo + 900 * i, v) for i, v in enumerate(vals)], lo, lo + 900 * len(vals))
    assert got["windows_scored"] == 8 and got["ties_settled_up"] == 1
    assert got["streak_windows"] == 3 and got["reversals"] == 2              # windows 3 (down after up, up, tie-up), 6 (down), 7 (up)
    assert abs(got["reversal_rate"] - 2 / 3) < 1e-12


# ------------------------------------------------------------------------------------- the whole test, from rows

def _coverage_rows(skip=()):
    rows = []
    for c in b.COINS:
        for ym in b.expected_months():
            if (c, ym) in skip:
                continue
            end = b.GRID_END if ym == "2026-12" else 0
            rows.append({"kind": "coverage", "key": c, "value": {"symbol": c, "month": ym, "end_s": end, "boundary_kept": 0 if (c == "XRP-USD" and ym < "2023-07") else 5,
                                                              "boundary_expected": 5}})
    return rows


def _validation_rows(noise, seed=3, n=None):
    """Index candles for every BTC boundary of the validation span and a stand-in that follows them with noise."""
    n = n or (b.VAL_HI - b.VAL_LO) // 900 + 1
    rng = np.random.default_rng(seed)
    idx = 50_000 + np.cumsum(rng.normal(0, 40, n)).round(2)
    off = rng.normal(0, noise, n)
    index_rows = [_candle(b.VAL_LO + 900 * i, float(idx[i])) for i in range(n)]
    cb = [_bar("BTC-USD", b.VAL_LO + 900 * i, round(float(idx[i]), 2), round(float(idx[i] + off[i]), 2)) for i in range(n)]
    return cb, index_rows


def test_a_missing_coin_month_stops_the_difference_before_any_number():
    cb, index_rows = _validation_rows(noise=0.0)
    stat, n, v, reason = b.streak_average_test(_coverage_rows(skip={("SOL-USD", "2024-05")}) + cb, index_rows, draws=50, ceiling_windows=20_000)
    assert v == "inconclusive" and n == 0 and "239 of 240 coin-months" in reason and "The stand-in holds" in reason
    assert "result" not in stat and "minimum_detectable_difference_points" not in stat and stat["coverage"]["n_coin_months_missing"] == 1
    assert stat["stop_rule"]["share"] == 1.0                                 # the stop rule is read first; it needs BTC 2026-09..12 only
    assert reason.startswith("Arithmetic benchmark, stated first")


def test_the_stop_rule_comes_first_whatever_else_is_missing():
    cb, index_rows = _validation_rows(noise=25.0)
    gone = {(c, ym) for c in ("ETH-USD", "SOL-USD", "XRP-USD", "DOGE-USD") for ym in b.expected_months() if ym < "2026-01"}
    stat, n, v, reason = b.streak_average_test(_coverage_rows(skip=gone) + cb, index_rows, draws=50, ceiling_windows=20_000)
    assert v == "inconclusive" and "the test stops as registered" in reason and n == 10752 and "result" not in stat


def test_without_the_btc_minutes_of_the_validation_span_the_stop_rule_is_not_read():
    cb, index_rows = _validation_rows(noise=0.0)
    stat, n, v, reason = b.streak_average_test(_coverage_rows(skip={("BTC-USD", "2026-10")}) + cb, index_rows, draws=50, ceiling_windows=20_000)
    assert v == "inconclusive" and n == 0 and "BTC candles of 2026-10 are not fetched" in reason
    assert "stop_rule" not in stat and "result" not in stat


def test_a_short_last_month_counts_as_missing():
    rows = _coverage_rows()
    for r in rows:
        if r["key"] == "DOGE-USD" and r["value"]["month"] == "2026-12":
            r["value"]["end_s"] = b.GRID_END - 86_400
    assert b.coverage(rows)["coin_months_missing"] == ["DOGE-USD 2026-12"]
    assert b.coverage(_coverage_rows())["spans"]["XRP-USD"]["first_month_with_candles"] == "2023-07"


def test_an_incomplete_index_bundle_cannot_pass_the_stop_rule():
    cb, index_rows = _validation_rows(noise=0.0)
    stat, n, v, reason = b.streak_average_test(_coverage_rows() + cb, index_rows[:-5], draws=50, ceiling_windows=20_000)
    assert v == "inconclusive" and n == 0 and "10748 of 10753" in reason and "result" not in stat and "stop_rule" not in stat


def test_the_stop_rule_ends_the_test_without_a_difference():
    cb, index_rows = _validation_rows(noise=25.0)                            # a stand-in that is too noisy to call the direction
    stat, n, v, reason = b.streak_average_test(_coverage_rows() + cb, index_rows, draws=50, ceiling_windows=20_000)
    assert stat["stop_rule"]["share"] < 0.98 and v == "inconclusive"
    assert "result" not in stat and "minimum_detectable_difference_points" not in stat
    assert "the test stops as registered" in reason and n == stat["stop_rule"]["index_windows"] == 10752
    assert stat["stop_rule_ceiling"]["windows"] == 20_000 and "made-up one-second random walk" in reason
    assert "0 of 10752 windows have no index candle" in reason and "equals the candle stamped T-1 in 0 of 0" in reason
    assert stat["settled_value_rate"]["streak_windows"] > 2000               # the settled-value rate is still reported


def _rows_with_unscored_windows(dropped):
    """A stand-in that agrees everywhere it is scored, on 10,750 index windows, with the given boundary minutes missing."""
    cb, index_rows = _validation_rows(noise=0.0)
    for r in index_rows[-2:]:
        r["tick_count"] = 0                                                  # nothing published at the last two boundaries: 10,750 windows
    return [r for i, r in enumerate(cb) if i not in dropped], index_rows


def test_the_stop_rule_inside_the_whole_test_at_exactly_98_percent():
    at_bar = set(range(0, 215, 2))                                           # boundaries 0, 2, .., 214 missing: windows 0..214 unscored, 215
    cb, index_rows = _rows_with_unscored_windows(at_bar)
    stat, n, v, reason = b.streak_average_test(_coverage_rows() + cb, index_rows, draws=50, ceiling_windows=20_000)
    assert (stat["stop_rule"]["index_windows"], stat["stop_rule"]["agree"]) == (10750, 10535) and stat["stop_rule"]["share"] == 0.98
    assert "the test stops as registered" not in reason and "result" in stat  # exactly 98% is "at least 98%": the test goes on
    under = set(range(3, 218, 2))                                            # boundaries 3, 5, .., 217 missing: windows 2..217 unscored, 216
    cb, index_rows = _rows_with_unscored_windows(under)
    stat, n, v, reason = b.streak_average_test(_coverage_rows() + cb, index_rows, draws=50, ceiling_windows=20_000)
    assert (stat["stop_rule"]["index_windows"], stat["stop_rule"]["agree"]) == (10750, 10534)
    assert v == "inconclusive" and n == 10750 and "the test stops as registered" in reason and "result" not in stat
    assert "declared re-read" in reason and "the candle stamped T-1 is used over the whole span" in reason


def test_n_is_the_smaller_of_the_two_counts_of_streak_window_times():
    n_b = (b.VAL_HI - b.VAL_LO) // 900 + 1
    rng = np.random.default_rng(11)
    idx = 50_000 + np.cumsum(rng.normal(0, 40, n_b)).round(2)
    close = (idx + rng.normal(0, 60, n_b)).round(2)                          # closes wander off the average: other streaks
    index_rows = [_candle(b.VAL_LO + 900 * i, float(idx[i])) for i in range(n_b)]
    cb = [_bar("BTC-USD", b.VAL_LO + 900 * i, float(close[i]), float(idx[i])) for i in range(n_b)]
    stat, n, v, reason = b.streak_average_test(_coverage_rows() + cb, index_rows, draws=50, ceiling_windows=20_000)
    times = stat["result"]["streak_window_times"]
    assert stat["stop_rule"]["share"] == 1.0 and times["average"] != times["close"]
    assert n == min(times["average"], times["close"]) and f"Only {n} streak window times" in reason


def test_under_min_n_the_verdict_is_inconclusive_with_the_count():
    cb, index_rows = _validation_rows(noise=0.0)                             # the stand-in agrees everywhere: the test goes on
    stat, n, v, reason = b.streak_average_test(_coverage_rows() + cb, index_rows, draws=50, ceiling_windows=20_000)
    assert stat["stop_rule"]["share"] == 1.0
    assert v == "inconclusive" and 0 < n < 20_000 and f"Only {n} streak window times" in reason
    keys = list(stat)
    assert keys.index("arithmetic_benchmark") < keys.index("stop_rule") < keys.index("minimum_detectable_difference_points") < keys.index("result")
    assert reason.index("Arithmetic benchmark") < reason.index("Stop rule") < reason.index("Minimum detectable difference") < reason.index("Result:")
    assert stat["coverage"]["spans"]["BTC-USD"]["first_candle"] == "2026-08-31T23:59Z"
    assert "\u2014" not in reason and "\u2013" not in reason
    json.dumps(stat)                                                         # the statistic is plain data


def test_missing_bundles_are_reported_not_guessed():
    class Empty:
        def get(self, name):
            raise KeyError(name)
    stat, n, v, reason = b.b20_updown15_streak_reversal_average(Empty())
    assert v == "inconclusive" and n == 0 and stat["missing"] == [b.CB_BUNDLE, b.INDEX_BUNDLE] and "rule 9" in reason
    assert b.HARNESSES["b20_updown15_streak_reversal_average"] is b.b20_updown15_streak_reversal_average
    assert b.THEORY_MAP == {"T-983": "b20_updown15_streak_reversal_average"} and set(b.BUNDLES) == set(b.HARNESSES)


# ------------------------------------------------------------------------------------- the fetcher's own rules

class _Resp:
    def __init__(self, code, body=None):
        self.status_code, self._body, self.text = code, body, "" if body is None else json.dumps(body)[:200]

    def json(self):
        if self._body is None:
            raise ValueError("no body")
        return self._body


class _Client:
    """Answers each request from ``script`` (a status code or 'ok'); 'ok' serves one candle a minute at a flat price."""

    def __init__(self, script):
        self.script, self.calls = list(script), []

    def get(self, url, params=None):
        self.calls.append((url, dict(params or {})))
        step = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        if step != "ok":
            return _Resp(step, {"message": "no"})
        a, e = (int(cbm.datetime.fromisoformat(params[k].replace("Z", "+00:00")).timestamp()) for k in ("start", "end"))
        return _Resp(200, [[t, 9.0, 11.0, 10.0, 10.5, 2.0] for t in range(e, a - 60, -60)])


def test_pages_cover_a_month_once_with_at_most_300_minutes_each():
    (ym, a, e), = [x for x in cbm.month_spans(2024) if x[0] == "2024-02"]
    pg = cbm.pages(a, e)
    assert pg[0][0] == a and pg[-1][1] == e - 60 and all(y - x <= 299 * 60 for x, y in pg)
    assert all(q[0] == p[1] + 60 for p, q in zip(pg, pg[1:]))                # no gap, no overlap
    assert cbm.boundary_expected(a, e) == 29 * 96
    assert cbm.month_spans(2026)[-1][2] == cbm._ts("2026-12-22") and cbm.month_spans(2022) == []


def test_keep_boundary_keeps_only_traded_boundary_minutes_inside_the_page():
    lo = cbm._ts("2024-03-05")
    page = [[lo + 840, 9, 11, 10, 10.5, 2.0],                                # 00:14, ends at 00:15: kept
            [lo + 900, 9, 11, 10, 10.5, 2.0],                                # 00:15, starts at the boundary: seen, not kept
            [lo + 1740, 9, 11, 10, 10.5, 0.0],                               # 00:29 with no volume: not a traded minute
            [lo + 2640, 12, 11, 10, 10.5, 2.0],                              # low above high: malformed
            [lo - 60, 9, 11, 10, 10.5, 2.0], "junk"]                         # before the page; not a candle
    kept, seen, bad = cbm.keep_boundary(page, lo, lo + 299 * 60)
    assert list(kept) == [lo + 840] and seen == 2 and bad == 2


def test_filled_rows_of_a_stored_minute_bundle_are_not_minutes():
    a = cbm._ts("2026-03-01")
    rows = [{"value": {"t": a + 840, "open": 10, "high": 11, "low": 9, "close": 10.5, "volume": 3.0}},
            {"value": {"t": a + 1740, "open": 10.5, "high": 10.5, "low": 10.5, "close": 10.5, "volume": 0.0}}]
    rec = cbm.month_from_minutes("BTC-USD", "2026-03", a, a + 86_400, rows, "coinbase-1m-BTC-USD-2026-03")
    assert [c[0] for c in rec["candles"]] == [a + 840] and rec["filled_dropped"] == 1 and rec["minutes_returned"] == 1


def test_merge_keeps_stored_months_and_replaces_a_refetched_one():
    a = cbm._ts("2024-01-01")

    def rec(coin, ym, start, ts):
        return {"coin": coin, "month": ym, "first_s": start, "end_s": start + 86_400, "requests": 1, "minutes_returned": len(ts),
                "from": "api", "fetched_at": "2026-12-22T00:00:00+00:00", "candles": [[t, 9, 11, 10, 10.5, 1.0] for t in ts]}
    old = cbm.month_rows(rec("BTC-USD", "2024-01", a, [a + 840, a + 1740])) + cbm.month_rows(rec("ETH-USD", "2024-01", a, [a + 840]))
    new = cbm.month_rows(rec("BTC-USD", "2024-01", a, [a + 840]))            # the refetch no longer has the 00:29 bar
    out = cbm.merge_rows(old, new)
    bars = [(r["key"], r["value"]["t"]) for r in out if r["kind"] == "bar1m"]
    assert bars == [("BTC-USD", a + 840), ("ETH-USD", a + 840)]
    assert sum(1 for r in out if r["kind"] == "coverage") == 2 and cbm.merge_rows(out, new) == out
    row = out[1]
    assert row["observed_at"] == "2024-01-01T00:14:00+00:00" and row["available_at"] == "2024-01-01T00:15:00+00:00"
    assert cbm.coin_years_complete(out) == []                                # one month is not a year
    assert cbm.coin_years_complete(("BTC-USD", ym) for ym, _, _ in cbm.month_spans(2026)) == ["BTC-USD-2026"]


def test_a_refusal_is_final_and_a_later_run_makes_no_request(tmp_path):
    c = _Client(["ok", "ok", 403])
    rep = cbm.run(tmp_path, coins=["BTC-USD"], years=[2023], client=c, log=lambda m: None, sleep=lambda s: None)
    assert rep["status"].startswith("refused") and len(c.calls) == 3         # asked once, never again
    assert (tmp_path / "REFUSED.json").exists() and not list(tmp_path.glob("BTC-USD/*.json"))
    c2 = _Client(["ok"])
    rep2 = cbm.run(tmp_path, coins=["BTC-USD"], years=[2023], client=c2, log=lambda m: None, sleep=lambda s: None)
    assert rep2["status"] == "refused earlier" and c2.calls == []


def test_a_429_ends_the_run_with_no_retry(tmp_path):
    c = _Client([429])
    rep = cbm.run(tmp_path, coins=["BTC-USD"], years=[2023], client=c, log=lambda m: None, sleep=lambda s: None)
    assert rep["status"].startswith("rate limited") and len(c.calls) == 1 and not (tmp_path / "REFUSED.json").exists()


def test_a_server_error_is_asked_again_twice_and_then_the_run_ends(tmp_path):
    waits = []
    c = _Client([500])
    rep = cbm.run(tmp_path, coins=["BTC-USD"], years=[2023], client=c, log=lambda m: None, sleep=waits.append)
    assert rep["status"].startswith("stopped") and len(c.calls) == 3 and [w for w in waits if w >= 5] == [5.0, 20.0]


def test_a_finished_month_is_written_whole_and_never_asked_for_again(tmp_path):
    c = _Client(["ok"])
    rep = cbm.run(tmp_path, coins=["BTC-USD"], years=[2023], client=c, max_requests=149, log=lambda m: None, sleep=lambda s: None)
    assert rep["status"] == "request budget used up" and rep["months_fetched"] == 1 and len(c.calls) == 149
    rec = json.loads((tmp_path / "BTC-USD" / "2023-01.json").read_text())
    assert len(rec["candles"]) == 31 * 96 and rec["minutes_returned"] == 31 * 1440 and all(cbm.is_boundary_minute(x[0]) for x in rec["candles"])
    assert c.calls[0][1] == {"granularity": 60, "start": "2023-01-01T00:00:00Z", "end": "2023-01-01T04:59:00Z"}
    assert not list(tmp_path.glob("BTC-USD/*.part")) and not (tmp_path / "BTC-USD" / "2023-02.json").exists()
    c2 = _Client(["ok"])
    cbm.run(tmp_path, coins=["BTC-USD"], years=[2023], client=c2, max_requests=10, log=lambda m: None, sleep=lambda s: None)
    assert c2.calls[0][1]["start"] == "2023-02-01T00:00:00Z"                 # January is on disk: the run starts at February


def test_a_second_run_on_the_same_directory_makes_no_request(tmp_path):
    import fcntl
    with open(tmp_path / "RUNNING.lock", "a+") as held:                      # another run holds the directory
        fcntl.flock(held.fileno(), fcntl.LOCK_EX)
        c = _Client(["ok"])
        rep = cbm.run(tmp_path, coins=["BTC-USD"], years=[2023], client=c, log=lambda m: None, sleep=lambda s: None)
        assert rep["status"] == "another run holds the directory" and c.calls == []
    c = _Client(["ok"])
    rep = cbm.run(tmp_path, coins=["BTC-USD"], years=[2023], client=c, max_requests=2, log=lambda m: None, sleep=lambda s: None)
    assert rep["status"] == "request budget used up" and len(c.calls) == 2   # the lock is free again: the run goes on


def test_the_pace_never_exceeds_three_requests_a_second():
    now, slept = [0.0], []

    def sleep(s):
        slept.append(s)
        now[0] += s
    p = cbm.Pace(50.0, clock=lambda: now[0], sleep=sleep)                    # asking for 50 a second still gives 3
    starts = []
    for _ in range(10):
        p.wait()
        starts.append(now[0])
        now[0] += 0.05                                                       # the request itself takes 50 ms
    assert all(b2 - a2 >= 1 / 3 - 1e-9 for a2, b2 in zip(starts, starts[1:]))
