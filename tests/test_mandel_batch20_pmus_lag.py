"""T-975 (b20_pmus_quote_lag): made-up rows only, no network, no archive bundle."""

import math
from pathlib import Path

import pytest

from mandel.experiments import batch20_pmus_lag as b

S = 1_794_525_300                      # a window start at 23:15:00 UTC
END = S + 81_900                       # 22:00:00 UTC the next day
D = 1e-4                               # background one-minute log move


# ------------------------------------------------------------------------------------------------ stamp check rows

def _stamp_rows(lo=-1.0, hi=1.2, copies=40, ref_polls=60, by=None, **over):
    """Two markets read live around 6 minute ends. lo / hi: seconds from the minute's end to the last non-final read of a
    point and to the first response in which a newer point had moved on. by = {market: (lo, hi)} overrides one market."""
    both = (lo, hi)
    t0 = 1_797_927_780
    rows = [{"kind": "session", "session": "live-1", "start": t0, "minutes": 6, "requests": 600, "first_sent": t0 - 5.0, "last_recv": t0 + 365.0,
             "clock_lo": over.get("clock_lo", 0.0), "clock_hi": over.get("clock_hi", 0.0)}]
    for asset in b.ASSETS:
        for k in range(ref_polls):
            sent = t0 + 6.3 * k + 0.4
            first = int(sent) - 15                                   # 16 candles, the newest is the second in progress
            rows.append({"kind": "ref_poll", "session": "live-1", "asset": asset, "sent": sent, "recv": sent + 0.06, "first": first, "n": 16,
                         "unticked": [first + 15], "final_unticked": [], "close_diff": []})
        lo, hi = (by or {}).get(asset, both)
        for m in range(6):
            stamp = t0 + 60 * m
            end = stamp + 60
            rows.append({"kind": "ph_point", "session": "live-1", "market": asset, "stamp": stamp, "first_seen": stamp + 0.1, "not_yet": stamp - 1.0,
                         "last_nonfinal_sent": end + lo if m == 2 else None, "first_final_recv": end + 0.1, "reads": 12, "reads_after_end": 6,
                         "nonfinal_after_end": 0, "last_nonfinal_after_end_sent": None, "fetch_agrees": True})
            rows.append({"kind": "ph_end", "session": "live-1", "market": asset, "stamp": stamp, "src": "ph",
                         "lo": end + lo if m == 2 else None, "hi": end + hi if m == 4 else end + 30.0, "case": "store"})
            rows.append({"kind": "ph_end", "session": "live-1", "market": asset, "stamp": stamp, "src": "mkt", "lo": end - 9.0, "hi": end + 9.0, "case": "span"})
    for k in range(copies):
        rows.append({"kind": "anchor", "session": "live-1", "market": "gold", "source": "bbo", "t": t0 + 30.0 * k, "case": "same", "bound": None,
                     "copy_display_differs": False})
    return rows


def test_both_stamps_pin_on_a_clean_live_record_and_the_quote_shift_is_one_minute():
    pin = b.stamp_pin(_stamp_rows())
    assert pin["pinned"] and pin["quote_offset_s"] == 60 and pin["why"] == ""
    h = pin["history"]
    assert h["freeze_lower_s"] == pytest.approx(-1.0) and h["freeze_upper_s"] == pytest.approx(1.2) and h["width_s"] == pytest.approx(2.2)
    assert h["points_that_changed_after_first_read"] == {"gold": 1, "wti": 1}
    assert h["first_served_after_stamp_s"] == [pytest.approx(0.1), pytest.approx(0.1)]
    r = pin["reference"]["gold"]
    assert r["pinned"] and r["unticked_after_5s"] == 0 and r["labels_in_future"] == 0 and r["labels_at_or_before_send"] == 60
    assert r["checks_5s"] == 660 and r["longest_seen_missing_s"] == pytest.approx(0.9, abs=1e-4)      # the second in progress, never an old one


def test_the_pin_is_an_interval_at_most_five_seconds_wide_with_evidence_on_both_sides():
    assert b.stamp_pin(_stamp_rows(lo=-3.0, hi=2.0))["pinned"]                       # exactly 5.0 s wide
    wide = b.stamp_pin(_stamp_rows(lo=-3.0, hi=2.01))
    assert not wide["pinned"] and wide["quote_offset_s"] is None and "5.01 s wide" in wide["why"]
    assert wide["history"]["every_bound_within_5s"] is True                         # the looser reading is reported and never decides
    for m in b.ASSETS:
        bm = wide["history"]["freeze_by_market"][m]
        assert bm["lower_s"] == pytest.approx(-3.0) and bm["upper_s"] == pytest.approx(2.01) and bm["width_s"] == pytest.approx(5.01)
    assert not b.stamp_pin(_stamp_rows(lo=0.5, hi=0.4))["pinned"]                    # the two bounds contradict each other
    far = b.stamp_pin(_stamp_rows(lo=-5.5, hi=-1.0))                                 # 4.5 s wide but further than 5 s from the minute's end
    assert not far["pinned"] and far["history"]["every_bound_within_5s"] is False
    rows = [r for r in _stamp_rows() if not (r["kind"] == "ph_end" and r["src"] == "ph" and r["lo"] is not None)]
    one_sided = b.stamp_pin(rows)
    assert not one_sided["pinned"] and one_sided["history"]["freeze_lower_s"] is None and "both sides" in one_sided["why"]


