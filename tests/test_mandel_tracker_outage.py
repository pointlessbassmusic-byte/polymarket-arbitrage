"""Tracker accounting after the 2026-11-16 outage: unfilled auction orders that never became an order, round trips no
rule asked for, and the row kinds the runner writes when a phase is missed or fails. Journals are plain lists; no network.

The paper box last ran on 2026-11-16 and stopped holding the 4 QQQM and 10 SPYM it bought at that close. Its next sale
closes a holding of weeks; the tracker must not book that as one night of the overnight rule, and the live arm (T-744)
must not report a fill share that leaves out the orders Alpaca refused."""

import json
from datetime import date, timedelta

import pytest

from mandel.live import dashboard_export as X
from mandel.live import nyse
from mandel.live import tracker as T

TODAY = date(2026, 12, 16)


def _fill(cid, side, qty, px, at, status="filled"):
    return {"kind": "order.fill", "client_order_id": cid, "symbol": cid.split("-")[2], "side": side, "qty": str(qty),
            "filled_qty": str(qty) if px else "0", "filled_avg_price": px, "status": status, "filled_at": at}


def _decision(day, **kw):
    return {"kind": "close.decision", "day": day, **kw}


def _rejected(cid, tif="cls"):
    return {"kind": "order.rejected", "order": {"symbol": cid.split("-")[2], "qty": "1", "side": "buy", "time_in_force": tif,
                                                "client_order_id": cid}, "error": "POST /v2/orders -> 422"}


def _print(sym, day, open_, close):
    return {"kind": "print.official", "symbol": sym, "day": day, "open": open_, "close": close, "source": "yahoo"}


# One ordinary night of the overnight rule (Friday's close to Monday's open), then the purchase the box stopped on.
BEFORE_THE_OUTAGE = [
    _decision("2026-11-13"), _decision("2026-11-16"),
    _fill("m-cls-QQQM-2026-11-13-aaaaaa", "buy", 4, 279.43, "2026-11-13T20:44:08Z"),
    _fill("m-opg-QQQM-2026-11-16-bbbbbb", "sell", 4, 283.1525, "2026-11-16T14:33:20Z"),
    _fill("m-cls-QQQM-2026-11-16-cccccc", "buy", 4, 272.23, "2026-11-16T20:44:09Z"),
    _print("QQQM", "2026-11-13", 280.0, 279.50), _print("QQQM", "2026-11-16", 283.00, 272.40),
]
SOLD_AFTER_THE_REBUILD = [_fill("m-opg-QQQM-2026-12-14-dddddd", "sell", 4, 260.0, "2026-12-14T14:30:05Z"),
                          _print("QQQM", "2026-12-14", 260.10, 261.0)]


# --------------------------------------------------------------------------------------------- 1. fill share --

def test_an_auction_order_rejected_at_submission_counts_as_unfilled_once():
    """T-744 criterion (b). Alpaca refuses a 'cls' order sent in the last ten minutes: the runner journals order.rejected
    and no Alpaca order exists, so no order.fill row can ever say 'rejected'. The old share was 1.0 here."""
    j = [_fill(f"m-cls-QQQM-2026-11-{d:02d}-aaaaaa", "buy", 1, 290.0, f"2026-11-{d:02d}T21:00:00Z") for d in (2, 3, 4)]
    j += [_rejected("m-opg-QQQM-2026-11-05-bbbbbb", "opg"),
          _rejected("m-opg-QQQM-2026-11-05-bbbbbb", "opg"),            # the same order journaled twice is one order
          _rejected("m-xsp-open-2026-11-05", "day"),                    # the spread's limit order is not an auction order
          _rejected("m-cls-QQQM-2026-11-04-aaaaaa"),                    # a submit that timed out, but the order filled: not unfilled
          _fill("m-cls-SPYM-2026-11-05-cccccc", "buy", 1, None, None, status="canceled"),   # unfilled after the auction
          _rejected("m-cls-SPYM-2026-11-05-cccccc")]                    # ... and already counted by its own order.fill row
    p = T.calendar_progress(j, TODAY)
    assert p["auction_fill_share"] == round(3 / 5, 4)                   # 0.75 before: the refused order was nowhere
    assert p["fills"] == 3 and p["expired"] == 1 and p["rejected_auction"] == 1 and p["unfilled"] == 2
    assert p["rejected"] == 5                                           # every order.rejected row, as before
    live = T.live_progress(j, TODAY)
    assert live["unfilled"] == 2 and "2 auction order(s) unfilled (1 after acceptance, 1 rejected at submission)" in live["trouble"]


def test_nineteen_fills_and_one_rejection_is_exactly_the_registered_95_percent():
    j = [_fill(f"m-cls-QQQM-2026-11-02-{i:06d}", "buy", 1, 290.0, "2026-11-02T21:00:00Z") for i in range(19)]
    assert T.calendar_progress(j, TODAY)["auction_fill_share"] == 1.0
    assert T.calendar_progress(j + [_rejected("m-cls-SPYM-2026-11-02-zzzzzz")], TODAY)["auction_fill_share"] == 0.95


# -------------------------------------------------------------------------------------------- 2. outage trips --

