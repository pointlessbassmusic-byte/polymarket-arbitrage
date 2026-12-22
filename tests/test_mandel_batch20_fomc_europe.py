"""T-864, European technology minus utilities around the FOMC decision day. Made-up prices only; nothing here reads the
archive or the network."""

import datetime as dt
import functools
import math

import numpy as np
import pytest

from mandel.experiments import batch20_fomc_europe as b

UTC = dt.timezone.utc


# ------------------------------------------------------------------------------------------------ made-up data --

def _stamp(day, hour=9):
    d = dt.date.fromisoformat(day)
    return int(dt.datetime(d.year, d.month, d.day, hour, tzinfo=b.BERLIN).timestamp())


def _bar(sym, day, adj, close=None, volume=100, hour=9):
    t = _stamp(day, hour)
    return {"source": "yahoo", "kind": "price", "key": sym, "observed_at": dt.datetime.fromtimestamp(t, UTC).isoformat(),
            "available_at": dt.datetime.fromtimestamp(t + 86400, UTC).isoformat(),
            "value": {"symbol": sym, "t": t, "close": adj if close is None else close, "adjclose": adj, "volume": volume}}


def _weekdays(first, last, closed=("01-01", "05-01", "12-25", "12-26")):
    d, end, out = dt.date.fromisoformat(first), dt.date.fromisoformat(last), []
    while d <= end:
        if d.weekday() < 5 and d.isoformat()[5:] not in closed:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _nth_wednesday(year, month, k):
    """The k-th Wednesday of a month (k = -1: the last)."""
    days = [dt.date(year, month, x) for x in range(1, 29)] + [dt.date(year, month, x) for x in (29, 30, 31) if _valid(year, month, x)]
    weds = [d for d in days if d.weekday() == 2]
    return weds[k if k < 0 else k - 1].isoformat()


def _valid(y, m, d):
    try:
        dt.date(y, m, d)
        return True
    except ValueError:
        return False


def _meetings():
    """Eight made-up Wednesday meetings a year, 2008 to 2026, with two real traps put in: 2011-11-02 (the statement at the
    Xetra close) and 2013-05-01 (Xetra shut)."""
    out = []
    for y in range(2008, 2027):
        out += [_nth_wednesday(y, m, -1) for m in (1, 4, 7, 10)] + [_nth_wednesday(y, m, 3) for m in (3, 6, 9, 12)]
    out = [d for d in out if d not in ("2011-10-26", "2013-04-24") and d <= "2026-11-30"]
    return sorted(out + ["2011-11-02", "2013-05-01"])


def _world(effect_t=0.0, effect_t1=0.0, seed=3, sd=0.01, hour=9, meetings=None, first="2008-01-02", last="2026-11-30"):
    """Rows for both funds. The utility fund follows a market factor; the technology fund adds the pair's noise and the
    planted event-day effects (log points)."""
    rng = np.random.default_rng(seed)
    days = _weekdays(first, last)
    meetings = _meetings() if meetings is None else meetings
    pos = {d: i for i, d in enumerate(days)}
    pair = rng.normal(0.0, sd, len(days))
    market = rng.normal(0.0, 0.012, len(days))
    for m in meetings:
        if m in pos:
            pair[pos[m]] += effect_t
            if pos[m] + 1 < len(days):
                pair[pos[m] + 1] += effect_t1
    tech, util = 50.0 * np.exp(np.cumsum(market + pair)), 40.0 * np.exp(np.cumsum(market))
    return ([_bar(b.TECH, d, float(x), hour=hour) for d, x in zip(days, tech)],
            [_bar(b.UTIL, d, float(x), hour=hour) for d, x in zip(days, util)], days, meetings)


def _fomc_rows(meetings, extra=()):
    rows = [{"source": "federalreserve.gov", "kind": "fomc", "key": d, "value": {"start": d, "decision_day": d, "scheduled": True, "future": False}}
            for d in meetings]
    return rows + list(extra)


def _ecb_rows(days):
    return [{"source": "ecb.europa.eu", "kind": "ecb", "key": d, "value": {"decision_day": d, "regular": True, "future": False}} for d in days]


class _Arch:
    def __init__(self, bundles):
        self.bundles = bundles

    def get(self, name):
        if name not in self.bundles:
            raise KeyError(name)
        return name

    def load(self, name):
        return iter(self.bundles[name])


