import datetime as dt
import functools
import gzip
import hashlib
import json
import re
from pathlib import Path

import pytest

from mandel.experiments import batch19_pmus as b


def _pts(quotes, t0=0, step=60):
    return [[t0 + step * i, ask, 1.0 - bid] for i, (bid, ask) in enumerate(quotes)]


def test_a_buy_fills_only_when_the_next_ask_reaches_our_bid_and_is_marked_six_minutes_on():
    q = [(0.50, 0.52), (0.44, 0.46)] + [(0.44, 0.46)] * 10                    # the book drops through our 0.50 bid
    r = b.replay(_pts(q), 0, 10_000, 1.0)
    assert r["fills"] == 100.0 and abs(r["pnl_6min"] - 100 * (0.45 - 0.50)) < 1e-9
    assert abs(r["pnl_settlement"] - 100 * (0.0 - 0.50)) < 1e-9
    assert b.replay(_pts([(0.50, 0.52)] * 12), 0, 10_000, 1.0)["fills"] == 0.0  # an unchanged book fills nothing


def test_the_volume_cap_and_the_tick_back_reduce_fills():
    q = [(0.50, 0.52), (0.44, 0.46)] + [(0.44, 0.46)] * 10
    assert b.replay(_pts(q), 0, 500, 0.10)["fills"] == 50.0                    # 10% of 500 contracts traded
    q2 = [(0.50, 0.52), (0.495, 0.50)] + [(0.49, 0.50)] * 10                   # the ask only touches 0.50
    assert b.replay(_pts(q2), 0, 10_000, 1.0)["fills"] == 100.0
    assert b.replay(_pts(q2), 0, 10_000, 1.0, back=1)["fills"] == 0.0


def test_wide_books_and_gaps_are_skipped():
    q = [(0.40, 0.60), (0.30, 0.35)] + [(0.30, 0.35)] * 10                    # a 20c spread is not quoted into
    assert b.replay(_pts(q), 0, 10_000, 1.0)["fills"] == 0.0


# ---------------------------------------------------------------- helpers for the family and harness tests ----

ASSETS = ("gold", "silver", "wti", "natgas")
DROP = [(0.50, 0.52), (0.44, 0.46)] + [(0.44, 0.46)] * 10                      # one buy of 100 at 0.50, marked at 0.45
QUIET = [(0.50, 0.52)] * 16                                                    # nothing fills
# A cheap first fill and two dear later ones: the first 10% of volume loses half a cent a contract, the rest far more.
CHEAP_THEN_DEAR = [(0.50, 0.52)] + [(0.49, 0.50)] * 7 + [(0.30, 0.32)] + [(0.10, 0.12)] * 11


def _wpool(asset):
    return b.POOLS[asset] * b.WINDOW_S / 86_400


def _day(i):
    return (dt.date(2026, 11, 10) + dt.timedelta(days=i)).isoformat()


def _slug(asset, day, hhmm="2315"):
    return f"cp-{asset}-updown-1d-{day}-{hhmm}z"


def _open(day, hhmm="2315"):
    d = dt.date.fromisoformat(day)
    return int(dt.datetime(d.year, d.month, d.day, int(hhmm[:2]), int(hhmm[2:]), tzinfo=dt.timezone.utc).timestamp())


def _row(asset, day, quotes, volume=1000.0, settlement=0, hhmm="2315", late_s=0):
    """One stored window whose first point is stamped late_s seconds after the open in its slug."""
    return {"asset": asset, "slug": _slug(asset, day, hhmm), "shares_traded": volume, "notional": 0.5 * (volume or 0.0),
            "settlement": settlement, "points": _pts(quotes, _open(day, hhmm) + late_s)}


class _Arch:
    def __init__(self, rows, name=b.BUNDLE):
        self.rows, self.name = rows, name

    def get(self, name):
        if name != self.name:
            raise KeyError(name)
        return name

    def load(self, name):
        return iter(self.rows)


@pytest.fixture
def few_draws(monkeypatch):
    """The harness with 200 bootstrap draws instead of 4000. The tests that use it build identical windows or do not read
    the interval, so the draw count does not change what they assert."""
    monkeypatch.setattr(b, "pickoff_family", functools.partial(b.pickoff_family, draws=200))
    monkeypatch.setattr(b, "post_hoc_family", functools.partial(b.post_hoc_family, draws=200))


# ------------------------------------------------------------------------------- the registered statistic ----

def test_an_empty_window_replays_to_zero_with_every_key():
    r = b.replay([], 0, 1000, 0.10)
    assert r == {"fills": 0.0, "minutes": 0, "pnl_6min": 0.0, "pnl_settlement": 0.0}
    assert b.replay([], None, 1000, 0.10)["pnl_settlement"] is None


def test_the_registered_replay_still_books_both_sides_of_a_locked_point():
    """The registered procedure is the result of record and is left as it ran: a static locked book fills both sides every
    minute at no net result. The post-hoc block is where that is taken out."""
    r = b.replay(_pts([(0.50, 0.50)] * 12), 0, 10_000, 1.0)
    assert r["fills"] == 1200.0 and r["minutes"] == 6 and abs(r["pnl_6min"]) < 1e-9


def test_pickoff_family_numbers_are_pinned():
    rows = [_row("gold", _day(1), DROP), _row("gold", _day(2), QUIET)]
    fam = b.pickoff_family(rows, draws=400)
    g, wp = fam["gold"], _wpool("gold")
    assert g["windows"] == 2 and g["window_pool_usd"] == 947.92 and g["session_dates"] == 2
    assert g["excluded"] == {"no_points": 0, "no_volume": 0}
    c = g["cap10"]                                                             # 10% of 1000 traded: the one fill spends it
    assert c["median_share_needed"] == pytest.approx(0.5 * 5.0 / wp, rel=1e-12)
    assert c["ci95"] == pytest.approx([0.0, 5.0 / wp], rel=1e-12)               # two dates: both quiet, or both the drop
    assert c["fills_per_window"] == 50.0 and c["loss_per_filled_contract_cents"] == pytest.approx(5.0)
    assert c["loss_usd_per_window"] == pytest.approx(2.5) and c["settlement_pnl_usd_per_window"] == pytest.approx(-25.0)
    assert c["pooled_share_needed"] == pytest.approx(2.5 / wp, rel=1e-12)
    assert c["cap_binds_windows"] == 1                                         # the quiet window never reaches its cap
    assert c["one_tick_back_loss_ratio"] == pytest.approx(0.8)                 # filled at 0.49 instead of 0.50
    assert c["one_tick_back_fills_per_window"] == 50.0 and c["one_tick_back_same_fills_windows"] == 2
    assert g["cap100"]["cap_binds_windows"] == 0 and g["cap100"]["fills_per_window"] == 50.0
    assert g["pool_usd_per_contract_traded_cents"] == pytest.approx(100 * wp * 2 / 2000.0)
    for a in ("silver", "wti", "natgas"):                                      # an asset with no window scores nothing
        assert fam[a]["windows"] == 0 and fam[a]["cap10"]["median_share_needed"] is None


