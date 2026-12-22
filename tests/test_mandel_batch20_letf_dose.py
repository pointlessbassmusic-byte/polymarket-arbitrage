"""T-985 (batch 20): the frozen weak-close rule, the leveraged-fund dose and its date-clustered slope. Made-up data only."""
import datetime as dt
import json
import math
from types import SimpleNamespace

import numpy as np
import pytest

from mandel.experiments import batch20_letf_dose as b


# ------------------------------------------------------------------------------------------------ builders

def _days(n, first="2020-01-01"):
    d0 = dt.date.fromisoformat(first)
    return [(d0 + dt.timedelta(days=i)).isoformat() for i in range(n)]


def _fund(ibs, closes=None, adj=None, volume=None, first="2020-01-01"):
    """Bars with low 100 and high 110, so IBS = (close - 100) / 10 exactly; None is a flat bar (zero range)."""
    n = len(ibs)
    c = np.array([100.0 + 10.0 * x if x is not None else 100.0 for x in ibs]) if closes is None else np.array(closes, dtype=float)
    lo = np.array([100.0 if x is not None else c[i] for i, x in enumerate(ibs)])
    hi = np.array([110.0 if x is not None else c[i] for i, x in enumerate(ibs)])
    a = c.copy() if adj is None else np.array(adj, dtype=float)
    v = np.full(n, 1e6) if volume is None else np.array(volume, dtype=float)
    return b.fund_arrays(_days(n, first), c, hi, lo, c, a, v)


def _entry_fund(up_day=False):
    """25 flat sessions at 100, a weak close at bar 25 (down 2%, or up 0.2%), a strong close at bar 26, then flat."""
    n = 34
    c, hi, lo = np.full(n, 100.0), np.full(n, 100.0), np.full(n, 100.0)
    if up_day:
        c[25], hi[25], lo[25] = 100.2, 103.0, 100.0                           # IBS 0.067 on an up day
    else:
        c[25], hi[25], lo[25] = 98.0, 100.0, 97.5                             # IBS 0.2 on a down day
    c[26], hi[26], lo[26] = 100.5, 101.0, 98.0                                # IBS 0.83: the exit
    c[27:], hi[27:], lo[27:] = 100.5, 100.5, 100.5
    v = np.full(n, 1e6)
    v[25] = 1e9                                                               # the entry day's own volume must not count
    return b.fund_arrays(_days(n), c, hi, lo, c, c.copy(), v)


def _nav(day, **assets):
    return [{"ticker": t, "day": day, "assets": a} for t, a in assets.items()]


# ------------------------------------------------------------------------------------------------ the frozen rule

def test_rule_enters_under_030_and_exits_on_the_first_close_above_05():
    #            0    1    2    3    4     5     6    7    8    9    10   11
    f = _fund([0.1, 0.4, 0.5, 0.9, 0.3, 0.29, 0.2, 0.2, 0.2, 0.2, 0.2, 0.9])
    t = b.desk_trades(f, start=0)
    assert [(x["i"], x["j"]) for x in t] == [(0, 3), (5, 10)]                 # 0.5 is not an exit, 0.30 is not an entry
    assert t[0]["hold"] == 3 and t[1]["hold"] == 5                            # the second is forced out at five sessions
    assert t[0]["day"] == f["day"][0] and t[0]["exit_day"] == f["day"][3]


def test_rule_return_is_the_log_of_adjusted_closes_less_the_cost():
    ibs = [0.1, 0.9] + [0.6] * 10
    closes = [100.0 + 10 * x for x in ibs]
    adj = list(closes)
    adj[0] = closes[0] * 0.99                                                # a dividend between entry and exit
    f = _fund(ibs, closes=closes, adj=adj)
    t2, t4 = b.desk_trades(f, cost_bp=2.0, start=0)[0], b.desk_trades(f, cost_bp=4.0, start=0)[0]
    gross = 1e4 * math.log(closes[1] / (0.99 * closes[0]))
    assert t2["gross_bp"] == pytest.approx(gross) and t2["net_bp"] == pytest.approx(gross - 2.0)
    assert t4["net_bp"] == pytest.approx(gross - 4.0)
    assert gross < 1e4 * (closes[1] / (0.99 * closes[0]) - 1)                 # the log return sits below the simple one


def test_rule_reenters_at_a_forced_exit_close_as_the_desk_did():
    f = _fund([0.1, 0.2, 0.2, 0.2, 0.2, 0.2, 0.4, 0.9, 0.6, 0.6, 0.6, 0.6])
    t = b.desk_trades(f, start=0)
    assert [(x["i"], x["j"]) for x in t] == [(0, 5), (5, 7)]
    assert t[0]["exit_day"] == t[1]["day"]                                    # sold and bought again at the same close


def test_rule_skips_flat_bars_the_warm_up_and_the_last_six_bars():
    pattern = [0.1, None, 0.9, 0.6, 0.6, 0.6, 0.1, 0.9, 0.6, 0.6, 0.6, 0.6]   # the weak close at bar 6 is in the tail
    f = _fund(pattern)
    assert [(x["i"], x["j"]) for x in b.desk_trades(f, start=0)] == [(0, 2)]  # a flat bar is neither entry nor exit
    assert b.desk_trades(f) == []                                             # the default scan starts at bar 200
    g = _fund([None] * 200 + pattern)
    assert [(x["i"], x["j"]) for x in b.desk_trades(g)] == [(200, 202)]
    h = _fund([0.1] * 199 + [0.9] + pattern)                                  # weak closes before bar 200 are never entered
    assert [(x["i"], x["j"]) for x in b.desk_trades(h)] == [(200, 202)]