def _archive(tech, util, meetings, ecb=(), extra_fomc=()):
    return _Arch({f"daily-history-{b.TECH}": tech, f"daily-history-{b.UTIL}": util, "fomc-meetings": _fomc_rows(meetings, extra_fomc),
                  "ecb-decision-days": _ecb_rows(ecb)})


@pytest.fixture
def few_draws(monkeypatch):
    """The harness with 300 bootstrap draws instead of 10,000: the planted effects below are many standard errors wide."""
    monkeypatch.setattr(b, "europe_fomc_family", functools.partial(b.europe_fomc_family, draws=300))


# ------------------------------------------------------------------------------------------- returns and days --

def test_the_pair_return_is_the_log_difference_over_the_sessions_both_funds_have():
    tech = {"2020-01-02": 100.0, "2020-01-03": 110.0, "2020-01-06": 121.0, "2020-01-07": 121.0}
    util = {"2020-01-02": 50.0, "2020-01-03": 50.0, "2020-01-07": 55.0}                 # no 2020-01-06 bar for this fund
    days, prev, y = b.pair_log_diff(tech, util, "2020-01-01", "2020-12-31")
    assert days == ["2020-01-03", "2020-01-07"] and prev == ["2020-01-02", "2020-01-03"]
    assert y[0] == pytest.approx(math.log(1.1))                                         # +10% against flat
    assert y[1] == pytest.approx(math.log(1.1) - math.log(1.1))                         # both legs over the same two sessions
    assert y[1] == pytest.approx(0.0, abs=1e-12)


def test_the_window_cuts_sessions_but_a_return_may_start_from_the_last_close_before_it():
    px = {"2007-12-28": 10.0, "2008-01-02": 11.0, "2008-01-03": 11.0, "2026-11-30": 12.1, "2026-12-01": 99.0}
    flat = {d: 1.0 for d in px}
    days, prev, y = b.pair_log_diff(px, flat)
    assert days == ["2008-01-02", "2008-01-03", "2026-11-30"] and prev[0] == "2007-12-28"
    assert y[0] == pytest.approx(math.log(1.1)) and y[2] == pytest.approx(math.log(1.1))
    first_only = b.pair_log_diff({"2008-01-02": 10.0, "2008-01-03": 11.0}, {"2008-01-02": 1.0, "2008-01-03": 1.0})
    assert first_only[0] == ["2008-01-03"]                                              # the pair's first close has no return
    early = {"2007-12-27": 5.0, **px}                                                   # a return that ends before the window
    days, prev, y = b.pair_log_diff(early, {d: 1.0 for d in early})
    assert days == ["2008-01-02", "2008-01-03", "2026-11-30"] and "2007-12-28" not in days and len(y) == 3


def test_a_row_without_an_adjusted_close_is_left_out_not_patched_from_the_raw_close():
    rows = [_bar(b.TECH, "2020-01-02", 10.0), _bar(b.TECH, "2020-01-03", 10.5), _bar(b.TECH, "2020-01-06", 11.0)]
    rows[1]["value"].pop("adjclose")
    rows.append({"value": {"t": _stamp("2020-01-07"), "close": 12.0, "adjclose": 0.0}})   # a zero is not a price
    assert b.adj_closes(rows) == {"2020-01-02": 10.0, "2020-01-06": 11.0}


def test_the_session_date_is_the_berlin_date_of_the_stamp():
    assert b.session_day(_stamp("2020-03-12", 9)) == "2020-03-12"                       # 08:00 UTC in winter
    assert b.session_day(_stamp("2020-07-29", 9)) == "2020-07-29"                       # 07:00 UTC in summer
    midnight = _stamp("2020-03-12", 0)                                                  # 23:00 UTC on the 11th
    assert dt.datetime.fromtimestamp(midnight, UTC).date().isoformat() == "2020-03-11"
    assert b.session_day(midnight) == "2020-03-12"                                      # a UTC date would be a day early
    assert b.session_day("2020-03-11T23:00:00+00:00") == "2020-03-12"                   # the same from observed_at text
    row = {"observed_at": "2020-03-11T23:00:00+00:00", "value": {"adjclose": 7.0}}      # no value.t: the row's stamp is used
    assert b.adj_closes([row]) == {"2020-03-12": 7.0}


