"""Spreads the account holds that no state file names, and state files that name spreads which never existed.

The replay tests run the widened sleeve on the box's real journal as it stood on 2026-12-10 (145 rows, last 2026-11-16;
tests/fixtures/wide_journal_2026-11-16.jsonl is a copy of mandel/state/linode/capture_status/wide-journal.jsonl) with
the positions and state files the capture installer printed that day. No network."""

import datetime as dt
import json
from datetime import date
from pathlib import Path

import pytest

from mandel.live import alpaca as A
from mandel.live import runner as R
from mandel.live import wide as W

FIXTURE = Path(__file__).parent / "fixtures" / "wide_journal_2026-11-16.jsonl"
REJECT_422 = ('POST https://paper-api.alpaca.markets/v2/orders -> 422: {"code":42210000,"message":"position intent mismatch, inferred: '
              'sell_to_close, specified: sell_to_open"}')
GLD_340 = {"expiry": "2026-12-18", "short": "GLD261218P00340000", "long": "GLD261218P00335000", "credit": 0.84, "opened": "2026-11-03"}
GLD_335 = {"expiry": "2026-12-18", "short": "GLD261218P00335000", "long": "GLD261218P00330000", "credit": 0.8, "opened": "2026-11-12"}
TLT_77 = {"expiry": "2026-12-18", "short": "TLT261218P00077000", "long": "TLT261218P00075000", "credit": 0.07, "opened": "2026-11-04"}
USO_132 = {"expiry": "2026-12-18", "short": "USO261218P00132000", "long": "USO261218P00130000", "credit": 0.79, "opened": "2026-11-16"}
# the account as 'wide status' printed it on the box, 2026-12-10 (quantities are strings, as Alpaca serves them)
BOX = [{"symbol": "GLD261218P00335000", "qty": "1"}, {"symbol": "GLD261218P00340000", "qty": "-1"}, {"symbol": "QQQ", "qty": "-30"},
       {"symbol": "SPYM", "qty": "10"}, {"symbol": "TLT261218P00075000", "qty": "1"}, {"symbol": "TLT261218P00077000", "qty": "-1"},
       {"symbol": "XSP261218P00713000", "qty": "1"}, {"symbol": "XSP261218P00716000", "qty": "-1"}]


class Box:
    """The paper account behind the box's keys. ``known`` is what /v2/orders:by_client_order_id answers; any other id is
    a 404. Nothing sent ever fills here: a second run is stopped by the journal alone."""
    live = False

    def __init__(self, positions=None, known=None):
        self.pos = list(BOX if positions is None else positions)
        self.known = dict(known or {})
        self.sent, self.lookups = [], []
        self.lookup_error = None

    def calendar(self, a, b):
        out, d = [], date.fromisoformat(a)
        while d <= date.fromisoformat(b):
            if d.weekday() < 5:
                out.append({"date": d.isoformat(), "close": "16:00"})
            d += dt.timedelta(days=1)
        return out

    def account(self):
        return {"equity": "100000", "cash": "100000"}

    def positions(self):
        return self.pos

    def stock_snapshots(self, syms):
        return {s: {"latestTrade": {"p": 100.0}} for s in syms}

    def option_contracts(self, *a):
        return []                                                  # no listed expiry: a plan row with no order

    def option_snapshots(self, syms):
        return {s: {"latestQuote": {"bp": 0.30, "ap": 0.40} if s.endswith(("340000", "077000")) else {"bp": 0.10, "ap": 0.20}} for s in syms}

    def submit(self, o):
        self.sent.append(o)
        return {"id": f"id-{len(self.sent)}", "status": "pending_new"}

    def order_by_client_id(self, cid):
        self.lookups.append(cid)
        if self.lookup_error:
            raise A.ApiError(*self.lookup_error)
        if cid not in self.known:
            raise A.ApiError(404, f"GET /v2/orders:by_client_order_id -> 404: {cid}")
        return dict(self.known[cid], client_order_id=cid)

    def activities(self, after, until=None):
        return []