def test_desk_check_cuts_the_bars_at_the_desk_last_day():
    days = _days(200, "2016-01-01") + ["2017-12-29", "2018-01-02", "2018-01-03", "2018-01-04", "2018-01-05", "2018-01-08", "2018-01-09", "2018-01-10",
                                       "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14",
                                       "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23"]
    ibs = [None] * 200 + [0.1, 0.9, 0.1, 0.9, 0.6, 0.6, 0.6, 0.6, 0.1, 0.9, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6]
    f = _fund(ibs)
    f["day"] = days
    assert [x["day"] for x in b.desk_trades(f)] == ["2017-12-29", "2018-01-03", "2026-12-07"]
    chk = b.desk_check({"SPY": f})
    assert chk["here"]["trades_from_split"] == 1 and chk["here"]["entry_days_from_split"] == 1   # 2026-12-07 is in the cut tail
    assert chk["here"]["entry_days_before_split"] == 1 and chk["counts_match"] is False
    assert chk["desk"]["trades_from_split"] == 1270 and chk["desk"]["entry_days_from_split"] == 684 and chk["desk"]["entry_days_before_split"] == 1670


# ------------------------------------------------------------------------------------------------ bars

def _bar(day, avail, t=None, **kw):
    t = t if t is not None else int(dt.datetime.fromisoformat(day + "T14:30:00+00:00").timestamp())
    v = {"t": t, "open": 100.0, "high": 110.0, "low": 100.0, "close": 105.0, "volume": 1000, "adjclose": 105.0}
    v.update(kw)
    return {"observed_at": day + "T14:30:00+00:00", "available_at": avail, "value": v}


def test_last_bar_is_dropped_while_its_stamp_is_in_the_future():
    rows = [_bar("2026-12-21", "2026-12-22T14:30:00+00:00"), _bar("2026-12-17", "2026-12-18T14:30:00+00:00"), _bar("2026-12-18", "2026-12-19T14:30:00+00:00")]
    kept, dropped = b.complete_bars(rows, "2026-12-22T08:20:00+00:00")
    assert [r["observed_at"][:10] for r in kept] == ["2026-12-17", "2026-12-18"] and dropped == ["2026-12-21"]
    kept, dropped = b.complete_bars(rows, "2026-12-22T14:30:00+00:00")        # at the stamp it is no longer in the future
    assert len(kept) == 3 and dropped == []


def test_a_bar_stored_before_its_session_closed_stays_dropped_after_the_stamp_passes():
    rows = [_bar("2026-12-18", "2026-12-19T14:30:00+00:00"), _bar("2026-12-21", "2026-12-22T14:30:00+00:00")]
    late = "2026-12-23T00:00:00+00:00"
    kept, dropped = b.complete_bars(rows, late, stored_at="2026-12-21T14:55:35.060992+00:00")
    assert [r["observed_at"][:10] for r in kept] == ["2026-12-18"] and dropped == ["2026-12-21"]
    kept, _ = b.complete_bars(rows, late, stored_at="2026-12-21T21:00:00+00:00")   # stored at the close: a whole session
    assert len(kept) == 2
    kept, _ = b.complete_bars(rows, late, stored_at="2026-12-21T20:59:59+00:00")
    assert len(kept) == 1


class _Arch:
    def __init__(self, bundles, created="2026-12-19T02:00:00+00:00", absent=()):
        self.bundles, self.created, self.absent = bundles, created, set(absent)

    def get(self, name):
        if name not in self.bundles:
            raise KeyError(name)
        return SimpleNamespace(created_at=self.created)

    def load(self, name):
        if name in self.absent:
            raise FileNotFoundError(f"bundle {name} is not on this machine")
        return iter(self.bundles[name])


def test_load_fund_applies_the_desk_filter_and_falls_back_to_the_close():
    rows = [_bar("2026-12-14", "2026-12-15T14:30:00+00:00"), _bar("2026-12-15", "2026-12-16T14:30:00+00:00", volume=0),
            _bar("2026-12-16", "2026-12-17T14:30:00+00:00", open=None), _bar("2026-12-17", "2026-12-18T14:30:00+00:00", adjclose=None),
            _bar("2026-12-18", "2026-12-19T14:30:00+00:00", adjclose=52.5), _bar("2026-12-21", "2026-12-22T14:30:00+00:00")]
    f = b.load_fund(_Arch({"daily-history-SPY": rows}), "SPY", now="2026-12-22T08:20:00+00:00")
    assert f["day"] == ["2026-12-14", "2026-12-17", "2026-12-18"] and f["dropped"] == ["2026-12-21"]
    assert list(f["adj"]) == [105.0, 105.0, 52.5] and f["ibs"][0] == pytest.approx(0.5)