def test_the_pooled_share_is_the_printed_fills_times_the_printed_loss():
    rows = [_row("gold", _day(1), DROP, volume=1000.0), _row("gold", _day(2), DROP, volume=400.0), _row("gold", _day(3), QUIET)]
    c = b.pickoff_family(rows, draws=50)["gold"]["cap10"]
    wp = _wpool("gold")
    assert c["median_share_needed"] == pytest.approx(0.05 * 40 / wp)           # the middle window: 40 contracts at 5c
    assert c["pooled_share_needed"] == pytest.approx(c["fills_per_window"] * c["loss_per_filled_contract_cents"] / 100 / wp)
    assert c["pooled_share_needed"] != pytest.approx(c["median_share_needed"])


def test_the_session_date_is_cut_from_the_slug_and_the_bootstrap_resamples_whole_dates():
    assert b.session_date("cpausp-gold-updown-1d-2026-11-11-2315z") == "2026-11-11"
    assert b.session_date("cpngf-natgas-updown-1d-2026-12-02-2315z") == "2026-12-02"
    # Five losing windows share one date and a sixth, quiet one has its own. Resampling the two dates gives a zero median
    # in a quarter of the draws; resampling the six windows would give one in under one draw in a hundred.
    rows = [_row("gold", _day(1), DROP, hhmm=f"23{m:02d}") for m in range(5)] + [_row("gold", _day(2), QUIET)]
    g = b.pickoff_family(rows, draws=2000)["gold"]
    assert g["windows"] == 6 and g["session_dates"] == 2
    assert g["cap100"]["ci95"] == pytest.approx([0.0, 5.0 / _wpool("gold")], rel=1e-12)


def test_an_empty_window_and_a_window_with_no_volume_are_left_out_and_counted():
    unpriced = [[_open(_day(6)) + 60 * i, None, None] for i in range(12)]       # stamps with no price on either side
    rows = [_row("gold", _day(1), DROP),
            {"asset": "gold", "slug": _slug("gold", _day(2)), "shares_traded": 800.0, "settlement": 0, "points": []},
            {"asset": "gold", "slug": _slug("gold", _day(3)), "shares_traded": 800.0, "settlement": 0},
            {"asset": "gold", "slug": _slug("gold", _day(6)), "shares_traded": 800.0, "settlement": 0, "points": unpriced},
            _row("gold", _day(4), DROP, volume=0.0), _row("gold", _day(5), DROP, volume=None),
            dict(_row("gold", _day(7), DROP), shares_traded="n/a"), dict(_row("gold", _day(8), DROP), shares_traded=float("nan"))]
    g = b.pickoff_family(rows, draws=50)["gold"]
    assert g["windows"] == 1 and g["excluded"] == {"no_points": 3, "no_volume": 4}
    assert g["cap100"]["median_share_needed"] == pytest.approx(5.0 / _wpool("gold"))  # not pulled to zero by the seven left out
    p = b.post_hoc_family(rows, draws=50)["gold"]
    assert p["windows"] == 1 and p["excluded"] == {"slug_not_parsed": 0, "no_points": 3, "no_volume": 4}


# ---------------------------------------------------------------------------------- the registered pass rule ----

def _cells(*triples):
    return {a: {"median_share_needed": m, "ci95": [lo, hi]} for a, (m, lo, hi) in zip(ASSETS, triples)}


def test_support_needs_a_five_percent_median_and_a_two_percent_lower_bound_on_three_of_four():
    yes, no = (0.05, 0.02, 0.30), (0.0, 0.0, 0.0)
    assert b.registered_verdict(_cells(yes, yes, yes, no)) == "supported"
    assert b.registered_verdict(_cells(yes, yes, no, no)) == "inconclusive"      # two of four is not enough
    assert b.registered_verdict(_cells(yes, yes, (0.0499, 0.02, 0.30), (0.10, 0.0199, 0.30))) == "inconclusive"
    assert b.registered_verdict(_cells((0.30, 0.02, 0.9), yes, (0.0499, 0.04, 0.30), yes)) == "supported"
    assert b.bar_counts(_cells(yes, yes, (0.0499, 0.02, 0.30), (0.10, 0.0199, 0.30))) == (2, 0)


def test_refute_needs_a_median_under_two_percent_and_an_upper_bound_under_five_on_three_of_four():
    yes, no = (0.0199, 0.0, 0.0499), (0.03, 0.03, 0.03)
    assert b.registered_verdict(_cells(yes, yes, yes, no)) == "not_supported"
    assert b.registered_verdict(_cells(yes, yes, no, no)) == "inconclusive"
    assert b.registered_verdict(_cells(yes, yes, (0.02, 0.0, 0.0499), (0.0199, 0.0, 0.05))) == "inconclusive"
    assert b.bar_counts(_cells(yes, yes, (0.02, 0.0, 0.0499), (0.0199, 0.0, 0.05))) == (0, 2)


def test_an_asset_with_no_scored_window_meets_neither_bar():
    none, yes = (None, None, None), (0.0, 0.0, 0.0)
    assert b.registered_verdict(_cells(yes, yes, none, none)) == "inconclusive"
    assert b.registered_verdict(_cells(yes, yes, yes, none)) == "not_supported"


