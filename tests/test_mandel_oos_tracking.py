"""Synthetic tests for mandel.experiments.oos_tracking: the window split, the point-in-time property of every series
builder, the rough gauge, the sleeve replay's accounting and its two periods, the completed-bar view and the CLI command.
No network, no real archive."""

from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from mandel.experiments import batch4_ohlc as OHLC
from mandel.experiments import batch6c_cal as CAL
from mandel.experiments import oos_tracking as M
from mandel.experiments.oos_tracking import Obs

UTC = timezone.utc
NY = ZoneInfo("America/New_York")


# ------------------------------------------------------------------------------------------------ fixtures --

def sessions(first: str, last: str) -> list:
    d, end, out = date.fromisoformat(first), date.fromisoformat(last), []
    while d <= end:
        if CAL.is_nyse_session(d):
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def calendar_days(first: str, last: str) -> list:
    d, end, out = date.fromisoformat(first), date.fromisoformat(last), []
    while d <= end:
        out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def make_bars(days: list, seed: int = 0, vol: float = 0.012, start: float = 100.0) -> OHLC.Bars:
    rng = np.random.default_rng(seed)
    n = len(days)
    close = start * np.exp(np.cumsum(rng.normal(0.0003, vol, n)))
    prev = np.concatenate([[start], close[:-1]])
    open_ = prev * np.exp(rng.normal(0, vol / 3, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, vol / 2, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, vol / 2, n)))
    return OHLC.Bars(list(days), open_, high, low, close, close.copy())


def bump(bars: OHLC.Bars, after: str, factor: float = 1.37) -> OHLC.Bars:
    """The same bars with every price after ``after`` multiplied (a different future)."""
    m = np.array([d > after for d in bars.days])
    f = np.where(m, factor * (1 + 0.01 * np.arange(len(m)) % 7), 1.0)
    return OHLC.Bars(list(bars.days), bars.open * f, bars.high * f, bars.low * f, bars.close * f, bars.adj * f)


def series(days: list, seed: int, level: float = 20.0, vol: float = 0.05) -> dict:
    rng = np.random.default_rng(seed)
    return dict(zip(days, level * np.exp(np.cumsum(rng.normal(0, vol, len(days))) - 0.0)))


def bump_dict(d: dict, after: str, factor: float = 1.61) -> dict:
    return {k: (v * factor if k > after else v) for k, v in d.items()}


def cut_dict(d: dict, through: str) -> dict:
    return {k: v for k, v in d.items() if k <= through}


def assert_causal(a: dict, b: dict, through: str) -> None:
    """``a`` and ``b`` were built from inputs that agree up to ``through`` and differ after it. Every observation
    decided on or before ``through`` must exist in both with the same days (the signal never read the future), and its
    value must be identical when its outcome is on or before ``through``."""
    for key in ("obs", "base"):
        xa, xb = a.get(key), b.get(key)
        assert (xa is None) == (xb is None)
        if xa is None:
            continue
        ka = {(o.decision, o.outcome): o.value for o in xa if o.decision <= through}
        kb = {(o.decision, o.outcome): o.value for o in xb if o.decision <= through}
        assert set(ka) == set(kb), f"{key}: a decision on or before {through} depends on later data"
        done = [k for k in ka if k[1] <= through]
        assert done, f"{key}: the fixture has no completed observation before {through}"
        for k in done:
            assert ka[k] == pytest.approx(kb[k], rel=1e-12, abs=1e-12), (key, k)


DAYS = sessions("2025-06-02", "2026-12-09")
CUT = "2026-10-30"


# ---------------------------------------------------------------------------------------------- window split --

def test_split_never_puts_a_window_end_day_out_of_sample():
    we = "2026-09-30"
    obs = [Obs("2026-09-29", "2026-09-30", 1.0),      # completes on the window's last day: in sample
           Obs("2026-09-30", "2026-09-30", 4.0),      # decided and completed that day: in sample
           Obs("2026-09-30", "2026-10-01", 2.0),      # decided at the last in-sample close, completes after: out of sample
           Obs("2026-09-10", "2026-10-09", 3.0),      # a forward window that overlaps in-sample returns: neither
           Obs("2026-10-05", "2026-10-06", 5.0)]
    ins, oos, strad = M.split_window(obs, we)
    assert [o.value for o in ins] == [1.0, 4.0]
    assert [o.value for o in oos] == [2.0, 5.0]
    assert [o.value for o in strad] == [3.0]
    assert all(o.outcome > we and o.decision >= we for o in oos)
    assert not any(o.outcome <= we for o in oos + strad)
    assert len(ins) + len(oos) + len(strad) == len(obs)


def test_split_is_a_partition_on_random_observations():
    rng = np.random.default_rng(3)
    days = calendar_days("2026-08-01", "2026-12-09")
    obs = []
    for _ in range(400):
        i = int(rng.integers(0, len(days) - 1))
        j = min(len(days) - 1, i + int(rng.integers(0, 35)))
        obs.append(Obs(days[i], days[j], float(rng.normal())))
    for we in ("2026-09-30", "2026-10-13", "2026-10-14", "2026-12-09", "2026-07-01"):
        ins, oos, strad = M.split_window(obs, we)
        assert len(ins) + len(oos) + len(strad) == len(obs)
        assert all(o.outcome <= we for o in ins)
        assert all(o.outcome > we and o.decision >= we for o in oos)
        assert all(o.decision < we < o.outcome for o in strad)


def test_split_on_a_one_day_rule_matches_the_harness_date_filter():
    """T-549's harness keeps the nights whose open is on or before the end date; the night decided at that day's close is
    the first out-of-sample one."""
    bars = make_bars(DAYS, 1)
    obs = M.overnight_obs(bars, DAYS[0])["obs"]
    we = "2026-09-30"
    ins, oos, strad = M.split_window(obs, we)
    assert not strad
    assert ins[-1].outcome == we and oos[0].decision == we
    x = M.B7.night_day(bars, DAYS[0], we)
    assert len(ins) == x["ds"].size
    assert np.mean([o.value for o in ins]) == pytest.approx((x["night"].mean() - 2e-4) * 1e4)


def test_overlapping_windows_straddling_the_end_are_in_neither_sample():
    idx, px = series(DAYS, 5), dict(zip(DAYS, make_bars(DAYS, 6).close))
    obs = M.vrp_obs(idx, px, 21, 252)["obs"]
    we = DAYS[-60]
    ins, oos, strad = M.split_window(obs, we)
    assert len(strad) == 20                                   # the 20 entries decided inside the last in-sample window
    assert ins[-1].outcome == we and oos[0].decision == we
    assert M.distinct_holds(oos) == 2 and len(oos) == 39      # 59 sessions after the window: 39 daily entries, two holds


# ---------------------------------------------------------------------------------------------------- gauge --

def test_z_is_none_without_out_of_sample_observations():
    obs = [Obs(f"2026-09-{d:02d}", f"2026-09-{d + 1:02d}", float(d)) for d in range(1, 20)]
    s = M.summarise(obs, "2026-09-30")
    assert s["oos_n"] == 0 and s["z"] is None and s["z_entries"] is None
    assert s["oos_mean"] is None and s["oos_sum"] is None and s["oos_worst"] is None and s["oos_hit_share"] is None
    assert "n = 0" in s["note"]
    assert M.gauge_z(1.0, 0.0, 2.0, 0) is None
    assert M.gauge_z(1.0, 0.0, 0.0, 5) is None and M.gauge_z(1.0, 0.0, None, 5) is None


def test_summary_numbers_on_a_hand_example():
    ins = [Obs("2026-09-01", "2026-09-02", v) for v in (1.0, 3.0, 5.0, 7.0)]                    # mean 4, sd sqrt(20/3)
    oos = [Obs("2026-10-01", "2026-10-02", 10.0), Obs("2026-10-02", "2026-10-05", -2.0), Obs("2026-10-05", "2026-10-06", 4.0)]
    base = [Obs("2026-09-03", "2026-09-04", 1.0), Obs("2026-09-04", "2026-09-08", 2.0), Obs("2026-10-06", "2026-10-07", 1.0)]
    s = M.summarise(ins + oos, "2026-09-30", base, expect=1, stat="diff", diff_adjust=0.5)
    sd = math.sqrt(20 / 3)
    assert (s["is_n"], s["oos_n"]) == (4, 3)
    assert s["is_mean"] == pytest.approx(4.0) and s["is_sd"] == pytest.approx(sd)
    assert s["oos_mean"] == pytest.approx(4.0) and s["oos_sum"] == pytest.approx(12.0)
    assert s["z"] == pytest.approx(0.0)
    assert s["oos_hit_share"] == pytest.approx(2 / 3)
    assert s["oos_worst"] == {"decision": "2026-10-02", "outcome": "2026-10-05", "value": -2.0}
    assert (s["oos_first"], s["oos_last"]) == ("2026-10-02", "2026-10-06")
    assert s["is_diff"] == pytest.approx(4.0 - 1.5 + 0.5) and s["oos_diff"] == pytest.approx(4.0 - 1.0 + 0.5)
    assert s["note"].startswith("too few to read")
    neg = M.summarise(ins + oos, "2026-09-30", expect=-1)
    assert neg["oos_hit_share"] == pytest.approx(1 / 3) and neg["oos_worst"]["value"] == 10.0
    assert M.summarise([Obs("2026-10-01", "2026-10-02", 2.0)] + ins, "2026-09-30")["z"] == pytest.approx((2.0 - 4.0) / sd)
    ratio = M.summarise(ins + oos, "2026-09-30", base, stat="ratio")
    assert ratio["is_ratio"] == pytest.approx(4.0 / 1.5) and ratio["oos_ratio"] == pytest.approx(4.0) and ratio["oos_hit_share"] is None