def test_the_qqqm_held_through_the_outage_is_booked_apart_and_leaves_the_pnl_untouched():
    before = T.calendar_progress(BEFORE_THE_OUTAGE, TODAY)
    after = T.calendar_progress(BEFORE_THE_OUTAGE + SOLD_AFTER_THE_REBUILD, TODAY)
    assert before["pnl_usd"] == pytest.approx(4 * (283.1525 - 279.43)) and before["round_trips"] == 1
    for k in ("pnl_usd", "round_trips", "shadow_pnl_usd", "slippage_usd", "shadowed_trips"):
        assert after[k] == before[k], k                                 # the old code added -48.92 and a second trip
    assert before["outage_trips"] == 0
    assert after["outage_trips"] == 1 and after["outage_trip_list"] == [("QQQM", "2026-11-16", "2026-12-14")]
    assert after["outage_pnl_usd"] == pytest.approx(4 * (260.0 - 272.23))
    assert after["realised_pnl_usd"] == pytest.approx(after["pnl_usd"] + after["outage_pnl_usd"])   # what left the account
    assert before["outage_pnl_usd"] is None and before["outage_trip_list"] == [] and before["realised_pnl_usd"] == before["pnl_usd"]
    # the per-side statistic is untouched by the classification: the late sale is still scored against its own open
    assert after["fill_gap_n"] == before["fill_gap_n"] + 1 == 4 and after["fills"] == 4


def test_a_night_across_thanksgiving_is_the_next_session_and_a_skipped_session_is_not():
    """2026-11-26 is a full-day holiday: Wednesday's close to Friday's open is one night of the rule. Friday 11-27 is an
    early close but a session, so a sale at Monday's open skipped one."""
    buy = _fill("m-cls-QQQM-2026-11-25-aaaaaa", "buy", 1, 300.0, "2026-11-25T21:00:00Z")
    friday = _fill("m-opg-QQQM-2026-11-27-bbbbbb", "sell", 1, 302.0, "2026-11-27T14:30:00Z")
    p = T.calendar_progress([buy, friday], TODAY)
    assert p["round_trips"] == 1 and p["pnl_usd"] == 2.0 and p["outage_trips"] == 0
    monday = _fill("m-opg-QQQM-2026-11-30-cccccc", "sell", 1, 302.0, "2026-11-30T14:30:00Z")
    p = T.calendar_progress([buy, monday], TODAY)
    assert p["round_trips"] == 0 and p["pnl_usd"] == 0.0
    assert p["outage_trip_list"] == [("QQQM", "2026-11-25", "2026-11-30")] and p["outage_pnl_usd"] == 2.0
    assert "2026-11-27" in T.outage_reason("QQQM", buy, monday, set())   # the reason names the session it should have sold on


def test_qqqm_sold_by_a_closing_order_or_by_a_queued_order_is_not_the_overnight_rule():
    buy = _fill("m-cls-QQQM-2026-11-02-aaaaaa", "buy", 1, 300.0, "2026-11-02T21:00:00Z")
    at_close = _fill("m-cls-QQQM-2026-11-03-bbbbbb", "sell", 1, 301.0, "2026-11-03T21:00:00Z")
    assert "closing order" in T.outage_reason("QQQM", buy, at_close, set())
    # an order sent after the close is queued: its id says 11-03, it filled at the open of 11-04 (two nights held)
    queued = _fill("m-opg-QQQM-2026-11-03-cccccc", "sell", 1, 301.0, "2026-11-04T14:30:00Z")
    assert "filled on 2026-11-04" in T.outage_reason("QQQM", buy, queued, set())
    assert T.calendar_progress([buy, queued], TODAY)["outage_trips"] == 1
    undated = {**buy, "client_order_id": "m-cls-QQQM-1", "filled_at": None}
    assert "no day" in T.outage_reason("QQQM", undated, at_close, set())   # NORMAL has to be shown, never assumed


def test_an_spym_hold_is_normal_only_while_every_session_in_between_has_a_close_decision():
    buy = _fill("m-cls-SPYM-2026-11-05-aaaaaa", "buy", 10, 86.0, "2026-11-05T21:00:00Z")
    sell = _fill("m-cls-SPYM-2026-11-10-bbbbbb", "sell", 10, 87.0, "2026-11-10T21:00:00Z")
    hold, flat = {"QQQM": 1200.0, "SPYM": 900.0}, {"QQQM": 1200.0, "SPYM": 0}
    held = [_decision("2026-11-05", targets=hold), _decision("2026-11-06", targets=hold), _decision("2026-11-09", targets=hold),
            _decision("2026-11-10", targets=flat)]
    p = T.calendar_progress(held + [buy, sell], TODAY)                    # IBS, then turn of month: three closes, all asked
    assert p["round_trips"] == 1 and p["pnl_usd"] == 10.0 and p["outage_trips"] == 0
    gap = [d for d in held if d["day"] != "2026-11-09"]                   # the close phase did not run on Monday 11-09
    p = T.calendar_progress(gap + [buy, sell], TODAY)
    assert p["round_trips"] == 0 and p["pnl_usd"] == 0.0
    assert p["outage_pnl_usd"] == 10.0
    assert p["outage_trip_list"] == [("SPYM", "2026-11-05", "2026-11-10")]
    assert p["sessions_undecided"] == 1 and T.calendar_progress(held + [buy, sell], TODAY)["sessions_undecided"] == 0
    assert "2026-11-09: no close decision" in T.outage_reason("SPYM", buy, sell, T.decisions(gap))
    assert T.outage_reason("SPYM", buy, sell, T.decisions(held)) is None
    dry = gap + [_decision("2026-11-09", dry_run=True, targets=hold)]     # a dry run asked nothing of the account
    assert T.calendar_progress(dry + [buy, sell], TODAY)["outage_trips"] == 1
    # the ordinary one-close hold needs no decision in between, and a holiday is not a session to be asked on
    nxt = _fill("m-cls-SPYM-2026-11-06-cccccc", "sell", 10, 87.0, "2026-11-06T21:00:00Z")
    assert T.outage_reason("SPYM", buy, nxt, set()) is None
    wed = _fill("m-cls-SPYM-2026-11-25-dddddd", "buy", 1, 86.0, "2026-11-25T21:00:00Z")
    fri = _fill("m-cls-SPYM-2026-11-27-eeeeee", "sell", 1, 87.0, "2026-11-27T18:00:00Z")      # 13:00 early close
    assert T.outage_reason("SPYM", wed, fri, set()) is None
    at_open = _fill("m-opg-SPYM-2026-11-06-ffffff", "sell", 10, 87.0, "2026-11-06T14:30:00Z")
    assert "opening order" in T.outage_reason("SPYM", buy, at_open, set())