def _box(monkeypatch, tmp_path, states=None, rows=None):
    """The widened sleeve's state directory as restored on the box: the real journal and the three state files."""
    monkeypatch.setattr(W, "STATE", tmp_path)
    monkeypatch.setattr(W, "JOURNAL", tmp_path / "journal.jsonl")
    monkeypatch.setattr(W, "KILL", tmp_path / "KILL")
    if rows is None:
        (tmp_path / "journal.jsonl").write_text(FIXTURE.read_text())
    else:
        (tmp_path / "journal.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    for u, st in ({"GLD": GLD_335, "TLT": TLT_77, "USO": USO_132} if states is None else states).items():
        (tmp_path / f"spread-{u}.json").write_text(json.dumps(st))
    return tmp_path / "journal.jsonl"


def _rows(j):
    return [json.loads(line) for line in j.read_text().splitlines()]


def _new(j, n=145):
    return [(r["kind"], r.get("underlying") or (r.get("order") or {}).get("client_order_id")) for r in _rows(j)[n:]]


def _at(day, hhmm="15:27"):
    return dt.datetime.fromisoformat(f"{day}T{hhmm}:00").replace(tzinfo=W.ET)


# ------------------------------------------------------------------------------------------ the pieces --

def test_a_post_the_broker_refused_is_proof_and_anything_less_is_not():
    assert A.post_refused({"error": REJECT_422})
    assert A.post_refused({"error": 'POST https://paper-api.alpaca.markets/v2/orders -> 403: {"message":"insufficient buying power"}'})
    for text in ("ReadTimeout: timed out",                                              # it may have landed
                 "POST https://paper-api.alpaca.markets/v2/orders -> 503: unavailable",
                 "POST https://paper-api.alpaca.markets/v2/orders -> 500: oops",
                 "POST https://paper-api.alpaca.markets/v2/orders -> 408: timeout",
                 "POST https://paper-api.alpaca.markets/v2/orders -> 429: slow down",
                 'POST https://paper-api.alpaca.markets/v2/orders -> 422: {"message":"client_order_id must be unique"}',   # it EXISTS
                 "GET https://paper-api.alpaca.markets/v2/orders -> 422: x", "", None):
        assert not A.post_refused({"error": text}), text
    sent = {"kind": "order.sent", "order": {"client_order_id": "c"}}
    rej = {"kind": "order.rejected", "order": {"client_order_id": "c"}, "error": REJECT_422}
    timeout = {"kind": "order.rejected", "order": {"client_order_id": "c"}, "error": "ReadTimeout"}
    assert A.opening_in_journal([rej], "c") == "unfilled" and A.opening_in_journal([rej, rej], "c") == "unfilled"
    assert A.opening_in_journal([rej, timeout], "c") is None       # mixed: one of the attempts may have landed
    assert A.opening_in_journal([rej, sent], "c") is None          # an order.sent row for the same id: ask the broker
    assert A.opening_in_journal([{**rej, "dry_run": True}], "c") is None
    assert A.opening_in_journal([], "c") is None
    fill = {"kind": "order.fill", "client_order_id": "c", "status": "filled", "filled_qty": "1"}
    assert A.opening_in_journal([rej, fill], "c") == "filled"
    assert A.opening_in_journal([sent, {**fill, "status": "expired", "filled_qty": "0"}], "c") == "unfilled"


def test_a_refused_opening_order_is_unfilled_with_no_lookup_and_an_unclear_one_still_asks():
    rej = {"kind": "order.rejected", "order": {"client_order_id": "w-GLD-open-2026-11-12"}, "error": REJECT_422}
    check = {"kind": "spread.check", "state": GLD_335}             # the checks the old code wrote for it prove nothing
    api = Box()
    assert A.spread_opening([rej, check], GLD_335, "w-GLD-open-2026-11-12", api) == ("unfilled", None) and api.lookups == []
    timeout = {**rej, "error": "ReadTimeout: timed out"}
    api = Box(known={"w-GLD-open-2026-11-12": {"status": "filled", "filled_qty": "1"}})
    assert A.spread_opening([timeout], GLD_335, "w-GLD-open-2026-11-12", api) == ("held", "broker order")
    assert api.lookups == ["w-GLD-open-2026-11-12"]


def test_option_legs_match_the_exact_root_and_never_guess_a_quantity():
    pos = BOX + [{"symbol": "GLDM261218P00040000", "qty": "2"}, {"symbol": "GLD", "qty": "5"}]
    assert A.option_legs(pos, "GLD") == {"GLD261218P00335000": 1.0, "GLD261218P00340000": -1.0}
    assert A.option_legs(pos, "GLDM") == {"GLDM261218P00040000": 2.0}
    assert A.option_legs(pos, "USO") == {} and A.option_legs(pos, "XSP") == {"XSP261218P00713000": 1.0, "XSP261218P00716000": -1.0}
    assert A.option_legs(pos, "QQQ") == {} and A.option_legs(pos, "SPYM") == {}      # stocks are not option legs
    assert A.option_legs([{"symbol": "GLD261218P00340000", "qty": None}], "GLD") is None
    assert A.option_legs([{"symbol": "GLD261218P00340000", "qty": "n/a"}], "GLD") is None
    assert A.option_legs([{"symbol": "GLD261218P00340000", "qty": "0"}], "GLD") == {}
    assert A.occ_expiry("GLD261218P00340000") == date(2026, 12, 18) and A.occ_expiry("GLD") is None
    assert A.occ_expiry("ABCDEFGHIJKLMNOPQRST") is None


def test_a_positions_answer_that_is_not_a_list_is_never_an_empty_account(monkeypatch, tmp_path):
    for bad in (None, {"message": "internal error"}, ["GLD"]):
        class Api(Box):
            def positions(self):
                return bad
        with pytest.raises(RuntimeError, match="not a list of positions"):
            A.account_positions(Api())
    j = _box(monkeypatch, tmp_path)

    class Empty(Box):
        def positions(self):
            return None
    api = Empty()
    with pytest.raises(RuntimeError):
        W.phase_options(api, dry=False, now=_at("2026-12-14"))
    assert api.sent == [] and len(_rows(j)) == 145                 # nothing planned, nothing journaled as fact


# ------------------------------------------------------------------- the box of 2026-12-10, replayed --

def test_verify_on_the_real_box_passes_with_notes_instead_of_stopping_the_install(monkeypatch, tmp_path, capsys):
    """2026-12-10: the capture installer stopped at the account check (exit 3) on the stale GLD and USO state files. The
    account was the right one: the journal itself shows both opening orders never filled."""
    _box(monkeypatch, tmp_path)
    api = Box()
    bad, notes = W.account_report(api, date(2026, 12, 14))
    assert bad == [] and len(notes) == 3
    assert "spread-GLD.json" in notes[0] and "never" in notes[0]                      # 335/330: its POST was refused (422)
    assert "GLD261218P00340000" in notes[1] and "no state file" in notes[1]           # the 340/335 spread nobody names
    assert "spread-USO.json" in notes[2] and "never" in notes[2]                      # 132/130: expired, 0 filled
    assert api.lookups == []                                       # TLT 77/75 is held: the account is anchored, nothing to ask
    monkeypatch.setattr(W, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: _at("2026-12-14", "11:00"))}))
    assert W.phase_verify(api) == 0
    out = capsys.readouterr().out
    assert out.count("verify: note:") == 3 and "nothing in the account contradicts" in out


