"""T-959: the record-only two-session shadow on the sleeve's weak-close signals."""
from mandel.live import tracker


def _dec(day, hold):
    return {"kind": "close.decision", "day": day, "dry_run": False,
            "reasons": {"ibs": "IBS 0.100 < 0.2 at the 15:45 snapshot: hold SPYM to the next close" if hold else "IBS 0.89: flat"}}


def _px(day, close, sym="SPYM"):
    return {"kind": "print.official", "day": day, "symbol": sym, "close": close, "dry_run": False}


def test_scores_one_and_two_sessions_net_of_cost():
    j = [_dec("2026-12-22", True), _px("2026-12-22", 100.0), _px("2026-12-23", 101.0), _px("2026-12-24", 102.0)]
    s = tracker.ibs_two_session_shadow(j)
    assert s["n_now"] == 1 and s["pending"] == 0
    assert s["rows"][0]["one_bp"] == 98.0 and s["rows"][0]["two_bp"] == 198.0
    assert s["mean_diff_bp"] == 100.0


def test_forward_only_and_pending_and_flat_days():
    j = [_dec("2026-12-18", True), _px("2026-12-18", 90.0), _px("2026-12-21", 91.0),      # before the start: never counted
         _dec("2026-12-22", False), _px("2026-12-22", 100.0),                              # no signal
         _dec("2026-12-23", True), _px("2026-12-23", 100.0), _px("2026-12-24", 101.0)]    # end print not in yet
    s = tracker.ibs_two_session_shadow(j)
    assert s["signals"] == 1 and s["n_now"] == 0 and s["pending"] == 1


def test_missing_own_print_is_excluded_not_filled_in():
    j = [_dec("2026-12-22", True), _px("2026-12-23", 101.0), _px("2026-12-24", 102.0), _px("2026-12-22", 100.0, sym="QQQM")]
    s = tracker.ibs_two_session_shadow(j)
    assert s["n_now"] == 0 and s["no_print"] == 1


def test_row_is_in_the_tracker_table():
    assert "T-959" in tracker.MANDEL_TESTS and tracker.REGISTERED["T-959"] == "2026-12-21"


def _d3(day, ibs_val):
    return {"kind": "close.decision", "day": day, "dry_run": False, "reasons": {},
            "snapshot_splg": {"high": 101.0, "low": 100.0, "last": 100.0 + ibs_val}}


def test_conditional_exit_waits_for_a_strong_close_and_does_not_overlap():
    days = ["2026-12-22", "2026-12-23", "2026-12-24", "2026-12-28", "2026-12-29"]
    j = [_d3(days[0], 0.25), _d3(days[1], 0.10), _d3(days[2], 0.60), _d3(days[3], 0.20), _d3(days[4], 0.90)]
    j += [_px(d, p) for d, p in zip(days, [100.0, 99.0, 102.0, 101.0, 103.0])]
    s = tracker.ibs_conditional_exit_shadow(j)
    assert [(r["day"], r["exit"], r["sessions"]) for r in s["rows"]] == [("2026-12-22", "2026-12-24", 2), ("2026-12-28", "2026-12-29", 1)]
    assert s["rows"][0]["bp"] == 198.0 and s["rows"][0]["one_bp"] == -102.0       # the 12-23 weak close is inside the hold: no new entry


def test_conditional_exit_caps_at_five_sessions_and_is_forward_only():
    days = ["2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-28", "2026-12-29", "2026-12-30"]
    j = [_d3(d, 0.10) for d in days] + [_px(d, 100.0 + i) for i, d in enumerate(days)]
    s = tracker.ibs_conditional_exit_shadow(j)
    assert s["rows"][0]["day"] == "2026-12-22" and s["rows"][0]["sessions"] == 5 and s["rows"][0]["exit"] == "2026-12-30"
    assert "T-963" in tracker.MANDEL_TESTS