def test_a_partial_sale_splits_fifo_lots_and_each_piece_is_judged_on_its_own_entry():
    """10 SPYM held through the outage, 10 more bought on the first day back, 15 sold the next close: FIFO closes the old
    lot (outage) and half of the new one (the rule's)."""
    j = [_decision("2026-12-14"), _decision("2026-12-15"),
         _fill("m-cls-SPYM-2026-11-16-aaaaaa", "buy", 10, 86.95, "2026-11-16T20:44:11Z"),
         _fill("m-cls-SPYM-2026-12-14-bbbbbb", "buy", 10, 85.0, "2026-12-14T21:00:00Z"),
         _fill("m-cls-SPYM-2026-12-15-cccccc", "sell", 15, 86.0, "2026-12-15T21:00:00Z")]
    p = T.calendar_progress(j, TODAY)
    assert p["round_trips"] == 1 and p["pnl_usd"] == pytest.approx(5 * (86.0 - 85.0))
    assert p["outage_trip_list"] == [("SPYM", "2026-11-16", "2026-12-15")] and p["outage_pnl_usd"] == pytest.approx(10 * (86.0 - 86.95))


def test_a_trip_in_a_year_the_offline_calendar_lacks_is_never_assumed_normal():
    buy = _fill("m-cls-QQQM-2029-01-02-aaaaaa", "buy", 1, 300.0, "2029-01-02T21:00:00Z")
    sell = _fill("m-opg-QQQM-2029-01-03-bbbbbb", "sell", 1, 301.0, "2029-01-03T14:30:00Z")
    assert "no NYSE holiday table for 2029" in T.outage_reason("QQQM", buy, sell, set())


# ------------------------------------------------------------------------------------- 3. the new row kinds --

ROWS_OF_A_BAD_WEEK = [
    {"kind": "phase.missed", "phase": "close", "day": "2026-12-14", "window": "15:30 <= now < 15:50 ET", "now": "2026-12-14T16:05:00-05:00"},
    {"kind": "phase.missed", "phase": "open", "day": "2026-12-15", "window": "07:00 <= now < 09:28 ET", "now": "2026-12-15T09:45:00-05:00"},
    {"kind": "phase.missed", "phase": "options", "day": "2026-12-15", "window": "15:15 <= now <= 15:45 ET", "now": "2026-12-15T16:00:00-05:00"},
    {"kind": "phase.failed", "phase": "close", "error": "ConnectError: all connection attempts failed"},
    {"kind": "phase.failed", "phase": "options", "error": "KeyError: 'latestQuote'"},
    {"kind": "print.official.missing", "day": "2026-12-01", "symbol": "QQQM", "source": "yahoo", "returned": None, "reason": "nothing"},
    {"kind": "live.skipped", "phase": "close", "reason": "the box's clock is 95 s from Alpaca's (limit 30 s)", "clock_skew_s": 95.0},
    {"kind": "live.skipped", "phase": "open", "reason": "open sleeve order(s) ['m-opg-QQQM-x']", "clock_skew_s": 0.0},
    {"kind": "spread.gone", "day": "2026-11-20", "today": "2026-12-14", "state": {"short": "XSP261120P00729000"}, "activities": []},
]


def test_missed_and_failed_phases_missing_prints_and_skipped_runs_are_counted():
    old = _fill("m-cls-QQQM-2026-12-01-aaaaaa", "buy", 1, 300.0, "2026-12-01T21:00:00Z")           # no print: flagged above
    scored = _fill("m-cls-QQQM-2026-12-14-bbbbbb", "buy", 1, 300.0, "2026-12-14T21:00:00Z")
    fresh = _fill("m-opg-QQQM-2026-12-15-cccccc", "sell", 1, 301.0, "2026-12-15T14:30:00Z")       # yesterday: the bar may not be out
    j = ROWS_OF_A_BAD_WEEK + [old, scored, fresh, _print("QQQM", "2026-12-14", 299.0, 300.0)]
    p = T.calendar_progress(j, TODAY)
    assert (p["phase_missed"], p["phase_failed"], p["print_official_missing"], p["live_skipped"]) == (2, 1, 1, 2)
    assert p["fills_without_print"] == 1 and p["fill_gap_n"] == 1
    assert T.calendar_progress(j, TODAY + timedelta(days=1))["fills_without_print"] == 2          # a day later the open's print is overdue
    s = T.spread_progress(j)                                           # the options phase is the spread's, counted there
    assert (s["phase_missed"], s["phase_failed"], s["gone"]) == (1, 1, 1)
    live = T.live_progress(j, TODAY)
    assert live["skipped"] == 2 and live["phase_missed"] == 2 and live["phase_failed"] == 1
    for part in ("2 phase(s) missed", "1 run(s) failed", "2 run(s) skipped", "1 fill(s) without an official print",
                 "1 outage trip(s) booked apart (+1.00 USD"):
        assert part in live["trouble"], part
    clean = T.live_progress([scored, _print("QQQM", "2026-12-14", 299.0, 300.0)], TODAY)
    assert clean["trouble"] == "" and clean["unfilled"] == 0