def test_volume_mean_excludes_the_entry_day_and_volatility_ends_on_it():
    n = 26
    c = np.array([100.0 + i for i in range(n)])
    v = np.full(n, 1e6)
    v[22] = 1e9
    f = b.fund_arrays(_days(n), c, c + 1, c - 1, c, c / 2.0, v)
    assert f["adv20"][22] == pytest.approx(float(np.mean(c[2:22] * 1e6)))     # sessions t-20..t-1, raw close x volume
    assert f["adv20"][23] > 1e9                                              # one session later it is in the window
    assert math.isnan(f["adv20"][19]) and math.isnan(f["vol20"][19])
    r = c[1:] / c[:-1] - 1                                                    # the adjusted series halves every price alike
    assert f["ret"][22] == pytest.approx(r[21]) and f["vol20"][22] == pytest.approx(float(np.std(r[2:22], ddof=1)))


# ------------------------------------------------------------------------------------------------ assets and dose

def test_k_weights_each_fund_by_l_squared_minus_l():
    rows = _nav("2020-01-02", SSO=100.0, UPRO=10.0, SH=5.0, SDS=3.0, SPXU=1.0, QLD=1.0, TQQQ=1.0, PSQ=1.0, QID=1.0, SQQQ=1.0, UWM=7.0, URTY=1.0, RWM=1.0, TWM=1.0, SRTY=1.0)
    k = b.k_table(rows)
    assert k["SPY"]["2020-01-02"] == pytest.approx(100 * 2 + 10 * 6 + 5 * 2 + 3 * 6 + 1 * 12)
    assert k["QQQ"]["2020-01-02"] == pytest.approx(2 + 6 + 2 + 6 + 12) and k["IWM"]["2020-01-02"] == pytest.approx(7 * 2 + 6 + 2 + 6 + 12)


def test_k_ignores_other_tickers_bad_figures_and_never_counts_a_row_twice():
    rows = (_nav("2020-01-02", SSO=100.0, TNA=1e9, SPXL=1e9) + _nav("2020-01-02", SSO=100.0) + _nav("2020-01-03", SSO=None, UPRO=0.0, SH=-5.0, SDS=float("nan"))
            + [{"ticker": "SSO", "assets": 50.0}])
    k = b.k_table(rows)
    assert k["SPY"] == {"2020-01-02": 200.0} and k["QQQ"] == {} and k["IWM"] == {}


def test_dose_reads_assets_at_the_session_before_the_entry_never_the_entry_day():
    f = _entry_fund()
    d = f["day"]
    nav = _nav(d[21], SSO=100.0) + _nav(d[24], SSO=500.0) + _nav(d[25], SSO=5e11) + _nav(d[27], SSO=2000.0)
    rows, skipped = b.dose_rows({"SPY": f}, b.k_table(nav), lo="2000-01-01", shift=3, start=21)
    assert len(rows) == 1 and skipped == {"before_window": 0, "under_20_sessions_of_history": 0, "assets_not_published": 0}
    r = rows[0]
    fall = 1 - 98.0 / 100.0
    assert r["day"] == d[25] and r["k"] == 1000.0 and r["fall"] == pytest.approx(fall) and r["adv"] == pytest.approx(1e8)
    assert r["dose"] == pytest.approx(1000.0 * fall / 1e8)                    # K(t-1) x fall / mean dollar volume of t-20..t-1
    assert r["dose_lag"] == pytest.approx(200.0 * fall / 1e8) and r["dose_lead"] == pytest.approx(4000.0 * fall / 1e8)
    assert r["net_bp"] == pytest.approx(1e4 * math.log(100.5 / 98.0) - 2.0) and r["year"] == 2020 and r["hold"] == 1


def test_assets_published_on_or_after_the_entry_day_do_not_move_the_dose():
    f = _entry_fund()
    d = f["day"]
    base = _nav(d[21], SSO=100.0) + _nav(d[24], SSO=500.0) + _nav(d[33], SSO=1.0)
    a, _ = b.dose_rows({"SPY": f}, b.k_table(base), lo="2000-01-01", shift=3, start=21)
    later = base + _nav(d[25], SSO=9e9, UPRO=9e9) + _nav(d[26], SSO=7e9) + _nav(d[27], SSO=3e9)
    c, _ = b.dose_rows({"SPY": f}, b.k_table(later), lo="2000-01-01", shift=3, start=21)
    assert c[0]["dose"] == a[0]["dose"] and c[0]["dose_lag"] == a[0]["dose_lag"] and c[0]["k"] == 1000.0
    assert a[0]["dose_lead"] == 0.0 and c[0]["dose_lead"] > 0                 # only the later-K placebo may read the future


def test_a_non_down_entry_has_dose_zero_and_stays_in_the_sample():
    f = _entry_fund(up_day=True)
    d = f["day"]
    rows, _ = b.dose_rows({"SPY": f}, b.k_table(_nav(d[24], SSO=500.0) + _nav(d[33], SSO=500.0)), lo="2000-01-01", shift=3, start=21)
    assert len(rows) == 1 and rows[0]["fall"] == 0.0 and rows[0]["dose"] == 0.0 and rows[0]["day_ret"] > 0