def test_data_notes_find_the_first_distribution_and_the_sessions_without_volume():
    rows = [_bar(b.UTIL, "2012-12-28", 9.0, close=10.0, volume=0), _bar(b.UTIL, "2013-01-14", 9.0, close=10.0),
            _bar(b.UTIL, "2013-01-15", 8.9, close=9.8), _bar(b.UTIL, "2013-01-16", 8.9 * 1.01, close=9.8 * 1.01, volume=None)]
    note = b.data_notes(rows)
    assert note == {"sessions": 4, "sessions_without_volume": 2, "first_distribution_in_adjusted_close": "2013-01-15"}
    assert b.data_notes(rows[:2])["first_distribution_in_adjusted_close"] is None


# ------------------------------------------------------------------------------------ the look-ahead guard --

def test_statement_times_are_the_ones_in_the_minutes():
    assert b.statement_time("2008-01-30") == (14, 15) and b.statement_time("2013-01-30") == (14, 15)
    assert b.statement_time("2013-03-20") == (14, 0) and b.statement_time("2026-10-28") == (14, 0)
    assert b.statement_time("2011-11-02") == (12, 30) and b.statement_time("2012-12-12") == (12, 30)
    assert len(b.STATEMENTS_1230) == 8 and all("2011-04" <= d <= "2012-12-31" for d in b.STATEMENTS_1230)


def test_only_one_statement_came_out_before_the_xetra_auction_ended():
    # 12:30 in New York is 18:30 in Frankfurt in an ordinary week: the 17:35 auction is long over.
    for d in sorted(b.STATEMENTS_1230 - {"2011-11-02"}):
        assert b.close_precedes_statement(d)
    # 2011-11-02: Europe left summer time on 30 October, the US on 6 November, so 12:30 EDT was 17:30 CET.
    assert not b.close_precedes_statement("2011-11-02")
    # The same week with a 14:00 statement is 19:00 in Frankfurt, still after the close.
    assert b.close_precedes_statement("2013-03-20") and b.close_precedes_statement("2014-10-29") and b.close_precedes_statement("2026-10-28")
    assert b.close_precedes_statement("2008-03-18")                                     # 14:15 EDT, 19:15 CET
    # The comparison is of instants, not clock readings: 11:35 New York time is exactly the auction's end in a normal week.
    assert not b.close_precedes_statement("2015-06-17", release=(11, 35))
    assert b.close_precedes_statement("2015-06-17", release=(11, 36))
    assert not b.close_precedes_statement("2015-06-17", release=(9, 0))


def test_day_t_is_the_decision_date_and_day_t1_the_next_session():
    days = ["2020-01-27", "2020-01-28", "2020-01-29", "2020-01-31", "2020-02-03"]        # no 2020-01-30 session
    prev = ["2020-01-24"] + days[:-1]
    ev = b.event_design(days, prev, {"2020-01-29"}, {"2020-01-31", "2020-01-27"})
    assert ev["used"] == ["2020-01-29"] and ev["days"] == days
    assert ev["d_t"].tolist() == [False, False, True, False, False]
    assert ev["d_t1"].tolist() == [False, False, False, True, False]                    # the next session, not the next date
    assert ev["ecb"].tolist() == [True, False, False, True, False]
    assert not (ev["d_t"] & ev["d_t1"]).any()


def test_a_decision_day_with_no_session_drops_the_meeting_and_the_session_that_spans_it():
    days = ["2013-04-29", "2013-04-30", "2013-05-02", "2013-05-03"]                      # Xetra shut on 1 May
    prev = ["2013-04-26"] + days[:-1]
    ev = b.event_design(days, prev, {"2013-05-01"}, set())
    assert ev["used"] == [] and ev["no_session"] == ["2013-05-01"]
    assert not ev["d_t"].any() and not ev["d_t1"].any()                                 # not rolled forward to 2 May
    assert ev["days"] == ["2013-04-29", "2013-04-30", "2013-05-03"]                     # 2 May holds the statement: out
    assert ev["keep"].tolist() == [True, True, False, True]