def test_the_options_run_restores_the_unnamed_gld_spread_and_closes_it_instead_of_planning_a_second(monkeypatch, tmp_path):
    j = _box(monkeypatch, tmp_path)
    api = Box()
    W.phase_options(api, dry=False, now=_at("2026-12-14"))
    assert _new(j) == [("spread.unfilled", "GLD"), ("spread.restored", "GLD"), ("spread.check", "GLD"), ("order.sent", "w-GLD-close-2026-12-14"),
                       ("spread.check", "TLT"), ("order.sent", "w-TLT-close-2026-12-14"),
                       ("spread.unfilled", "USO"), ("spread.plan", "USO")]
    rows = _rows(j)[145:]
    assert rows[0]["state"] == GLD_335 and rows[6]["state"] == USO_132
    restored = {**GLD_340, "closing": ["w-GLD-close-2026-11-05"], "restored": "2026-12-14"}
    assert rows[1]["state"] == restored and rows[1]["opening_order"] == "w-GLD-open-2026-11-03"
    assert rows[1]["legs"] == {"GLD261218P00335000": 1.0, "GLD261218P00340000": -1.0}
    assert rows[2]["state"] == restored and "4 days to expiry" in rows[2]["exit"]
    assert [o["client_order_id"] for o in api.sent] == ["w-GLD-close-2026-12-14", "w-TLT-close-2026-12-14"]
    gld = api.sent[0]
    assert [(leg["symbol"], leg["side"], leg["position_intent"]) for leg in gld["legs"]] == [
        ("GLD261218P00340000", "buy", "buy_to_close"), ("GLD261218P00335000", "sell", "sell_to_close")]
    assert gld["limit_price"] == "0.20" and gld["qty"] == "1"      # (0.30+0.40)/2 - (0.10+0.20)/2
    assert json.loads((tmp_path / "spread-GLD.json").read_text()) == {**restored, "closing": ["w-GLD-close-2026-11-05", "w-GLD-close-2026-12-14"]}
    assert json.loads((tmp_path / "spread-GLD-unfilled-2026-12-14.json").read_text()) == GLD_335
    assert json.loads((tmp_path / "spread-USO-unfilled-2026-12-14.json").read_text()) == USO_132
    assert not (tmp_path / "spread-USO.json").exists()
    assert api.lookups == []                                       # both stale states are settled by the journal alone
    assert not [r for r in rows if r["kind"] == "spread.plan" and r["underlying"] == "GLD"]

    W.phase_options(api, dry=False, now=_at("2026-12-14", "15:40"))                # a second run in the window does nothing
    assert len(_rows(j)) == 145 + 8 and len(api.sent) == 2
    assert W.account_report(api, date(2026, 12, 14)) == ([], [])                    # and the account check is clean now

    # both closing orders expire (a day limit at the mid): the next session checks again and sends new ones
    with j.open("a") as f:
        for u in ("GLD", "TLT"):
            f.write(json.dumps({"kind": "order.fill", "client_order_id": f"w-{u}-close-2026-12-14", "status": "expired", "filled_qty": "0"}) + "\n")
    W.phase_options(api, dry=False, now=_at("2026-12-15"))
    assert [o["client_order_id"] for o in api.sent[2:]] == ["w-GLD-close-2026-12-15", "w-TLT-close-2026-12-15"]
    assert json.loads((tmp_path / "spread-GLD.json").read_text())["closing"] == ["w-GLD-close-2026-11-05", "w-GLD-close-2026-12-14",
                                                                                   "w-GLD-close-2026-12-15"]

    # the second one fills: the legs leave, the reconcile journals it, and the spread is booked closed, then a new plan
    api.pos = [p for p in BOX if not p["symbol"].startswith("GLD")]
    with j.open("a") as f:
        f.write(json.dumps({"kind": "order.fill", "client_order_id": "w-GLD-close-2026-12-15", "status": "filled", "filled_qty": "1"}) + "\n")
    W.phase_options(api, dry=False, now=_at("2026-12-16"))
    gld = [r for r in _rows(j) if r.get("underlying") == "GLD" and r.get("day") == "2026-12-16"]
    assert [r["kind"] for r in gld] == ["spread.closed", "spread.plan"] and gld[0]["closing_order"] == "w-GLD-close-2026-12-15"
    assert gld[0]["state"]["restored"] == "2026-12-14"             # the row says this spread came back from the journal