def test_entries_left_out_before_the_window_without_history_and_without_published_assets():
    f = _entry_fund()
    d = f["day"]
    nav = _nav(d[24], SSO=500.0) + _nav(d[33], SSO=500.0)
    rows, skipped = b.dose_rows({"SPY": f}, b.k_table(nav), lo=d[26], shift=3, start=21)
    assert rows == [] and skipped["before_window"] == 1
    g = _fund([0.1, 0.9] + [0.6] * 30)                                        # an entry at bar 0: no 20 sessions behind it
    rows, skipped = b.dose_rows({"SPY": g}, b.k_table(_nav(g["day"][31], SSO=1.0)), lo="2000-01-01", shift=3, start=0)
    assert rows == [] and skipped["under_20_sessions_of_history"] == 1
    rows, skipped = b.dose_rows({"SPY": f}, b.k_table(_nav(d[23], SSO=500.0)), lo="2000-01-01", shift=3, start=21)
    assert rows == [] and skipped["assets_not_published"] == 1                # the record ends before t-1
    rows, skipped = b.dose_rows({"SPY": f}, {}, lo="2000-01-01", shift=3, start=21)
    assert rows == [] and skipped["assets_not_published"] == 1                # no file for the index at all


def test_placebo_k_is_none_off_the_record_and_zero_before_the_first_fund():
    f = _entry_fund()
    d = f["day"]
    rows, _ = b.dose_rows({"SPY": f}, b.k_table(_nav(d[24], SSO=500.0) + _nav(d[26], SSO=500.0)), lo="2000-01-01", shift=3, start=21)
    assert rows[0]["dose_lead"] is None and rows[0]["dose_lag"] == 0.0        # day 27 is past the last assets; day 21 had no fund
    rows, _ = b.dose_rows({"SPY": f}, b.k_table(_nav(d[24], SSO=500.0) + _nav(d[33], SSO=500.0)), lo="2000-01-01", shift=30, start=21)
    assert rows[0]["dose_lag"] is None and rows[0]["dose_lead"] is None       # 30 sessions either way leaves the price record


def test_an_index_with_no_fund_yet_keeps_its_entries_at_dose_zero():
    f = _entry_fund()
    d = f["day"]
    k = b.k_table(_nav(d[26], UWM=10.0) + _nav(d[33], UWM=10.0))              # the first Russell fund starts after t-1
    rows, _ = b.dose_rows({"IWM": f}, k, lo="2000-01-01", shift=3, start=21)
    assert len(rows) == 1 and rows[0]["k"] == 0.0 and rows[0]["dose"] == 0.0 and rows[0]["fall"] > 0


# ------------------------------------------------------------------------------------------------ the regression

def test_t_tail_matches_closed_forms():
    assert b.t_sf(0.0, 7) == pytest.approx(0.5)
    assert b.t_sf(1.0, 1) == pytest.approx(0.25) and b.t_sf(-1.0, 1) == pytest.approx(0.75)          # Cauchy
    assert b.t_sf(math.sqrt(2), 2) == pytest.approx(0.5 - math.sqrt(2) / 4)                          # 0.5 - t / (2 sqrt(2 + t^2))
    assert b.t_sf(2.2281388519649385, 10) == pytest.approx(0.025, abs=1e-9)
    assert b.t_sf(2.3263478740408408, 1e7) == pytest.approx(0.01, abs=1e-6)
    assert b.t_sf(2.33, 2000) > 0.5 * math.erfc(2.33 / math.sqrt(2))                                 # heavier tail than the normal
    assert b.t_sf(40.0, 500) < 1e-100 and math.isnan(b.t_sf(float("nan"), 5))


def _sandwich(y, x, Z, groups):
    """The whole cluster-robust sandwich, written out, for the coefficient on x."""
    X = np.column_stack([x, Z])
    n, k = X.shape
    beta = np.linalg.solve(X.T @ X, X.T @ y)
    e = y - X @ beta
    labels = sorted(set(groups))
    meat = np.zeros((k, k))
    for g in labels:
        m = np.array([h == g for h in groups])
        s = X[m].T @ e[m]
        meat += np.outer(s, s)
    bread = np.linalg.inv(X.T @ X)
    G = len(labels)
    V = bread @ meat @ bread * (G / (G - 1)) * ((n - 1) / (n - k))
    r = x - Z @ np.linalg.lstsq(Z, x, rcond=None)[0]
    return beta[0], math.sqrt(V[0, 0]), float(((x - x.mean()) ** 2).sum() / (r @ r))


def _panel(seed=1, dates=120, per=3, slope=2.0):
    rng = np.random.default_rng(seed)
    n = dates * per
    groups = [f"d{i // per:04d}" for i in range(n)]
    z1, z2 = rng.normal(size=n), rng.normal(size=n)
    x = 0.6 * z1 + rng.normal(size=n)
    shock = np.repeat(rng.normal(size=dates), per)
    y = slope * x + 1.5 * z1 - 0.7 * z2 + 2.0 * shock + rng.normal(size=n)
    return y, x, np.column_stack([np.ones(n), z1, z2]), groups


