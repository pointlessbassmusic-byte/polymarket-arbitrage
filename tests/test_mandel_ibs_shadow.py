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