def test_the_auction_time_meeting_is_dropped_under_the_guard_and_kept_without_it():
    days = ["2011-11-01", "2011-11-02", "2011-11-03", "2011-11-04"]
    prev = ["2011-10-31"] + days[:-1]
    g = b.event_design(days, prev, {"2011-11-02"}, {"2011-11-03"}, guard=True)
    assert g["used"] == [] and g["statement_at_close"] == ["2011-11-02"]
    assert g["days"] == ["2011-11-01", "2011-11-04"] and not g["d_t"].any() and not g["d_t1"].any()
    lit = b.event_design(days, prev, {"2011-11-02"}, {"2011-11-03"}, guard=False)
    assert lit["used"] == ["2011-11-02"] and lit["statement_at_close"] == []
    assert lit["d_t"].tolist() == [False, True, False, False] and lit["d_t1"].tolist() == [False, False, True, False]
    assert lit["ecb"].tolist() == [False, False, True, False]


def test_meetings_outside_the_window_or_the_pair_history_are_not_used():
    days = ["2020-01-03", "2020-01-06", "2020-01-07"]
    prev = ["2020-01-02"] + days[:-1]
    ev = b.event_design(days, prev, {"2007-12-11", "2019-12-11", "2020-01-02", "2020-01-08", "2027-01-27"}, set())
    assert ev["used"] == []
    assert ev["outside_history"] == ["2019-12-11", "2020-01-08"]                        # before the first close, after the last session
    assert ev["no_prior_close"] == ["2020-01-02"]                                       # the pair's first close: no return to it
    assert ev["days"] == ["2020-01-06", "2020-01-07"]                                   # the session after it holds the statement
    last = b.event_design(days, prev, {"2020-01-07"}, set())
    assert last["used"] == ["2020-01-07"] and last["no_next_session"] == ["2020-01-07"] and not last["d_t1"].any()


def test_a_move_after_the_decision_day_close_never_reaches_day_t():
    tech, util, days, meetings = _world(seed=5)
    fam = b.europe_fomc_family(tech, util, set(meetings), set(), draws=0)
    base = fam["samples"]["pre_statement_closes"]["full"]
    # Replant: every session after a decision day jumps 5%. Day t must not move at all; day t+1 takes all of it.
    tech2, util2, _, _ = _world(seed=5, effect_t1=0.05)
    after = b.europe_fomc_family(tech2, util2, set(meetings), set(), draws=0)["samples"]["pre_statement_closes"]["full"]
    assert after["day_t"]["event_mean_bp"] == pytest.approx(base["day_t"]["event_mean_bp"], abs=1e-6)
    assert after["day_t"]["dummied"]["diff_bp"] == pytest.approx(base["day_t"]["dummied"]["diff_bp"], abs=1e-6)
    assert after["day_t1"]["dummied"]["diff_bp"] == pytest.approx(base["day_t1"]["dummied"]["diff_bp"] + 500.0, abs=1e-6)
    # And the mirror: a move on the decision day itself is day t's, not day t+1's.
    tech3, util3, _, _ = _world(seed=5, effect_t=0.05)
    on = b.europe_fomc_family(tech3, util3, set(meetings), set(), draws=0)["samples"]["pre_statement_closes"]["full"]
    assert on["day_t"]["dummied"]["diff_bp"] == pytest.approx(base["day_t"]["dummied"]["diff_bp"] + 500.0, abs=1e-6)
    assert on["day_t1"]["dummied"]["diff_bp"] == pytest.approx(base["day_t1"]["dummied"]["diff_bp"], abs=1e-6)


def test_bars_stamped_at_local_midnight_give_the_same_answer_as_bars_stamped_at_the_open():
    tech, util, _, meetings = _world(seed=7, effect_t=0.01)
    tech0, util0, _, _ = _world(seed=7, effect_t=0.01, hour=0)                          # 23:00 or 22:00 UTC the evening before
    a = b.europe_fomc_family(tech, util, set(meetings), set(), draws=0)["samples"]["pre_statement_closes"]["full"]
    z = b.europe_fomc_family(tech0, util0, set(meetings), set(), draws=0)["samples"]["pre_statement_closes"]["full"]
    assert z["day_t"]["dummied"]["diff_bp"] == pytest.approx(a["day_t"]["dummied"]["diff_bp"], abs=1e-9)
    assert z["day_t1"]["dummied"]["diff_bp"] == pytest.approx(a["day_t1"]["dummied"]["diff_bp"], abs=1e-9)
    assert a["day_t"]["dummied"]["diff_bp"] > 60.0                                      # the planted 100 bp sits on day t


# ----------------------------------------------------------------------------------------------- statistics --