def test_clustered_slope_equals_the_written_out_sandwich():
    y, x, Z, groups = _panel()
    r = b.clustered_slope(y, x, Z, groups)
    beta, se, vif = _sandwich(y, x, Z, groups)
    assert r["slope"] == pytest.approx(beta, rel=1e-10) and r["se"] == pytest.approx(se, rel=1e-9) and r["vif"] == pytest.approx(vif, rel=1e-10)
    assert r["n"] == 360 and r["n_dates"] == 120 and r["k"] == 4
    assert r["t"] == pytest.approx(beta / se, rel=1e-9) and r["p_one_sided"] == pytest.approx(b.t_sf(beta / se, 119))
    sxx = float(((x - x.mean()) ** 2).sum()) / r["vif"]
    assert float(r["tilt"].sum()) / sxx == pytest.approx(beta, rel=1e-9) and len(r["tilt"]) == 120   # the tilt's total P&L is the slope


def test_clustering_by_date_is_wider_than_treating_fund_days_as_independent():
    y, x, Z, groups = _panel()
    by_date = b.clustered_slope(y, x, Z, groups)
    alone = b.clustered_slope(y, x, Z, list(range(len(y))))
    assert by_date["slope"] == pytest.approx(alone["slope"])
    twice = b.clustered_slope(np.tile(y, 2), np.tile(x, 2), np.vstack([Z, Z]), groups + groups)       # the same days counted twice
    n, k = len(y), 4
    assert twice["slope"] == pytest.approx(by_date["slope"])
    assert twice["se"] == pytest.approx(by_date["se"] * math.sqrt(((2 * n - 1) / (2 * n - k)) / ((n - 1) / (n - k))), rel=1e-9)


def test_clustered_slope_handles_idle_and_repeated_controls_and_a_collinear_dose():
    y, x, Z, groups = _panel()
    base = b.clustered_slope(y, x, Z, groups)
    padded = b.clustered_slope(y, x, np.column_stack([Z, np.zeros(len(y)), Z[:, 1]]), groups)        # an empty and a repeated column
    assert padded["slope"] == pytest.approx(base["slope"]) and padded["se"] == pytest.approx(base["se"]) and padded["k"] == 4
    stuck = b.clustered_slope(y, Z[:, 1] * 3.0, Z, groups)                                           # the dose is one of the controls
    assert stuck["slope"] is None and stuck["vif"] == float("inf") and stuck["p_one_sided"] is None
    flat = b.clustered_slope(y, np.ones(len(y)), Z, groups)
    assert flat["slope"] is None and flat["vif"] is None


def test_controls_are_the_registered_set_with_one_fall_slope_a_fund_and_a_year():
    rows = [{"sym": s, "day": f"{y}-03-0{k + 1}", "year": y, "day_ret": -0.01 * (k + 1), "fall": 0.01 * (k + 1), "vol20": 0.02}
            for y in (2009, 2010, 2012) for s in ("SPY", "QQQ", "IWM") for k in range(2)]
    names, Z = b.controls(rows)
    assert names == ["const", "day_ret", "fall", "vol20", "year_trend", "fund_QQQ", "fall_x_QQQ", "fund_SPY", "fall_x_SPY", "fall_x_2010", "fall_x_2012"]
    col = dict(zip(names, Z.T, strict=True))
    year = np.array([r["year"] for r in rows])
    fall = np.array([100 * r["fall"] for r in rows])
    assert list(col["year_trend"]) == list(year - 2009.0) and np.allclose(col["fall"], fall)
    assert np.allclose(col["fall_x_2012"], np.where(year == 2012, fall, 0.0)) and np.allclose(col["fall_x_2010"], np.where(year == 2010, fall, 0.0))
    assert np.allclose(col["fall_x_QQQ"], [100 * r["fall"] if r["sym"] == "QQQ" else 0.0 for r in rows])
    assert np.allclose(col["fund_SPY"], [1.0 if r["sym"] == "SPY" else 0.0 for r in rows]) and np.allclose(col["day_ret"], -fall)


def _entries(seed=0, dates=760, effect=3000.0, stale=0.0, lead_missing=60):
    """Three funds a date, 2008 to 2023. K over volume varies entry by entry; the return loads on the real dose
    (`effect`) and on a second, unrelated K over volume that the placebo columns carry (`stale`)."""
    rng = np.random.default_rng(seed)
    start = dt.date(2008, 1, 2)
    rows = []
    for i in range(dates):
        day = (start + dt.timedelta(days=int(i * 7.5))).isoformat()
        shock = rng.normal(0, 60)
        for j, sym in enumerate(("SPY", "QQQ", "IWM")):
            ret = rng.normal(0.0, 0.012) - 0.009                              # three entries in four on a down day
            fall = max(-ret, 0.0)
            ratio = (1.0 + j) * (1.0 + 0.1 * (int(day[:4]) - 2008)) * math.exp(rng.normal(0, 0.6))
            other = 2.0 * math.exp(rng.normal(0, 0.6))
            dose, fake = ratio * fall, other * fall
            net = 20.0 + effect * dose + stale * fake + 400.0 * fall + shock + rng.normal(0, 90)
            rows.append({"sym": sym, "day": day, "year": int(day[:4]), "net_bp": net, "day_ret": ret, "fall": fall, "vol20": 0.01 + 0.002 * rng.random(),
                         "adv": 1.0, "k": ratio, "dose": dose, "dose_lag": fake, "dose_lead": None if i >= dates - lead_missing else fake})
    return rows