def test_status_lines_say_what_went_wrong_and_stay_as_they_were_when_nothing_did(tmp_path):
    def rows(paper, live):
        (tmp_path / "paper.jsonl").write_text("".join(json.dumps(r) + "\n" for r in paper))
        (tmp_path / "live.jsonl").write_text("".join(json.dumps(r) + "\n" for r in live))
        return {r["id"]: r for r in T.build(TODAY, tmp_path / "paper.jsonl", out=tmp_path, live_journal_path=tmp_path / "live.jsonl")}
    armed = {"ts": "2026-12-14T20:30:00+00:00", "kind": "live.armed", "phase": "close", "switch": True, "read_only": False}
    live_fill = _fill("m-cls-QQQM-2026-12-14-aaaaaa", "buy", 1, 300.0, "2026-12-14T21:00:00Z")
    cross = {**_print("QQQM", "2026-12-14", 299.0, 300.0), "kind": "print.auction"}      # the live gap is read against the exchange's cross
    good = rows(BEFORE_THE_OUTAGE, [armed, live_fill, _print("QQQM", "2026-12-14", 299.0, 300.0), cross])
    assert good["T-559"]["status"] == "running" and good["T-559"]["outage_trips"] == 0
    assert good["T-744"]["status"] == "running: 1 session(s) with a fill, 1 auction fills, mean gap 0.0 bp"
    assert good["T-744"]["unfilled"] == 0 and good["T-744"]["phase_missed"] == 0

    bad = rows(BEFORE_THE_OUTAGE + SOLD_AFTER_THE_REBUILD + ROWS_OF_A_BAD_WEEK,
               [armed, live_fill, _rejected("m-opg-QQQM-2026-12-15-bbbbbb", "opg"),
                _fill("m-cls-SPYM-2026-12-14-cccccc", "buy", 1, None, None, status="canceled")] + ROWS_OF_A_BAD_WEEK)
    t559, t744 = bad["T-559"], bad["T-744"]
    assert t559["status"] == "running; 2 phase(s) missed, 1 run(s) failed, 1 outage trip(s) booked apart (-48.92 USD, not in the P&L)"
    assert t559["state"] == "running" and t559["outage_trips"] == 1 and t559["outage_pnl_usd"] == -48.92
    assert t559["pnl_usd"] == pytest.approx(4 * (283.1525 - 279.43))    # the row's P&L is the rule's trips only
    assert t744["status"].startswith("running: 1 session(s) with a fill, 1 auction fills; 2 auction order(s) unfilled "
                                     "(1 after acceptance, 1 rejected at submission), 2 phase(s) missed, 1 run(s) failed")
    assert t744["state"] == "running" and (t744["unfilled"], t744["expired"], t744["rejected_auction"]) == (2, 1, 1)
    assert (t744["phase_missed"], t744["phase_failed"], t744["skipped"]) == (2, 1, 2)
    assert t744["auction_fill_share"] == round(1 / 3, 4)
    # Ledger seq 7839: a spread that left the account counts as ended, however it ended. This row names one leg and no
    # activity, so it has no figure, and the line says so (it read "gone ... no P&L booked" and counted nothing).
    assert bad["T-560"]["status"] == ("installed: waiting for a qualifying spread; 1 spread(s) ended (1 gone with no record of how): "
                                      "1 counted; 1 with no figure (the journal does not name both legs); 1 phase(s) missed, 1 run(s) failed")
    assert (bad["T-560"]["n_now"], bad["T-560"]["pnl_usd"], bad["T-560"]["beyond_max"]) == (1, None, 0)
    assert good["T-560"]["status"] == "installed: waiting for a qualifying spread" and good["T-560"]["n_now"] == 0

    # armed, and every order refused: 'no fill yet' alone would hide the reason
    none = rows([], [armed, _rejected("m-cls-QQQM-2026-12-14-aaaaaa"), ROWS_OF_A_BAD_WEEK[3]])
    assert none["T-744"]["status"] == ("armed: the switch is set, no fill yet; 1 auction order(s) unfilled (0 after acceptance, "
                                       "1 rejected at submission), 1 run(s) failed")
    assert none["T-744"]["auction_fill_share"] == 0.0


# -------------------------------------------------------------------------------------- 4. dashboard export --

