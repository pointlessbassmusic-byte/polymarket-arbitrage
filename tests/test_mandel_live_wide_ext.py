"""T-931: the opt-in live extension of the calendar sleeve to IEF (T-576, the night before month-end) and IWM (T-567,
the night before a pre-holiday session). One share each, bought and sold in the closing auction, off by default."""
from __future__ import annotations

import json
from datetime import date, timedelta

from mandel.live import alpaca as A
from tests.test_mandel_live import LiveFake

HOLIDAYS = {date(2026, 11, 26), date(2026, 12, 25)}


def _cal(start: date, end: date) -> list:
    d, out = start, []
    while d <= end:
        if d.weekday() < 5 and d not in HOLIDAYS:
            out.append({"date": d.isoformat(), "close": "16:00"})
        d += timedelta(days=1)
    return out


class WideFake(LiveFake):
    held: dict = {}  # noqa: RUF012

    def calendar(self, start, end):
        return _cal(date.fromisoformat(start), date.fromisoformat(end))


def _freeze(monkeypatch, R, tmp_path, day: date, wide: bool, hour=15, minute=40):
    monkeypatch.setattr(R, "STATE", tmp_path); monkeypatch.setattr(R, "KILL", tmp_path / "KILL")
    monkeypatch.setattr(R, "HALT", tmp_path / "HALT"); monkeypatch.setattr(R, "JOURNAL", tmp_path / "j.jsonl")
    monkeypatch.setattr(R, "USE_LEDGER", False)
    if wide:
        monkeypatch.setenv("MANDEL_LIVE_WIDE", "1")
    else:
        monkeypatch.delenv("MANDEL_LIVE_WIDE", raising=False)

    class D:
        @staticmethod
        def now(tz=None):
            import datetime as dt
            return dt.datetime(day.year, day.month, day.day, hour, minute, tzinfo=tz)
    monkeypatch.setattr(R, "datetime", D)


def _wide_orders(api) -> list:
    return [(o["symbol"], o["side"], o["qty"], o["time_in_force"]) for o in api.sent if o["symbol"] in ("IEF", "IWM")]


def _decision(tmp_path) -> dict:
    return [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines() if '"close.decision"' in l][-1]


def test_rules_on_the_calendar():
    from mandel.live import runner as R
    cal = {date.fromisoformat(r["date"]): None for r in _cal(date(2026, 10, 1), date(2027, 1, 31))}
    assert R.wide_targets(date(2026, 10, 29), cal)[0] == {"IEF": 1.0, "IWM": 0.0}    # Fri 10-30 is October's last session
    assert R.wide_targets(date(2026, 11, 24), cal)[0] == {"IEF": 0.0, "IWM": 1.0}    # Wed 11-25 precedes Thanksgiving
    assert R.wide_targets(date(2026, 12, 23), cal)[0] == {"IEF": 0.0, "IWM": 1.0}    # Thu 12-24 precedes Christmas
    assert R.wide_targets(date(2026, 12, 30), cal)[0] == {"IEF": 1.0, "IWM": 0.0}    # Thu 12-31: month-end (1-1 not listed)
    assert R.wide_targets(date(2026, 10, 14), cal)[0] == {"IEF": 0.0, "IWM": 0.0}


def test_off_by_default_nothing_changes(monkeypatch, tmp_path):
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path, date(2026, 10, 29), wide=False)
    api = WideFake(date(2026, 10, 29))
    R.phase_close(api, dry=False)
    assert _wide_orders(api) == [] and {o["symbol"] for o in api.sent} == {"QQQM", "SPYM"}
    dec = _decision(tmp_path)
    assert set(dec["targets"]) == {"QQQM", "SPYM"} and dec["wide"] is False
    assert R.sleeve_syms(True) == R.SLEEVE_SYMS


def test_month_end_buys_one_ief_and_sells_it_at_the_next_close(monkeypatch, tmp_path):
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path, date(2026, 10, 29), wide=True)
    api = WideFake(date(2026, 10, 29))
    R.phase_close(api, dry=False)
    assert _wide_orders(api) == [("IEF", "buy", "1", "cls")]
    dec = _decision(tmp_path)
    assert dec["wide"] is True and dec["targets"]["IEF"] == 1.0 and "T-576" in dec["reasons"]["IEF"]
    armed = [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines() if '"live.armed"' in l][-1]
    assert armed["wide"] is True

    _freeze(monkeypatch, R, tmp_path / "d2", date(2026, 10, 30), wide=True)
    (tmp_path / "d2").mkdir()

    class Holding(WideFake):
        held = {"IEF": 1}  # noqa: RUF012
    api = Holding(date(2026, 10, 30))
    R.phase_close(api, dry=False)
    assert _wide_orders(api) == [("IEF", "sell", "1", "cls")]


