import json
from datetime import datetime, timezone

from mandel.live import runner as R
from mandel.live import tracker as T
from mandel.live.prints import primary_auctions

# QQQM on 2026-12-15 as Alpaca returned it: Arca's one-share "official open" comes first, the Nasdaq cross after it
DAY = {"d": "2026-12-15", "o": [{"c": "Q", "p": 262.52, "s": 1, "x": "P"}, {"c": "O", "p": 262.77, "s": 48239, "x": "Q"}, {"c": "Q", "p": 262.77, "s": 48239, "x": "Q"}],
       "c": [{"c": "M", "p": 261.0, "s": 100, "x": "P"}, {"c": "6", "p": 261.2, "s": 90000, "x": "Q"}]}


def test_the_listing_exchanges_cross_is_used_not_a_one_share_print():
    assert primary_auctions({"auctions": {"QQQM": [DAY]}}) == {"QQQM": {"2026-12-15": {"open": 262.77, "close": 261.2}}}
    assert primary_auctions({"auctions": {"X": [{"d": "2026-12-15", "o": [], "c": []}]}}) == {} == primary_auctions({"auctions": None})


def _fill(phase, side, px):
    return {"client_order_id": f"m-{phase}-QQQM-2026-12-15-0bac70", "symbol": "QQQM", "side": side, "qty": "1", "filled_qty": "1",
            "filled_avg_price": str(px), "time_in_force": phase, "status": "filled", "filled_at": "2026-12-15T14:30:01Z", "order_class": ""}


def test_rows_are_written_once_and_never_before_both_crosses_are_in(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "JOURNAL", tmp_path / "j.jsonl")
    monkeypatch.setattr(R, "USE_LEDGER", False)
    asked, answer = [], {"QQQM": {"2026-12-15": {"open": 262.77}}}

    class Api:
        def auction_prints(self, syms, start, end):
            asked.append((syms, start, end))
            return answer
    now = datetime(2026, 12, 15, 21, 20, tzinfo=timezone.utc)
    f = [_fill("opg", "sell", 262.77)]
    assert R.journal_auction_prints(Api(), f, "m-", now) == 0
    answer["QQQM"]["2026-12-15"]["close"] = 261.2
    assert R.journal_auction_prints(Api(), f, "m-", now) == 1
    assert R.journal_auction_prints(Api(), f, "m-", now) == 0 and len(asked) == 2
    assert asked[0] == (["QQQM"], "2026-12-15", "2026-12-15T21:04:00Z")            # never inside the plan's last 15 minutes
    row = json.loads((tmp_path / "j.jsonl").read_text())
    assert (row["kind"], row["open"], row["close"]) == ("print.auction", 262.77, 261.2)
    assert R.journal_auction_prints(object(), f, "m-", now) == 0


def test_a_perfect_auction_fill_scores_zero_even_when_yahoo_differs():
    j = [{"kind": "order.fill", **_fill("opg", "sell", 262.77)},
         {"kind": "print.official", "symbol": "QQQM", "day": "2026-12-15", "open": 262.45, "close": 261.2},
         {"kind": "print.auction", "symbol": "QQQM", "day": "2026-12-15", "open": 262.77, "close": 261.2}]
    p = T.calendar_progress(j)
    assert (p["cross_gap_bp_mean"], p["cross_gap_n"]) == (0.0, 1) and p["fill_gap_bp_mean"] > 10