def test_export_totals_equal_the_tracker_totals_with_an_outage_trip_present():
    j = [_decision("2026-11-13", equity=1000.0), _decision("2026-11-16", equity=1001.0), _decision("2026-12-14", equity=950.0)] \
        + [r for r in BEFORE_THE_OUTAGE if r["kind"] != "close.decision"] + SOLD_AFTER_THE_REBUILD \
        + [_fill("m-cls-SPYM-2026-11-16-eeeeee", "buy", 10, 86.95, "2026-11-16T20:44:11Z"),
           _fill("m-cls-SPYM-2026-12-14-ffffff", "sell", 10, 85.0, "2026-12-14T21:00:00Z"),
           _fill("m-cls-QQQM-2026-12-14-gggggg", "buy", 4, 261.0, "2026-12-14T21:00:01Z")]
    prog, trips, sessions = T.calendar_progress(j, TODAY), X.round_trips(j), X.paper_sessions(j)
    assert [(t["symbol"], t["entry_day"], t["exit_day"], t["outage"]) for t in trips] == [
        ("QQQM", "2026-11-13", "2026-11-16", False), ("QQQM", "2026-11-16", "2026-12-14", True), ("SPYM", "2026-11-16", "2026-12-14", True)]
    rule, outage = [t for t in trips if not t["outage"]], [t for t in trips if t["outage"]]
    assert round(sum(t["pnl_usd"] for t in rule), 2) == prog["pnl_usd"] and len(rule) == prog["round_trips"]
    assert round(sum(t["pnl_usd"] for t in outage), 2) == prog["outage_pnl_usd"] == round(4 * (260.0 - 272.23) + 10 * (85.0 - 86.95), 2)
    assert [(t["symbol"], t["entry_day"], t["exit_day"]) for t in outage] == prog["outage_trip_list"]
    assert round(sum(t["shadow_pnl_usd"] for t in rule if t["shadow_pnl_usd"] is not None), 2) == prog["shadow_pnl_usd"]
    assert all(t["outage_reason"] for t in outage) and all(t["outage_reason"] is None for t in rule)
    # the running total is the tracker's pnl_usd on every session, the day the outage trips closed included
    assert [s["realised_pnl_to_date_usd"] for s in sessions] == [0.0, prog["pnl_usd"], prog["pnl_usd"]]
    assert [(s["round_trips_closed"], s["outage_trips_closed"]) for s in sessions] == [(0, 0), (1, 0), (0, 2)]
    assert prog["sessions_undecided"] == 18                              # 11-17 to 12-11 less Thanksgiving: the closes nobody decided


def test_sessions_between_decisions_that_nobody_decided_are_counted_without_any_row_saying_so(tmp_path):
    """A box that is down writes no phase.missed row, and on a normal day no timer fires after the close window to write
    one. The gap in the decisions themselves is the record."""
    days = ["2026-12-14", "2026-12-15", "2026-12-17", "2026-12-23", "2026-12-28"]     # no 12-16, 12-18, 12-21, 12-22, 12-24
    j = [_decision(d) for d in days]
    assert T.calendar_progress(j, date(2026, 12, 29))["sessions_undecided"] == 5      # 12-25 is a holiday, not a missed close
    assert T.calendar_progress([_decision("2026-12-14")], TODAY)["sessions_undecided"] == 0 == T.calendar_progress([], TODAY)["sessions_undecided"]
    assert T.calendar_progress(j + [_decision("2029-01-02")], TODAY)["sessions_undecided"] is None   # beyond the table: unknown, not zero
    armed = {"ts": "2026-12-14T20:30:00+00:00", "kind": "live.armed", "phase": "close", "switch": True, "read_only": False}
    (tmp_path / "live.jsonl").write_text("".join(json.dumps(r) + "\n" for r in [armed] + j))
    row = {r["id"]: r for r in T.build(date(2026, 12, 29), tmp_path / "none.jsonl", out=tmp_path, live_journal_path=tmp_path / "live.jsonl")}["T-744"]
    assert row["status"] == "armed: the switch is set, no fill yet; 5 session(s) without a close decision" and row["sessions_undecided"] == 5


# -------------------------------------------------------------------------------------- the offline calendar --

def _easter(y):
    """Gregorian Easter Sunday (anonymous algorithm)."""
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    j, k = c // 4, c % 4
    m = (a + 11 * h) // 319
    r = (2 * e + 2 * j - k - h + m + 32) % 7
    month = (h - m + r + 90) // 25
    return date(y, month, (h - m + r + month + 19) % 32)


def _nth(y, m, weekday, n):
    d = date(y, m, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7)
    return d + timedelta(days=7 * (n - 1))


def _last_monday(y, m):
    d = date(y, m + 1, 1) - timedelta(days=1)
    return d - timedelta(days=d.weekday())


def _by_rule(y):
    """NYSE's holidays from the rules, independently of the table: fixed dates move to Friday from a Saturday and to
    Monday from a Sunday, except that a Saturday New Year's Day is not observed (the Friday closes the year's books)."""
    out = {_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _easter(y) - timedelta(days=2), _last_monday(y, 5), _nth(y, 9, 0, 1), _nth(y, 11, 3, 4)}
    for m, d in ((1, 1), (6, 19), (7, 4), (12, 25)):
        day = date(y, m, d)
        if day.weekday() == 5 and (m, d) == (1, 1):
            continue
        out.add(day - timedelta(days=1) if day.weekday() == 5 else day + timedelta(days=1) if day.weekday() == 6 else day)
    return out