# ---------------------------------------------------------------------------------------------- the harness ----

def _family_rows(quotes_for, per_asset=23, volume=1000.0):
    return [_row(a, _day(i), quotes_for(i), volume=volume) for a in ASSETS for i in range(per_asset)]


def test_the_verdict_reads_the_ten_percent_cap_and_the_reason_says_what_it_rests_on(few_draws):
    rows = _family_rows(lambda i: CHEAP_THEN_DEAR)
    rows = [{"value": r, "observed_at": "2026-12-22"} if k % 2 else r for k, r in enumerate(rows)]   # both stored shapes load
    stat, n, verdict, reason = b.b19_pmus_pickoff_replay(_Arch(rows))
    assert n == 92
    # At the 10% cap every asset loses 50 cents a window, under 2% of any pool: the refute bar. At the registered 100% cap
    # every asset loses 57.50 dollars, over 5% of any pool: the support bar. The registered rule names the 10% cap.
    assert stat["gold"]["cap10"]["median_share_needed"] == pytest.approx(0.50 / _wpool("gold"))
    assert stat["gold"]["cap100"]["median_share_needed"] == pytest.approx(57.50 / _wpool("gold"))
    assert b.VERDICT_CAP == "cap10" and verdict == "not_supported"
    assert stat["rule_read_at_cap100"]["reading"] == "supported" and "Not a verdict" in stat["rule_read_at_cap100"]["note"]
    assert stat["registered_bar"] == {"cap": "cap10", "windows": 92, "min_windows": 90, "assets_meeting_support": 0,
                                      "assets_meeting_refute": 4, "assets_needed": 3}
    assert reason.startswith("92 settled windows, fills capped at 10% of each window's volume, marked six minutes on")
    assert "The cap binds in 92 of 92 windows" in reason
    assert "gold 0.1% (95% 0.1 to 0.1) and 6.1% at the 100% cap" in reason
    assert "natgas 0.2% (95% 0.2 to 0.2) and 24.3% at the 100% cap" in reason
    assert "its direction depends on the assumed cap" in reason and "would read supported, which is not a verdict" in reason
    assert "stamp check not done" in reason and "minute label of unknown offset" in reason
    assert "0 of 4 assets meet the support test and 4 of 4 the refute test" in reason
    assert "post_hoc" in reason and "never used for the verdict" in reason
    assert "stamp check" in stat["not_done"] and "30 s" not in stat["not_done"]
    assert "on this machine" not in reason      # the runner reads that phrase in an inconclusive reason as a no-data row
    assert "\u2014" not in reason and "\u2013" not in reason


def test_the_post_hoc_block_cannot_move_the_verdict(few_draws, monkeypatch):
    rows = _family_rows(lambda i: CHEAP_THEN_DEAR)
    loud = {a: {k: {"median_share_needed": 0.99, "ci95": [0.99, 0.99]} for k in ("uncapped", "cap10", "cap100")} for a in ASSETS}
    monkeypatch.setattr(b, "post_hoc_family", lambda rows, **kw: dict(loud, label="stub"))
    stat, _, verdict, _ = b.b19_pmus_pickoff_replay(_Arch(rows))
    assert verdict == "not_supported" and stat["post_hoc"]["gold"]["cap10"]["median_share_needed"] == 0.99


def test_a_fault_in_the_post_hoc_block_does_not_cost_the_registered_result(few_draws, monkeypatch):
    def broken(rows, **kw):
        raise KeyError("a row the post-hoc replay cannot read")
    monkeypatch.setattr(b, "post_hoc_family", broken)
    stat, n, verdict, reason = b.b19_pmus_pickoff_replay(_Arch(_family_rows(lambda i: CHEAP_THEN_DEAR)))
    assert n == 92 and verdict == "not_supported"
    assert stat["gold"]["cap10"]["median_share_needed"] == pytest.approx(0.50 / _wpool("gold"))
    assert "KeyError" in stat["post_hoc"]["error"] and "never used for the verdict" in stat["post_hoc"]["label"]
    assert "post-hoc block of the statistic was not computed" in reason and "stamp check not done" in reason
    assert "one-tick-back" not in reason


def test_the_printed_pooled_figures_multiply_out(few_draws):
    rows = _family_rows(lambda i: CHEAP_THEN_DEAR if i % 2 == 0 else QUIET)      # 12 losing and 11 quiet windows an asset
    stat, n, _, reason = b.b19_pmus_pickoff_replay(_Arch(rows))
    assert n == 92 and "The cap binds in 48 of 92 windows" in reason
    found = re.findall(r"(\w+) (\d+) contracts filled a window times ([\d.]+)c lost a contract is \$([\d.]+) a window, "
                       r"([\d.]+)% of its \$([\d.]+) window pool", reason)
    assert [f[0] for f in found] == list(ASSETS)
    for asset, fills, cents, usd, pct, pool in found:
        assert float(fills) * float(cents) / 100 == pytest.approx(float(usd), abs=0.011)
        assert 100 * float(usd) / float(pool) == pytest.approx(float(pct), abs=0.006)
        assert float(pool) == stat[asset]["window_pool_usd"]
        assert float(pct) == pytest.approx(100 * stat[asset]["cap10"]["pooled_share_needed"], abs=0.006)
    c = stat["gold"]["cap10"]                                                   # the median window is a losing one, the mean is not
    assert c["median_share_needed"] == pytest.approx(0.50 / _wpool("gold"))
    assert c["pooled_share_needed"] == pytest.approx(12 * 0.50 / 23 / _wpool("gold"))