def test_notes_carry_n_and_never_a_verdict():
    many = [Obs(d, e, 1.0) for d, e in zip(DAYS[-40:-1], DAYS[-39:])]
    s = M.summarise(many, DAYS[-41])
    assert s["oos_n"] == 39 and "n = 39" in s["note"] and "cannot confirm or refute" in s["note"]
    idx, px = series(DAYS, 5), dict(zip(DAYS, make_bars(DAYS, 6).close))
    v = M.summarise(M.vrp_obs(idx, px, 21, 252)["obs"], DAYS[-60])
    assert v["oos_n"] == 39 and v["oos_distinct_holds"] == 2 and v["note"].startswith("too few to read")
    assert "2 distinct holds" in v["note"] and v["z_entries"] is not None
    assert abs(v["z"]) < abs(v["z_entries"])                   # the row's z is on the distinct holds, the smaller of the two
    for note in (s["note"], v["note"], M._note(0, 0, 2), M._note(5, 5)):
        assert "n = " in note
        assert not any(w in note.lower().split() for w in ("pass", "fail", "passes", "fails", "supported", "refuted"))


def test_distinct_holds_counts_non_overlapping_windows():
    one_day = [Obs(d, e, 0.0) for d, e in zip(DAYS[:10], DAYS[1:11])]
    assert M.distinct_holds(one_day) == 10
    overlapping = [Obs(DAYS[i], DAYS[i + 21], 0.0) for i in range(30)]
    assert M.distinct_holds(overlapping) == 2
    assert M.distinct_holds([]) == 0


# ------------------------------------------------------------------ signals use only data known at the decision --

def test_bar_rules_do_not_read_the_future():
    bars = make_bars(DAYS, 11)
    other = bump(bars, CUT)
    assert_causal(M.overnight_obs(bars, DAYS[0]), M.overnight_obs(other, DAYS[0]), CUT)
    a, b = M.ibs_obs(bars, DAYS[0]), M.ibs_obs(other, DAYS[0])
    assert_causal(a, b, CUT)
    assert 20 < len(a["obs"]) < len(a["base"])                 # the signal fires on some days, not all
    assert_causal(M.tom_obs(bars.days, bars.adj), M.tom_obs(other.days, other.adj), CUT)
    assert_causal(M.pre_holiday_obs(bars.days, bars.adj, DAYS[0]), M.pre_holiday_obs(other.days, other.adj, DAYS[0]), CUT)
    assert_causal(M.etf_month_end_obs(bars.days, bars.adj), M.etf_month_end_obs(other.days, other.adj), CUT)


def test_a_signal_survives_cutting_the_future_off():
    """Stronger than a changed future: with the data stopped at the cut, every observation completed by then is the same."""
    bars = make_bars(DAYS, 12)
    k = DAYS.index(CUT) + 1
    short = OHLC.Bars(DAYS[:k], bars.open[:k], bars.high[:k], bars.low[:k], bars.close[:k], bars.adj[:k])
    for full, cut in ((M.overnight_obs(bars, DAYS[0]), M.overnight_obs(short, DAYS[0])),
                      (M.ibs_obs(bars, DAYS[0]), M.ibs_obs(short, DAYS[0]))):
        for key in ("obs", "base"):
            if full[key] is None:
                continue
            want = [o for o in full[key] if o.outcome <= CUT]
            assert want and want == cut[key]
    idx, px = series(DAYS, 5), dict(zip(DAYS, bars.close))
    full = M.vrp_obs(idx, px, 21, 252)["obs"]
    assert [o for o in full if o.outcome <= CUT] == M.vrp_obs(cut_dict(idx, CUT), cut_dict(px, CUT), 21, 252)["obs"]
    cd = calendar_days("2025-01-01", "2026-12-08")
    btc = make_bars(cd, 13, vol=0.03).close
    kk = cd.index(CUT) + 1
    full = M.btc_reversal_obs(cd, btc, window=60, start="2025-01-01")
    part = M.btc_reversal_obs(cd[:kk], btc[:kk], window=60, start="2025-01-01")
    assert [o for o in full["obs"] if o.outcome <= CUT] == part["obs"] and len(part["obs"]) > 10


def test_month_end_rebalancing_signal_does_not_read_the_future():
    spy, tlt = make_bars(DAYS, 21, vol=0.02), make_bars(DAYS, 22, vol=0.004)
    for lag in (0, 1):
        a = M.monthend_skip_obs((spy.days, spy.adj), (tlt.days, tlt.adj), lag)
        b = M.monthend_skip_obs((spy.days, bump(spy, CUT).adj), (tlt.days, bump(tlt, CUT, 0.8).adj), lag)
        assert_causal(a, b, CUT)
        assert a["obs"] and a["base"]
        assert all(o.outcome[:7] == o.decision[:7] for o in a["obs"] + a["base"])          # T-3 close to the month's last close
    # the final month in the data is never scored (its last session is not known to be its last)
    assert max(o.outcome for o in a["obs"] + a["base"]) <= "2026-11-30"


def test_index_rules_do_not_read_the_future():
    vx, v3, vv = series(DAYS, 31, 20, 0.07), series(DAYS, 32, 21, 0.04), series(DAYS, 33, 95, 0.03)
    px = dict(zip(DAYS, make_bars(DAYS, 34).close))
    bx, b3, bv, bp = (bump_dict(d, CUT) for d in (vx, v3, vv, px))
    b3 = bump_dict(v3, CUT, 0.7)
    assert_causal(M.vrp_obs(vx, px, 21, 252), M.vrp_obs(bx, bp, 21, 252), CUT)
    assert_causal(M.term_structure_obs(vx, v3), M.term_structure_obs(bx, b3), CUT)
    a = M.contango_obs(vx, v3, vv)
    assert_causal(a, M.contango_obs(bx, b3, bv), CUT)
    assert a["obs"]
    closes = np.array([px[d] for d in DAYS])
    assert_causal(M.variance_swap_obs(DAYS, closes, vx), M.variance_swap_obs(DAYS, np.array([bp[d] for d in DAYS]), bx), CUT)
    assert_causal(M.gap_obs(DAYS, closes, vx, 21, 252, "var", None, 1e4),
                  M.gap_obs(DAYS, np.array([bp[d] for d in DAYS]), bx, 21, 252, "var", None, 1e4), CUT)
    hot = {d: 40.0 + (i % 5) for i, d in enumerate(DAYS)}                                   # VIX above 30 and above VIX3M: events
    cool = {d: 25.0 for d in DAYS}
    sp = M.spike_obs(hot, cool, vv)
    assert len(sp["obs"]) >= 10 and all(b.decision >= a_.outcome for a_, b in zip(sp["obs"], sp["obs"][1:]))
    assert_causal(sp, M.spike_obs(bump_dict(hot, CUT, 1.2), cool, bump_dict(vv, CUT)), CUT)


def test_yield_and_crypto_rules_do_not_read_the_future():
    y = {d: 4.0 + 0.3 * math.sin(i / 9) for i, d in enumerate(DAYS)}
    y2 = {d: (v + 0.8 if d > CUT else v) for d, v in y.items()}
    a = M.treasury_month_end_obs(DAYS, [y[d] for d in DAYS], DAYS[0])
    assert_causal(a, M.treasury_month_end_obs(DAYS, [y2[d] for d in DAYS], DAYS[0]), CUT)
    assert len(a["obs"]) == 18 and a["obs"][-1].outcome == "2026-11-30"     # complete months 2025-06 .. 2026-11; December is unfinished
    cd = calendar_days("2025-01-01", "2026-12-08")
    btc = make_bars(cd, 41, vol=0.03)
    other = bump(btc, CUT)
    assert_causal(M.btc_monday_obs(cd, btc.close), M.btc_monday_obs(cd, other.close), CUT)
    assert_causal(M.btc_weekend_obs(dict(zip(cd, btc.close)), 2025), M.btc_weekend_obs(dict(zip(cd, other.close)), 2025), CUT)
    assert_causal(M.btc_reversal_obs(cd, btc.close, start="2025-01-01"), M.btc_reversal_obs(cd, other.close, start="2025-01-01"), CUT)
    mon = M.btc_monday_obs(cd, btc.close)
    assert all(date.fromisoformat(o.outcome).weekday() == 0 for o in mon["obs"])
    assert all(date.fromisoformat(o.outcome).weekday() != 0 for o in mon["base"])
    wk = M.btc_weekend_obs(dict(zip(cd, btc.close)), 2025)
    assert all(date.fromisoformat(o.outcome).weekday() >= 5 and o.value >= 0 for o in wk["obs"])


def test_calendar_flags_do_not_come_from_where_the_data_stop():
    bars = make_bars(DAYS, 51)                                 # ends 2026-12-09, mid-month
    t = M.tom_obs(bars.days, bars.adj)
    december = sorted(o.outcome for o in t["obs"] if o.outcome.startswith("2026-12"))
    assert december == ["2026-12-01", "2026-12-02", "2026-12-03"]         # the first three; 12-04..12-09 are not 'the last four'
    november = sorted(o.outcome for o in t["obs"] if o.outcome.startswith("2026-11"))
    assert november == ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-24", "2026-11-25", "2026-11-27", "2026-11-30"]
    f = M.complete_month_last_flags(DAYS)
    assert not f[-1] and DAYS[int(np.where(f)[0][-1])] == "2026-11-30"
    e = M.etf_month_end_obs(bars.days, bars.adj)
    assert max(o.outcome for o in e["obs"]) == "2026-11-30"
    pre = M.pre_holiday_obs(bars.days, bars.adj, DAYS[0])
    assert "2026-11-25" in {o.outcome for o in pre["obs"]} and "2026-11-27" not in {o.outcome for o in pre["obs"]}


# --------------------------------------------------------------------------------------------- sleeve replay --

def _sleeve_inputs(seed: int = 0):
    spy, qqq, tlt = make_bars(DAYS, 60 + seed), make_bars(DAYS, 70 + seed, vol=0.015), make_bars(DAYS, 80 + seed, vol=0.006)
    return spy, qqq, (tlt.days, tlt.adj)