def test_a_dry_run_on_the_box_shows_the_same_decisions_and_changes_nothing(monkeypatch, tmp_path, capsys):
    j = _box(monkeypatch, tmp_path)
    api = Box()
    W.phase_options(api, dry=True, now=_at("2026-12-14", "03:12"))                  # the installer's dry run, at any hour
    out = capsys.readouterr().out
    assert '"kind": "spread.restored"' in out and "w-GLD-close-2026-12-14" in out and "DRY RUN, not sent" in out
    assert '"kind": "spread.orphan"' not in out
    assert api.sent == [] and len(_rows(j)) == 145
    assert json.loads((tmp_path / "spread-GLD.json").read_text()) == GLD_335 and (tmp_path / "spread-USO.json").exists()


# ------------------------------------------------------------- legs that cannot be tied to this sleeve --

def _orphan_case(monkeypatch, tmp_path, positions, rows=None, states=None):
    j = _box(monkeypatch, tmp_path, states=states or {}, rows=rows)
    api = Box(positions=positions)
    n = len(_rows(j))
    W.phase_options(api, dry=False, now=_at("2026-12-14"))
    return api, j, [r for r in _rows(j)[n:] if r.get("underlying") == "GLD"]


def test_option_legs_the_journal_cannot_explain_are_an_orphan_and_nothing_is_planned_beside_them(monkeypatch, tmp_path):
    held = [{"symbol": "GLD261218P00340000", "qty": "-1"}, {"symbol": "GLD261218P00335000", "qty": "1"}]
    api, j, rows = _orphan_case(monkeypatch, tmp_path, held, rows=[])               # an empty journal: nothing proves them ours
    assert [r["kind"] for r in rows] == ["spread.orphan"] and "no filled opening order" in rows[0]["reason"]
    assert rows[0]["legs"] == {"GLD261218P00340000": -1.0, "GLD261218P00335000": 1.0}
    assert not (tmp_path / "spread-GLD.json").exists() and api.sent == []
    n = len(_rows(j))
    W.phase_options(api, dry=False, now=_at("2026-12-14", "15:35"))                # one orphan row a day, not one a run
    assert len(_rows(j)) == n
    W.phase_options(api, dry=False, now=_at("2026-12-15"))
    assert [r["kind"] for r in _rows(j)[n:] if r.get("underlying") == "GLD"] == ["spread.orphan"]