def test_windows_left_out_do_not_count_toward_the_minimum(few_draws):
    rows = _family_rows(lambda i: CHEAP_THEN_DEAR)
    extra = [{"asset": "gold", "slug": _slug("gold", _day(40)), "shares_traded": 900.0, "settlement": 1, "points": []},
             _row("silver", _day(41), DROP, volume=0.0)]
    stat, n, verdict, reason = b.b19_pmus_pickoff_replay(_Arch(rows + extra))
    assert n == 92 and verdict == "not_supported"
    assert stat["gold"]["excluded"]["no_points"] == 1 and stat["silver"]["excluded"]["no_volume"] == 1
    assert "2 windows were left out" in reason
    stat, n, verdict, reason = b.b19_pmus_pickoff_replay(_Arch(rows[:-3] + extra))   # 89 scored windows and 2 left out
    assert n == 89 and verdict == "inconclusive" and "89 windows < min_n 90" in reason
    assert "stamp check not done" in reason and "post_hoc" in stat
    # Under the minimum the rule is not read at either cap, although every asset would meet the refute test.
    assert stat["registered_bar"]["windows"] == 89 and stat["registered_bar"]["assets_meeting_refute"] == 4
    assert stat["rule_read_at_cap100"]["reading"] == "inconclusive"


def test_an_asset_with_no_window_and_a_slug_with_no_open_time_are_named_in_the_reason(few_draws):
    rows = [_row(a, _day(i), CHEAP_THEN_DEAR) for a in ("gold", "silver", "wti") for i in range(30)]
    rows.append(dict(_row("gold", _day(31), CHEAP_THEN_DEAR), slug="gold-daily-window"))
    stat, n, verdict, reason = b.b19_pmus_pickoff_replay(_Arch(rows))
    assert n == 91 and verdict == "not_supported"                              # three assets under 2% is the refute bar
    assert stat["natgas"]["windows"] == 0 and "No window was scored for natgas" in reason
    assert "3 of 4 the refute test" in reason and "natgas 0" not in reason
    assert stat["gold"]["windows"] == 31 and stat["post_hoc"]["gold"]["windows"] == 30
    assert "1 window is missing from the post-hoc block because the slug gives no open time" in reason


def test_the_reason_when_both_caps_read_the_same_and_when_nothing_fills(few_draws):
    # 30% of volume is the whole path at either cap: 57.50 dollars a window, over 5% of every pool.
    stat, n, verdict, reason = b.b19_pmus_pickoff_replay(_Arch(_family_rows(lambda i: CHEAP_THEN_DEAR, volume=3000.0)))
    assert n == 92 and verdict == "supported" and stat["rule_read_at_cap100"]["reading"] == "supported"
    assert "The registered support bar is met: at the 10% cap 4 of 4 assets meet the support test and 0 of 4 the refute test" in reason
    assert "reads the same here" in reason and "its direction depends on the assumed cap" not in reason
    assert "The cap binds in 92 of 92 windows" in reason
    stat, n, verdict, reason = b.b19_pmus_pickoff_replay(_Arch(_family_rows(lambda i: QUIET)))
    assert n == 92 and verdict == "not_supported" and "The registered refute bar is met" in reason
    assert "The cap binds in 0 of 92 windows" in reason
    assert "gold 0 contracts filled a window times 0.000c lost a contract is $0.00 a window, 0.00% of its $947.92 window pool" in reason


def test_between_the_two_bars_the_verdict_is_inconclusive(few_draws):
    # 10% of 1600 traded is the cheap fill and 60 contracts of the first dear one: 23.30 dollars a window, which is 2.5%,
    # 3.3% and 4.9% of the gold, silver and WTI pools and 9.8% of the natural gas pool.
    stat, n, verdict, reason = b.b19_pmus_pickoff_replay(_Arch(_family_rows(lambda i: CHEAP_THEN_DEAR, volume=1600.0)))
    assert n == 92 and verdict == "inconclusive"
    assert stat["wti"]["cap10"]["median_share_needed"] == pytest.approx(23.30 / _wpool("wti"))
    assert "Neither bar is met: at the 10% cap 1 of 4 assets meet the support test and 0 of 4 the refute test" in reason
    assert "would read supported, which is not a verdict" in reason
    assert "on this machine" not in reason


def test_a_gain_and_a_rounded_zero_are_printed_with_the_right_sign(few_draws):
    assert b._num(-0.0, 1) == "0.0" and b._num(-0.0004, 2) == "0.00" and b._num(4.76, 1) == "4.8" and b._num(-1.26, 1) == "-1.3"
    assert b._usd(-0.0) == "$0.00" and b._usd(-0.004) == "$0.00" and b._usd(48.457) == "$48.46" and b._usd(-9.5) == "-$9.50"
    # Three locked minutes and then a drop: as registered the cap goes on phantom round trips and the window shows a gain.
    locked_then_drop = [(0.50, 0.50)] * 3 + [(0.50, 0.51)] + [(0.40, 0.41)] * 12
    stat, n, _, reason = b.b19_pmus_pickoff_replay(_Arch(_family_rows(lambda i: locked_then_drop, volume=5000.0)))
    assert n == 92
    assert "gold 500 contracts filled a window times -1.900c lost a contract is -$9.50 a window, -1.00% of its $947.92 window pool" in reason
    assert stat["gold"]["cap10"]["median_share_needed"] == pytest.approx(-9.5 / _wpool("gold"))
    assert stat["post_hoc"]["gold"]["cap10"]["median_share_needed"] == pytest.approx(+9.5 / _wpool("gold"))   # the same windows


def test_the_sentences_about_windows_left_out_agree_in_number():
    def fam(empty, idle):
        return dict({a: {"excluded": {"no_points": 0, "no_volume": 0}} for a in ASSETS}, gold={"excluded": {"no_points": empty, "no_volume": idle}})
    assert b._left_out_sentence(fam(0, 0)) == "" and b._dropped_sentence(0) == ""
    assert b._left_out_sentence(fam(1, 0)).startswith("1 window was left out and not scored: 1 with no stored points and 0 with")
    assert b._left_out_sentence(fam(1, 2)).startswith("3 windows were left out and not scored: 1 with no stored points and 2 with")
    assert b._dropped_sentence(1).startswith("1 window is missing") and b._dropped_sentence(4).startswith("4 windows are missing")


def test_a_missing_bundle_is_inconclusive():
    stat, n, verdict, reason = b.b19_pmus_pickoff_replay(_Arch([], name="some-other-bundle"))
    assert n == 0 and verdict == "inconclusive" and "not archived" in reason and stat == {"missing": [b.BUNDLE]}


# ------------------------------------------------------------------- the post-hoc block: one window at a time ----