def test_family_supports_a_planted_dose_effect_and_counts_its_arms():
    rows = _entries()
    fam = b.dose_family(rows)
    assert fam["entries"] == 2280 and fam["entry_dates"] == 760 and fam["by_fund"] == {"IWM": 760, "QQQ": 760, "SPY": 760}
    assert fam["positive_dose_entries"] == fam["down_entries"] == sum(1 for r in rows if r["day_ret"] < 0) >= 1500
    m = fam["primary"]
    assert m["slope_bp_per_sd"] > 0 and m["p_one_sided"] < 0.01 and 1.0 < m["vif"] < 10.0
    assert m["slope_bp_per_1pct_of_volume"] == pytest.approx(m["slope_bp_per_sd"] / m["dose_sd"] * 0.01)
    assert 20.0 < m["slope_bp_per_1pct_of_volume"] < 40.0                     # planted at 3000 bp per unit, 30 bp per 1%
    assert all(v is True for v in fam["criteria"].values())
    lag, lead = fam["placebo"]["k_250_sessions_earlier"], fam["placebo"]["k_250_sessions_later"]
    assert lag["real_same_entries"] == m and lag["placebo"]["n"] == 2280      # same entries: the real slope is the main one
    assert lead["placebo"]["n"] == 2100 and lead["real_same_entries"]["n"] == 2100 and lead["real_same_entries"] != m
    assert fam["arms_fitted"] == 7 and fam["dsr_trials"] == 1179 + 10 + 7 and 0.0 <= fam["dsr_of_dose_tilt"] <= 1.0
    assert b.dose_family(rows, family_n=1)["dsr_of_dose_tilt"] > fam["dsr_of_dose_tilt"]             # more trials, lower DSR
    assert fam["2006_2015"]["n"] + fam["2016_2026"]["n"] == 2280 and fam["without_qqq"]["n"] == 1520
    assert b.decide(fam) == ("supported", "every registered criterion passes")
    assert json.dumps(b._out(fam, fam["entries"], "supported", "x")[0], allow_nan=False)


def test_a_double_cost_leaves_the_slope_alone_and_moves_the_mean_by_two_bp():
    fam = b.dose_family(_entries())
    assert fam["slope_at_4bp_bp_per_sd"] == pytest.approx(fam["primary"]["slope_bp_per_sd"], rel=1e-9)
    assert fam["mean_net_bp"]["at_4bp"] == pytest.approx(fam["mean_net_bp"]["at_2bp"] - 2.0)


def test_the_slope_per_standard_deviation_does_not_depend_on_the_dose_unit():
    rows = _entries(dates=300)
    a, c = b.fit(rows), b.fit([dict(r, dose=r["dose"] * 1000.0) for r in rows])
    assert c["slope_bp_per_sd"] == pytest.approx(a["slope_bp_per_sd"], rel=1e-9) and c["t"] == pytest.approx(a["t"], rel=1e-9)
    assert c["dose_sd"] == pytest.approx(1000.0 * a["dose_sd"]) and c["vif"] == pytest.approx(a["vif"], rel=1e-9)


def test_family_does_not_support_when_nothing_is_planted():
    fam = b.dose_family(_entries(seed=3, effect=0.0))
    assert fam["criteria"]["slope_positive_p_below_0.01"] is False and b.decide(fam)[0] == "not_supported"


def test_a_slope_that_does_not_fall_under_the_placebo_is_not_supported():
    fam = b.dose_family(_entries(seed=5, effect=3000.0, stale=9000.0))
    assert fam["criteria"]["slope_positive_p_below_0.01"] is True
    lag, lead = fam["placebo"]["k_250_sessions_earlier"], fam["placebo"]["k_250_sessions_later"]
    assert lag["falls"] is False and lead["falls"] is False and fam["criteria"]["placebo_slope_falls"] is False
    verdict, why = b.decide(fam)
    assert verdict == "not_supported" and "placebo" in why


def test_fit_reports_no_slope_when_the_dose_does_not_vary():
    rows = [dict(r, dose=0.0) for r in _entries(dates=40)]
    r = b.fit(rows)
    assert r["slope_bp_per_sd"] is None and r["n"] == 120 and b._positive(r) is None
    assert b.fit([])["n"] == 0


# ------------------------------------------------------------------------------------------------ the verdict

def _fam(n=1500, slope=5.0, p=0.0099, vif=10.0, **crit):
    c = {"slope_positive_p_below_0.01": b._clears_bar({"slope_bp_per_sd": slope, "p_one_sided": p}), "positive_2006_2015": True,
         "positive_2016_2026": True, "positive_without_qqq": True, "placebo_slope_falls": True}
    c.update(crit)
    return {"entries": n, "primary": {"slope_bp_per_sd": slope, "p_one_sided": p, "vif": vif}, "criteria": c}