def test_sleeve_replay_periods_are_disjoint_and_their_days_sum_to_the_total():
    spy, qqq, tlt = _sleeve_inputs()
    rep = M.sleeve_replay(spy, qqq, tlt, start="2026-10-20", recorded_through="2026-11-16")
    a, b = rep["periods"]["runner_recorded"], rep["periods"]["outage_replay_only"]
    days = [r["day"] for r in rep["days"]]
    assert days == [d for d in DAYS if d >= "2026-10-20"] and len(set(days)) == len(days)
    first = {r["day"] for r in rep["days"] if r["period"] == "runner_recorded"}
    second = {r["day"] for r in rep["days"] if r["period"] == "outage_replay_only"}
    assert not first & second and first | second == set(days)
    assert max(first) == "2026-11-16" and min(second) == "2026-11-17"
    assert (a["first"], a["last"], b["first"], b["last"]) == ("2026-10-20", "2026-11-16", "2026-11-17", "2026-12-09")
    assert a["n_days"] + b["n_days"] == rep["n_days_total"] == len(days) == 36
    for p, sel in ((a, first), (b, second)):
        rows = [r for r in rep["days"] if r["day"] in sel]
        for k in ("overnight", "ibs", "tom", "total"):
            assert p[k] == pytest.approx(sum(r[k] for r in rows))
        assert p["total"] == pytest.approx(p["overnight"] + p["ibs"] + p["tom"])
    # no figure merges the two periods
    assert not any(k in rep for k in ("total", "overnight", "ibs", "tom", "combined", "forward_record"))
    assert set(rep["periods"]) == {"runner_recorded", "outage_replay_only"}
    assert rep["calendar_mismatch"] == [] and rep["decision_inconsistent_days"] == []


def test_sleeve_replay_decisions_do_not_read_the_future():
    spy, qqq, tlt = _sleeve_inputs(1)
    cut = "2026-11-10"
    a = M.sleeve_replay(spy, qqq, tlt, start="2026-10-20", recorded_through="2026-11-16")
    tl = make_bars(DAYS, 81, vol=0.006)
    b = M.sleeve_replay(bump(spy, cut), bump(qqq, cut, 0.6), (tl.days, bump(tl, cut, 1.2).adj), start="2026-10-20",
                        recorded_through="2026-11-16")
    ra = [r for r in a["days"] if r["day"] <= cut]
    rb = [r for r in b["days"] if r["day"] <= cut]
    assert len(ra) == len(rb) > 10
    for x, y in zip(ra, rb):
        assert (x["day"], x["ibs_on"], x["tom_on"], x["tom_skipped"]) == (y["day"], y["ibs_on"], y["tom_on"], y["tom_skipped"])
        for k in ("overnight", "ibs", "tom", "total"):
            assert x[k] == pytest.approx(y[k], abs=1e-9)


def test_sleeve_replay_arithmetic_on_a_planted_path():
    """QQQ opens 1% above each previous close; SPY closes at its low every Tuesday (IBS 0) and at its high otherwise, and
    rises 0.5% a day close to close."""
    days = DAYS
    n = len(days)
    qc = 100.0 * np.ones(n)
    qqq = OHLC.Bars(list(days), qc * 1.01, qc * 1.02, qc * 0.99, qc, qc.copy())
    sc = 100.0 * 1.005 ** np.arange(n)
    tue = np.array([date.fromisoformat(d).weekday() == 1 for d in days])
    high = np.where(tue, sc * 1.01, sc)
    low = np.where(tue, sc, sc * 0.99)
    spy = OHLC.Bars(list(days), sc, high, low, sc, sc.copy())
    tlt = (list(days), sc.copy())                              # TLT keeps pace with SPY: the month-end gap is 0, never a skip
    rep = M.sleeve_replay(spy, qqq, tlt, start="2026-10-20", recorded_through="2026-11-16")
    rows = {r["day"]: r for r in rep["days"]}
    # every round trip is booked whole on the session of its outcome: the first close only buys, so its row is empty
    assert rows["2026-10-20"]["overnight"] == 0.0 and rows["2026-10-20"]["total"] == 0.0
    mid = rows["2026-11-12"]
    assert mid["overnight"] == pytest.approx(400 * (0.01 - 2e-4))                  # the night that ended at this open, both sides
    last = rows[days[-1]]
    assert last["overnight"] == pytest.approx(400 * (0.01 - 2e-4)) and last["decision"] is None     # flat after the last open
    assert rows["2026-11-10"]["ibs_on"] and rows["2026-11-10"]["ibs_at_decision"] == pytest.approx(0.0)     # a Tuesday
    assert not rows["2026-11-11"]["ibs_on"] and rows["2026-11-11"]["ibs_at_decision"] == pytest.approx(1.0)
    assert rows["2026-11-10"]["ibs"] == 0.0                                        # bought at Tuesday's close: its side travels with the position
    assert rows["2026-11-11"]["ibs"] == pytest.approx(300 * 0.005 - 0.06)          # sold at Wednesday's close: profit and both sides
    assert rows["2026-11-12"]["ibs"] == 0.0 and rows["2026-11-12"]["tom"] == 0.0
    # turn of month: held over return days -4..+3 of November/December, entered at the close before day -4
    assert rows["2026-11-23"]["tom_on"] and not rows["2026-11-20"]["tom_on"]
    assert rows["2026-11-23"]["tom"] == 0.0
    assert rows["2026-11-24"]["tom"] == pytest.approx(300 * 0.005 - 0.03)          # the first day held carries the entry side
    assert rows["2026-11-25"]["tom"] == pytest.approx(300 * 0.005)                 # a continuing position is not re-traded
    assert rows["2026-12-03"]["tom"] == pytest.approx(300 * 0.005 - 0.03) and not rows["2026-12-03"]["tom_on"]
    # Tuesday 2026-11-24 is both: the SPY leg's one order is netted, and the ibs slot pays its own side only
    assert rows["2026-11-24"]["ibs_on"] and rows["2026-11-24"]["tom_on"] and rows["2026-11-24"]["ibs"] == 0.0
    assert rows["2026-11-25"]["ibs"] == pytest.approx(300 * 0.005 - 0.06)
    assert rep["periods"]["outage_replay_only"]["n_days_skipped"] == 0
    assert all(r["monthend_skip_effect"] == pytest.approx(0.0) for r in rep["days"])


def test_sleeve_replay_applies_the_month_end_skip_from_the_previous_close():
    """SPY jumps 6% early in November while TLT is flat: at the close before day -3 the month-to-date gap is above 2 pp,
    so return days -2 and -1 are skipped and the slot re-enters for December's first three days."""
    days = DAYS
    n = len(days)
    step = np.where(np.array(days) >= "2026-11-05", 1.06, 1.0)
    sc = 100.0 * step * 1.0002 ** np.arange(n)                 # a drift too small to open a 2 pp gap by itself
    spy = OHLC.Bars(list(days), sc, sc * 1.001, sc * 0.99, sc * 1.001, sc * 1.001)          # closes at the high: IBS 1, never fires
    qc = 50.0 * np.ones(n)
    qqq = OHLC.Bars(list(days), qc, qc * 1.01, qc * 0.99, qc, qc.copy())
    tlt = (list(days), 90.0 * np.ones(n))
    rep = M.sleeve_replay(spy, qqq, tlt, start="2026-10-20", recorded_through="2026-11-16")
    rows = {r["day"]: r for r in rep["days"]}
    # November's last four sessions: 24, 25, 27, 30. Held over day -4 and -3; days -2 (11-27) and -1 (11-30) skipped.
    assert rows["2026-11-23"]["tom_on"] and rows["2026-11-24"]["tom_on"]
    assert rows["2026-11-25"]["tom_skipped"] and not rows["2026-11-25"]["tom_on"]          # decision for return day -2
    assert rows["2026-11-27"]["tom_skipped"] and not rows["2026-11-27"]["tom_on"]          # decision for return day -1
    assert rows["2026-11-30"]["tom_on"] and not rows["2026-11-30"]["tom_skipped"]          # re-enter for December's day +1
    assert rows["2026-11-25"]["spy_minus_tlt_mtd"] > 0.02
    r01 = float(spy.adj[days.index("2026-12-01")] / spy.adj[days.index("2026-11-30")] - 1)
    assert rows["2026-11-27"]["tom"] == 0.0 and rows["2026-11-30"]["tom"] == 0.0
    assert rows["2026-12-01"]["tom"] == pytest.approx(300 * r01 - 0.03)            # the re-entry's side is booked with its first day
    r27 = float(spy.adj[days.index("2026-11-27")] / spy.adj[days.index("2026-11-25")] - 1)
    r30 = float(spy.adj[days.index("2026-11-30")] / spy.adj[days.index("2026-11-27")] - 1)
    out = rep["periods"]["outage_replay_only"]
    assert out["n_days_skipped"] == 2
    # what the skip took out of the SPY leg: the two skipped days' returns, less the two extra sides it paid (out and back in)
    assert out["monthend_skip_effect"] == pytest.approx(-300 * (r27 + r30) - 0.06)
    # October: no jump yet, the gap is small, nothing skipped
    assert rep["periods"]["runner_recorded"]["n_days_skipped"] == 0 and rows["2026-10-28"]["tom_on"]


def test_sleeve_replay_reads_the_skip_once_per_day_as_the_runner_does():
    """The runner re-reads the month-to-date gap at every close (through the previous close), so return day -1 can be
    skipped when day -2 was not: the replay follows the sleeve as coded, not T-345's single T-3 reading."""
    days = DAYS
    n = len(days)
    step = np.where(np.array(days) >= "2026-11-25", 1.06, 1.0)             # the gap opens at the close of day -3
    sc = 100.0 * step * 1.0002 ** np.arange(n)
    spy = OHLC.Bars(list(days), sc, sc * 1.001, sc * 0.99, sc * 1.001, sc * 1.001)
    qc = 50.0 * np.ones(n)
    qqq = OHLC.Bars(list(days), qc, qc * 1.01, qc * 0.99, qc, qc.copy())
    rep = M.sleeve_replay(spy, qqq, (list(days), 90.0 * np.ones(n)), start="2026-10-20", recorded_through="2026-11-16")
    rows = {r["day"]: r for r in rep["days"]}
    assert rows["2026-11-25"]["tom_on"] and not rows["2026-11-25"]["tom_skipped"]          # day -2 held: the gap at the day -4 close was small
    assert rows["2026-11-27"]["tom_skipped"] and not rows["2026-11-27"]["tom_on"]          # day -1 skipped: the gap at the day -3 close is 6 pp