def test_each_market_needs_its_own_bracket_and_the_pooled_one_pins_nothing():
    """The live record's shape: pooled over the two markets the bracket is narrow, but one market's own upper bound
    lies more than 5 s after the minute's end."""
    pin = b.stamp_pin(_stamp_rows(by={"gold": (-1.9, 5.2), "wti": (-1.0, 2.0)}))
    h = pin["history"]
    assert h["freeze_lower_s"] == pytest.approx(-1.0) and h["freeze_upper_s"] == pytest.approx(2.0) and h["width_s"] == pytest.approx(3.0)
    assert not pin["pinned"] and pin["quote_offset_s"] is None
    assert "gold: the freeze is bracketed only to between -1.90 s and +5.20 s" in pin["why"] and "wti:" not in pin["why"]
    assert h["bounds_within_5s_by_market"] == {"gold": False, "wti": True} and h["every_bound_within_5s"] is False
    assert h["freeze_by_market"]["gold"]["width_s"] == pytest.approx(7.1) and h["freeze_by_market"]["gold"]["upper_events_within_5s"] == 0
    assert h["freeze_by_market"]["wti"]["upper_events_within_5s"] == 1 and h["freeze_by_market"]["wti"]["lower_events_within_5s"] == 1
    text = b._pin_text(pin)
    assert "Own bracket of gold: -1.90 s to +5.20 s, 7.10 s wide" in text and "not both bounds are inside 5 s" in text
    assert "pins nothing" in text and "fails for gold." in text and "Each bound is inside" not in text
    # each market narrow by itself but 5 s wide only when pooled the other way round: both pin
    assert b.stamp_pin(_stamp_rows(by={"gold": (-3.0, 2.0), "wti": (-2.0, 3.0)}))["pinned"]
    # one market inside 5 s on each side but 5.01 s wide: the looser reading holds for it and still does not pin
    wide = b.stamp_pin(_stamp_rows(by={"wti": (-3.0, 2.01)}))
    assert not wide["pinned"] and wide["history"]["every_bound_within_5s"] is True and "holds for every market." in b._pin_text(wide)
    # a market with no bracket of its own is not covered by the other market's
    rows = [r for r in _stamp_rows() if not (r["kind"] == "ph_end" and r["src"] == "ph" and r["market"] == "gold" and r["lo"] is not None)]
    alone = b.stamp_pin(rows)
    assert not alone["pinned"] and "gold: no live quote change" in alone["why"] and alone["history"]["freeze_lower_s"] == pytest.approx(-1.0)
    assert alone["history"]["every_bound_within_5s"] is False and "Own bracket of gold: not closed on both sides." in b._pin_text(alone)
    # brackets that do not overlap across the markets are an inconsistent pair
    apart = b.stamp_pin(_stamp_rows(by={"gold": (-4.0, -2.0), "wti": (1.0, 3.0)}))
    assert not apart["pinned"] and "pooled over the markets the two bounds contradict" in apart["why"]


def test_the_second_witness_never_pins_the_stamp_by_itself():
    rows = _stamp_rows(lo=-30.0, hi=30.0)
    for r in rows:
        if r["kind"] == "ph_end" and r["src"] == "mkt":
            r["lo"], r["hi"] = r["stamp"] + 60 - 0.5, r["stamp"] + 60 + 0.5
    pin = b.stamp_pin(rows)
    assert not pin["pinned"] and pin["history"]["market_quote_witness"]["lower_s"] == pytest.approx(-0.5)


def test_clock_bounds_widen_the_interval_never_narrow_it():
    pin = b.stamp_pin(_stamp_rows(lo=-1.0, hi=1.2, clock_lo=-0.2, clock_hi=0.3))
    assert pin["history"]["freeze_lower_s"] == pytest.approx(-1.2) and pin["history"]["freeze_upper_s"] == pytest.approx(1.5)


@pytest.mark.parametrize("edit,word", [
    (lambda p: p.update(last_nonfinal_after_end_sent=p["stamp"] + 60 + 5.0, nonfinal_after_end=1), "still changed"),
    (lambda p: p.update(fetch_agrees=False), "later fetch"),
    (lambda p: p.update(reads_after_end=1), "fewer than twice"),
])
def test_a_point_that_is_not_frozen_after_its_minute_breaks_the_pin(edit, word):
    rows = _stamp_rows()
    edit(next(r for r in rows if r["kind"] == "ph_point"))
    pin = b.stamp_pin(rows)
    assert not pin["pinned"] and word in pin["why"]