@pytest.mark.parametrize("positions, why", [
    ([{"symbol": "GLD261218P00340000", "qty": "-2"}, {"symbol": "GLD261218P00335000", "qty": "2"}], "not short exactly 1"),
    ([{"symbol": "GLD261218P00340000", "qty": "-1"}], "1 option position(s)"),                       # an uncovered short
    ([{"symbol": "GLD261218P00340000", "qty": "-1"}, {"symbol": "GLD261218P00335000", "qty": "1"},
      {"symbol": "GLD270115P00330000", "qty": "1"}], "3 option position(s)"),
    ([{"symbol": "GLD261218P00340000", "qty": "1"}, {"symbol": "GLD261218P00335000", "qty": "-1"}], "no filled opening order"),   # the legs swapped
    ([{"symbol": "GLD261218P00345000", "qty": "-1"}, {"symbol": "GLD261218P00340000", "qty": "1"}], "no filled opening order"),   # 345/340: rejected
    ([{"symbol": "GLD261120P00358000", "qty": "-1"}, {"symbol": "GLD261120P00353000", "qty": "1"}], "no filled opening order"),   # sent 10-20, expired unfilled
])
def test_what_is_not_exactly_one_proven_spread_is_never_restored(monkeypatch, tmp_path, positions, why):
    api, _, rows = _orphan_case(monkeypatch, tmp_path, positions)                   # the real journal
    assert [r["kind"] for r in rows] == ["spread.orphan"] and why in rows[0]["reason"]
    assert api.sent == [] or all("GLD" not in o["client_order_id"] for o in api.sent)
    assert not (tmp_path / "spread-GLD.json").exists()