def test_journal_check_compares_recorded_decisions(tmp_path):
    spy, qqq, tlt = _sleeve_inputs(2)
    rep = M.sleeve_replay(spy, qqq, tlt, start="2026-10-20", recorded_through="2026-11-16")
    d0, d1 = rep["days"][0], rep["days"][1]
    j = tmp_path / "journal.jsonl"
    rows = [{"ts": "2026-10-20T20:44:00+00:00", "kind": "close.decision", "dry_run": False, "day": d0["day"], "targets": {"QQQM": 1200.0},
             "reasons": {"ibs": "IBS 0.1 < 0.2 at the 15:45 snapshot: hold SPYM to the next close" if not d0["ibs_on"] else "IBS 0.5: flat",
                         "tom": "next session is a turn-of-month return day: hold SPYM" if d0["tom_on"] else "outside the turn-of-month window: flat"}},
            {"ts": "2026-10-21T20:44:00+00:00", "kind": "close.decision", "dry_run": False, "day": d1["day"], "targets": {"QQQM": 1200.0},
             "reasons": {"ibs": "IBS 0.1 < 0.2 at the 15:45 snapshot: hold SPYM to the next close" if d1["ibs_on"] else "IBS 0.5: flat",
                         "tom": "hold SPYM" if d1["tom_on"] else "flat"}}]
    j.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    chk = M.journal_check(rep, j)
    assert chk["compared"] == 2 and chk["journal_decisions"] == 2
    assert [x["day"] for x in chk["ibs_differs"]] == [d0["day"]] and chk["tom_differs"] == []
    assert chk["last_close_decision"]["day"] == d1["day"] and chk["exits_journalled_after_it"] == 0
    assert M.journal_check(rep, tmp_path / "absent.jsonl") is None


# ------------------------------------------------------------------------------------------ view and running --

class _Entry:
    def __init__(self, name, created_at, rows):
        self.name, self.created_at, self.rows = name, created_at, rows


class FakeArchive:
    def __init__(self, bundles: dict, created_at: str = "2026-12-10T00:54:00+00:00"):
        self.b, self.cap = bundles, created_at

    def get(self, name):
        if name not in self.b:
            raise KeyError(name)
        return _Entry(name, self.cap, len(self.b[name]))

    def load(self, name):
        return iter(self.b[name])


def yahoo_rows(sym: str, bars: OHLC.Bars, hour: int = 14, minute: int = 30) -> list:
    out = []
    for i, d in enumerate(bars.days):
        t = datetime.fromisoformat(d).replace(hour=hour, minute=minute, tzinfo=UTC)
        out.append({"source": "yahoo", "kind": "price", "key": sym, "observed_at": t.isoformat(),
                    "available_at": (t + timedelta(days=1)).isoformat(),
                    "value": {"symbol": sym, "t": int(t.timestamp()), "open": float(bars.open[i]), "high": float(bars.high[i]),
                              "low": float(bars.low[i]), "close": float(bars.close[i]), "volume": 1000, "adjclose": float(bars.adj[i])}})
    return out


def test_completed_view_keeps_the_last_closed_session_and_drops_an_open_bar():
    spy = make_bars(DAYS, 90)
    cd = calendar_days("2026-11-01", "2026-12-10")             # a UTC-day crypto history whose last bar is still open at capture
    btc = make_bars(cd, 91)
    arch = FakeArchive({"daily-history-SPY": yahoo_rows("SPY", spy), "daily-history-BTC-USD": yahoo_rows("BTC-USD", btc, 0, 0)})
    view = M.CompletedView(arch)
    assert OHLC._bars(arch, "SPY").days[-1] == "2026-12-08"          # the harness convention: stamped available a day later
    assert OHLC._bars(view, "SPY").days[-1] == "2026-12-09"          # the session had closed at capture: kept
    assert OHLC._bars(view, "SPY").days[:-1] == OHLC._bars(arch, "SPY").days
    assert sorted(M._px(view, "BTC-USD"))[-1] == "2026-12-09"        # the 12-10 bar opened at 00:00 and was still open at 00:54
    assert view.get("daily-history-SPY").created_at is None
    with pytest.raises(KeyError):
        view.get("daily-history-QQQ")
    same_day = M.CompletedView(FakeArchive({"daily-history-SPY": yahoo_rows("SPY", spy)}, created_at="2026-12-09T23:50:00+00:00"))
    assert OHLC._bars(same_day, "SPY").days[-1] == "2026-12-08"      # captured on the session's own UTC date: not assumed closed


def test_run_tracker_names_a_missing_bundle_and_reconciles_a_recorded_run():
    spy = make_bars(DAYS, 92)
    view = M.CompletedView(FakeArchive({"daily-history-SPY": yahoo_rows("SPY", spy)}))
    t = M.Tracker(key="X/SPY", theory_id="T-X", family="calendar sleeve", rule="overnight", window_end="2026-09-30", window_basis="test",
                  unit="bp per night", cost="1 bp per side", bundles=("daily-history-SPY",),
                  build=lambda v: M.overnight_obs(OHLC._bars(v, "SPY"), DAYS[0]))
    row = M.run_tracker(t, view)
    assert row["is_n"] == DAYS.index("2026-09-30") and row["oos_n"] == len(DAYS) - 1 - row["is_n"] == 49
    assert row["data_through"] == "2026-12-09" and row["oos_first"] == "2026-10-01" and row["reconcile"] is None
    t.recorded = {"x": "X-test", "is_n": row["is_n"], "is_mean": row["is_mean"], "tol": 1e-9}
    assert M.run_tracker(t, view)["reconcile"]["match"] is True
    t.recorded = {"x": "X-test", "is_n": row["is_n"] + 4, "is_mean": row["is_mean"], "tol": 1e-9}
    rec = M.run_tracker(t, view)["reconcile"]
    assert rec["match"] is False and rec["checks"]["is_n"]["match"] is False and rec["checks"]["is_mean"]["match"] is True
    t.bundles = ("daily-history-SPY", "cboe-VIX-history")
    miss = M.run_tracker(t, view)
    assert miss["missing_bundles"] == ["cboe-VIX-history"] and miss["oos_n"] == 0 and miss["z"] is None and "not archived" in miss["note"]


def test_default_trackers_are_well_formed_and_cover_what_they_say():
    ts = M.default_trackers()
    keys = [t.key for t in ts]
    assert len(set(keys)) == len(keys)
    for t in ts:
        assert t.rule.endswith(".") and t.unit and t.cost and t.window_basis and t.bundles
        assert "2026-09-30" <= t.window_end <= "2026-10-15" and t.expect in (1, -1) and t.stat in ("mean", "diff", "ratio")
    ids = {t.theory_id for t in ts}
    assert {"T-549", "T-332", "T-59", "T-345", "T-349", "T-574", "T-48", "T-49", "T-50", "T-63", "T-64", "T-246", "T-540", "T-53",
            "T-534", "T-535", "T-436", "T-515", "T-320"} <= ids
    assert not ids & set(M.SKIPPED)


def test_skipped_list_names_every_untracked_supported_theory(tmp_path):
    reg = tmp_path / "registry.json"
    reg.write_text(json.dumps({"theories": [{"id": "T-549", "slug": "a", "status": "supported"}, {"id": "T-113", "slug": "b", "status": "supported"},
                                            {"id": "T-999", "slug": "c", "status": "supported"}, {"id": "T-2", "slug": "d", "status": "not_supported"}]}))
    out = M.skipped_list({"T-549"}, reg)
    assert [s["theory_id"] for s in out] == ["T-113", "T-999"]
    assert "model-priced" in out[0]["reason"] and out[1]["reason"].startswith("not classified")


def _store_synthetic(root):
    from mandel.archive import Archive
    from mandel.ledger import Ledger
    arch = Archive(root=root, ledger=Ledger(root / "ledger.jsonl"))
    for sym, seed, vol in (("SPY", 100, 0.012), ("QQQ", 101, 0.015), ("TLT", 102, 0.006), ("IWM", 103, 0.014)):
        arch.store(f"daily-history-{sym}", "data", yahoo_rows(sym, make_bars(DAYS, seed, vol)), recipe="synthetic test bars")
    return arch


def test_cli_command_writes_the_json_and_the_report(tmp_path, capsys):
    from mandel import cli
    root = tmp_path / "archive"
    _store_synthetic(root)
    out, md = tmp_path / "out" / "oos_tracking.json", tmp_path / "out" / "report.md"
    rc = cli.main(["oos-track", "--archive-root", str(root), "--out", str(out), "--report", str(md), "--as-of", "2026-12-10"])
    assert rc == 0
    rep = json.loads(out.read_text())
    assert rep["as_of"] == "2026-12-10" and rep["data_through"] == "2026-12-09"
    assert set(rep) >= {"as_of", "data_through", "trackers", "sleeve_replay", "skipped"}
    rows = {r["key"]: r for r in rep["trackers"]}
    assert rows["T-549/QQQ"]["oos_n"] == 49 and rows["T-549/QQQ"]["z"] is not None
    assert rows["T-48"]["missing_bundles"] and rows["T-48"]["oos_n"] == 0 and rows["T-48"]["z"] is None
    for r in rep["trackers"]:
        assert "is_n" in r and "oos_n" in r and r["note"] and "window_end" in r and r["rule"]
        assert not {"verdict", "pass", "fail", "status"} & set(r)
    sl = rep["sleeve_replay"]
    assert sl["periods"]["runner_recorded"]["n_days"] + sl["periods"]["outage_replay_only"]["n_days"] == sl["n_days_total"] == 36
    text = md.read_text()
    assert text.startswith("# Out-of-sample tracking") and "This is tracking, not a test" in text and "T-549/QQQ" in text
    assert str(out) in capsys.readouterr().out
    rc = cli.main(["oos-track", "--archive-root", str(root), "--out", str(tmp_path / "only.json"), "--no-report"])
    assert rc == 0 and (tmp_path / "only.json").exists()