def test_a_change_under_five_seconds_after_the_minute_end_is_reported_but_allowed():
    rows = _stamp_rows()
    p = next(r for r in rows if r["kind"] == "ph_point")
    p.update(last_nonfinal_after_end_sent=p["stamp"] + 60 + 4.9, nonfinal_after_end=1)
    pin = b.stamp_pin(rows)
    assert pin["pinned"] and pin["history"]["latest_change_after_minute_end_s"] == pytest.approx(4.9)


def test_each_market_must_show_the_point_changing_inside_its_minute():
    rows = _stamp_rows()
    for r in rows:
        if r["kind"] == "ph_point" and r["market"] == "wti":
            r["last_nonfinal_sent"] = None
    pin = b.stamp_pin(rows)
    assert not pin["pinned"] and "no wti point" in pin["why"]


def test_cached_copies_must_show_the_display_quote_equal_to_the_book():
    rows = _stamp_rows()
    next(r for r in rows if r["kind"] == "anchor")["copy_display_differs"] = True
    assert "differs from the book" in b.stamp_pin(rows)["why"]
    few = b.stamp_pin(_stamp_rows(copies=39))
    assert not few["pinned"] and "only 39 cached copies" in few["why"]


def test_reference_stamp_fails_on_a_late_tick_a_revision_a_future_label_or_too_few_checks():
    def first_poll(rows):
        return next(r for r in rows if r["kind"] == "ref_poll" and r["asset"] == "gold")

    rows = _stamp_rows()
    p = first_poll(rows)
    p["unticked"] = [p["first"] + 10, p["first"] + 15]              # 5.4 s after its stamp and still no tick, ticked in the end
    late = b.stamp_pin(rows)
    assert not late["pinned"] and late["reference"]["gold"]["unticked_after_5s"] == 1 and late["reference"]["wti"]["pinned"]
    assert "1 late" in late["why"]

    rows = _stamp_rows()
    p = first_poll(rows)
    p["unticked"], p["final_unticked"] = [p["first"] + 10, p["first"] + 15], [p["first"] + 10]      # never published: not a late tick
    assert b.stamp_pin(rows)["pinned"]

    rows = _stamp_rows()
    p = first_poll(rows)
    p["unticked"] = [p["first"] + 11, p["first"] + 15]              # 4.4 s old: inside the 5 s allowance
    ok = b.stamp_pin(rows)
    assert ok["pinned"] and ok["reference"]["gold"]["longest_seen_missing_s"] == pytest.approx(4.4)

    rows = _stamp_rows()
    first_poll(rows)["close_diff"] = [first_poll(rows)["first"] + 3]
    assert b.stamp_pin(rows)["reference"]["gold"]["revised_after_5s"] == 1 and not b.stamp_pin(rows)["pinned"]

    rows = _stamp_rows()
    first_poll(rows)["first"] += 2                                   # the newest label is a second after the response arrived
    assert b.stamp_pin(rows)["reference"]["gold"]["labels_in_future"] == 1 and not b.stamp_pin(rows)["pinned"]

    assert not b.stamp_pin(_stamp_rows(ref_polls=40))["pinned"]      # 40 polls x 11 old candles = 440 checks < 500
    no_wti = [r for r in _stamp_rows() if not (r["kind"] == "ref_poll" and r["asset"] == "wti")]
    assert "wti was not read live" in b.stamp_pin(no_wti)["why"]


# ------------------------------------------------------------------------------------------------ the statistic

def _ref_row(start, slug=None, jumps=None, open_=100.0, gaps=()):
    """A reference window whose one-minute log moves alternate +D, -D, plus level jumps {minute index: log jump}."""
    level, ref = 0.0, []
    for i in range(1366):
        level += (jumps or {}).get(i, 0.0)
        ref.append(None if i in gaps else open_ * math.exp(level + (D if i % 2 else 0.0)))
    return {"asset": "gold", "start": start, "end": start + 81_900, "slug": slug, "open": open_, "ref": ref}


def _priors(n, asset="gold"):
    return [{**_ref_row(S - 86_400 * (n - k)), "asset": asset} for k in range(n)]


def _book(mids, spread=0.02, start=S):
    """Stored points [stamp, ask, 1 - bid]: stamp start + 60 j holds the quote at the END of that minute."""
    return [[start + 60 * j, round(m + spread / 2, 4), round(1.0 - (m - spread / 2), 4)] for j, m in enumerate(mids)]


def test_minute_moves_skip_minutes_without_a_published_tick():
    row = _ref_row(S, gaps={5})
    ts = [t for t, _ in b.minute_moves(row)]
    assert S + 60 * 5 not in ts and S + 60 * 6 not in ts and S + 60 * 4 in ts and S + 60 * 7 in ts and len(ts) == 1363
    assert b.minute_moves(row)[0] == (S + 60, pytest.approx(D))