def test_the_holiday_table_agrees_with_the_rules_for_every_year_it_carries():
    assert set(nyse.HOLIDAYS) >= {2026, 2027}
    for y, days in nyse.HOLIDAYS.items():
        assert {date.fromisoformat(d) for d in days} == _by_rule(y), y
    assert len(nyse.HOLIDAYS[2026]) == len(nyse.HOLIDAYS[2027]) == 10 and len(nyse.HOLIDAYS[2028]) == 9


def test_sessions_around_holidays_and_the_edge_of_the_table():
    assert not nyse.is_session(date(2026, 11, 26)) and nyse.is_session(date(2026, 11, 27))      # Thanksgiving; the early close is a session
    assert nyse.is_session(date(2026, 12, 24)) and not nyse.is_session(date(2026, 12, 25))
    assert not nyse.is_session(date(2026, 12, 12))                                                # a Saturday
    assert nyse.next_session(date(2026, 11, 25)) == date(2026, 11, 27)
    assert nyse.next_session(date(2026, 11, 16)) == date(2026, 11, 17)
    assert nyse.next_session(date(2027, 12, 23)) == date(2027, 12, 27)                            # Christmas observed on the Friday
    assert nyse.is_session(date(2027, 12, 31)) and nyse.next_session(date(2027, 12, 31)) == date(2028, 1, 3)   # no New Year holiday in 2028
    assert len(nyse.sessions_between(date(2026, 11, 16), date(2026, 12, 14))) == 18              # 19 weekdays less Thanksgiving
    assert nyse.sessions_between(date(2026, 11, 16), date(2026, 11, 17)) == [] == nyse.sessions_between(date(2026, 11, 17), date(2026, 11, 16))
    for bad in (date(2025, 12, 31), date(2029, 1, 2)):
        with pytest.raises(LookupError):
            nyse.is_session(bad)
    with pytest.raises(LookupError):
        nyse.next_session(date(max(nyse.HOLIDAYS), 12, 31))                                       # the next year is not in the table


def test_ny_date_reads_alpaca_timestamps_and_never_guesses_a_zone():
    assert nyse.ny_date("2026-10-27T19:44:08.528720542Z") == "2026-10-27"                         # nine fractional digits
    assert nyse.ny_date("2026-11-17T00:30:00Z") == "2026-11-16"                                   # 19:30 in New York the day before
    assert nyse.ny_date("2026-11-16T20:44:09+00:00") == "2026-11-16" == nyse.ny_date("2026-11-16T15:44:09.5-05:00")
    for bad in (None, "", "2026-11-16T20:44:09", "yesterday", "2026-13-40T00:00:00Z"):
        assert nyse.ny_date(bad) is None


def test_a_damaged_journal_line_costs_that_line_and_not_the_read(tmp_path):
    """The live loss guard reads the journal through tracker._journal before every order phase (runner.realised_loss). A
    torn write used to raise UnicodeDecodeError there, which would have stopped the morning's sale with the phase."""
    j = tmp_path / "journal.jsonl"
    good = [_fill("m-cls-QQQM-2026-12-14-aaaaaa", "buy", 1, 300.0, "2026-12-14T21:00:00Z"),
            _fill("m-opg-QQQM-2026-12-15-bbbbbb", "sell", 1, 290.0, "2026-12-15T14:30:00Z")]
    j.write_bytes(json.dumps(good[0]).encode() + b"\n" + b'{"kind": "order.fill", "client_order_id": "m-cls-\xff\xfe' + b"\n"
                  + b"[1, 2]\nnull\n" + json.dumps({"kind": "order.rejected", "order": "not an object"}).encode() + b"\n"
                  + json.dumps({**_decision("2026-12-15"), "dry_run": True}).encode() + b"\n" + json.dumps(good[1]).encode() + b"\n")
    rows = T._journal(j)
    assert [r["kind"] for r in rows] == ["order.fill", "order.rejected", "order.fill"]
    p = T.calendar_progress(rows, TODAY)
    assert p["pnl_usd"] == -10.0 and p["rejected"] == 1 and p["rejected_auction"] == 0
    assert T._journal(tmp_path / "none.jsonl") == []


# ---------------------------------------------------------------------------- the live loss halt (runner.py) --

def test_the_live_loss_halt_counts_money_lost_on_an_outage_trip(tmp_path):
    """The 40-dollar halt is on money lost, whichever trip lost it. One share held through an outage and sold 50 lower
    must count in full."""
    from mandel.live import runner as R
    j = tmp_path / "journal.jsonl"
    j.write_text("".join(json.dumps(r) + "\n" for r in [
        _fill("m-cls-QQQM-2026-11-16-aaaaaa", "buy", 1, 300.0, "2026-11-16T21:00:00Z"),
        _fill("m-opg-QQQM-2026-12-14-bbbbbb", "sell", 1, 250.0, "2026-12-14T14:30:00Z")]))
    assert T.calendar_progress(T._journal(j), TODAY)["realised_pnl_usd"] == -50.0                 # the tracker has the number
    assert R.realised_loss(j) == pytest.approx(-50.0)


# ================================================================== the review of 2026-12-10, second pass ==

HOLD, FLAT = {"QQQM": 1200.0, "SPYM": 900.0}, {"QQQM": 1200.0, "SPYM": 0}