def test_a_closing_order_the_journal_saw_filled_with_the_legs_still_held_is_an_orphan(monkeypatch, tmp_path):
    rows = _rows(FIXTURE) + [{"kind": "order.fill", "client_order_id": "w-GLD-close-2026-11-05", "status": "filled", "filled_qty": "1"}]
    held = [{"symbol": "GLD261218P00340000", "qty": "-1"}, {"symbol": "GLD261218P00335000", "qty": "1"}]
    _, _, got = _orphan_case(monkeypatch, tmp_path, held, rows=rows)
    assert [r["kind"] for r in got] == ["spread.orphan"] and "w-GLD-close-2026-11-05 filled" in got[0]["reason"]


def test_a_quantity_that_cannot_be_read_is_unknown_and_asked_again_on_the_next_run(monkeypatch, tmp_path):
    api, j, rows = _orphan_case(monkeypatch, tmp_path, [{"symbol": "GLD261218P00340000", "qty": None}], rows=[])
    assert [r["kind"] for r in rows] == ["spread.unknown"] and "cannot be read" in rows[0]["error"] and api.sent == []
    n = len(_rows(j))
    W.phase_options(api, dry=False, now=_at("2026-12-14", "15:35"))                # unknown is not a decision: it asks again
    assert [r["kind"] for r in _rows(j)[n:] if r.get("underlying") == "GLD"] == ["spread.unknown"]


def test_a_spread_never_checked_is_restored_from_its_plan_row(monkeypatch, tmp_path):
    rows = [r for r in _rows(FIXTURE) if not (r["kind"] == "spread.check" and r.get("underlying") == "GLD")]
    held = [{"symbol": "GLD261218P00340000", "qty": "-1"}, {"symbol": "GLD261218P00335000", "qty": "1"}]
    _, _, got = _orphan_case(monkeypatch, tmp_path, held, rows=rows)
    assert [r["kind"] for r in got] == ["spread.restored", "spread.check"]
    assert got[0]["state"] == {**GLD_340, "closing": ["w-GLD-close-2026-11-05"], "restored": "2026-12-14"}


def test_a_position_on_another_root_does_not_block_a_plan(monkeypatch, tmp_path):
    api, _, rows = _orphan_case(monkeypatch, tmp_path, [{"symbol": "GLDM261218P00040000", "qty": "-1"}, {"symbol": "GLD", "qty": "3"}], rows=[])
    assert [r["kind"] for r in rows] == ["spread.plan"]


# ----------------------------------------------------------------------- the account check, the hard cases --

def test_verify_still_stops_when_the_journal_saw_a_spread_filled_and_the_account_lacks_it(monkeypatch, tmp_path, capsys):
    _box(monkeypatch, tmp_path, states={"TLT": TLT_77})            # w-TLT-open-2026-11-04 filled in the real journal
    api = Box(positions=[{"symbol": "QQQ", "qty": "-30"}])
    bad, notes = W.account_report(api, date(2026, 12, 14))
    assert len(bad) == 2 and "saw its opening order FILLED" in bad[0] and "TLT261218P00077000" in bad[0]
    assert "keys of another account" in bad[1] and api.lookups == ["w-TLT-open-2026-11-04"]   # the newest filled id: a 404 here
    monkeypatch.setattr(W, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: _at("2026-12-14", "11:00"))}))
    assert W.phase_verify(api) == W.VERIFY_MISMATCH == 3
    assert "does NOT hold" in capsys.readouterr().out


def test_verify_with_nothing_held_asks_the_broker_for_the_newest_filled_order(monkeypatch, tmp_path):
    _box(monkeypatch, tmp_path, states={})                         # every spread closed: no state file, no option position
    right = Box(positions=[], known={"w-TLT-open-2026-11-04": {"status": "filled", "filled_qty": "1"}})
    assert W.account_report(right, date(2026, 12, 14)) == ([], []) and right.lookups == ["w-TLT-open-2026-11-04"]
    other = Box(positions=[])                                      # valid keys, another account: it never had that order
    bad, _ = W.account_report(other, date(2026, 12, 14))
    assert len(bad) == 1 and "w-TLT-open-2026-11-04" in bad[0]
    unfilled = Box(positions=[], known={"w-TLT-open-2026-11-04": {"status": "expired", "filled_qty": "0"}})
    assert len(W.account_report(unfilled, date(2026, 12, 14))[0]) == 1               # an answer is not enough: it must be filled
    down = Box(positions=[])
    down.lookup_error = (503, "GET /v2/orders:by_client_order_id -> 503: unavailable")
    with pytest.raises(A.ApiError):                                # "could not ask" is not "matches"
        W.account_report(down, date(2026, 12, 14))
    fresh = Box(positions=[])                                      # a new box: no journal, no state, nothing to compare
    _box(monkeypatch, tmp_path, states={}, rows=[])
    assert W.account_report(fresh, date(2026, 12, 14)) == ([], []) and fresh.lookups == []