def test_verdict_at_the_edges_of_the_bar():
    assert b.decide(_fam())[0] == "supported"                                 # 1500 entries, p 0.0099, inflation exactly 10
    assert b.decide(_fam(p=0.01))[0] == "not_supported"                       # p must be below 0.01
    assert b.decide(_fam(p=0.010001))[0] == "not_supported"
    assert b.decide(_fam(slope=0.0, p=0.001))[0] == "not_supported" and b.decide(_fam(slope=-1.0, p=0.001))[0] == "not_supported"
    v, why = b.decide(_fam(n=1499, p=1e-9))
    assert v == "inconclusive" and "1499 entries < min_n 1500" in why
    short = dict(_fam(n=1800, p=1e-9), positive_dose_entries=1499)            # enough entries, too few that carry a dose
    v, why = b.decide(short)
    assert v == "inconclusive" and "1499 entries with a dose above zero < min_n 1500" in why
    assert b.decide(dict(short, positive_dose_entries=1500))[0] == "supported"
    v, why = b.decide(_fam(vif=10.000001, p=1e-9))
    assert v == "inconclusive" and "not judged" in why                        # above 10: reported, never judged
    assert b.decide(_fam(vif=10.000001, p=0.9))[0] == "inconclusive"          # nor judged against


def test_every_named_condition_is_needed():
    for key in ("positive_2006_2015", "positive_2016_2026", "positive_without_qqq", "placebo_slope_falls"):
        assert b.decide(_fam(**{key: False}))[0] == "not_supported"
        v, why = b.decide(_fam(**{key: None}))
        assert v == "inconclusive" and why.startswith("undecided")
    assert b.decide(_fam(positive_2006_2015=None, positive_without_qqq=False))[0] == "not_supported"   # a failure outranks an open item


def test_sign_helpers_at_zero_and_above_the_inflation_stop():
    assert b._positive({"slope_bp_per_sd": 0.0, "vif": 2.0}) is False and b._positive({"slope_bp_per_sd": 1e-9, "vif": 2.0}) is True
    assert b._positive({"slope_bp_per_sd": 3.0, "vif": 10.0}) is True and b._positive({"slope_bp_per_sd": 3.0, "vif": 10.5}) is None
    assert b._positive({"slope_bp_per_sd": None, "vif": 2.0}) is None and b._clears_bar({"slope_bp_per_sd": None, "p_one_sided": None}) is None
    assert b._clears_bar({"slope_bp_per_sd": 2.0, "p_one_sided": 0.00999}) is True and b._clears_bar({"slope_bp_per_sd": 2.0, "p_one_sided": 0.01}) is False


def test_placebo_needs_both_directions():
    rows = _entries(seed=5, effect=3000.0, stale=9000.0)
    rng = np.random.default_rng(11)
    for r in rows:                                                            # the later-K placebo becomes a K the return never saw
        r["dose_lead"] = None if r["dose_lead"] is None else r["fall"] * 2.0 * math.exp(rng.normal(0, 0.6))
    fam = b.dose_family(rows)
    lag, lead = fam["placebo"]["k_250_sessions_earlier"], fam["placebo"]["k_250_sessions_later"]
    assert lag["falls"] is False and lead["falls"] is True and fam["criteria"]["placebo_slope_falls"] is None
    assert all(v is True for k, v in fam["criteria"].items() if k != "placebo_slope_falls")
    verdict, why = b.decide(fam)
    assert verdict == "inconclusive" and why == "undecided: fall in the slope under the placebo, both ways"


def test_a_placebo_dose_that_is_only_the_fall_cannot_be_estimated_and_decides_nothing():
    rows = _entries(seed=5)
    for r in rows:
        r["dose_lag"] = r["fall"] * 2.0                                       # K over volume constant: the dose is the fall itself
    fam = b.dose_family(rows)
    lag = fam["placebo"]["k_250_sessions_earlier"]
    assert lag["placebo"]["slope_bp_per_sd"] is None and lag["placebo"]["vif"] == float("inf") and lag["falls"] is None
    assert fam["criteria"]["placebo_slope_falls"] is None and b.decide(fam)[0] == "inconclusive"


def test_a_placebo_slope_equal_to_the_real_one_has_not_fallen():
    rows = _entries(seed=5)
    for r in rows:                                                            # the placebo dose is the real dose: a tie
        r["dose_lag"] = r["dose"]
        r["dose_lead"] = None if r["dose_lead"] is None else r["dose"]
    fam = b.dose_family(rows)
    lag, lead = fam["placebo"]["k_250_sessions_earlier"], fam["placebo"]["k_250_sessions_later"]
    assert lag["placebo"]["slope_bp_per_sd"] == lag["real_same_entries"]["slope_bp_per_sd"]
    assert lead["placebo"]["slope_bp_per_sd"] == lead["real_same_entries"]["slope_bp_per_sd"]
    assert lag["falls"] is False and lead["falls"] is False and fam["criteria"]["placebo_slope_falls"] is False
    assert b.decide(fam)[0] == "not_supported"


def test_the_one_sided_p_uses_the_number_of_dates_less_one_not_the_number_of_entries():
    y, x, Z, groups = _panel(seed=4, dates=8, per=30, slope=0.25)             # 240 entries on 8 dates
    r = b.clustered_slope(y, x, Z, groups)
    assert r["n"] == 240 and r["n_dates"] == 8 and 1.0 < r["t"] < 6.0
    assert r["p_one_sided"] == pytest.approx(b.t_sf(r["t"], 7), rel=1e-12)
    assert r["p_one_sided"] > 1.2 * b.t_sf(r["t"], 239)                       # seven degrees of freedom: a heavier tail