def test_welch_on_a_case_worked_by_hand():
    w = b.welch(np.array([1.0, 2.0, 3.0, 4.0, 5.0]), np.array([0.0, 1.0, 2.0]))
    # means 3 and 1; s^2/n = 2.5/5 and 1/3; t = 2 / sqrt(5/6); df = (5/6)^2 / (0.25/4 + (1/9)/2) = 100/17
    assert w["diff_bp"] == pytest.approx(2.0e4) and w["t"] == pytest.approx(2.0 / math.sqrt(5.0 / 6.0))
    assert w["df"] == pytest.approx(100.0 / 17.0)
    assert w["p_t"] == pytest.approx(0.0359433, abs=1e-6)                               # scipy ttest_ind(equal_var=False, greater)
    assert w["p_normal"] == pytest.approx(0.0142299, abs=1e-6) and w["p_normal"] < w["p_t"]
    assert math.isnan(b.welch(np.array([1.0]), np.array([0.0, 1.0]))["t"])


def test_the_student_tail_matches_the_printed_tables():
    assert b.t_sf(1.812, 10) == pytest.approx(0.05, abs=2e-4) and b.t_sf(2.228, 10) == pytest.approx(0.025, abs=2e-4)
    assert b.t_sf(12.706, 1) == pytest.approx(0.025, abs=1e-5) and b.t_sf(0.0, 7) == 0.5
    assert b.t_sf(-2.0, 10) == pytest.approx(1.0 - b.t_sf(2.0, 10)) and b.t_sf(2.0, 10) == pytest.approx(0.0366940, abs=1e-6)
    assert b.t_sf(1.645, 1e7) == pytest.approx(b.norm_sf(1.645), abs=1e-6)              # many degrees of freedom: the normal
    assert b.t_sf(1.645, 146) > b.norm_sf(1.645) > 0.0499                               # the Student tail is the fatter one
    assert math.isnan(b.t_sf(float("nan"), 10)) and math.isnan(b.t_sf(1.0, 0.0))


def test_the_hc2_error_of_a_single_flag_is_exactly_welchs():
    rng = np.random.default_rng(11)
    y = rng.normal(0, 1, 500)
    flag = np.zeros(500, bool)
    flag[::17] = True
    y[flag] = y[flag] * 3 + 0.4                                                         # unequal variances
    coef, se = b.ols_hc2(y, flag.astype(float)[:, None])
    w = b.welch(y[flag], y[~flag])
    assert coef[1] * 1e4 == pytest.approx(w["diff_bp"], rel=1e-10) and coef[1] / se[1] == pytest.approx(w["t"], rel=1e-10)


def test_the_ecb_dummy_takes_an_ecb_day_effect_out_of_day_t1():
    n = 600
    y = np.random.default_rng(2).normal(0.0, 2e-5, n)                                   # a fifth of a basis point of noise
    ecb = np.zeros(n, bool)
    ecb[5::20] = True                                                                   # 30 ECB days, each worth +100 bp
    y = y + 0.01 * ecb
    d_t1 = np.zeros(n, bool)
    d_t1[5::40] = True                                                                  # 15 day-t+1 sessions, all of them ECB days
    d_t1[12::40] = True                                                                 # and 15 that are not
    d_t = np.roll(d_t1, -1) & ~ecb
    r = b.analyse(y, d_t, d_t1, ecb, draws=0)
    assert r["day_t1"]["n"] == 30 and r["day_t1_on_ecb_days"] == 15 and r["ecb_days"] == 30
    assert r["day_t1"]["plain"]["diff_bp"] > 40.0 and r["day_t1"]["plain"]["p_t"] < 0.001  # the raw comparison sees the ECB days
    assert abs(r["day_t1"]["dummied"]["diff_bp"]) < 0.5                                    # the dummied one does not
    assert r["ecb_coef_bp"] == pytest.approx(100.0, abs=0.5)
    assert r["day_t1"]["boot_p"] is None