def test_report_never_labels_a_row_pass_or_fail(tmp_path):
    arch = _store_synthetic(tmp_path / "archive")
    rep = M.run(arch, out=None, report=None, as_of="2026-12-10", journal=tmp_path / "none.jsonl")
    text = M.render_report(rep).lower()
    body = text.split("## 8.")[0]
    assert "## 8. supported theories not tracked" in text
    for word in (" passed", " failed", "verdict: ", "| pass |", "| fail |", "confirmed", "refuted"):
        assert word not in body
    assert "no row is a pass or a fail" in body and "cannot confirm or refute" in body
    assert rep["sleeve_replay"]["journal_check"] is None


# ============================================================================== regression tests (2026-12-10 reconcile) ==
# One block per defect two independent recomputations reported against the first version of the module.

REG = ("09:30", "10:30", "11:30", "12:30", "13:30", "14:30", "15:30")


def hourly_rows(sym: str, sessions_: dict, close_print: Optional[dict] = None) -> list:
    """``sessions_`` {day: {"HH:MM" New York: (open, high, low, close)}}; ``close_print`` {day: ("HH:MM", price)} adds
    Yahoo's zero-volume print at the session's end."""
    out = []

    def row(day, hhmm, o, h, l, c, vol):
        t = datetime.fromisoformat(f"{day}T{hhmm}:00").replace(tzinfo=NY).astimezone(UTC)
        return {"source": "yahoo", "kind": "bar1h", "key": sym, "observed_at": t.isoformat(),
                "available_at": (t + timedelta(hours=1)).isoformat(),
                "value": {"symbol": sym, "t": int(t.timestamp()), "open": o, "high": h, "low": l, "close": c, "volume": vol}}
    for day, bars in sessions_.items():
        for hhmm, (o, h, l, c) in bars.items():
            out.append(row(day, hhmm, o, h, l, c, 5000))
        if close_print and day in close_print:
            hhmm, px = close_print[day]
            out.append(row(day, hhmm, px, px, px, px, 0))
    return out


def flat_session(open_: float, last: float, high: Optional[float] = None, low: Optional[float] = None) -> dict:
    """Seven regular bars: the first opens at ``open_``; the 14:30 bar closes at ``last``; the day's range to 15:30 is
    [low, high]. The 15:30 bar repeats ``last``."""
    high, low = high or max(open_, last), low or min(open_, last)
    bars = {t: (open_, high, low, open_) for t in REG}
    bars["14:30"] = (open_, high, low, last)
    bars["15:30"] = (last, last, last, last)
    return bars


def index_rows(key: str, by_day: dict) -> list:
    return [{"source": "cboe", "kind": "index", "key": key, "observed_at": f"{d}T21:15:00+00:00", "available_at": f"{d}T21:30:00+00:00",
             "value": {"day": d, "close": float(v)}} for d, v in by_day.items()]


# ---- the IBS signal read at the close it trades at (look-ahead for a 15:45 decision) ----------------------------------

def test_hourly_snapshot_uses_only_the_bars_completed_before_the_decision():
    full = flat_session(100.0, 104.0, high=105.0, low=99.0)
    late = dict(full)
    late["15:30"] = (104.0, 111.0, 90.0, 90.5)                 # the last half hour: a new high, a new low, a different close
    half = {t: (50.0, 51.0, 49.0, 50.5) for t in REG[:3]}      # an early close: Yahoo serves three bars and a 13:00 print
    broken = {t: v for t, v in full.items() if t != "11:30"}
    rows = hourly_rows("SPY", {"2026-11-05": full, "2026-11-06": late, "2026-11-27": half, "2026-11-30": broken},
                       close_print={"2026-11-27": ("13:00", 50.7), "2026-11-06": ("16:00", 90.4)})
    hs = M.hourly_sessions(M.CompletedView(FakeArchive({"hourly-SPY": rows})), "SPY")
    assert hs["2026-11-05"]["snap"] == {"high": 105.0, "low": 99.0, "last": 104.0, "through": "15:30"}
    assert hs["2026-11-06"]["snap"] == hs["2026-11-05"]["snap"]            # nothing after 15:30 reaches the snapshot
    assert hs["2026-11-06"]["close_print"] == 90.4 and hs["2026-11-06"]["last_bar_close"] == 90.5
    assert hs["2026-11-27"]["snap"] == {"high": 51.0, "low": 49.0, "last": 50.5, "through": "12:30"}
    assert hs["2026-11-27"]["close_print"] == 50.7
    assert hs["2026-11-30"]["snap"] is None and hs["2026-11-30"]["open"] == 100.0       # a bar missing: no reading, never a guess
    assert M._ibs_of(hs["2026-11-05"]["snap"]) == pytest.approx(5 / 6)
    assert M.hourly_sessions(M.CompletedView(FakeArchive({})), "SPY") is None


def test_ibs_decision_time_reading_drops_the_trades_only_the_close_created():
    bars = make_bars(DAYS, 11)
    i_close = DAYS.index("2026-11-06")                         # the close makes the signal: IBS 0 at the close, 0.5 at 15:30
    i_early = DAYS.index("2026-11-12")                         # the signal is there at 15:30 and gone by the close
    high, low, close = bars.high.copy(), bars.low.copy(), bars.close.copy()
    close[i_close], close[i_early] = low[i_close], high[i_early]
    bars = OHLC.Bars(list(DAYS), bars.open, high, low, close, close.copy())
    snaps = {d: {"high": 10.0, "low": 0.0, "last": 5.0} for d in DAYS if d != "2026-11-17"}       # 11-17 has no hourly bars
    snaps["2026-11-12"] = {"high": 10.0, "low": 0.0, "last": 1.0}
    built = M.ibs_obs(bars, DAYS[0], snapshot=snaps)
    main = {o.decision: o for o in built["obs"]}
    alt = {o.decision: o for o in built["alts"]["decision_time"]["obs"]}
    assert "2026-11-06" in main and "2026-11-06" not in alt
    assert "2026-11-12" in alt and "2026-11-12" not in main
    r = float(bars.adj[i_early + 1] / bars.adj[i_early] - 1)
    assert alt["2026-11-12"].outcome == DAYS[i_early + 1] and alt["2026-11-12"].value == pytest.approx((r - 2e-4) * 1e4)    # still in at the official close
    assert set(alt) == {"2026-11-12"} and "2026-11-17" not in built["alts"]["decision_time"]["covered"]
    # the decision-time reading does not move when the day's own close, high or low does
    h2, l2, c2 = high.copy(), low.copy(), close.copy()
    c2[i_early], l2[i_early] = low[i_early] * 0.9, low[i_early] * 0.9
    other = M.ibs_obs(OHLC.Bars(list(DAYS), bars.open, h2, l2, c2, bars.adj), DAYS[0], snapshot=snaps)
    assert {o.decision for o in other["alts"]["decision_time"]["obs"]} == set(alt)
    t = M.Tracker(key="X", theory_id="T-X", family="calendar sleeve", rule="ibs.", window_end="2026-09-30", window_basis="test",
                  unit="bp", cost="2 bp", bundles=(), build=lambda v: built, stat="diff", diff_adjust=2.0)
    row = M.run_tracker(t, None)
    a = row["alternatives"]["decision_time"]
    assert a["n"] == 1 and a["added"] == ["2026-11-12"] and "2026-11-06" in a["dropped"]
    assert a["dropped_values"]["2026-11-06"] == pytest.approx(main["2026-11-06"].value)
    assert set(a["no_reading"]) <= {"2026-11-17"}              # a trade of the row on a day with no hourly bars is named, not called dropped
    assert a["readings"]["2026-11-06"]["close"] == pytest.approx(0.0) and a["readings"]["2026-11-06"]["decision_time"] == pytest.approx(0.5)


def _planted_sleeve(ibs_days: set):
    """QQQ opens 1% above each previous close; SPY rises 0.5% a day and closes at its low on ``ibs_days`` (IBS 0), at its
    high otherwise; TLT keeps pace with SPY, so the month-end skip never triggers."""
    n = len(DAYS)
    qc = 100.0 * np.ones(n)
    qqq = OHLC.Bars(list(DAYS), qc * 1.01, qc * 1.02, qc * 0.99, qc, qc.copy())
    sc = 100.0 * 1.005 ** np.arange(n)
    on = np.array([d in ibs_days for d in DAYS])
    spy = OHLC.Bars(list(DAYS), sc, np.where(on, sc * 1.01, sc), np.where(on, sc, sc * 0.99), sc, sc.copy())
    return spy, qqq, (list(DAYS), sc.copy())