def test_event_needs_a_move_strictly_over_two_standard_deviations_of_the_same_hour():
    prior = _priors(5)
    sd = b.hour_sds(prior)[b.hour_of(S + 60 * 100)]
    assert sd == pytest.approx(D, rel=0.01)
    assert b.hour_of(S + 60) == 23 and b.hour_of(S + 60 * 45) == 23 and b.hour_of(S + 60 * 46) == 0      # the hour the minute STARTS in
    ev = b.event_minutes(_ref_row(S, jumps={100: 10 * D, 400: -10 * D}), prior)
    assert [(e["T"], e["sign"]) for e in ev] == [(S + 60 * 100, 1), (S + 60 * 400, -1)]
    over = b.event_minutes(_ref_row(S, jumps={100: 2 * sd + D + 1e-9}), prior)          # that minute's background move is -D
    under = b.event_minutes(_ref_row(S, jumps={100: 2 * sd + D - 1e-9}), prior)
    assert [e["T"] for e in over] == [S + 60 * 100] and over[0]["r"] == pytest.approx(2 * sd + 1e-9, abs=1e-12) and under == []


def test_a_move_of_exactly_two_standard_deviations_is_not_an_event(monkeypatch):
    row = {"asset": "gold", "start": S, "end": END, "slug": None, "open": 1.0, "ref": [1.0, math.e]}
    assert b.minute_moves(row) == [(S + 60, 1.0)]                                # a log move of exactly 1
    monkeypatch.setattr(b, "hour_sds", lambda prior: {23: 0.5})
    assert b.event_minutes(row, []) == []                                        # 1.0 is not over 2 x 0.5
    monkeypatch.setattr(b, "hour_sds", lambda prior: {23: 0.4999})
    assert [e["T"] for e in b.event_minutes(row, [])] == [S + 60]


def test_an_hour_with_under_sixty_prior_moves_has_no_threshold_and_no_event():
    thin = [{**r, "ref": r["ref"][:20] + [None] * 1346} for r in _priors(5)]           # 19 moves a window, all in hour 23
    assert b.hour_sds(thin).keys() == {23}                                              # 95 moves: enough for hour 23 only
    assert b.event_minutes(_ref_row(S, jumps={10: 10 * D, 100: 10 * D}), thin)[0]["T"] == S + 600
    assert len(b.event_minutes(_ref_row(S, jumps={10: 10 * D, 100: 10 * D}), thin)) == 1
    assert b.event_minutes(_ref_row(S, jumps={10: 10 * D}), [{**r, "ref": r["ref"][:12] + [None] * 1354} for r in _priors(5)]) == []   # 55 moves


def test_events_under_ten_minutes_apart_are_one_event_at_the_first_minute():
    ev = [{"T": 1000, "sign": 1}, {"T": 1300, "sign": -1}, {"T": 1899, "sign": -1}, {"T": 2499, "sign": 1}, {"T": 3100, "sign": 1}]
    out = b.merge_events(ev)
    assert [(e["T"], e["sign"], e["merged"]) for e in out] == [(1000, 1, 3), (2499, 1, 1), (3100, 1, 1)]     # 1899 -> 2499 is 600 s: not merged


def test_point_exclusions_mid_band_spread_and_crossed_or_one_sided_books():
    assert b.point_ok(0.51, 0.49) and b.point_ok(0.55, 0.50)                     # a 5c spread is allowed
    assert not b.point_ok(0.56, 0.50)                                           # over 5c
    assert b.point_ok(0.06, 0.04) and not b.point_ok(0.05, 0.04)                # mid 0.05 in, 0.045 out
    assert b.point_ok(0.96, 0.94) and not b.point_ok(0.97, 0.94)
    assert not b.point_ok(0.49, 0.51) and not b.point_ok(0.50, 0.0) and not b.point_ok(1.0, 0.99)
    assert b.point_ok(0.50, 0.50)                                               # a locked quote has a mid


def test_completion_uses_the_points_that_describe_t_minus_60_t_and_t_plus_300_not_equal_stamps():
    """Look-ahead guard. The stored point stamped M is the quote at M + 60. For a reference minute that ends at T the
    'before' quote is the point stamped T - 120; a join on equal stamps would take the point stamped T - 60, which
    already holds the whole reaction."""
    T = S + 60 * 100
    mids = [0.50] * 1366
    mids[99] = 0.54                     # stamp T - 60: the quote at T
    for j in range(100, 104):
        mids[j] = 0.545
    for j in range(104, 1366):
        mids[j] = 0.55                  # stamp T + 240: the quote at T + 300
    book = b.described(_book(mids), 60)
    times = [p[0] for p in book]
    term, why = b.completion_term({"T": T, "sign": 1}, book, times, END)
    assert why == "used" and term == (pytest.approx(0.04), pytest.approx(0.05))
    naive = b.described(_book(mids), 0)                                          # equal stamps: before is already 0.54
    assert b.completion_term({"T": T, "sign": 1}, naive, [p[0] for p in naive], END)[0] == (pytest.approx(0.005), pytest.approx(0.01))
    assert b.completion_term({"T": T, "sign": -1}, book, times, END)[0] == (pytest.approx(-0.04), pytest.approx(-0.05))


