"""T-957: the opt-in PAPER GLD night. One share bought at every close and sold at the next open; off by default; never
on the live account; never sells GLD it did not buy (the wide sleeve's put spreads can be assigned 100 shares)."""
from __future__ import annotations

import datetime as dt
import json
from datetime import date

import pytest

from tests.test_mandel_live import FakeApi


class Api(FakeApi):
    held: dict = {}  # noqa: RUF012

    def positions(self):
        return [{"symbol": s, "qty": str(q)} for s, q in self.held.items()]


@pytest.fixture
def R(monkeypatch, tmp_path):
    from mandel.live import runner as R
    monkeypatch.setattr(R, "STATE", tmp_path); monkeypatch.setattr(R, "KILL", tmp_path / "KILL")
    monkeypatch.setattr(R, "JOURNAL", tmp_path / "j.jsonl"); monkeypatch.setattr(R, "USE_LEDGER", False)
    return R


def _at(monkeypatch, R, y, m, d, hh, mm):
    class D:
        @staticmethod
        def now(tz=None):
            return dt.datetime(y, m, d, hh, mm, tzinfo=tz)
    monkeypatch.setattr(R, "datetime", D)


def _gld(api):
    return [o for o in api.sent if o["symbol"] == "GLD"]


def test_off_by_default_and_never_on_live(monkeypatch, R):
    monkeypatch.delenv("MANDEL_PAPER_GLD_NIGHT", raising=False)
    assert "GLD" not in R.sleeve_syms(False)
    monkeypatch.setenv("MANDEL_PAPER_GLD_NIGHT", "1")
    assert "GLD" in R.sleeve_syms(False) and "GLD" not in R.sleeve_syms(True)
    monkeypatch.setenv("MANDEL_LIVE_WIDE", "1")
    assert "GLD" not in R.sleeve_syms(True)


def test_close_buys_one_share_from_flat_and_open_sells_it(monkeypatch, R, tmp_path):
    monkeypatch.setenv("MANDEL_PAPER_GLD_NIGHT", "1")
    _at(monkeypatch, R, 2026, 10, 14, 15, 45)
    api = Api(date(2026, 10, 14)); api.held = {}
    R.phase_close(api, dry=False)
    (buy,) = _gld(api)
    assert buy["side"] == "buy" and buy["qty"] == "1" and buy["client_order_id"].startswith("m-cls-GLD-2026-10-14")
    dec = [json.loads(x) for x in (tmp_path / "j.jsonl").read_text().splitlines() if '"close.decision"' in x][-1]
    assert dec["gld_night"] is True and dec["wide"] is False

    _at(monkeypatch, R, 2026, 10, 15, 8, 30)
    nxt = Api(date(2026, 10, 15)); nxt.held = {"GLD": 1}
    R.phase_open(nxt, dry=False)
    (sell,) = _gld(nxt)
    assert sell["side"] == "sell" and sell["qty"] == "1" and sell["client_order_id"].startswith("m-opg-GLD-2026-10-15")

    _at(monkeypatch, R, 2026, 10, 16, 8, 30)                       # nothing bought on the 15th: no second sale
    again = Api(date(2026, 10, 16)); again.held = {"GLD": 1}
    R.phase_open(again, dry=False)
    assert _gld(again) == []


def test_shares_from_elsewhere_are_never_sold_or_added_to(monkeypatch, R):
    monkeypatch.setenv("MANDEL_PAPER_GLD_NIGHT", "1")
    _at(monkeypatch, R, 2026, 10, 14, 15, 45)
    api = Api(date(2026, 10, 14)); api.held = {"GLD": 100}          # an assigned put spread
    R.phase_close(api, dry=False)
    assert _gld(api) == []
    _at(monkeypatch, R, 2026, 10, 15, 8, 30)
    nxt = Api(date(2026, 10, 15)); nxt.held = {"GLD": 100}
    R.phase_open(nxt, dry=False)
    assert _gld(nxt) == []                                        # the journal holds no T-957 buy


def test_switch_off_sends_no_gld_order(monkeypatch, R):
    monkeypatch.delenv("MANDEL_PAPER_GLD_NIGHT", raising=False)
    _at(monkeypatch, R, 2026, 10, 14, 15, 45)
    api = Api(date(2026, 10, 14)); api.held = {}
    R.phase_close(api, dry=False)
    assert _gld(api) == []


def test_tracker_scores_gld_apart_from_the_calendar_sleeve():
    from mandel.live import tracker as T
    rows = [{"kind": "close.decision", "day": "2026-10-14"},
            {"kind": "order.fill", "client_order_id": "m-cls-GLD-2026-10-14-a", "symbol": "GLD", "side": "buy"},
            {"kind": "order.fill", "client_order_id": "m-cls-QQQM-2026-10-14-b", "symbol": "QQQM", "side": "buy"},
            {"kind": "print.official", "symbol": "GLD", "day": "2026-10-14"}]
    base, gld = T.split_syms(rows, T.GLD_NIGHT_SYMS)
    assert [r.get("symbol") for r in base] == [None, "QQQM"] and [r.get("symbol") for r in gld] == [None, "GLD", "GLD"]