def test_an_spym_night_the_rule_asked_to_be_flat_is_not_the_rules_holding():
    """Bought at the 12-14 close; the 12-15 decision targets 0 and its closing sale ends 'canceled' (or is refused at
    submission); sold at the 12-16 close 5 lower. Any decision on 12-15 used to count as 'the rule said hold', so the
    extra night's loss went into pnl_usd and round_trips although the registered text calls it an outage trip."""
    buy = _fill("m-cls-SPYM-2026-12-14-aaaaaa", "buy", 1, 90.0, "2026-12-14T21:00:00Z")
    sell = _fill("m-cls-SPYM-2026-12-16-cccccc", "sell", 1, 85.0, "2026-12-16T21:00:00Z")
    days = [_decision("2026-12-14", targets=HOLD), _decision("2026-12-15", targets=FLAT), _decision("2026-12-16", targets=FLAT)]
    canceled = _fill("m-cls-SPYM-2026-12-15-bbbbbb", "sell", 1, None, None, status="canceled")
    for unsold in ([canceled], [_rejected("m-cls-SPYM-2026-12-15-bbbbbb")], []):          # [] = the run died before the submit
        p = T.calendar_progress(days + [buy, sell] + unsold, TODAY + timedelta(days=1))
        assert (p["pnl_usd"], p["round_trips"], p["outage_trips"], p["outage_pnl_usd"]) == (0.0, 0, 1, -5.0)
        assert p["outage_trip_list"] == [("SPYM", "2026-12-14", "2026-12-16")] and p["realised_pnl_usd"] == -5.0
    why = T.outage_reason("SPYM", buy, sell, T.decisions(days))
    assert "2026-12-15: the close decision did not target SPYM" in why
    held = [days[0], _decision("2026-12-15", targets=HOLD), days[2]]                      # the rule did say hold on 12-15
    p = T.calendar_progress(held + [buy, sell], TODAY + timedelta(days=1))
    assert (p["pnl_usd"], p["round_trips"], p["outage_trips"]) == (-5.0, 1, 0)
    assert T.outage_reason("SPYM", buy, sell, {"2026-12-15"}) is not None                 # a bare day says nothing about a target
    assert T.decisions(days + [_decision("2026-12-17", dry_run=True, targets=HOLD), _decision("2026-12-18")]) == {
        "2026-12-14": HOLD, "2026-12-15": FLAT, "2026-12-16": FLAT, "2026-12-18": {}}


def _day_rows(day, nxt, buy_px, sell_px, held_at_open=None):
    """One ordinary night of the overnight rule as the runner journals it: the close decision (nothing held), the buy at
    that close, the next morning's open decision (the share held) and the sale at that open."""
    return [{"kind": "close.decision", "day": day, "ts": f"{day}T20:40:05+00:00", "held": {}, "targets": HOLD},
            _fill(f"m-cls-QQQM-{day}-aaaaaa", "buy", 4, buy_px, f"{day}T21:00:00Z"),
            {"kind": "open.decision", "day": nxt, "ts": f"{nxt}T13:30:05+00:00", "held": {"QQQM": 4} if held_at_open is None else held_at_open},
            _fill(f"m-opg-QQQM-{nxt}-bbbbbb", "sell", 4, sell_px, f"{nxt}T14:30:00Z")]


def test_a_lot_the_account_no_longer_holds_is_retired_so_later_trips_pair_with_their_own_purchase():
    """The restored journal ends holding 4 QQQM and 10 SPYM from 2026-11-16. If those shares left the account with no
    sleeve order (sold by hand, a reset paper account, another account's keys), the lots stayed at the head of the FIFO
    book: each later sale paired with the previous night's purchase, so no QQQM trip was 'the next session' again and
    the rule's P&L froze while everything was booked as outage trips against the wrong prices."""
    stale = [_decision("2026-11-16"),
             _fill("m-cls-QQQM-2026-11-16-cccccc", "buy", 4, 272.23, "2026-11-16T20:44:09Z"),
             _fill("m-cls-SPYM-2026-11-16-dddddd", "buy", 10, 86.95, "2026-11-16T20:44:11Z")]
    assert T.open_lots(stale) == {"QQQM": 4.0, "SPYM": 10.0}
    after = stale + _day_rows("2026-12-14", "2026-12-15", 260.0, 261.0) + _day_rows("2026-12-15", "2026-12-16", 262.0, 263.0) \
        + _day_rows("2026-12-16", "2026-12-17", 264.0, 265.0)
    p = T.calendar_progress(after, date(2026, 12, 18))
    assert p["lots_retired"] == 2 and p["lots_retired_list"] == [("QQQM", "2026-11-16", 4.0, "2026-12-14"), ("SPYM", "2026-11-16", 10.0, "2026-12-14")]
    assert (p["round_trips"], p["pnl_usd"], p["outage_trips"], p["realised_pnl_usd"]) == (3, 12.0, 0, 12.0)   # three nights at +1 x 4
    assert T.open_lots(after) == {}
    assert "2 lot(s) left the account without a sleeve order" in T.trouble(p)
    # shares that ARE still there are not retired: the first sale after the rebuild closes the outage trip, as before
    kept = stale + [{"kind": "open.decision", "day": "2026-12-14", "ts": "2026-12-14T13:30:05+00:00", "held": {"QQQM": 4, "SPYM": 10}},
                    _fill("m-opg-QQQM-2026-12-14-eeeeee", "sell", 4, 260.0, "2026-12-14T14:30:05Z")]
    p = T.calendar_progress(kept, date(2026, 12, 18))
    assert p["lots_retired"] == 0 and p["outage_trip_list"] == [("QQQM", "2026-11-16", "2026-12-14")] and T.open_lots(kept) == {"SPYM": 10.0}
    # half sold by hand: the oldest shares go, the rest stay in the book
    half = stale + [{"kind": "open.decision", "day": "2026-12-14", "ts": "2026-12-14T13:30:05+00:00", "held": {"QQQM": 1, "SPYM": 10}}]
    assert T.open_lots(half) == {"QQQM": 1.0, "SPYM": 10.0} and T.calendar_progress(half, TODAY)["lots_retired_list"] == [("QQQM", "2026-11-16", 3.0, "2026-12-14")]