def test_an_event_with_a_missing_or_excluded_point_is_dropped_not_filled_from_a_later_one():
    T = S + 60 * 100
    mids = [0.50] * 1366

    def term(points, end=END):
        book = b.described(points, 60)
        return b.completion_term({"T": T, "sign": 1}, book, [p[0] for p in book], end)[1]

    pts = _book(mids)
    assert term(pts) == "used"
    assert term([p for p in pts if p[0] != T - 120]) == "no_before"            # the point stamped T - 180 is not used instead
    assert term([p for p in pts if p[0] != T - 60]) == "no_after"
    assert term([p for p in pts if p[0] != T + 240]) == "no_five"
    wide = [list(p) for p in pts]
    wide[99] = [T - 60, 0.56, 0.50]                                             # bid 0.50, ask 0.56
    assert term(wide) == "after_excluded"
    rail = [list(p) for p in pts]
    rail[104] = [T + 240, 0.97, 0.04]                                           # mid 0.965
    assert term(rail) == "five_excluded"
    low = [list(p) for p in pts]
    low[98] = [T - 120, 0.04, 0.97]
    assert term(low) == "before_excluded"
    assert term(pts, end=T + 299) == "past_end" and term(pts, end=T + 300) == "used"
    assert b.described([[T, None, 0.5], [T + 60, 0.5, None], [T + 120, 0.51, 0.51]], 60) == [(T + 180, 0.51, pytest.approx(0.49))]


def test_fee_fair_value_and_the_taker_rule():
    assert b.fee(0.6) == pytest.approx(0.0695 * 0.24)
    assert b.fair_up(100.0, 100.0, 1e-4, 3600) == pytest.approx(0.5)
    z = math.log(100.2 / 100.0) / (1e-4 * math.sqrt(100.0))
    assert b.fair_up(100.2, 100.0, 1e-4, 6000) == pytest.approx(0.5 * (1 + math.erf(z / math.sqrt(2))))
    assert b.fair_up(100.2, 100.0, 1e-4, 0) is None and b.fair_up(100.2, None, 1e-4, 60) is None and b.fair_up(100.2, 100.0, None, 60) is None
    T = S + 6000
    book = [(T + 60, 0.40, 0.38), (T + 120, 0.60, 0.58), (T + 180, 0.10, 0.08)]
    times = [p[0] for p in book]
    e = {"T": T, "sign": 1}
    ret, side = b.taker_trade(e, 0.80, book, times, END, 1)                     # the ask AFTER T+60 is 0.60, not the 0.40 at T+60
    cost = 0.60 + 0.0695 * 0.6 * 0.4
    assert side == "yes" and ret == pytest.approx((1.0 - cost) / cost)
    assert b.taker_trade(e, 0.80, book, times, END, 0)[0] == pytest.approx(-1.0)
    ret, side = b.taker_trade(e, 0.20, book, times, END, 0)                     # No ask = 1 - 0.58 = 0.42
    cno = 0.42 + 0.0695 * 0.42 * 0.58
    assert side == "no" and ret == pytest.approx((1.0 - cno) / cno)
    edge = 0.60 + 0.0695 * 0.24 + 0.02
    assert b.taker_trade(e, edge, book, times, END, 1)[1] == "yes"              # exactly 2c after the fee
    assert b.taker_trade(e, edge - 1e-6, book, times, END, 1) == (None, "no_edge")
    assert b.taker_trade(e, None, book, times, END, 1) == (None, "no_fair")
    assert b.taker_trade(e, 0.8, book, times, END, None) == (None, "unsettled")
    assert b.taker_trade(e, 0.8, [(T + 60, 0.4, 0.38)], [T + 60], END, 1) == (None, "no_fill_point")
    assert b.taker_trade(e, 0.8, [(T + 240, 0.4, 0.38)], [T + 240], END, 1) == (None, "no_fill_point")      # later than T+180
    assert b.taker_trade(e, 0.8, book, times, T + 100, 1) == (None, "no_fill_point")                         # after the window's end
    assert b.taker_trade(e, 0.9, [(T + 120, 0.60, 0.50)], [T + 120], END, 1) == (None, "fill_excluded")