def test_the_block_bootstrap_finds_a_planted_shift_and_agrees_with_the_t_test_without_one():
    rng = np.random.default_rng(21)
    n = 1500
    flag = np.zeros(n, bool)
    flag[20::25] = True
    other = np.zeros(n, bool)
    other[7::30] = True
    noise = rng.normal(0, 0.01, n)
    X = np.column_stack([flag, other]).astype(float)
    p_shift = b.block_boot_p(noise + 0.006 * flag, X, draws=400, seed=1)
    assert p_shift[0] < 0.01                                                            # 60 bp on 60 days of 1% noise
    p_none = b.block_boot_p(noise, X, draws=400, seed=1)
    coef, se = b.ols_hc2(noise, X)
    assert p_none[0] == pytest.approx(b.norm_sf(coef[1] / se[1]), abs=0.08)             # near the analytic tail
    assert b.block_boot_p(noise, X, draws=400, seed=1) == p_none                        # the seed fixes the draws
    p_neg = b.block_boot_p(noise - 0.006 * flag, X, draws=400, seed=1)
    assert p_neg[0] > 0.99                                                              # a negative shift is nowhere near


# ---------------------------------------------------------------------------------------- the verdict rule --

def _leg(diff=10.0, p=0.01, boot=0.01, n=146, p_normal=None, plain_diff=None, plain_p=None):
    pn = p if p_normal is None else p_normal
    return {"n": n, "plain": {"diff_bp": diff if plain_diff is None else plain_diff, "p_t": p if plain_p is None else plain_p,
                              "p_normal": pn if plain_p is None else plain_p},
            "dummied": {"diff_bp": diff, "p_t": p, "p_normal": pn}, "boot_p": boot}


def _samples(day_t, day_t1, day_t_lit=None, day_t1_lit=None):
    return {"pre_statement_closes": {"full": {"day_t": day_t, "day_t1": day_t1}},
            "all_scheduled_days": {"full": {"day_t": day_t_lit or day_t, "day_t1": day_t1_lit or day_t1}}}


QUIET = dict(diff=1.0, p=0.40, boot=0.40)


def test_the_bar_is_one_sided_five_percent_on_every_test_for_day_t():
    assert b.decide(_samples(_leg(p=0.0499, boot=0.0499), _leg(**QUIET))) == ("supported", 146, "pre-statement")
    assert b.decide(_samples(_leg(p=0.05, boot=0.01), _leg(**QUIET)))[0] == "not_supported"       # 0.05 is not below 0.05
    assert b.decide(_samples(_leg(p=0.01, boot=0.05), _leg(**QUIET)))[0] == "not_supported"       # the bootstrap alone fails it
    assert b.decide(_samples(_leg(p=0.01, boot=0.01, plain_p=0.06), _leg(**QUIET)))[0] == "not_supported"   # so does plain Welch
    assert b.decide(_samples(_leg(diff=-10.0, p=0.99, boot=0.99), _leg(**QUIET))) == ("not_supported", 146, "no excess on either day")
    # The Student tail decides day t: p 0.0495 on the normal tail but 0.0505 on Student's is not a pass.
    assert b.decide(_samples(_leg(p=0.0505, p_normal=0.0495, boot=0.01), _leg(**QUIET)))[0] == "not_supported"


def test_day_t1_fails_the_claim_if_any_test_calls_it_positive():
    good = _leg(p=0.01, boot=0.01)
    assert b.decide(_samples(good, _leg(diff=8.0, p=0.20, boot=0.0499)))[0] == "not_supported"     # the bootstrap alone
    assert b.decide(_samples(good, _leg(diff=8.0, p=0.20, boot=0.20, plain_p=0.0499)))[0] == "not_supported"   # plain Welch alone
    assert b.decide(_samples(good, _leg(diff=8.0, p=0.0505, p_normal=0.0495, boot=0.20)))[0] == "not_supported"  # the normal tail
    assert b.decide(_samples(good, _leg(diff=8.0, p=0.05, boot=0.05)))[0] == "supported"           # 0.05 is not significant
    assert b.decide(_samples(good, _leg(diff=-8.0, p=0.99, boot=0.99)))[0] == "supported"          # a negative day t+1 is fine
    assert b.decide(_samples(good, _leg(diff=8.0, p=0.01, boot=0.01)))[2] == "both days show an excess on some test"


def test_the_reverse_pattern_is_recorded_as_statement_response():
    v = b.decide(_samples(_leg(**QUIET), _leg(p=0.01, boot=0.01)))
    assert v == ("not_supported", 146, "statement response")
    assert b.decide(_samples(_leg(**QUIET), _leg(p=0.01, boot=0.20)))[2] == "a day-t+1 excess that not every test confirms"
    assert b.decide(_samples(_leg(p=0.01, boot=0.20), _leg(**QUIET)))[2] == "a day-t excess that not every test confirms"