def test_a_static_locked_book_fills_nothing_in_the_post_hoc_replay():
    r = b.replay_post_hoc(_pts([(0.50, 0.50)] * 12), 0, 10_000, 1.0, 0)
    assert r["fills"] == 0.0 and r["minutes"] == 0 and r["pnl_6min"] == 0.0
    assert r["skipped"]["locked_or_crossed"] == 12
    crossed = b.replay_post_hoc(_pts([(0.52, 0.50)] * 12), 0, 10_000, 1.0, 0)   # the bid above the ask
    assert crossed["fills"] == 0.0 and crossed["skipped"]["locked_or_crossed"] == 12


def test_locked_minutes_no_longer_spend_the_cap_before_a_real_pick_off():
    q = [(0.50, 0.50)] * 3 + [(0.50, 0.51)] + [(0.40, 0.41)] * 12
    reg = b.replay(_pts(q), 0, 5_000, 0.10)
    assert reg["fills"] == 500.0 and reg["pnl_6min"] == pytest.approx(+9.50)    # as registered: the cap went on phantom round trips
    post = b.replay_post_hoc(_pts(q), 0, 5_000, 0.10, 0)
    assert post["fills"] == 100.0 and post["pnl_6min"] == pytest.approx(-9.50)
    assert post["skipped"]["locked_or_crossed"] == 3


def test_a_one_tick_book_whose_float_spread_is_under_a_tick_is_still_quoted():
    bid, ask = 0.29, 0.30
    assert ask - (1.0 - (1.0 - bid)) < b.TICK                                   # the trap: a plain comparison calls this locked
    q = [(bid, ask), (0.23, 0.24)] + [(0.23, 0.24)] * 10
    r = b.replay_post_hoc(_pts(q), 0, 10_000, 1.0, 0)
    assert r["fills"] == 100.0 and r["skipped"]["locked_or_crossed"] == 0
    assert r["pnl_6min"] == pytest.approx(100 * (0.235 - 0.29))


def test_the_post_hoc_replay_never_books_both_sides_in_one_minute():
    q = [(0.50, 0.52), (0.53, 0.48)] + [(0.50, 0.52)] * 10                      # the next point is crossed through both quotes
    assert b.replay(_pts(q), 0, 10_000, 1.0)["fills"] == 400.0                  # as registered: both sides, then both again
    r = b.replay_post_hoc(_pts(q), 0, 10_000, 1.0, 0)
    assert r["fills"] == 0.0 and r["skipped"]["fill_point_locked_or_crossed"] == 1
    for back in (0, 1):                                                         # and on any path at most 100 a minute
        x = b.replay_post_hoc(_pts(CHEAP_THEN_DEAR), 0, 10_000, None, 0, back=back)
        assert x["fills"] <= 100.0 * x["minutes"] and x["max_fill_in_a_minute"] <= 100.0


def test_the_post_hoc_window_is_anchored_on_the_open_in_the_slug():
    assert b.slug_open_ts("cpausp-gold-updown-1d-2026-11-11-2315z") == 1794438900
    assert b.slug_open_ts("cpc-btc-updown-1d-2026-11-11-2200z") == 1794438900 - 75 * 60
    for bad in ("cpausp-gold-updown-1d-2026-13-41-2315z", "cpausp-gold-updown-1d-2026-11-11", "gold", "", None):
        assert b.slug_open_ts(bad) is None
    # A window stored from ten minutes after its open. The pull runs past the window's end, where the points show the
    # settled value. Counted from the first stored point, those points sit inside 81,900 seconds and fill the last quote.
    o = 1794438900
    live = [[t, 0.52, 0.50] for t in range(o + 600, o + b.WINDOW_S, 60)]
    settled = [[t, 0, 1] for t in range(o + b.WINDOW_S, o + 86_400 + 1, 60)]
    reg = b.replay(live + settled, 0, 10_000, 1.0)
    assert reg["fills"] == 100.0 and reg["pnl_6min"] == pytest.approx(-50.0)    # as registered: filled and marked after the close
    post = b.replay_post_hoc(live + settled, 0, 10_000, 1.0, o)
    assert post["fills"] == 0.0 and post["pnl_6min"] == 0.0
    assert post["last_stamp_read"] < o + b.WINDOW_S
    early = [[t, 0.52, 0.50] for t in range(o - 600, o, 60)]                    # nor is a point from before the open read
    assert b.replay_post_hoc(early + live, 0, 10_000, 1.0, o)["first_stamp_read"] == o + 600
    drop = _pts(DROP, o + 600)                                                  # a pick-off inside the window still fills
    assert b.replay_post_hoc(drop, 0, 10_000, 1.0, o)["fills"] == 100.0


def test_the_fill_and_mark_points_are_picked_by_timestamp():
    # The stamp at 120 s is missing. By position the mark of the first fill slides to 420 s and the quote at 60 s is
    # filled from a point two minutes on.
    books = {0: (0.50, 0.52), 60: (0.44, 0.46), 180: (0.44, 0.46), 240: (0.44, 0.46), 300: (0.44, 0.46), 360: (0.44, 0.46)}
    books.update({t: (0.40, 0.42) for t in range(420, 1500, 60)})
    pts = [[t, ask, 1.0 - bid] for t, (bid, ask) in sorted(books.items())]
    reg = b.replay(pts, 0, 10_000, 1.0)
    assert reg["fills"] == 200.0 and reg["pnl_6min"] == pytest.approx(-9.0 - 3.0)   # as registered: marked at 420 s
    post = b.replay_post_hoc(pts, 0, 10_000, 1.0, 0)
    assert post["fills"] == 200.0 and post["pnl_6min"] == pytest.approx(-5.0 - 3.0)  # marked at 360 s
    assert post["skipped"]["no_fill_point"] >= 1                                 # the quote at 60 s has no point a minute on
    gap = [[0, 0.52, 0.50], [60, 0.52, 0.50]] + [[t, 0.46, 0.56] for t in range(180, 1500, 60)]
    assert b.replay(gap, 0, 10_000, 1.0)["fills"] == 100.0                       # as registered: a two-minute step fills
    assert b.replay_post_hoc(gap, 0, 10_000, 1.0, 0)["fills"] == 0.0
    # The stamp at 360 s is missing, so the first quote has no point six minutes on. By position it is marked at 420 s.
    holed = [p for p in _pts(DROP + [(0.44, 0.46)] * 4) if p[0] != 360]
    assert b.replay(holed, 0, 10_000, 1.0)["fills"] == 100.0                     # as registered
    post = b.replay_post_hoc(holed, None, 10_000, 1.0, 0)
    assert post["fills"] == 0.0 and post["pnl_settlement"] is None and post["skipped"]["no_mark_point"] >= 1
    whole = b.replay_post_hoc(_pts(DROP), 0, 10_000, 1.0, 0)                     # twelve points a minute apart
    assert whole["minutes"] == 6 and whole["skipped"]["no_mark_point"] == 5 and whole["skipped"]["no_fill_point"] == 1