def test_cluster_statistics_have_known_answers():
    m = b.cluster_mean({"w1": [0.1, 0.1], "w2": [0.3]})
    assert m["n"] == 3 and m["windows"] == 2 and m["mean"] == pytest.approx(1 / 6) and m["se"] == pytest.approx(0.0888889, rel=1e-5)
    assert m["t"] == pytest.approx(1.875) and m["ci95"][0] == pytest.approx(1 / 6 - 1.96 * 0.0888889, rel=1e-5)
    assert b.cluster_mean({"w1": [0.1, -0.2]})["t"] is None and b.cluster_mean({})["n"] == 0
    r = b.cluster_ratio({"a": 0.9, "b": 1.8, "c": 0.45}, {"a": 1.0, "b": 2.0, "c": 0.5}, draws=500)
    assert r["ratio"] == pytest.approx(0.9) and r["lower"] == pytest.approx(0.9) and r["upper"] == pytest.approx(0.9) and r["windows"] == 3
    spread = b.cluster_ratio({"a": 1.0, "b": 0.5}, {"a": 1.0, "b": 1.0}, draws=2000)
    assert spread["ratio"] == pytest.approx(0.75) and spread["lower"] == pytest.approx(0.5) and spread["upper"] == pytest.approx(1.0)
    assert b.cluster_ratio({"a": 1.0}, {"a": -1.0})["ratio"] is None
    bad = b.cluster_ratio({"a": 1.0, "b": 1.0}, {"a": 2.0, "b": -1.0}, draws=2000)           # some resamples have no positive denominator
    assert bad["ratio"] == pytest.approx(2.0) and bad["bad_draws"] > 0 and bad["lower"] is None


def test_verdict_at_the_boundary_of_the_bar():
    assert b.judge(300, 40, 0.90, 0.8001, 1.6499)[0] == "supported"
    assert b.judge(299, 40, 0.99, 0.95, 0.0)[0] == "inconclusive" and "299 event minutes over 40 windows" in b.judge(299, 40, 0.99, 0.95, 0.0)[1]
    assert b.judge(300, 39, 0.99, 0.95, 0.0)[0] == "inconclusive"
    assert b.judge(300, 40, 0.8999, 0.89, 0.0)[0] == "not_supported"
    assert b.judge(300, 40, 0.95, 0.80, 0.0)[0] == "inconclusive"                    # the lower bound must be ABOVE 80%
    assert b.judge(300, 40, 0.95, None, 0.0)[0] == "inconclusive"
    assert b.judge(300, 40, None, None, 0.0)[0] == "inconclusive"
    assert b.judge(300, 40, 0.95, 0.85, None)[0] == "inconclusive"
    assert b.judge(300, 40, 0.95, 0.85, 1.65)[0] == "not_supported"                   # the t must be BELOW 1.65
    v, why = b.judge(300, 40, 0.95, 0.85, 2.0)
    assert v == "not_supported" and "leak audit" in why
    assert "leak audit" not in b.judge(300, 40, 0.95, 0.85, 1.99)[1]
    assert b.judge(300, 40, 0.95, 0.85, -3.0)[0] == "supported"


def _case(n_prior=20, settlement=1):
    """One gold window: +10 D reference jump in the minute that ends at T1, -10 D in the one that ends at T2."""
    i1, i2 = 100, 400
    mids = [0.50] * 1366
    mids[i1 - 1] = 0.54                                        # the quote at T1
    for j in range(i1, i1 + 4):
        mids[j] = 0.545
    for j in range(i1 + 4, i2 - 1):
        mids[j] = 0.55                                         # from T1 + 300 on
    mids[i2 - 1] = 0.52                                        # the quote at T2
    for j in range(i2, 1366):
        mids[j] = 0.50                                         # from T2 + 60 on
    ref = _priors(n_prior) + [_ref_row(S, slug="g1", jumps={i1: 10 * D, i2: -10 * D})]
    quotes = [{"asset": "gold", "slug": "g1", "settlement": settlement, "points": _book(mids)},
              {"asset": "silver", "slug": "s1", "settlement": 1, "points": _book(mids)}]
    return quotes, ref


def test_the_statistic_on_a_constructed_window_with_a_known_answer():
    quotes, ref = _case()
    out = b.quote_lag(quotes, ref, 60)
    assert out["events"] == 2 and out["windows"] == 1 and out["by_asset"]["gold"]["raw_event_minutes"] == 2
    assert out["completion"]["ratio"] == pytest.approx((0.04 + 0.03) / (0.05 + 0.05))
    # taker: after the up minute the reference is 10 D over the open with 1265 minutes left and volatility D a minute
    fair = 0.5 * (1 + math.erf(10 * D / (D * math.sqrt(1265.0)) / math.sqrt(2)))
    assert fair == pytest.approx(0.6107, abs=1e-4)
    cost = 0.555 + 0.0695 * 0.555 * 0.445                                    # the ask that describes T1 + 120
    assert fair - cost >= 0.02
    assert out["dropped"] == {"used": 2, "taker_no_edge": 1}                 # after the down minute the reference is back at the open
    assert out["taker"]["n"] == 1 and out["taker"]["sides"] == {"yes": 1, "no": 0} and out["taker"]["mean"] == pytest.approx((1.0 - cost) / cost)
    assert out["taker"]["t"] is None                                         # one window: no clustered t
    assert out["verdict"] == "inconclusive" and "2 event minutes over 1 windows" in out["why"]
    assert out["by_asset"]["wti"]["windows_with_quotes"] == 0
    lost = b.quote_lag(_case(settlement=0)[0], ref, 60)
    assert lost["taker"]["mean"] == pytest.approx(-1.0)