def test_sleeve_replay_ibs_reading_cannot_see_the_close(tmp_path):
    spy, qqq, tlt = _planted_sleeve({"2026-11-06"})            # only the official close says IBS < 0.2 on 11-06
    snaps = {d: {"high": 10.0, "low": 0.0, "last": 5.0} for d in DAYS}
    snaps["2026-11-10"] = {"high": 10.0, "low": 0.0, "last": 0.5}          # at 15:30 the signal is on 11-10 instead
    del snaps["2026-11-12"]                                    # a session with no hourly bars
    close = M.sleeve_replay(spy, qqq, tlt)
    early = M.sleeve_replay(spy, qqq, tlt, ibs_bars=snaps, reading="decision_time")
    hold = lambda rep: [r["day"] for r in rep["days"] if r["ibs_held"]]
    assert hold(close) == ["2026-11-09"] and hold(early) == ["2026-11-11"]
    assert early["sessions_without_ibs_reading"] == ["2026-11-12"] and close["sessions_without_ibs_reading"] == []
    assert {r["ibs_source"] for r in early["days"] if r["decision"]} == {"snapshot", "no reading"}
    assert early["decision_inconsistent_days"] == [] and early["reading"] == "decision_time"
    # the official bar of the decision day can change in any way: the decision-time replay decides the same
    spy2, _, _ = _planted_sleeve({"2026-11-06", "2026-11-10", "2026-11-13", "2026-11-20"})
    again = M.sleeve_replay(spy2, qqq, tlt, ibs_bars=snaps, reading="decision_time")
    assert hold(again) == hold(early)
    assert [r["ibs"] for r in again["days"]] == pytest.approx([r["ibs"] for r in early["days"]])
    # every reading the inputs allow, the decision-time one first; without hourly bars the only reading is flagged
    hs = {d: {"open": None, "snap": s, "close_print": None, "last_bar_close": None} for d, s in snaps.items()}
    both = M.sleeve_readings(spy, qqq, tlt, spy_hourly=hs, journal=tmp_path / "absent.jsonl")
    assert both["primary_reading"] == "decision_time" and both["primary_is_look_ahead"] is False
    assert list(both["readings"]) == ["decision_time", "entry_close"]
    assert both["periods"] == both["readings"]["decision_time"]["periods"]
    gap = both["readings"]["entry_close"]["periods"]["runner_recorded"]["ibs"] - both["readings"]["decision_time"]["periods"]["runner_recorded"]["ibs"]
    assert gap == pytest.approx(0.0)                           # here both hold one 0.5% day: the readings differ in WHICH day, not by luck of the path
    only = M.sleeve_readings(spy, qqq, tlt, journal=tmp_path / "absent.jsonl")
    assert only["primary_reading"] == "entry_close" and only["primary_is_look_ahead"] is True and list(only["readings"]) == ["entry_close"]


def test_sleeve_replay_books_each_round_trip_whole_in_the_period_of_its_outcome():
    """An IBS position bought at the last recorded close (2026-11-16) has its profit on 11-17, in the other period. Its
    entry side must be there too: a period's total is a sum of complete round trips."""
    spy, qqq, tlt = _planted_sleeve({"2026-11-09", "2026-11-16", "2026-12-01"})
    rep = M.sleeve_replay(spy, qqq, tlt, start="2026-10-20", recorded_through="2026-11-16")
    rows = {r["day"]: r for r in rep["days"]}
    a, b = rep["periods"]["runner_recorded"], rep["periods"]["outage_replay_only"]
    trip = 300 * 0.005 - 0.06                                  # one IBS round trip: one day's return, one side in, one side out
    night = 400 * (0.01 - 2e-4)
    assert rows["2026-11-16"]["ibs_on"] and rows["2026-11-16"]["ibs"] == 0.0           # bought here: nothing booked here
    assert rows["2026-11-17"]["ibs"] == pytest.approx(trip)                            # profit and both sides, in the outcome's period
    assert a["ibs"] == pytest.approx(trip) and a["ibs_hold_days"] == ["2026-11-10"]
    assert b["ibs"] == pytest.approx(2 * trip) and b["ibs_hold_days"] == ["2026-11-17", "2026-12-02"]
    # 12-01 is also a turn-of-month day: the tom position stays, so the netted order is the ibs slot's alone (one side in),
    # and so is its exit on 12-02 (one side out): the 12-02 trip pays its two sides like any other
    assert rows["2026-12-01"]["ibs"] == 0.0 and rows["2026-12-02"]["ibs"] == pytest.approx(trip)
    # the unguarded booking put the 11-16 entry side in the first period: its total was 0.03 lower, the second's 0.03 higher
    assert sum(r["ibs"] for r in rep["days"] if r["day"] <= "2026-11-16") == pytest.approx(trip)
    assert a["overnight"] == pytest.approx(a["n_nights"] * night) and a["n_nights"] == 19
    assert b["overnight"] == pytest.approx(b["n_nights"] * night) and b["n_nights"] == 16
    assert rows["2026-10-20"]["total"] == 0.0 and rows["2026-10-20"]["night_exit"] is False
    assert "booked whole" in rep["cost"]


def test_sleeve_cost_total_is_the_netted_one_side_per_order_whatever_the_booking_day():
    """Rebooking moves a side between sessions, never changes what is charged: over the whole replay the costs are one
    side per night at each print and one side on every change of the netted SPY target."""
    spy, qqq, tlt = _planted_sleeve({"2026-11-09", "2026-11-16", "2026-11-24", "2026-12-01"})
    with_cost = M.sleeve_replay(spy, qqq, tlt)
    free = M.sleeve_replay(spy, qqq, tlt, cost_side=0.0)
    paid = sum(r["total"] for r in free["days"]) - sum(r["total"] for r in with_cost["days"])
    nights = sum(r["night_exit"] for r in with_cost["days"])
    tgt = [0.3 * r["ibs_on"] + 0.3 * r["tom_on"] for r in with_cost["days"]]
    turnover = sum(abs(x - y) for x, y in zip(tgt, [0.0] + tgt[:-1]))
    assert paid == pytest.approx(nights * 2 * 0.04 + turnover * 1000 * 1e-4)


# ---- the journal: a rejected order on a stale ticker is not a reading-time difference --------------------------------

def test_journal_check_names_the_cause_of_each_ibs_difference(tmp_path):
    spy, qqq, tlt = _planted_sleeve(set())                     # the replay never holds the IBS slot
    rep = M.sleeve_replay(spy, qqq, tlt)
    d0, d1, d2, d3 = (r["day"] for r in rep["days"][:4])
    stale = {"high": 80.685, "low": 79.985, "last": 79.99}

    def decision(day, sym, snap, ibs, hold, oid):
        return {"ts": f"{day}T19:44:07+00:00", "kind": "close.decision", "dry_run": False, "day": day, "snapshot_splg": snap,
                "targets": {"QQQM": 1200.0, sym: 900.0 if hold else 0.0},
                "reasons": {"ibs": f"IBS {ibs} < 0.2 at the 15:45 snapshot: hold {sym} to the next close" if hold else f"IBS {ibs}: flat", "tom": "flat"},
                "orders": [{"symbol": "QQQM", "client_order_id": f"q-{day}"}] + ([{"symbol": sym, "side": "buy", "client_order_id": oid}] if hold else [])}
    rows = [decision(d0, "SPLG", stale, "0.007", True, "o0"),
            {"ts": f"{d0}T19:44:08+00:00", "kind": "order.rejected", "order": {"symbol": "SPLG", "client_order_id": "o0"}, "error": "422 asset not found"},
            decision(d1, "SPLG", stale, "0.007", True, "o1"),
            {"ts": f"{d1}T19:44:08+00:00", "kind": "order.rejected", "order": {"symbol": "SPLG", "client_order_id": "o1"}, "error": "422 asset not found"},
            decision(d2, "SPYM", {"high": 90.3, "low": 89.6, "last": 89.67}, "0.100", True, "o2"),
            decision(d3, "SPYM", {"high": 90.0, "low": 89.0, "last": 89.9}, "0.9", False, "o3")]
    j = tmp_path / "journal.jsonl"
    j.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    jr = M.read_journal(j)["decisions"]
    assert [jr[d]["effective_ibs_on"] for d in (d0, d1, d2, d3)] == [False, False, True, False]        # a rejected order opened nothing
    assert jr[d1]["stale_snapshot"] and not jr[d2]["stale_snapshot"] and jr[d2]["ibs_1545"] == pytest.approx(0.1)
    chk = M.journal_check(rep, j)
    by = {x["day"]: x for x in chk["ibs_differs"]}
    assert set(by) == {d0, d1, d2} and chk["rejected_orders"] == [d0, d1]
    for d in (d0, d1):
        assert "not a difference in reading time" in by[d]["cause"] and "rejected" in by[d]["cause"] and "SPLG" in by[d]["cause"]
    assert "the same SPLG snapshot as the session before" in by[d1]["cause"] and "a snapshot of SPLG" in by[d0]["cause"]
    assert "15:45 SPYM snapshot" in by[d2]["cause"] and "reading time" not in by[d2]["cause"]
    # the journal reading holds what the runner actually opened: d2's decision only, and only the recorded period is kept
    both = M.sleeve_readings(spy, qqq, tlt, journal=j)
    jrn = both["readings"]["journal"]
    assert list(jrn["periods"]) == ["runner_recorded"] and jrn["periods"]["runner_recorded"]["ibs_hold_days"] == [d3]
    assert jrn["decisions"][d0]["ibs_on"] is False and jrn["decisions"][d2]["source"] == "journal"


# ---- the completed-bar view --------------------------------------------------------------------------------------------

def test_a_session_that_crosses_utc_midnight_is_not_taken_for_closed():
    cap = "2026-12-10T00:54:00+00:00"

    def bar(observed: str, source: str = "yahoo", kind: str = "price") -> dict:
        t = datetime.fromisoformat(observed)
        return {"source": source, "kind": kind, "observed_at": t.isoformat(), "available_at": (t + timedelta(days=1)).isoformat()}
    assert M._complete(bar("2026-12-09T14:30:00+00:00"), cap)              # a US session of the day before: closed at 21:00 UTC
    assert M._complete(bar("2026-07-01T13:30:00+00:00"), "2026-07-02T00:10:00+00:00")       # the same in daylight time
    assert not M._complete(bar("2026-12-09T23:00:00+00:00"), cap)          # Sydney: opened 23:00 UTC yesterday, still trading
    assert not M._complete(bar("2026-12-10T00:00:00+00:00"), cap)          # Tokyo, or a crypto UTC day: opened at midnight, open
    assert M._complete(bar("2026-12-09T00:00:00+00:00"), cap)              # a crypto UTC day that ended at midnight: stamped available
    assert not M._complete(bar("2026-12-09T14:30:00+00:00"), "2026-12-09T23:50:00+00:00")   # captured on the session's own date
    assert not M._complete(bar("2026-12-09T14:30:00+00:00", source="other"), cap)
    harness = M.CompletedView(FakeArchive({"daily-history-SPY": yahoo_rows("SPY", make_bars(DAYS, 90))}), harness=True)
    assert OHLC._bars(harness, "SPY").days[-1] == "2026-12-08"             # the harness convention: no last-session bar