def test_both_samples_must_pass_and_min_n_is_120_decision_days():
    good, quiet = _leg(p=0.01, boot=0.01), _leg(**QUIET)
    assert b.decide(_samples(good, quiet, day_t_lit=_leg(p=0.06, boot=0.06)))[0] == "not_supported"     # fails with the meeting kept
    assert b.decide(_samples(_leg(p=0.06, boot=0.06), quiet, day_t_lit=good))[0] == "not_supported"     # fails with it dropped
    assert b.decide(_samples(good, quiet, day_t1_lit=_leg(p=0.01, boot=0.01)))[0] == "not_supported"
    assert b.decide(_samples(_leg(p=0.001, boot=0.001, n=119), quiet, day_t_lit=_leg(p=0.001, boot=0.001, n=120))) == (
        "inconclusive", 119, "too few decision days")
    assert b.decide(_samples(_leg(p=0.001, boot=0.001, n=120), quiet, day_t_lit=_leg(p=0.001, boot=0.001, n=121)))[:2] == ("supported", 120)
    assert b.MIN_N == 120 and b.ALPHA == 0.05


# ------------------------------------------------------------------------------------------------ the harness --

def test_a_missing_bundle_is_inconclusive_and_named():
    stat, n, verdict, reason = b.b20_europe_tech_utils_fomc(_Arch({"fomc-meetings": []}))
    assert (n, verdict) == (0, "inconclusive") and "not archived" in reason and "ecb-decision-days" in reason
    assert set(stat["missing"]) == {f"daily-history-{b.TECH}", f"daily-history-{b.UTIL}", "ecb-decision-days"}


def test_bundles_with_no_rows_are_inconclusive_not_a_crash():
    stat, n, verdict, reason = b.b20_europe_tech_utils_fomc(_archive([], [], []))
    assert (n, verdict) == (0, "inconclusive") and "min_n 120" in reason and stat["sessions_with_a_return"] == 0
    one = [_bar(b.TECH, "2020-01-02", 10.0)], [_bar(b.UTIL, "2020-01-02", 10.0)]
    assert b.b20_europe_tech_utils_fomc(_archive(*one, ["2020-01-29"]))[2] == "inconclusive"


def test_a_planted_pre_statement_excess_is_supported(few_draws):
    tech, util, days, meetings = _world(effect_t=0.006, seed=3)
    ecb = [d for d in days if dt.date.fromisoformat(d).weekday() == 3 and 8 <= int(d[8:]) <= 14]   # a Thursday a month
    unscheduled = {"key": "2020-03-16", "value": {"decision_day": "2020-03-16", "scheduled": False, "future": False}}
    future = {"key": "2026-11-18", "value": {"decision_day": "2026-11-18", "scheduled": True, "future": True}}
    stat, n, verdict, reason = b.b20_europe_tech_utils_fomc(_archive(tech, util, meetings, ecb, extra_fomc=[unscheduled, future]))
    main, lit = stat["samples"]["pre_statement_closes"], stat["samples"]["all_scheduled_days"]
    assert verdict == "supported" and stat["pattern"] == "pre-statement"
    assert main["dropped_no_xetra_session"] == ["2013-05-01"] and main["dropped_statement_at_close"] == ["2011-11-02"]
    assert lit["dropped_statement_at_close"] == [] and lit["meetings_used"] == main["meetings_used"] + 1
    assert n == main["meetings_used"] == len(meetings) - 2 == main["full"]["day_t"]["n"] and n >= b.MIN_N
    assert "2020-03-16" not in str(main) and main["last_meeting"] < "2026-11-18"        # unscheduled and future rows not used
    assert main["sessions_removed"] == 3 and lit["sessions_removed"] == 1               # 2 May 2013; 2 and 3 Nov 2011
    assert 35.0 < main["full"]["day_t"]["dummied"]["diff_bp"] < 85.0                    # 60 bp planted, se about 8
    assert main["full"]["day_t"]["boot_p"] < 0.01 and main["full"]["day_t1"]["boot_p"] > 0.05
    assert set(main["halves"]) == {"to 2016-12-31", "after 2016-12-31"}
    assert sum(h["day_t"]["n"] for h in main["halves"].values()) == n
    assert stat["choices"] == b.CHOICES and len(stat["choices"]) >= 8 and "not_done" in stat
    assert f"{n} scheduled FOMC decision days" in reason and "min_n 120" in reason and "bp" in reason and "No costs" in reason
    assert f"{main['full']['ecb_days']} ECB decision days" in reason and "Not done:" in reason
    assert "no distribution before" not in reason                                       # these made-up funds never pay one
    assert "\u2014" not in reason and "\u2013" not in reason