def test_the_arm_without_qqq_drops_qqq_and_no_other_fund():
    rows = [r for i, r in enumerate(_entries()) if not (r["sym"] == "SPY" and i % 2) and not (r["sym"] == "IWM" and i % 5 == 0)]
    count = {s: sum(1 for r in rows if r["sym"] == s) for s in ("SPY", "QQQ", "IWM")}
    assert len(set(count.values())) == 3                                      # three different counts: the wrong fund shows
    fam = b.dose_family(rows)
    assert fam["without_qqq"]["n"] == count["SPY"] + count["IWM"]
    assert fam["without_qqq"] == b._public(b.fit([r for r in rows if r["sym"] != "QQQ"]))
    assert fam["without_qqq"] != b._public(b.fit([r for r in rows if r["sym"] != "SPY"]))


# ------------------------------------------------------------------------------------------------ the harness

def _walk(seed, n=520, first="2015-01-01"):
    rng = np.random.default_rng(seed)
    days = _days(n, first)
    out, px = [], 100.0
    for d in days:
        o = px
        c = o * math.exp(rng.normal(0, 0.012))
        hi, lo = max(o, c) * (1 + abs(rng.normal(0, 0.004))), min(o, c) * (1 - abs(rng.normal(0, 0.004)))
        out.append(_bar(d, d + "T23:00:00+00:00", open=o, high=hi, low=lo, close=c, adjclose=c, volume=int(1e6 * (1 + rng.random()))))
        px = c
    return out


def _fake_archive(**kw):
    bars = {f"daily-history-{s}": _walk(k) for k, s in enumerate(b.FUNDS)}
    days = [r["observed_at"][:10] for r in bars["daily-history-SPY"]]
    nav = [{"source": "proshares", "kind": "nav", "key": tk, "value": {"ticker": tk, "day": d, "assets": 1e8 * (1 + i % 7)}}
           for m in b.LEVERAGE.values() for tk in m for i, d in enumerate(days)]
    return _Arch({**bars, b.NAV_BUNDLE: nav}, created="2030-01-01T00:00:00+00:00", **kw)


def test_harness_names_a_missing_bundle():
    a = _fake_archive()
    del a.bundles[b.NAV_BUNDLE]
    stat, n, verdict, reason = b.b20_weak_close_letf_dose(a)
    assert n == 0 and verdict == "inconclusive" and stat == {"missing": [b.NAV_BUNDLE]} and "not archived" in reason and "(rule 9)" in reason


def test_harness_says_when_the_local_only_bundle_is_not_on_this_machine():
    stat, n, verdict, reason = b.b20_weak_close_letf_dose(_fake_archive(absent=[b.NAV_BUNDLE]))
    assert n == 0 and verdict == "inconclusive" and "on this machine" in reason and stat == {"missing": [b.NAV_BUNDLE]}


def test_harness_runs_end_to_end_and_stops_under_min_n():
    stat, n, verdict, reason = b.b20_weak_close_letf_dose(_fake_archive())
    assert 20 < n < 1500 and n == stat["entries"] and verdict == "inconclusive" and f"{n} entries < min_n 1500" in reason
    assert stat["skipped"]["before_window"] == 0 and stat["primary"]["n"] == n and stat["arms_fitted"] >= 6
    assert set(stat["criteria"]) == set(b.LABELS) and stat["choices"] == b.CHOICES and stat["not_done"] == b.NOT_DONE
    assert stat["desk_check"]["desk"]["trades_from_split"] == 1270 and stat["desk_check"]["counts_match"] is False
    assert "15:30 read" in reason and "ProShares funds only" in reason and "Desk check" in reason
    assert "\u2014" not in reason and "\u2013" not in reason
    json.dumps(stat, allow_nan=False)


def test_module_contract_and_no_long_dashes():
    assert set(b.HARNESSES) == {"b20_weak_close_letf_dose"} and b.THEORY_MAP == {"T-985": "b20_weak_close_letf_dose"}
    assert b.BUNDLES == {"b20_weak_close_letf_dose": ["daily-history-SPY", "daily-history-QQQ", "daily-history-IWM", "proshares-nav-history-2026-12-22"]}
    assert (b.IBS_IN, b.IBS_OUT, b.MAX_HOLD, b.DESK_START, b.DESK_TAIL) == (0.30, 0.5, 5, 200, 6)
    assert (b.LO, b.SPLIT, b.MIN_N, b.P_BAR, b.VIF_STOP, b.SHIFT, b.FAMILY_N) == ("2006-07-01", "2016-01-01", 1500, 0.01, 10.0, 250, 1179)
    assert b.LANE_ARMS_BEFORE == 10
    src = open(b.__file__, encoding="utf-8").read()
    assert "\u2014" not in src and "\u2013" not in src
    assert sorted(tk for m in b.LEVERAGE.values() for tk in m) == sorted("SSO UPRO SDS SH SPXU QLD TQQQ PSQ QID SQQQ UWM URTY RWM TWM SRTY".split())