def test_a_feed_with_two_points_a_minute_is_quoted_once_a_minute():
    q = [(0.50, 0.52), (0.44, 0.46), (0.44, 0.46), (0.44, 0.46)] + [(0.40, 0.42)] * 12
    minute = b.replay_post_hoc(_pts(q), 0, 10_000, 1.0, 0)
    dense = b.replay_post_hoc(_pts([x for x in q for _ in range(2)], step=30), 0, 10_000, 1.0, 0)
    assert minute["fills"] == dense["fills"] == 200.0
    assert minute["pnl_6min"] == pytest.approx(-12.0) and dense["pnl_6min"] == pytest.approx(-12.0)
    assert minute["minutes"] == dense["minutes"]
    shuffled = b.replay_post_hoc(list(reversed(_pts(q))), 0, 10_000, 1.0, 0)     # stored order does not matter
    assert shuffled["fills"] == 200.0 and shuffled["pnl_6min"] == pytest.approx(-12.0)


def test_the_post_hoc_caps_follow_the_registered_cap_rule_and_none_means_uncapped():
    pts = _pts(CHEAP_THEN_DEAR)
    assert b.replay_post_hoc(pts, 0, 1000, 0.10, 0)["fills"] == 100.0
    assert b.replay_post_hoc(pts, 0, 1000, 0.10, 0)["cap_reached_s"] == 60       # spent on the first fill, a minute in
    assert b.replay_post_hoc(pts, 0, 250, 1.00, 0)["fills"] == 250.0
    unc = b.replay_post_hoc(pts, 0, 250, None, 0)
    assert unc["fills"] == 300.0 and unc["cap_reached_s"] is None and unc["pnl_6min"] == pytest.approx(-57.5)
    assert b.replay_post_hoc(pts, 0, 0, None, 0)["fills"] == 300.0               # no cap reads no volume
    assert b.replay_post_hoc([], 0, 1000, 0.10, 0)["fills"] == 0.0


def test_a_sell_fills_when_the_next_bid_reaches_our_ask_in_both_replays():
    q = [(0.50, 0.52), (0.56, 0.58)] + [(0.56, 0.58)] * 10                      # the book rises through our 0.52 ask
    for r in (b.replay(_pts(q), 1, 10_000, 1.0), b.replay_post_hoc(_pts(q), 1, 10_000, 1.0, 0)):
        assert r["fills"] == 100.0 and r["pnl_6min"] == pytest.approx(-100 * (0.57 - 0.52))
        assert r["pnl_settlement"] == pytest.approx(-100 * (1.0 - 0.52))


def test_the_inventory_limit_refuses_the_sixth_fill_on_one_side_in_both_replays():
    stairs = [(0.90 - 0.10 * i, 0.92 - 0.10 * i) for i in range(7)] + [(0.30, 0.32)] * 10   # six drops in six minutes
    assert b.replay(_pts(stairs), 0, 100_000, 1.0)["fills"] == 500.0
    assert b.replay_post_hoc(_pts(stairs), 0, 100_000, None, 0)["fills"] == 500.0
    turn = stairs[:6] + [(0.60, 0.62), (0.50, 0.52)] + [(0.50, 0.52)] * 10          # a sale at 0.42 frees room for one more buy
    assert b.replay(_pts(turn), 0, 100_000, 1.0)["fills"] == 700.0
    assert b.replay_post_hoc(_pts(turn), 0, 100_000, None, 0)["fills"] == 700.0


def test_the_post_hoc_replay_skips_wide_books_and_the_rails_as_registered():
    wide = [(0.40, 0.60), (0.30, 0.35)] + [(0.30, 0.35)] * 10                   # a 20c spread is not quoted into
    rail = [(0.0, 0.03), (0.05, 0.06)] + [(0.05, 0.06)] * 10                    # no bid at all: the ask alone is not quoted
    for q, why in ((wide, "wide"), (rail, "rail")):
        assert b.replay(_pts(q), 0, 10_000, 1.0)["fills"] == 0.0
        r = b.replay_post_hoc(_pts(q), 0, 10_000, 1.0, 0)
        assert r["fills"] == 0.0 and r["skipped"][why] == 1


def test_the_post_hoc_replay_counts_dollars_at_risk_and_marks_taken_off_a_book():
    high = [(0.90, 0.92), (0.84, 0.86)] + [(0.84, 0.86)] * 10                   # a buy at 0.90 risks 10 cents a contract
    r = b.replay_post_hoc(_pts(high), 1, 10_000, 1.0, 0)
    assert r["fills"] == 100.0 and r["at_risk_usd"] == pytest.approx(10.0) and r["marked_off_book"] == 0.0
    locked_mark = [(0.50, 0.52), (0.44, 0.46)] + [(0.44, 0.46)] * 4 + [(0.45, 0.45)] * 6
    r = b.replay_post_hoc(_pts(locked_mark), 0, 10_000, 1.0, 0)                 # a locked point is still the six-minute mark
    assert r["fills"] == 100.0 and r["pnl_6min"] == pytest.approx(-5.0) and r["marked_off_book"] == 100.0


# ------------------------------------------------------------------------ the post-hoc block: the family ----