def test_every_row_also_carries_the_harness_loader_reading(tmp_path):
    spy = make_bars(DAYS, 92)
    arch = FakeArchive({"daily-history-SPY": yahoo_rows("SPY", spy)})
    t = M.Tracker(key="X/SPY", theory_id="T-X", family="calendar sleeve", rule="overnight.", window_end="2026-09-30", window_basis="test",
                  unit="bp per night", cost="1 bp per side", bundles=("daily-history-SPY",),
                  build=lambda v: M.overnight_obs(OHLC._bars(v, "SPY"), DAYS[0]))
    rep = M.run(arch, out=None, report=None, trackers=[t], registry=tmp_path / "none.json", journal=tmp_path / "none.jsonl")
    row = rep["trackers"][0]
    hl = row["harness_loader"]
    assert (row["oos_n"], hl["n"]) == (49, 48) and hl["data_through"] == "2026-12-08" and hl["same_as_row"] is False
    last_night = (spy.open[-1] / spy.close[-2] - 1 - 2e-4) * 1e4
    assert hl["sum"] == pytest.approx(row["oos_sum"] - last_night)
    assert "without the capture's last session n = 48" in row["note"]
    chk = rep["last_session_checks"]
    assert [c["symbol"] for c in chk] == ["SPY"] and chk[0]["day"] == "2026-12-09" and chk[0]["hourly_bundle"] is False


def test_last_session_checks_report_what_the_archive_can_show():
    spy = make_bars(DAYS, 93)
    rows = yahoo_rows("SPY", spy)
    rows[-1]["value"]["volume"] = 45932307                     # a same-evening print: not rounded as settled bars are
    o, c = float(spy.open[-1]), float(spy.close[-1])
    sess = flat_session(o * 1.001, c * 0.999)
    arch = FakeArchive({"daily-history-SPY": rows, "hourly-SPY": hourly_rows("SPY", {DAYS[-1]: sess}, close_print={DAYS[-1]: ("16:00", c)})})
    (rec,) = M.last_session_checks(arch, M.CompletedView(arch), ("SPY", "QQQ"))
    assert rec["volume_rounded_to_100"] is False and rec["share_of_earlier_bars_rounded"] == 1.0
    assert rec["open_vs_first_hourly_open_bp"] == pytest.approx((1 / 1.001 - 1) * 1e4)
    assert rec["close_equals_yahoo_close_print"] is True
    assert rec["close_vs_last_hourly_bar_bp"] == pytest.approx((1 / 0.999 - 1) * 1e4)       # reported, and never a proof of the close


# ---- forward windows count rows: a missing bar must not be squared as one day ----------------------------------------

def test_a_window_over_a_missing_bar_is_skipped_out_of_sample_and_named():
    cd = calendar_days("2026-05-01", "2026-12-10")
    full = dict(zip(cd, make_bars(cd, 13, vol=0.03).close))
    idx = {d: 60.0 for d in cd}
    px = {d: v for d, v in full.items() if d not in ("2026-07-15", "2026-12-09")}       # one gap in sample, one at the end
    built = M.vrp_obs(idx, px, 30, 365)
    irr = built["irregular"]
    spans = {(date.fromisoformat(o.outcome) - date.fromisoformat(o.decision)).days for o in built["obs"] if M._key(o) in irr}
    assert spans == {31} and ("2026-11-09", "2026-12-10") in irr           # the entry the unguarded code scored over 31 days
    assert len([k for k in irr if k[1] <= "2026-09-30"]) == 30
    we = "2026-10-14"
    s = M.summarise(built["obs"], we, irregular=irr)
    plain = M.summarise(built["obs"], we)
    assert plain["oos_n"] == s["oos_n"] + 1 and plain["oos_last"] == "2026-12-10" and s["oos_last"] == "2026-12-08"
    assert s["oos_irregular_skipped"] == [{"decision": "2026-11-09", "outcome": "2026-12-10"}] and "not of the registered length" in s["note"]
    assert s["is_n"] == plain["is_n"] and s["is_n_irregular"] == 30        # in sample the harness's windows stay, counted
    assert s["is_mean"] == pytest.approx(plain["is_mean"])
    days = sorted(px)
    g = M.gap_obs(days, np.array([px[d] for d in days]), idx, 30, 365, "var", None, 1e4)
    assert g["irregular"] == irr
    # 21 trading days: a session missing from the price history makes 21 rows span 22 rule-calendar sessions
    etf = dict(zip(DAYS, make_bars(DAYS, 14).close))
    vix = {d: 20.0 for d in DAYS}
    assert M.vrp_obs(vix, etf, 21, 252)["irregular"] == set()
    del etf["2026-11-18"]
    hole = M.vrp_obs(vix, etf, 21, 252)
    over = {M._key(o) for o in hole["obs"] if o.decision < "2026-11-18" < o.outcome}
    assert hole["irregular"] == over and len(over) == 14       # every scored window that contains the hole, and no other
    assert M.summarise(hole["obs"], "2026-10-13", irregular=hole["irregular"])["oos_last_decision"] < "2026-10-20"


def test_btc_one_day_rules_skip_a_return_that_spans_a_missing_day():
    cd = [d for d in calendar_days("2025-01-01", "2026-12-10") if d != "2026-11-22"]     # a Sunday is missing
    c = make_bars(cd, 41, vol=0.03).close
    mon = M.btc_monday_obs(cd, c)
    assert mon["irregular"] == {("2026-11-21", "2026-11-23")}             # the 'Monday return' is a two-day return
    s = M.summarise(mon["obs"], "2026-10-14", mon["base"], stat="diff", irregular=mon["irregular"])
    assert s["oos_irregular_skipped"] == [{"decision": "2026-11-21", "outcome": "2026-11-23"}]
    assert s["oos_n"] == M.summarise(mon["obs"], "2026-10-14", mon["base"], stat="diff")["oos_n"] - 1
    wk = M.btc_weekend_obs(dict(zip(cd, c)), 2025)
    assert wk["irregular"] == {("2026-11-21", "2026-11-23")}
    rv = M.btc_reversal_obs(cd, c, start="2025-01-01")
    assert ("2026-11-21", "2026-11-23") in rv["irregular"]                  # the next-day return spans two days
    assert all(k[0] in ("2026-11-21", "2026-11-23") for k in rv["irregular"])           # ...and so does the signal return decided on 11-23
    assert M.btc_monday_obs(calendar_days("2025-01-01", "2026-12-08"), make_bars(calendar_days("2025-01-01", "2026-12-08"), 41).close)["irregular"] == set()


def test_run_tracker_names_a_missing_recent_day_of_a_calendar_day_series():
    cd = [d for d in calendar_days("2025-01-01", "2026-12-10") if d != "2026-12-09"]    # as archived: no 12-09 bar, 12-10 still open
    arch = FakeArchive({"daily-history-BTC-USD": yahoo_rows("BTC-USD", make_bars(cd, 41, vol=0.03), 0, 0)})
    t = M.Tracker(key="X/BTC", theory_id="T-X", family="crypto calendar", rule="monday.", window_end="2026-10-14", window_basis="test",
                  unit="bp", cost="none", bundles=("daily-history-BTC-USD",), stat="diff", calendar_days=True,
                  build=lambda v: M.btc_monday_obs(*M.U2.load_series(v, "BTC-USD")))
    row = M.run_tracker(t, M.CompletedView(arch))
    assert row["data_through"] == "2026-12-08" and row["missing_recent_days"] == ["2026-12-09"]
    assert "no completed bar for 2026-12-09" in row["note"] and row["oos_irregular_skipped"] == []


# ---- overlapping entries: no P&L-looking sum, z on distinct holds ------------------------------------------------------

def test_overlapping_entries_carry_no_sum_and_their_z_is_on_distinct_holds():
    idx, px = series(DAYS, 5), dict(zip(DAYS, make_bars(DAYS, 6).close))
    obs = M.vrp_obs(idx, px, 21, 252)["obs"]
    s = M.summarise(obs, DAYS[-60])
    assert s["oos_n"] == 39 and s["oos_distinct_holds"] == 2
    assert s["oos_sum"] is None and s["oos_sum_overlapping_entries"] == pytest.approx(s["oos_mean"] * 39)
    assert s["z"] == pytest.approx(M.gauge_z(s["oos_mean"], s["is_mean"], s["is_sd"], 2))
    assert s["z_entries"] == pytest.approx(M.gauge_z(s["oos_mean"], s["is_mean"], s["is_sd"], 39))
    assert abs(s["z_entries"]) == pytest.approx(abs(s["z"]) * math.sqrt(39 / 2))
    one = M.summarise(M.overnight_obs(make_bars(DAYS, 1), DAYS[0])["obs"], "2026-09-30")
    assert one["oos_sum"] == pytest.approx(one["oos_mean"] * one["oos_n"]) and one["oos_sum_overlapping_entries"] is None
    assert one["z_entries"] is None and one["z"] == pytest.approx(M.gauge_z(one["oos_mean"], one["is_mean"], one["is_sd"], one["oos_n"]))
    assert M.describe(M.split_window(obs, DAYS[-60])[1])["sum"] is None


# ---- the window-end day -----------------------------------------------------------------------------------------------

def test_strict_reading_leaves_out_what_was_decided_on_the_window_end_day():
    we, run_end = "2026-10-13", "2026-10-14"
    obs = [Obs("2026-09-10", "2026-10-09", 9.0),               # in sample
           Obs(we, "2026-11-11", 1.0),                         # decided on the window-end day: out of sample, not strict
           Obs(run_end, "2026-11-12", 3.0),                    # decided on the last day the run's loader held
           Obs("2026-10-15", "2026-11-13", 5.0)]
    s = M.summarise(obs, we, run_data_end=run_end)
    assert s["oos_n"] == 3 and s["oos_mean"] == pytest.approx(3.0)
    assert s["oos_strict"]["n"] == 2 and s["oos_strict"]["mean"] == pytest.approx(4.0) and s["oos_strict"]["first_decision"] == run_end
    assert s["oos_after_run_data"] == {"run_data_end": run_end, **M.describe([obs[3]])}
    assert "oos_after_run_data" not in M.summarise(obs, we)
    base = [Obs(we, "2026-10-14", 2.0), Obs("2026-10-14", "2026-10-15", 4.0)]
    d = M.summarise([Obs("2026-10-19", "2026-10-20", 10.0)], we, base, stat="diff")
    assert d["oos_diff"] == pytest.approx(10.0 - 3.0) and d["oos_strict"]["diff"] == pytest.approx(10.0 - 4.0) and d["oos_strict"]["base_n"] == 1
    five = {t.key: t for t in M.default_trackers() if t.key in ("T-48", "T-50", "T-63", "T-64", "T-49")}
    assert {k: t.run_data_end for k, t in five.items()} == {"T-48": "2026-10-14", "T-50": "2026-10-14", "T-63": "2026-10-14",
                                                           "T-64": "2026-10-14", "T-49": "2026-10-15"}
    for t in five.values():
        assert "last window the recorded run" in t.window_basis and "data's end at" not in t.window_basis