def _with_fill_mid(quotes, mid):
    """The same quotes with the point that describes T1 + 120 (stamp T1 + 60) moved to another mid."""
    q = dict(quotes[0], points=[list(p) for p in quotes[0]["points"]])
    q["points"][101] = [S + 60 * 101, round(mid + 0.01, 4), round(1.0 - (mid - 0.01), 4)]
    return [q]


def test_the_taker_uses_the_reference_as_of_t_and_only_prior_windows_for_volatility():
    """Look-ahead guards. The reference jumps 2% in the minute AFTER the event minute. At T1 the taker knows only the
    10 D move (fair 0.611), and the volatility is the prior windows' D a minute, not a figure the jump has inflated."""
    quotes, ref = _case()
    sample, i1 = ref[-1], 100
    later = dict(sample, ref=[v * (math.exp(0.02) if i > i1 else 1.0) for i, v in enumerate(sample["ref"])])
    rows = ref[:-1] + [later]
    assert b.minute_vol(ref[:-1]) == pytest.approx(D, rel=1e-9)
    assert b.minute_vol(rows) > 1.5 * D                                       # what the volatility would be with the window's own jump
    assert [e["T"] for e in b.merge_events(b.event_minutes(later, ref[-6:-1]))] == [S + 60 * i1, S + 60 * 400]   # the jump is merged into T1
    # ask 0.63 at T1 + 120: no edge on what is known at T1 (0.611), a large one on the reference a minute later (fair near 1)
    a = b.quote_lag(_with_fill_mid(quotes, 0.62), rows, 60)
    c2 = 0.51 + b.fee(0.51)                                                   # only the T2 event trades: fair near 1 by then, ask 0.51
    assert a["taker"]["n"] == 1 and a["taker"]["mean"] == pytest.approx((1.0 - c2) / c2) and a["dropped"]["taker_no_edge"] == 1
    # ask 0.57 at T1 + 120: an edge of 2.4c with the prior windows' volatility, none if the window's own jump were counted in it
    v = b.quote_lag(_with_fill_mid(quotes, 0.56), rows, 60)
    c1 = 0.57 + b.fee(0.57)
    assert 0.6107 - c1 >= 0.02 and v["taker"]["n"] == 2
    assert v["taker"]["mean"] == pytest.approx(((1.0 - c1) / c1 + (1.0 - c2) / c2) / 2)


def test_prior_window_rules_five_for_events_twenty_for_the_taker():
    quotes, ref = _case(n_prior=4)
    out = b.quote_lag(quotes, ref, 60)
    assert out["events"] == 0 and out["dropped"] == {"window_under_5_prior": 1} and out["by_asset"]["gold"]["windows_with_quotes"] == 1
    quotes, ref = _case(n_prior=19)
    out = b.quote_lag(quotes, ref, 60)
    assert out["events"] == 2 and out["taker"]["n"] == 0 and out["dropped"]["taker_window_under_20_prior"] == 2
    assert out["by_asset"]["gold"]["windows_with_20_prior"] == 0 and out["by_asset"]["gold"]["windows_with_5_prior"] == 1


def _loud(row):
    """The same window with one-minute moves of 100 D instead of D."""
    return dict(row, ref=[100.0 * math.exp(100 * D if i % 2 else 0.0) for i in range(1366)])


def test_only_the_last_five_prior_windows_set_the_threshold_and_the_last_twenty_the_volatility():
    quotes, ref = _case(n_prior=6)
    quiet = b.quote_lag(quotes, ref, 60)
    assert quiet["events"] == 2
    out = b.quote_lag(quotes, [_loud(ref[0])] + ref[1:], 60)                # the sixth window back is loud: it is not in the last 5
    assert out["events"] == 2 and out["by_asset"]["gold"]["raw_event_minutes"] == 2
    assert b.quote_lag(quotes, ref[:5] + [_loud(ref[5])] + ref[6:], 60)["events"] == 0      # the latest prior window is: 10 D is no event
    quotes, ref = _case(n_prior=21)
    base = b.quote_lag(quotes, ref, 60)
    out = b.quote_lag(quotes, [_loud(ref[0])] + ref[1:], 60)                # the 21st window back is not in the volatility
    assert base["taker"]["n"] == 1 and out["taker"]["n"] == 1 and out["taker"]["mean"] == pytest.approx(base["taker"]["mean"])
    near = b.quote_lag(quotes, ref[:1] + [_loud(ref[1])] + ref[2:], 60)     # the 20th window back is: fair falls to about 0.505
    assert near["events"] == 2 and near["taker"]["n"] == 0 and near["dropped"]["taker_no_edge"] == 2