def test_post_hoc_family_numbers_are_pinned_and_differ_from_the_registered_ones_on_locked_minutes():
    locked_then_drop = [(0.50, 0.50)] * 3 + [(0.50, 0.51)] + [(0.40, 0.41)] * 12
    rows = [_row("gold", _day(1), locked_then_drop, volume=5000.0), _row("gold", _day(2), QUIET, volume=5000.0)]
    wp = _wpool("gold")
    reg = b.pickoff_family(rows, draws=50)["gold"]["cap10"]
    assert reg["median_share_needed"] == pytest.approx(-0.5 * 9.5 / wp)          # as registered: a gain, the cap spent on phantoms
    post = b.post_hoc_family(rows, draws=400)
    assert "not the registered procedure" in post["label"] and "never used for the verdict" in post["label"]
    assert set(ASSETS) <= set(post) and "locked or crossed" in post["rules"]
    g = post["gold"]
    assert g["windows"] == 2 and g["excluded"] == {"slug_not_parsed": 0, "no_points": 0, "no_volume": 0}
    for label in ("uncapped", "cap10", "cap100"):
        c = g[label]
        assert c["median_share_needed"] == pytest.approx(0.5 * 9.5 / wp) and c["ci95"] == pytest.approx([0.0, 9.5 / wp])
        assert c["pooled_share_needed"] == pytest.approx(0.5 * 9.5 / wp)
        assert c["fills_per_window"] == 50.0 and c["loss_per_filled_contract_cents"] == pytest.approx(9.5)
        assert c["fills_over_volume"] == pytest.approx(0.01)
    assert g["uncapped"]["cap_binds_windows"] is None and g["cap10"]["cap_binds_windows"] == 0
    assert g["one_tick_back_uncapped"]["loss_ratio"] == pytest.approx(8.5 / 9.5)
    assert g["one_tick_back_uncapped"]["fills_ratio"] == pytest.approx(1.0)
    assert g["skipped_minutes"]["locked_or_crossed"] == 3
    assert "one_tick_back_loss_ratio" not in g["cap10"] and "one_tick_back_loss_ratio" not in g["cap100"]


def test_a_static_locked_book_fills_nothing_in_the_post_hoc_block():
    rows = [_row("gold", _day(i), [(0.50, 0.50)] * 16) for i in range(3)]
    reg = b.pickoff_family(rows, draws=50)["gold"]["cap100"]
    assert reg["fills_per_window"] == 1000.0 and reg["cap_binds_windows"] == 3   # as registered: phantom round trips to the cap
    g = b.post_hoc_family(rows, draws=50)["gold"]
    for label in ("uncapped", "cap10", "cap100"):
        assert g[label]["fills_per_window"] == 0.0 and g[label]["median_share_needed"] == 0.0
        assert g[label]["loss_per_filled_contract_cents"] is None
        assert "-" not in json.dumps([g[label]["median_share_needed"], g[label]["pooled_share_needed"], g[label]["ci95"]])
    assert g["quoted_minutes_per_window"] == 0.0 and g["skipped_minutes"]["locked_or_crossed"] == 48
    assert g["max_contracts_in_a_minute"] == 0.0 and g["one_tick_back_uncapped"]["loss_ratio"] is None


def test_the_post_hoc_cap_cells_count_where_the_cap_binds_and_how_soon():
    rows = [_row("silver", _day(i), CHEAP_THEN_DEAR, volume=1000.0) for i in range(3)]
    s = b.post_hoc_family(rows, draws=50)["silver"]
    wp = _wpool("silver")
    assert s["cap10"]["cap_binds_windows"] == 3 and s["cap10"]["median_hours_to_cap"] == pytest.approx(60 / 3600)
    assert s["cap10"]["median_share_needed"] == pytest.approx(0.50 / wp)
    assert s["cap100"]["cap_binds_windows"] == 0 and s["cap100"]["median_hours_to_cap"] is None
    assert s["uncapped"]["median_share_needed"] == pytest.approx(57.50 / wp)
    assert s["uncapped"]["fills_over_volume"] == pytest.approx(0.3)
    # One tick back with no cap: the cheap first fill is missed and the two dear ones are taken a cent lower. At the 10%
    # cap the back quote would spend the same 100 contracts on the first dear fill, which is not a comparison of fills.
    assert s["one_tick_back_uncapped"] == {"loss_ratio": pytest.approx(55.0 / 57.5), "fills_ratio": pytest.approx(2 / 3),
                                           "fills_per_window": 200.0}
    # Dollars at risk beside the contract cap: 100 contracts at 0.50 are 50 dollars against a venue bound of
    # min(notional, contracts - notional) = 500 dollars.
    assert s["cap10"]["at_risk_vs_venue_bound"] == {"windows": 3, "median_ratio": pytest.approx(0.1), "windows_over_1": 0}
    assert s["cap10"]["marked_off_book_share"] == 0.0
    # The bound is the smaller side: 960 dollars of notional on 1000 contracts leaves 40. A notional that cannot be
    # dollars at the Yes price, or none at all, takes the window out of the comparison.
    rows[0]["notional"], rows[1]["notional"], rows[2]["notional"] = 960.0, 1500.0, None
    a = b.post_hoc_family(rows, draws=50)["silver"]["cap10"]["at_risk_vs_venue_bound"]
    assert a == {"windows": 1, "median_ratio": pytest.approx(50.0 / 40.0), "windows_over_1": 1}


def test_a_slug_that_does_not_parse_drops_the_window_from_the_post_hoc_block_loudly():
    bad = dict(_row("gold", _day(2), DROP), slug="gold-daily-window")
    rows = [_row("gold", _day(1), DROP), bad]
    g = b.post_hoc_family(rows, draws=50)["gold"]
    assert g["windows"] == 1 and g["excluded"]["slug_not_parsed"] == 1 and g["slugs_not_parsed"] == ["gold-daily-window"]
    assert g["uncapped"]["median_share_needed"] == pytest.approx(5.0 / _wpool("gold"))