# ---- T-48 against T-540: the join cannot see a price bar the index file has not reached -------------------------------

def test_an_entry_complete_on_the_price_calendar_but_unseen_by_the_join_is_named_not_scored():
    px = dict(zip(DAYS, make_bars(DAYS, 6).close))
    vix = {d: 20.0 + (i % 7) for i, d in enumerate(DAYS[:-1])}             # the index file ends one session before the prices
    built = M.vrp_obs(vix, px, 21, 252)
    assert built["index_last"] == DAYS[-2] and built["price_last"] == DAYS[-1]
    assert built["obs"][-1].decision == DAYS[-23] and built["obs"][-1].outcome == DAYS[-2]        # the join's last scored entry
    (extra,) = built["complete_unscored"]
    assert (extra.decision, extra.outcome) == (DAYS[-22], DAYS[-1])
    r = np.diff(np.log(np.array([px[d] for d in DAYS[-22:]])))
    assert extra.value == pytest.approx(((vix[DAYS[-22]] / 100) ** 2 - float(np.sum(r ** 2) * 252 / 21)) * 1e4)
    swap = M.variance_swap_obs(DAYS, np.array([px[d] for d in DAYS]), vix)["obs"]                  # T-540's own-calendar form scores it
    assert swap[-1].decision == DAYS[-22] and len(swap) == len(built["obs"]) + 1
    assert swap[-1].value == pytest.approx(extra.value / 12.0)
    same = M.vrp_obs({d: 20.0 for d in DAYS}, px, 21, 252)
    assert same["complete_unscored"] == []
    t = M.Tracker(key="X", theory_id="T-X", family="variance premium", rule="vrp.", window_end="2026-10-13", window_basis="test",
                  unit="vol pts^2", cost="none", bundles=(), build=lambda v: built)
    row = M.run_tracker(t, None)
    assert row["complete_unscored"]["n"] == 1 and row["complete_unscored"]["entries"][0]["decision"] == DAYS[-22]
    assert DAYS[-2] in row["complete_unscored"]["why"] and DAYS[-1] in row["complete_unscored"]["why"]


def test_pending_windows_say_which_open_entries_are_already_decided():
    n = len(DAYS)
    calm = 100.0 * 1.0001 ** np.arange(n)
    quiet = M.pending_windows(DAYS, calm, np.full(n, 0.04), 21, 252)
    assert quiet["n"] == 21 and quiet["n_already_negative"] == 0 and (quiet["first"], quiet["last"]) == (DAYS[-21], DAYS[-1])
    shock = calm.copy()
    shock[-5:] *= 0.85                                         # one -15% day, five sessions before the data end
    p = M.pending_windows(DAYS, shock, np.full(n, 0.04), 21, 252)
    lower_bound = math.log(0.85) ** 2 * 252 / 21               # that day alone, annualised over the full window: 0.317 > 0.04
    assert lower_bound > 0.04
    assert p["n_already_negative"] == 16 and (p["already_negative_first"], p["already_negative_last"]) == (DAYS[-21], DAYS[-6])
    iv = np.full(n, 0.04)
    iv[-10] = np.nan                                           # no index print that day: no entry
    assert M.pending_windows(DAYS, shock, iv, 21, 252)["n"] == 20
    built = M.vrp_obs({d: 20.0 for d in DAYS}, dict(zip(DAYS, shock)), 21, 252)
    assert built["pending"]["n_already_negative"] == 16
    assert all(o.outcome <= DAYS[-1] and DAYS.index(o.outcome) - DAYS.index(o.decision) == 21 for o in built["obs"])       # still only complete windows scored


# ---- the opening print ------------------------------------------------------------------------------------------------

def test_overnight_alternative_reads_the_first_hourly_open():
    bars = make_bars(DAYS, 1)
    d = "2026-11-05"
    j = DAYS.index(d)
    alt_open = {x: float(o) for x, o in zip(DAYS, bars.open) if x >= "2026-10-01"}
    alt_open[d] = float(bars.open[j]) / 1.0027                 # the daily open is 27 bp above the first hourly bar's
    del alt_open["2026-11-10"]                                 # no hourly bar that day
    built = M.overnight_obs(bars, DAYS[0], alt_open=alt_open)
    alt = {o.outcome: o for o in built["alts"]["hourly_open"]["obs"]}
    main = {o.outcome: o for o in built["obs"]}
    assert "2026-11-10" not in alt and "2026-09-30" not in alt and set(alt) < set(main)
    assert alt["2026-11-04"].value == pytest.approx(main["2026-11-04"].value)
    assert alt[d].value == pytest.approx((alt_open[d] / bars.close[j - 1] - 1 - 2e-4) * 1e4)
    assert main[d].value - alt[d].value == pytest.approx((bars.open[j] - alt_open[d]) / bars.close[j - 1] * 1e4)
    t = M.Tracker(key="X", theory_id="T-X", family="calendar sleeve", rule="overnight.", window_end="2026-09-30", window_basis="test",
                  unit="bp", cost="1 bp a side", bundles=(), build=lambda v: built)
    a = M.run_tracker(t, None)["alternatives"]["hourly_open"]
    assert a["largest_gap"]["day"] == d and a["largest_gap"]["gap_bp"] == pytest.approx(27.0) and a["n_main_without_reading"] == 1


# ---- the whole run on a synthetic archive -----------------------------------------------------------------------------

def _full_fake_archive():
    b = {}
    for sym, seed, vol in (("SPY", 100, 0.012), ("QQQ", 101, 0.015), ("TLT", 102, 0.006), ("IWM", 103, 0.014)):
        b[f"daily-history-{sym}"] = yahoo_rows(sym, make_bars(DAYS, seed, vol))
    b["cboe-VIX-history"] = index_rows("VIX", {d: 18.0 + (i % 5) for i, d in enumerate(DAYS[:-1])})      # Cboe's file ends a session early
    spy = make_bars(DAYS, 100, 0.012)
    sess = {d: flat_session(float(o), float(c), float(h), float(l))
            for d, o, h, l, c in zip(DAYS, spy.open, spy.high, spy.low, spy.close) if d >= "2026-09-01"}
    b["hourly-SPY"] = hourly_rows("SPY", sess)
    return FakeArchive(b)


def test_report_shows_every_reading_and_no_sum_for_overlapping_rows(tmp_path):
    rep = M.run(_full_fake_archive(), out=None, report=None, as_of="2026-12-10", journal=tmp_path / "none.jsonl")
    rows = {r["key"]: r for r in rep["trackers"]}
    assert rows["T-48"]["oos_n"] == 19 and rows["T-540"]["oos_n"] == 20            # the one entry the join cannot see
    assert rows["T-48"]["complete_unscored"]["n"] == 1 and rows["T-48"]["oos_sum"] is None
    assert rows["T-48"]["z"] == pytest.approx(M.gauge_z(rows["T-48"]["oos_mean"], rows["T-48"]["is_mean"], rows["T-48"]["is_sd"], 1))
    assert rows["T-48"]["oos_strict"]["n"] == 18 and rows["T-48"]["oos_after_run_data"]["n"] == 17
    assert rows["T-48"]["pending_windows"]["n"] == 21
    assert rows["T-332"]["alternatives"]["decision_time"]["n"] >= 0 and rows["T-549/QQQ"]["alternatives"] == {}     # no hourly QQQ here
    sl = rep["sleeve_replay"]
    assert sl["primary_reading"] == "decision_time" and list(sl["readings"]) == ["decision_time", "entry_close"]
    json.dumps(rep, default=M._json_default)                   # serialisable as written
    text = M.render_report(rep)
    var = text.split("## 2. Variance-premium family")[1].split("## 3.")[0]
    assert "since: sum" not in var and "z (distinct holds)" in var and "z if the entries were independent" in var
    assert "has a complete price window and is still not scored" in var and "are not scored because their windows are still open" in var
    assert "that is the whole difference between T-48's n = 19 and T-540's n = 20" in var
    assert "since: sum" in text.split("## 2.")[0]              # the one-day rules keep their sum
    assert "decision time (hourly bars to 15:30 ET)" in text and "look-ahead for the runner" in text
    assert "reading IBS on the official close instead of at decision time changes the ibs slot by" in text
    assert "## 5. How much each row rests on two choices" in text and "without the capture's last session (harness loaders)" in text
    assert "Yahoo's same-evening print" in text and "is final" not in text.replace("does not show the print is final", "")
    out = M.summary(rep)
    assert "IBS decision_time" in out and "IBS entry_close" in out and "never summed" in out
    for line in out.splitlines():
        assert not any(w in line.lower().split() for w in ("pass", "fail", "passes", "fails"))


def test_every_default_tracker_has_a_unit_class_and_pooling_refuses_to_mix():
    from mandel.experiments import oos_tracking as O
    assert {t.key for t in O.default_trackers()} == set(O.UNIT_CLASS)
    O.pool_check(["T-549/QQQ", "T-349"])
    for keys, allow in ((["T-549/QQQ", "T-48"], ("return",)), (["T-new"], ("return",)), (["T-53"], ("descriptive",))):
        with pytest.raises(ValueError):
            O.pool_check(keys, allow)