def test_verify_between_the_send_and_the_reconcile_says_so(monkeypatch, tmp_path):
    rows = [{"kind": "spread.plan", "underlying": "USO", "day": "2026-12-14", "plan": {"expiry": "2027-01-15", "credit_mid": 0.5}},
            {"kind": "order.sent", "order": {"client_order_id": "w-USO-open-2026-12-14", "qty": "1", "legs": []}}]
    st = {"expiry": "2027-01-15", "short": "USO270115P00120000", "long": "USO270115P00118000", "credit": 0.5, "opened": "2026-12-14"}
    _box(monkeypatch, tmp_path, states={"USO": st}, rows=rows)
    bad, _ = W.account_report(Box(positions=[]), date(2026, 12, 14))
    assert len(bad) == 1 and "does not hold the outcome" in bad[0] and "reconcile" in bad[0]


def test_verify_notes_a_state_whose_own_closing_order_filled(monkeypatch, tmp_path):
    rows = _rows(FIXTURE) + [{"kind": "order.fill", "client_order_id": "w-TLT-close-2026-12-14", "status": "filled", "filled_qty": "1"}]
    _box(monkeypatch, tmp_path, states={"TLT": {**TLT_77, "closing": ["w-TLT-close-2026-12-14"]}}, rows=rows)
    api = Box(positions=[], known={"w-TLT-close-2026-12-14": {"status": "filled", "filled_qty": "1"}})
    bad, notes = W.account_report(api, date(2026, 12, 15))
    assert bad == [] and len(notes) == 1 and "closing order w-TLT-close-2026-12-14 filled" in notes[0]


# -------------------------------------------------------------------------- the paper runner (T-560) --

def _runner(monkeypatch, tmp_path, day="2026-12-14", hhmm="15:25"):
    for name, leaf in (("STATE", None), ("JOURNAL", "j.jsonl"), ("KILL", "KILL"), ("HALT", "HALT"), ("SPREAD_STATE", "spread.json")):
        monkeypatch.setattr(R, name, tmp_path / leaf if leaf else tmp_path)
    monkeypatch.setattr(R, "USE_LEDGER", False)                    # never the repository's hash-chained ledger
    monkeypatch.setattr(R, "_now", lambda: dt.datetime.fromisoformat(f"{day}T{hhmm}:00").replace(tzinfo=R.ET))
    return tmp_path / "j.jsonl"


class PaperBox(Box):
    def daily_bars(self, syms, start):
        return {s: [] for s in syms}


def test_the_paper_runner_plans_nothing_beside_xsp_legs_no_state_names(monkeypatch, tmp_path):
    j = _runner(monkeypatch, tmp_path)
    api = PaperBox()                                               # XSP 716/713 in the account, no spread.json
    R.phase_options(api, dry=False)
    rows = _rows(j)
    assert [r["kind"] for r in rows] == ["spread.orphan"] and api.sent == []
    assert rows[0]["legs"] == {"XSP261218P00713000": 1.0, "XSP261218P00716000": -1.0} and not (tmp_path / "spread.json").exists()
    monkeypatch.setattr(R, "_now", lambda: dt.datetime(2026, 12, 14, 15, 40, tzinfo=R.ET))
    R.phase_options(api, dry=False)                                # already decided for the day: one row, not one a run
    assert len(_rows(j)) == 1

    unreadable = PaperBox(positions=[{"symbol": "XSP261218P00716000", "qty": None}])
    j.write_text("")
    R.phase_options(unreadable, dry=False)
    assert [r["kind"] for r in _rows(j)] == ["spread.orphan"] and "cannot be read" in _rows(j)[0]["reason"] and unreadable.sent == []