def test_pre_holiday_buys_one_iwm_then_sells(monkeypatch, tmp_path):
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path, date(2026, 11, 24), wide=True)
    api = WideFake(date(2026, 11, 24))
    R.phase_close(api, dry=False)
    assert _wide_orders(api) == [("IWM", "buy", "1", "cls")]

    (tmp_path / "d2").mkdir()
    _freeze(monkeypatch, R, tmp_path / "d2", date(2026, 11, 25), wide=True)

    class Holding(WideFake):
        held = {"IWM": 1}  # noqa: RUF012
    api = Holding(date(2026, 11, 25))
    R.phase_close(api, dry=False)
    assert _wide_orders(api) == [("IWM", "sell", "1", "cls")]


def test_cash_goes_to_the_registered_sleeve_first(monkeypatch, tmp_path):
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path, date(2026, 10, 29), wide=True)

    class Poor(WideFake):
        def account(self):
            return {"equity": "300", "cash": "300"}             # QQQM at 250 fits; SPYM at 92 and IEF at 250 do not
    api = Poor(date(2026, 10, 29))
    R.phase_close(api, dry=False)
    assert [o["symbol"] for o in api.sent] == ["QQQM"]
    dec = _decision(tmp_path)
    assert "never borrow" in dec["skipped"]["IEF"]


def test_halt_refuses_the_ief_buy_but_not_its_sale(monkeypatch, tmp_path):
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path, date(2026, 10, 29), wide=True)
    (tmp_path / "HALT").write_text("test\n")
    api = WideFake(date(2026, 10, 29))
    R.phase_close(api, dry=False)
    assert _wide_orders(api) == [] and "HALT" in _decision(tmp_path)["skipped"]["IEF"]

    (tmp_path / "d2").mkdir()
    _freeze(monkeypatch, R, tmp_path / "d2", date(2026, 10, 30), wide=True)
    (tmp_path / "d2" / "HALT").write_text("test\n")

    class Holding(WideFake):
        held = {"IEF": 1}  # noqa: RUF012
    api = Holding(date(2026, 10, 30))
    R.phase_close(api, dry=False)
    assert _wide_orders(api) == [("IEF", "sell", "1", "cls")]


def test_a_paper_account_never_trades_the_extension(monkeypatch):
    from mandel.live import runner as R
    monkeypatch.setenv("MANDEL_LIVE_WIDE", "1")
    assert R.sleeve_syms(False) == R.SLEEVE_SYMS and A.PAPER


def test_tracker_scores_the_extension_apart_from_t744():
    from mandel.live import tracker as T
    fill = lambda cid, sym, side, px, at: {"kind": "order.fill", "client_order_id": cid, "symbol": sym, "side": side,
                                           "qty": "1", "filled_qty": "1", "filled_avg_price": px, "status": "filled", "filled_at": at}
    j = [{"kind": "live.armed", "wide": True, "switch": True, "ts": "2026-10-29T19:40:00Z"},
         {"kind": "close.decision", "day": "2026-10-29"}, {"kind": "close.decision", "day": "2026-10-30"},
         fill("m-cls-QQQM-2026-10-29-a", "QQQM", "buy", 250.0, "2026-10-29T20:00:00Z"),
         fill("m-cls-IEF-2026-10-29-b", "IEF", "buy", 95.0, "2026-10-29T20:00:00Z"),
         fill("m-cls-IEF-2026-10-30-c", "IEF", "sell", 95.2, "2026-10-30T20:00:00Z"),
         {"kind": "order.sent", "order": {"symbol": "IEF", "client_order_id": "m-cls-IEF-2026-10-29-b"}}]
    base, wide = T.split_wide(j)
    assert [r["symbol"] for r in base if r["kind"] == "order.fill"] == ["QQQM"]
    assert [r["symbol"] for r in wide if r["kind"] == "order.fill"] == ["IEF", "IEF"]
    assert all(r["order"]["symbol"] == "IEF" for r in wide if r["kind"] == "order.sent")
    assert sum(r["kind"] == "close.decision" for r in base) == sum(r["kind"] == "close.decision" for r in wide) == 2
    assert T.live_progress(wide)["pnl_usd"] == 0.2