def test_an_event_day_on_an_unadjusted_ex_date_is_reported():
    tech, util, days, meetings = _world(seed=3)
    clean = b.europe_fomc_family(tech, util, set(meetings), set(), draws=0)
    assert clean["unadjusted_ex_dates"] == {"distinct": 16, "sessions_in_sample": 16}
    assert all(c["unadjusted_ex_dates_on_day_t"] == [] and c["unadjusted_ex_dates_on_day_t1"] == [] for c in clean["samples"].values())
    more = set(meetings) | {"2009-07-15", "2012-04-13"}                                  # an ex-date, and the Friday before one
    cell = b.europe_fomc_family(tech, util, more, set(), draws=0)["samples"]["pre_statement_closes"]
    assert cell["unadjusted_ex_dates_on_day_t"] == ["2009-07-15"] and cell["unadjusted_ex_dates_on_day_t1"] == ["2012-04-16"]
    assert set(b.UNADJUSTED_EX_DATES[b.TECH]) <= set(b.UNADJUSTED_EX_DATES[b.UTIL])
    assert max(d for ds in b.UNADJUSTED_EX_DATES.values() for d in ds) < "2013-01-15"


def test_a_planted_statement_response_is_not_supported_and_named(few_draws):
    tech, util, days, meetings = _world(effect_t1=0.006, seed=4)
    for r in tech + util:                                                               # a vendor whose adjustment starts in 2013
        if b.session_day(r["value"]["t"]) < "2013-01-15":
            r["value"]["close"] = r["value"]["adjclose"] / 0.9
    stat, n, verdict, reason = b.b20_europe_tech_utils_fomc(_archive(tech, util, meetings))
    assert verdict == "not_supported" and stat["pattern"] == "statement response" and "statement response" in reason
    assert stat["samples"]["pre_statement_closes"]["full"]["day_t1"]["dummied"]["diff_bp"] > 35.0
    assert stat["yahoo"][b.TECH]["first_distribution_in_adjusted_close"] == "2013-01-15"
    assert "carries no distribution before 2013-01-15" in reason and "16 ex-dates before then and 0 of them fall on" in reason


def test_no_planted_effect_is_not_supported_and_too_few_meetings_is_inconclusive(few_draws):
    tech, util, days, meetings = _world(seed=9)
    stat, n, verdict, reason = b.b20_europe_tech_utils_fomc(_archive(tech, util, meetings))
    assert verdict == "not_supported" and n >= b.MIN_N
    # The last 120 made-up meetings include 2013-05-01 (no session), so 119 are usable: one short, whatever the effect.
    short = meetings[-120:]
    stat, n, verdict, reason = b.b20_europe_tech_utils_fomc(_archive(*_world(effect_t=0.02, seed=9, meetings=short)[:2], short))
    assert short[0] > "2011-11-02" and n == 119 and verdict == "inconclusive" and "119" in reason and "min_n 120" in reason
    # Two more reach back past 2011-11-02: 120 with it dropped, 121 with it kept. The count is the smaller one and the bar applies.
    enough = meetings[-122:]
    stat, n, verdict, reason = b.b20_europe_tech_utils_fomc(_archive(*_world(effect_t=0.02, seed=9, meetings=enough)[:2], enough))
    assert "2011-11-02" in enough and n == 120 and verdict == "supported"
    assert stat["samples"]["all_scheduled_days"]["meetings_used"] == 121


def test_the_module_exports_the_contract():
    assert b.HARNESSES == {"b20_europe_tech_utils_fomc": b.b20_europe_tech_utils_fomc}
    assert b.THEORY_MAP == {"T-864": "b20_europe_tech_utils_fomc"}
    assert b.BUNDLES == {"b20_europe_tech_utils_fomc": ["daily-history-EXV3.DE", "daily-history-EXH9.DE", "fomc-meetings", "ecb-decision-days"]}
    assert (b.LO, b.HI, b.SPLIT, b.BLOCK) == ("2008-01-01", "2026-11-30", "2016-12-31", 10)
    src = open(b.__file__, encoding="utf-8").read()
    assert "\u2014" not in src and "\u2013" not in src