def test_the_paper_runner_still_plans_on_an_account_with_no_xsp_option_and_checks_a_named_spread(monkeypatch, tmp_path):
    j = _runner(monkeypatch, tmp_path)
    api = PaperBox(positions=[p for p in BOX if not p["symbol"].startswith("XSP")])   # the GLD and TLT legs are not XSP's
    R.phase_options(api, dry=False)
    assert [r["kind"] for r in _rows(j)] == ["spread.plan"]

    j2 = _runner(monkeypatch, tmp_path / "b" if (tmp_path / "b").mkdir() is None else tmp_path)
    xsp = {"expiry": "2026-12-18", "short": "XSP261218P00716000", "long": "XSP261218P00713000", "credit": 0.32, "opened": "2026-11-03"}
    (tmp_path / "b" / "spread.json").write_text(json.dumps(xsp))
    held = PaperBox()
    R.phase_options(held, dry=False)
    assert [r["kind"] for r in _rows(j2)] == ["spread.check", "order.sent"]
    assert [o["client_order_id"] for o in held.sent] == ["m-xsp-close-2026-12-14"]

    class NoAnswer(PaperBox):
        def positions(self):
            return None
    j3 = _runner(monkeypatch, tmp_path / "c" if (tmp_path / "c").mkdir() is None else tmp_path)
    with pytest.raises(RuntimeError, match="not a list of positions"):
        R.phase_options(NoAnswer(), dry=False)
    assert not j3.exists()


# ------------------------------------------------------------------- the forward record's round-trip count --

def test_spreads_closed_late_after_the_outage_are_reported_apart_and_are_not_cycles(monkeypatch, tmp_path):
    """Ledger seq 6985: a position opened on or before 2026-11-17 and closed after 2026-12-10 is an outage trip. GLD
    340/335 (opened 11-03) and TLT 77/75 (11-04) passed their 21-day exit on 11-27 with the box off."""
    from mandel.live import tracker as T
    j = _box(monkeypatch, tmp_path)
    W.phase_options(Box(), dry=False, now=_at("2026-12-14"))
    uso = {"expiry": "2027-01-15", "short": "USO270115P00120000", "long": "USO270115P00118000", "credit": 0.5, "opened": "2026-12-14"}
    rows = _rows(j) + [
        {"kind": "order.fill", "client_order_id": "w-GLD-close-2026-12-14", "status": "filled", "filled_qty": "1"},
        {"kind": "order.fill", "client_order_id": "w-GLD-close-2026-12-14", "status": "filled", "filled_qty": "1"},   # journaled twice
        {"kind": "order.fill", "client_order_id": "w-TLT-close-2026-12-14", "status": "filled", "filled_qty": "1"},
        {"kind": "spread.check", "underlying": "USO", "day": "2026-12-28", "state": uso, "exit": "x"},
        {"kind": "order.sent", "order": {"client_order_id": "w-USO-close-2026-12-28",
                                         "legs": [{"symbol": uso["short"], "side": "buy"}, {"symbol": uso["long"], "side": "sell"}]}},
        {"kind": "order.fill", "client_order_id": "w-USO-close-2026-12-28", "status": "filled", "filled_qty": "1"}]
    normal, outage = T.spread_closes(rows, "-close-")
    assert outage == ["w-GLD-close-2026-12-14", "w-TLT-close-2026-12-14"] and normal == ["w-USO-close-2026-12-28"]
    (tmp_path / "wide-journal.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    p = T.linode_progress(tmp_path)["T-568"]
    assert p["n_now"] == 1 and p["outage_closed"] == outage and p["restored"] == 1 and p["orphan_days"] == 0
    assert (p["filled"], p["expired"]) == (3, 14)                  # distinct orders in the real journal, not 5 and 18 rows