def test_a_late_start_window_reads_nothing_after_the_close_in_the_post_hoc_family():
    o = _open(_day(1))
    live = [[t, 0.52, 0.50] for t in range(o + 600, o + b.WINDOW_S, 60)]
    settled = [[t, 0, 1] for t in range(o + b.WINDOW_S, o + 86_400 + 1, 60)]
    rows = [{"asset": "wti", "slug": _slug("wti", _day(1)), "shares_traded": 10_000.0, "settlement": 0, "points": live + settled}]
    assert b.pickoff_family(rows, draws=20)["wti"]["cap100"]["loss_usd_per_window"] == pytest.approx(50.0)   # as registered
    assert b.post_hoc_family(rows, draws=20)["wti"]["cap100"]["loss_usd_per_window"] == 0.0


def test_stamp_evidence_counts_the_end_and_open_stamps():
    o1, o2 = _open(_day(1)), _open(_day(2))
    a = {"asset": "gold", "slug": _slug("gold", _day(1)), "shares_traded": 100.0, "settlement": 1,
         "points": [[o1, 0.52, 0.50], [o1 + b.WINDOW_S - 60, 0.99, 0.02], [o1 + b.WINDOW_S, 1, 0]]}
    c = {"asset": "wti", "slug": _slug("wti", _day(2)), "shares_traded": 100.0, "settlement": 0,
         "points": [[o2 + 60, 0.52, 0.50], [o2 + b.WINDOW_S - 60, 0, 1], [o2 + b.WINDOW_S, 0.03, 0.98]]}
    o3 = _open(_day(3))
    d = {"asset": "silver", "slug": _slug("silver", _day(3)), "shares_traded": 100.0, "settlement": None,
         "points": [[o3, 0.98, 0.02], [o3 + b.WINDOW_S, 0, 1]]}                 # a locked placeholder at the open, no settlement
    e = b.stamp_evidence([a, c, d, {"asset": "gold", "slug": "unreadable", "settlement": 0, "points": [[0, 0.5, 0.5]]}])
    assert e["windows"] == 3
    assert e["end_stamp"] == {"present": 2, "shows_settled_value": 1}
    assert e["minute_before_end"] == {"present": 2, "shows_settled_value": 1}
    assert e["open_stamp"] == {"present": 2, "two_sided_book": 1}
    assert "unknown offset" in e["reading"]


def test_the_harness_statistic_carries_the_post_hoc_block_and_the_stamp_counts(few_draws):
    rows = _family_rows(lambda i: CHEAP_THEN_DEAR)
    stat = b.b19_pmus_pickoff_replay(_Arch(rows))[0]
    post = stat["post_hoc"]
    assert "never used for the verdict" in post["label"]
    for a in ASSETS:
        assert post[a]["windows"] == 23
        assert {"uncapped", "cap10", "cap100", "one_tick_back_uncapped"} <= set(post[a])
        assert post[a]["uncapped"]["median_share_needed"] == pytest.approx(57.50 / _wpool(a))
    assert post["stamp_evidence"]["windows"] == 92 and post["stamp_evidence"]["open_stamp"]["present"] == 92
    json.dumps(stat)                                                            # the statistic goes into the ledger as JSON


# ------------------------------------------------------------------- the result of record, where the data is ----

_ROOT = Path(__file__).resolve().parents[1]
_BUNDLE_FILE = _ROOT / "mandel" / "archive" / "data" / f"{b.BUNDLE}.jsonl.gz"
_BUNDLE_SHA = "99a8dfa370cf6504f9894ed965dbaf99bc6d08412ae806e6188aca0ea12f2785"
_RECORD_FILE = _ROOT / "mandel" / "state" / "experiments.jsonl"


def _recorded_statistic():
    if not _RECORD_FILE.exists():
        return None
    for line in _RECORD_FILE.read_text(encoding="utf-8").splitlines():
        if '"X-9bfeef7c"' in line:
            return json.loads(line)["statistic"]
    return None


def _same(a, c, path=""):
    if isinstance(a, dict):
        return [m for k in a for m in (_same(a[k], c[k], f"{path}/{k}") if k in c else [f"{path}/{k} missing"])]
    if isinstance(a, list):
        return [m for i, (x, y) in enumerate(zip(a, c)) for m in _same(x, y, f"{path}[{i}]")]
    if isinstance(a, float) or isinstance(c, float):
        return [] if abs(a - c) <= 1e-12 else [f"{path}: {a} recorded, {c} now"]
    return [] if a == c else [f"{path}: {a} recorded, {c} now"]


def test_the_harness_is_still_mapped_to_its_theory_and_its_bundle():
    assert b.HARNESSES == {"b19_pmus_pickoff_replay": b.b19_pmus_pickoff_replay}
    assert b.THEORY_MAP == {"T-971": "b19_pmus_pickoff_replay"}
    assert b.BUNDLE == "pmus-daily-updown-minute-history-2026-12-22" and b.MIN_N == 90
    assert b.CAPS == (("cap10", 0.10), ("cap100", 1.00)) and b.WINDOW_S == 81_900


def test_the_registered_statistic_still_reproduces_the_result_of_record():
    """Runs only where the local, uncommitted bundle is present with the content the result was computed on. The
    intervals also depend on numpy's generator stream, so a numpy release that changes the stream will show here."""
    recorded = _recorded_statistic()
    if recorded is None or not _BUNDLE_FILE.exists():
        pytest.skip("the bundle or the result of record is not in this checkout")
    with gzip.open(_BUNDLE_FILE, "rt", encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    content = hashlib.sha256()                                                  # the archive's content hash, as its INDEX holds it
    for r in rows:
        content.update(json.dumps(r, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8"))
    if content.hexdigest() != _BUNDLE_SHA:
        pytest.skip("the local bundle is not the one the result of record was computed on")
    rows = [r["value"] if "value" in r and "asset" not in r else r for r in rows]
    fam = b.pickoff_family([r for r in rows if r.get("asset") in b.POOLS])
    assert _same({k: v for k, v in recorded.items() if k in b.POOLS}, fam) == []
    assert sum(fam[a]["windows"] for a in b.POOLS) == 92
    assert sum(fam[a]["cap10"]["cap_binds_windows"] for a in b.POOLS) == 92
    assert b.registered_verdict({a: fam[a]["cap10"] for a in b.POOLS}) == "inconclusive"
    assert b.registered_verdict({a: fam[a]["cap100"] for a in b.POOLS}) == "supported"