def test_a_window_without_a_settlement_of_zero_or_one_makes_no_taker_trade():
    quotes, ref = _case(settlement=None)
    out = b.quote_lag(quotes, ref, 60)
    assert out["events"] == 2 and out["taker"]["n"] == 0 and out["dropped"]["taker_unsettled"] == 2
    T = S + 6000
    book = [(T + 120, 0.60, 0.58)]
    for bad in (0.5, 2, -1, "1", None):
        assert b.taker_trade({"T": T, "sign": 1}, 0.80, book, [T + 120], END, bad) == (None, "unsettled")


def test_a_prior_window_with_under_half_of_its_minutes_published_is_not_a_window():
    quotes, ref = _case(n_prior=5)
    assert b.quote_lag(quotes, ref, 60)["events"] == 2
    holed = dict(ref[0], ref=ref[0]["ref"][:683] + [None] * 683)            # 682 of 1365 moves: under half
    assert not b.half_covered(holed) and b.half_covered(dict(ref[0], ref=ref[0]["ref"][:684] + [None] * 682))
    out = b.quote_lag(quotes, [holed] + ref[1:], 60)
    assert out["events"] == 0 and out["dropped"] == {"window_under_5_prior": 1}
    assert out["by_asset"]["gold"]["reference_windows"] == 6 and out["by_asset"]["gold"]["reference_windows_half_covered"] == 5


def test_prior_windows_of_another_asset_do_not_count():
    quotes, ref = _case(n_prior=3)
    out = b.quote_lag(quotes, _priors(10, asset="wti") + ref, 60)
    assert out["events"] == 0 and out["dropped"] == {"window_under_5_prior": 1}


# ------------------------------------------------------------------------------------------------ harness

class FakeArchive:
    def __init__(self, bundles):
        self.bundles, self.loaded = bundles, []

    def get(self, name):
        if name not in self.bundles:
            raise KeyError(name)
        return name

    def load(self, name):
        self.loaded.append(name)
        if self.bundles[name] is None:
            raise FileNotFoundError(f"bundle {name} is not on this machine")
        return iter(self.bundles[name])


def test_the_harness_reads_the_stamp_check_first_and_nothing_else_when_it_does_not_pin():
    stat, n, verdict, reason = b.b20_pmus_quote_lag(FakeArchive({}))
    assert verdict == "inconclusive" and n == 0 and stat == {"missing": [b.STAMPS]} and "not archived" in reason
    arch = FakeArchive({b.STAMPS: _stamp_rows(lo=-30.0, hi=30.0), b.QUOTES: None, b.REFERENCE: None})
    stat, n, verdict, reason = b.b20_pmus_quote_lag(arch)
    assert verdict == "inconclusive" and n == 0 and arch.loaded == [b.STAMPS]               # no further bundle was opened
    assert stat["stamp_check"]["pinned"] is False and "Not pinned to within 5 seconds" in reason and "no offset was guessed" in reason
    assert "stamp + 60 s" in reason and stat["not_done"] and stat["choices"] == b.CHOICES
    stat, n, verdict, reason = b.b20_pmus_quote_lag(FakeArchive({b.STAMPS: None}))
    assert verdict == "inconclusive" and "not on this machine" in reason


def test_the_harness_runs_the_statistic_once_both_stamps_are_pinned():
    quotes, ref = _case()
    arch = FakeArchive({b.STAMPS: _stamp_rows(), b.QUOTES: quotes, b.REFERENCE: ref})
    stat, n, verdict, reason = b.b20_pmus_quote_lag(arch)
    assert arch.loaded == [b.STAMPS, b.QUOTES, b.REFERENCE]
    assert n == 2 and verdict == "inconclusive" and stat["quote_offset_s"] == 60 and stat["completion"]["ratio"] == pytest.approx(0.7)
    assert "shifted by 60 s" in reason and "2 merged event minutes over 1 windows" in reason and "70.0%" in reason
    stat, n, verdict, reason = b.b20_pmus_quote_lag(FakeArchive({b.STAMPS: _stamp_rows()}))
    assert verdict == "inconclusive" and stat["missing"] == [b.QUOTES, b.REFERENCE] and stat["stamp_check"]["pinned"]
    stat, n, verdict, reason = b.b20_pmus_quote_lag(FakeArchive({b.STAMPS: _stamp_rows(), b.QUOTES: quotes, b.REFERENCE: None}))
    assert verdict == "inconclusive" and "on this machine" in reason


def test_contract_names_and_no_long_dash():
    assert b.HARNESSES == {"b20_pmus_quote_lag": b.b20_pmus_quote_lag} and b.THEORY_MAP == {"T-975": "b20_pmus_quote_lag"}
    assert b.BUNDLES["b20_pmus_quote_lag"][0] == b.STAMPS
    for path in (Path(b.__file__), Path(__file__)):
        assert chr(0x2014) not in path.read_text(encoding="utf-8")