def test_retiring_is_never_a_guess():
    buy = _fill("m-cls-QQQM-2026-12-14-aaaaaa", "buy", 4, 260.0, "2026-12-14T21:00:00Z")
    for row in ({"kind": "open.decision", "day": "2026-12-15", "ts": "2026-12-15T13:30:05+00:00"},                   # no 'held' on the row
                {"kind": "open.decision", "day": "2026-12-15", "held": {}},                                          # no time on the row
                {"kind": "open.decision", "day": "2026-12-15", "ts": "2026-12-15T13:30:05+00:00", "held": {}, "dry_run": True},
                {"kind": "close.decision", "day": "2026-12-14", "ts": "2026-12-14T21:00:30+00:00", "held": {}},       # within a minute of the fill
                {"kind": "close.decision", "day": "2026-12-14", "ts": "2026-12-14T20:40:05+00:00", "held": {}},       # before the purchase
                {"kind": "live.armed", "phase": "open", "ts": "2026-12-15T13:30:05+00:00", "held": {}}):              # not a decision row
        assert T.open_lots([buy, row]) == {"QQQM": 4.0}, row
    undated = {**buy, "filled_at": None}                           # a lot with no fill time cannot be placed before a decision
    assert T.open_lots([undated, {"kind": "open.decision", "day": "2026-12-15", "ts": "2026-12-15T13:30:05+00:00", "held": {}}]) == {"QQQM": 4.0}
    assert T.open_lots([buy, {"kind": "open.decision", "day": "2026-12-15", "ts": "2026-12-15T13:30:05+00:00", "held": {}}]) == {}


def test_the_loss_halt_figure_is_not_bent_by_a_lot_sold_by_hand(tmp_path):
    """The live arm after the documented KILL procedure (the user closes the position by hand): the share bought at 300
    is gone, and the next three nights each lose 15. Paired against the stale 300 lot the realised figure read +, then
    wrong for ever; the guard must see the 45 the later trips actually lost."""
    from mandel.live import runner as R
    rows = [_decision("2026-12-11"), _fill("m-cls-QQQM-2026-12-11-zzzzzz", "buy", 1, 300.0, "2026-12-11T21:00:00Z")]
    for day, nxt, px in (("2026-12-14", "2026-12-15", 320.0), ("2026-12-15", "2026-12-16", 330.0), ("2026-12-16", "2026-12-17", 340.0)):
        rows += [{**r, "qty": "1", "filled_qty": "1"} if r["kind"] == "order.fill" else r
                 for r in _day_rows(day, nxt, px, px - 15.0, held_at_open={"QQQM": 1})]
    j = tmp_path / "journal.jsonl"
    j.write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert R.realised_loss(j) == pytest.approx(-45.0)
    assert T.calendar_progress(T._journal(j), date(2026, 12, 18))["lots_retired_list"] == [("QQQM", "2026-12-11", 1.0, "2026-12-14")]


def test_export_running_total_carries_a_trip_whose_exit_day_has_no_close_decision():
    """QQQM bought at the 12-14 close, sold at the 12-15 open for -3; the 12-15 close run failed, 12-16 decides normally.
    The export summed trips only on days with a decision row: 0.0 on every row and no trip, against the tracker's -3."""
    j = [_decision("2026-12-14", equity=1000.0, targets=HOLD),
         _fill("m-cls-QQQM-2026-12-14-aaaaaa", "buy", 1, 300.0, "2026-12-14T21:00:00Z"),
         _fill("m-opg-QQQM-2026-12-15-bbbbbb", "sell", 1, 297.0, "2026-12-15T14:30:00Z"),
         {"kind": "phase.failed", "phase": "close", "error": "RuntimeError: GET /v2/calendar -> 503"},
         _decision("2026-12-16", equity=997.0, targets=HOLD)]
    prog, sessions = T.calendar_progress(j, date(2026, 12, 17)), X.paper_sessions(j)
    assert (prog["pnl_usd"], prog["round_trips"]) == (-3.0, 1)
    assert [(s["day"], s["realised_pnl_to_date_usd"], s["round_trips_closed"]) for s in sessions] == [("2026-12-14", 0.0, 0), ("2026-12-16", -3.0, 1)]
    assert sessions[-1]["realised_pnl_to_date_usd"] == prog["pnl_usd"] and sum(s["round_trips_closed"] for s in sessions) == prog["round_trips"]
    page = (X.OUT.parent / "index.html").read_text()               # the page's own by-day total carries the trip the same way
    assert "trips[i].exit_day) <= String(s.day)" in page and "by[s.day]" not in page
