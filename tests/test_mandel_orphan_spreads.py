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
USO_152 = {"expiry": "2026-11-20", "short": "USO261120P00152000", "long": "USO261120P00150000", "credit": 0.54, "opened": "2026-10-20",
           "closing": ["w-USO-close-2026-10-30"]}
ANCHOR = "w-cls-IEF-2026-10-29-afaefd"      # the last share order the real journal holds as filled: what the account check asks for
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
            if any(o.get("client_order_id") == cid for o in self.sent):     # an order this broker accepted: a day limit that did not fill
                return {"status": "expired", "filled_qty": "0", "client_order_id": cid}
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
                       ("spread.gone", "USO"), ("spread.unfilled", "USO"), ("spread.plan", "USO")]
    rows = _rows(j)[145:]
    assert rows[0]["state"] == GLD_335 and rows[7]["state"] == USO_132
    # USO 152/150 (opened 2026-10-20, its one closing order expired, gone at its expiry on 2026-11-20 with the box off):
    # the end row ledger seq 6992 owed, written once, from the journal's own filled opening order
    assert rows[6]["state"] == USO_152 and rows[6]["opening_order"] == "w-USO-open-2026-10-20" and rows[6]["activities"] == []
    assert rows[6]["end_seen"] == "the expiry day has passed" and "no state file named" in rows[6]["swept"]
    restored = {**GLD_340, "closing": ["w-GLD-close-2026-11-05"], "restored": "2026-12-14"}
    assert rows[1]["state"] == restored and rows[1]["opening_order"] == "w-GLD-open-2026-11-03"
    assert rows[1]["legs"] == {"GLD261218P00335000": 1.0, "GLD261218P00340000": -1.0}
    assert rows[2]["state"] == restored and "4 days to expiry" in rows[2]["exit"]
    assert [o["client_order_id"] for o in api.sent] == ["w-GLD-close-2026-12-14", "w-TLT-close-2026-12-14"]
    gld = api.sent[0]
    assert [(leg["symbol"], leg["side"], leg["position_intent"]) for leg in gld["legs"]] == [
        ("GLD261218P00340000", "buy", "buy_to_close"), ("GLD261218P00335000", "sell", "sell_to_close")]
    # four days to expiry: the quoted cost (short ask 0.40 minus long bid 0.10), not the mid 0.20 (rule of 2026-12-22)
    assert gld["limit_price"] == "0.30" and gld["qty"] == "1"
    assert rows[2]["closing_limit"] == 0.30 and rows[2]["closing_price_rule"].startswith("quoted cost")
    assert json.loads((tmp_path / "spread-GLD.json").read_text()) == {**restored, "closing": ["w-GLD-close-2026-11-05", "w-GLD-close-2026-12-14"]}
    assert json.loads((tmp_path / "spread-GLD-unfilled-2026-12-14.json").read_text()) == GLD_335
    assert json.loads((tmp_path / "spread-USO-unfilled-2026-12-14.json").read_text()) == USO_132
    assert not (tmp_path / "spread-USO.json").exists()
    assert api.lookups == []                                       # both stale states are settled by the journal alone
    assert not [r for r in rows if r["kind"] == "spread.plan" and r["underlying"] == "GLD"]

    W.phase_options(api, dry=False, now=_at("2026-12-14", "15:40"))                # a second run in the window does nothing
    assert len(_rows(j)) == 145 + 9 and len(api.sent) == 2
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
    assert len(bad) == 2 and "its opening order FILLED (order.fill)" in bad[0] and "not short TLT261218P00077000" in bad[0]
    assert "keys of another account" in bad[1] and api.lookups == [ANCHOR]         # a share order the journal saw filled: a 404 here
    monkeypatch.setattr(W, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: _at("2026-12-14", "11:00"))}))
    assert W.phase_verify(api) == W.VERIFY_MISMATCH == 3
    assert "does NOT hold" in capsys.readouterr().out


def test_verify_with_nothing_held_asks_the_broker_for_the_newest_filled_order(monkeypatch, tmp_path):
    _box(monkeypatch, tmp_path, states={})                         # every spread closed: no state file, no option position
    right = Box(positions=[], known={ANCHOR: {"status": "filled", "filled_qty": "16"}})
    assert W.account_report(right, date(2026, 12, 14)) == ([], []) and right.lookups == [ANCHOR]
    other = Box(positions=[])                                      # valid keys, another account: it never had that order
    bad, _ = W.account_report(other, date(2026, 12, 14))
    assert len(bad) == 1 and ANCHOR in bad[0] and "share order" in bad[0]
    unfilled = Box(positions=[], known={ANCHOR: {"status": "expired", "filled_qty": "0"}})
    assert len(W.account_report(unfilled, date(2026, 12, 14))[0]) == 1               # an answer is not enough: it must be filled
    down = Box(positions=[])
    down.lookup_error = (503, "GET /v2/orders:by_client_order_id -> 503: unavailable")
    with pytest.raises(A.ApiError):                                # "could not ask" is not "matches"
        W.account_report(down, date(2026, 12, 14))
    fresh = Box(positions=[])                                      # a new box: no journal, no state, nothing to compare
    _box(monkeypatch, tmp_path, states={}, rows=[])
    assert W.account_report(fresh, date(2026, 12, 14)) == ([], []) and fresh.lookups == []


def test_verify_between_the_send_and_the_reconcile_asks_the_broker(monkeypatch, tmp_path):
    """The opening order was sent at 15:27 and the reconcile journals its outcome at 16:22. In between the journal knows
    nothing, so the check asks the broker, as the options run does. Until 2026-12-15 it read the journal only and called
    every one of these "another account"."""
    cid = "w-USO-open-2026-12-14"
    rows = [{"kind": "spread.plan", "underlying": "USO", "day": "2026-12-14", "plan": {"expiry": "2027-01-15", "credit_mid": 0.5}},
            {"kind": "order.sent", "order": {"client_order_id": cid, "qty": "1", "legs": []}}]
    st = {"expiry": "2027-01-15", "short": "USO270115P00120000", "long": "USO270115P00118000", "credit": 0.5, "opened": "2026-12-14"}
    _box(monkeypatch, tmp_path, states={"USO": st}, rows=rows)
    for status, word in (("new", "still working"), ("accepted", "still working"), ("expired", "never existed"), ("canceled", "never existed")):
        bad, notes = W.account_report(Box(positions=[], known={cid: {"status": status, "filled_qty": "0"}}), date(2026, 12, 14))
        assert bad == [] and len(notes) == 1 and word in notes[0], status
    filled = Box(positions=[], known={cid: {"status": "filled", "filled_qty": "1"}})          # it filled and the short leg is not here
    bad, notes = W.account_report(filled, date(2026, 12, 14))
    assert len(bad) == 1 and "FILLED (broker order)" in bad[0] and "not short USO270115P00120000" in bad[0] and notes == []
    held = Box(positions=[{"symbol": st["short"], "qty": "-1"}, {"symbol": st["long"], "qty": "1"}])
    assert W.account_report(held, date(2026, 12, 14)) == ([], []) and held.lookups == []       # held: nothing to ask
    # the broker ACCEPTED this id (order.sent) and this account answers 404 for it: another account, or one that was reset
    bad, notes = W.account_report(Box(positions=[]), date(2026, 12, 14))
    assert len(bad) == 1 and "acceptance of w-USO-open-2026-12-14" in bad[0] and "another account" in bad[0] and notes == []
    down = Box(positions=[])
    down.lookup_error = (503, "GET /v2/orders:by_client_order_id -> 503: unavailable")
    with pytest.raises(A.ApiError):                                # "could not ask" is not "matches"
        W.account_report(down, date(2026, 12, 14))
    # a POST lost to a timeout created nothing the journal saw accepted: a 404 there is "never existed", a note
    _box(monkeypatch, tmp_path, states={"USO": st}, rows=[rows[0], {"kind": "order.rejected", "order": rows[1]["order"], "error": "ReadTimeout"}])
    bad, notes = W.account_report(Box(positions=[]), date(2026, 12, 14))
    assert bad == [] and len(notes) == 1 and "never existed" in notes[0]


def test_verify_on_the_evening_a_spread_expires_or_its_closing_order_filled_is_a_note(monkeypatch, tmp_path, capsys):
    """Friday 2026-12-18 after the close: GLD 340/335 and TLT 77/75 expire and their legs leave the account that evening.
    Until 2026-12-15 an installer run that night stopped at exit 3 on each."""
    _box(monkeypatch, tmp_path, states={"TLT": TLT_77})            # w-TLT-open-2026-11-04 filled in the real journal
    gone = Box(positions=[{"symbol": "QQQ", "qty": "-30"}], known={ANCHOR: {"status": "filled", "filled_qty": "16"}})
    bad, notes = W.account_report(gone, date(2026, 12, 18))
    assert bad == [] and len(notes) == 1 and "expires today" in notes[0]
    assert len(W.account_report(gone, date(2026, 12, 17))[0]) == 1                   # a day earlier it is still a mismatch
    bad, notes = W.account_report(gone, date(2026, 12, 19))       # past the expiry: nothing to compare, and it says what is still owed
    assert bad == [] and len(notes) == 1 and "expired 2026-12-18" in notes[0] and "records its end" in notes[0]
    # a closing order that filled at 15:28, before the 16:22 reconcile journals it: the broker's record of it decides
    _box(monkeypatch, tmp_path, states={"TLT": {**TLT_77, "closing": ["w-TLT-close-2026-12-15"]}})
    api = Box(positions=[], known={"w-TLT-close-2026-12-15": {"status": "filled", "filled_qty": "1"},
                                   "w-TLT-open-2026-11-04": {"status": "filled", "filled_qty": "1"},
                                   ANCHOR: {"status": "filled", "filled_qty": "16"}})
    bad, notes = W.account_report(api, date(2026, 12, 15))
    assert bad == [] and len(notes) == 1 and "closing order w-TLT-close-2026-12-15 filled (broker order)" in notes[0]
    monkeypatch.setattr(W, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: _at("2026-12-15", "17:00"))}))
    assert W.phase_verify(api) == 0 and "verify: note:" in capsys.readouterr().out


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
    # Ledger seq 7839: every ended spread counts, so USO 152/150 (gone at its 2026-11-20 expiry) is a cycle too.
    assert p["n_now"] == 2 and p["outage_closed"] == outage and p["restored"] == 1 and p["orphan_days"] == 0
    assert (p["filled"], p["expired"]) == (3, 14)                  # distinct orders in the real journal, not 5 and 18 rows


# ------------------------------------------------------- an end is recorded only when an end was seen --

STOCKS = [{"symbol": "QQQ", "qty": "-30"}, {"symbol": "SPYM", "qty": "10"}]      # a positions answer with the option rows missing


class Acts(Box):
    """A Box whose account activities are ``acts`` (an exception instance is raised: the broker cannot be read)."""

    def __init__(self, positions=None, known=None, acts=None):
        super().__init__(positions, known)
        self.acts = acts

    def activities(self, after, until=None):
        if isinstance(self.acts, Exception):
            raise self.acts
        return list(self.acts or [])


def _of(j, u, n=145):
    return [r for r in _rows(j)[n:] if r.get("underlying") == u]


def test_the_pieces_of_the_end_rule():
    st = {"short": "TLT261218P00077000", "long": "TLT261218P00075000"}
    assert A.spread_end_seen({"state": st, "activities": [], "past_expiry": False}) is None
    assert A.spread_end_seen({"state": st, "activities": None, "past_expiry": False}) is None           # unread is not an end
    assert A.spread_end_seen({"state": st, "activities": None, "past_expiry": True}) == "the expiry day has passed"
    opening = [{"type": "FILL", "symbol": st["short"], "side": "sell_short", "date": "2026-11-04"},
               {"type": "FILL", "symbol": st["long"], "side": "buy", "date": "2026-11-04"}]
    assert A.spread_end_seen({"state": st, "activities": opening, "past_expiry": False}) is None      # its own opening fills
    for typ in A.OPTION_END_ACTIVITIES:
        for leg in (st["short"], st["long"]):
            assert typ in A.spread_end_seen({"state": st, "activities": opening + [{"type": typ, "symbol": leg, "date": "2026-12-11"}]})
        # booked under the root alone it cannot be tied to this spread (the share side of an assignment, or the expiry of
        # an older spread on the root dated after this one opened): kept in the row, never an end
        assert A.spread_end_seen({"state": st, "activities": opening + [{"type": typ, "symbol": "TLT", "date": "2026-12-11"}]}) is None
        assert A.spread_end_seen({"state": st, "activities": [{"type": typ, "symbol": "TLT261218P00080000", "date": "2026-12-11"}]}) is None
    bought = opening + [{"type": "FILL", "symbol": st["short"], "side": "buy", "date": "2026-12-11"}]
    assert "bought back TLT261218P00077000" in A.spread_end_seen({"state": st, "activities": bought, "past_expiry": False})
    # a quantity that cannot be read on the short leg's own row is never "not held"
    with pytest.raises(RuntimeError, match="cannot be read"):
        A.spread_held([{"symbol": st["short"], "qty": None}], st["short"])
    assert A.spread_held([{"symbol": st["short"], "qty": "-1"}], st["short"]) and not A.spread_held([{"symbol": st["short"], "qty": "1"}], st["short"])
    assert not A.spread_held([{"symbol": st["long"], "qty": None}], st["short"])       # another row's quantity is not this leg's
    with pytest.raises(RuntimeError, match="no symbol"):           # a row nobody can put under an underlying
        A.account_positions(Box(positions=[{"qty": "1"}, *STOCKS]))
    with pytest.raises(RuntimeError, match="no symbol"):
        A.account_positions(Box(positions=[{"symbol": "", "qty": "1"}]))


def test_a_refusal_that_names_the_order_id_says_the_order_exists():
    cid = "w-GLD-open-2026-11-12"
    post = "POST https://paper-api.alpaca.markets/v2/orders -> 422: "
    for text in ('{"message":"client order id must be unique"}', '{"message":"duplicate order"}', '{"message":"order already exists"}',
                 '{"message":"an order w-GLD-open-2026-11-12 is open"}'):
        assert not A.post_refused({"error": post + text}, cid), text
    assert A.post_refused({"error": REJECT_422}, cid) and A.post_refused({"error": REJECT_422})
    rej = {"kind": "order.rejected", "order": {"client_order_id": cid}, "error": post + '{"message":"an order w-GLD-open-2026-11-12 is open"}'}
    api = Box(known={cid: {"status": "filled", "filled_qty": "1"}})
    assert A.spread_opening([rej], GLD_335, cid, api) == ("held", "broker order") and api.lookups == [cid]   # asked, not assumed


def test_an_order_the_broker_accepted_and_this_account_never_had_is_another_account():
    cid = "w-GLD-open-2026-11-03"
    sent = {"kind": "order.sent", "order": {"client_order_id": cid}, "id": "x", "status": "pending_new"}
    with pytest.raises(A.OtherAccount, match="acceptance of w-GLD-open-2026-11-03"):
        A.spread_opening([sent], GLD_340, cid, Box())
    assert issubclass(A.OtherAccount, RuntimeError)                # every "nothing is decided" handler still catches it
    assert A.spread_opening([{**sent, "dry_run": True}], GLD_340, cid, Box()) == ("unfilled", None)   # a dry run sent nothing
    assert A.spread_opening([], GLD_340, cid, Box()) == ("unfilled", None)


def test_one_positions_answer_without_the_legs_is_not_an_end_and_nothing_is_planned_beside_it(monkeypatch, tmp_path):
    """The 2026-11-11 incident from the other side: a positions answer that lists the stock rows only. Until 2026-12-15
    TLT 77/75 was journaled 'spread.gone', its state set aside, and a new TLT spread planned in the same run; GLD
    340/335, which no state names, had a second spread planned beside it."""
    j = _box(monkeypatch, tmp_path, states={"TLT": TLT_77})
    api = Box(positions=STOCKS)
    W.phase_options(api, dry=False, now=_at("2026-12-15"))
    tlt, gld = _of(j, "TLT"), _of(j, "GLD")
    assert [r["kind"] for r in tlt] == ["spread.unknown"] and "not recorded as gone" in tlt[0]["error"] and tlt[0]["state"] == TLT_77
    assert json.loads((tmp_path / "spread-TLT.json").read_text()) == TLT_77
    assert [r["kind"] for r in gld] == ["spread.unknown"] and gld[0]["opening_order"] == "w-GLD-open-2026-11-03"
    assert gld[0]["state"]["short"] == GLD_340["short"] and "nothing is planned beside" in gld[0]["error"]
    assert [r["kind"] for r in _of(j, "USO")] == ["spread.gone", "spread.plan"]      # 152/150 expired 2026-11-20: recorded, then a plan
    assert api.sent == []
    api.pos = list(BOX)                                            # the next answer is whole: both spreads are there
    W.phase_options(api, dry=False, now=_at("2026-12-15", "15:40"))
    assert [r["kind"] for r in _of(j, "TLT")] == ["spread.unknown", "spread.check"]
    assert [r["kind"] for r in _of(j, "GLD")] == ["spread.unknown", "spread.restored", "spread.check"]
    assert [o["client_order_id"] for o in api.sent] == ["w-GLD-close-2026-12-15", "w-TLT-close-2026-12-15"]


def test_a_spread_is_recorded_gone_when_the_broker_shows_its_end_or_its_expiry_has_passed(monkeypatch, tmp_path):
    asn = {"activity_type": "OPASN", "symbol": "TLT261218P00077000", "qty": "1", "date": "2026-12-11"}
    buy = {"activity_type": "FILL", "symbol": "TLT261218P00077000", "side": "buy", "qty": "1", "price": "0.05",
           "transaction_time": "2026-12-11T15:00:00Z"}
    for name, acts, day, seen in (("asn", [asn], "2026-12-15", "OPASN on TLT261218P00077000"), ("buy", [buy], "2026-12-15", "bought back"),
                                  ("exp", [], "2026-12-21", "the expiry day has passed"),
                                  ("exp-unread", RuntimeError("503"), "2026-12-21", "the expiry day has passed")):
        (tmp_path / name).mkdir()
        j = _box(monkeypatch, tmp_path / name, states={"TLT": TLT_77})
        api = Acts(positions=STOCKS, acts=acts)
        W.phase_options(api, dry=False, now=_at(day))
        tlt = _of(j, "TLT")
        assert [r["kind"] for r in tlt] == ["spread.gone", "spread.plan"], name
        assert seen in tlt[0]["end_seen"] and tlt[0]["state"] == TLT_77 and tlt[0]["confirmed_by"] == "order.fill", name
        assert (tmp_path / name / f"spread-TLT-gone-{day}.json").exists() and not (tmp_path / name / "spread-TLT.json").exists()
    (tmp_path / "unread").mkdir()                                  # before the expiry, with activities that cannot be read
    j = _box(monkeypatch, tmp_path / "unread", states={"TLT": TLT_77})
    W.phase_options(Acts(positions=STOCKS, acts=RuntimeError("503 unavailable")), dry=False, now=_at("2026-12-15"))
    assert [r["kind"] for r in _of(j, "TLT")] == ["spread.unknown"] and "could not be read" in _of(j, "TLT")[0]["error"]
    assert (tmp_path / "unread" / "spread-TLT.json").exists()


def test_the_sweep_records_each_unnamed_end_once_from_the_brokers_record_or_not_at_all(monkeypatch, tmp_path, capsys):
    """No options run before Friday 2026-12-18: GLD 340/335 (which no state names) expires unseen, as USO 152/150 did on
    2026-11-20. The first runs after it record both ends, with the broker's activities, exactly once."""
    j = _box(monkeypatch, tmp_path, states={})
    down = Acts(positions=STOCKS, acts=RuntimeError("503 unavailable"))
    W.phase_options(down, dry=True, now=_at("2026-12-21"))        # a dry run writes nothing
    assert len(_rows(j)) == 145
    capsys.readouterr()
    W.phase_options(down, dry=False, now=_at("2026-12-21"))       # the activities cannot be read: no end is written from a guess
    assert [(r["kind"], r["underlying"]) for r in _rows(j)[145:]] == [("spread.plan", "GLD"), ("spread.plan", "TLT"), ("spread.plan", "USO")]
    assert capsys.readouterr().out.count("is not recorded yet") == 3
    exp = [{"activity_type": "OPEXP", "symbol": s, "qty": "1", "date": "2026-12-19"} for s in (GLD_340["short"], GLD_340["long"])]
    api = Acts(positions=STOCKS, acts=exp)
    W.phase_options(api, dry=False, now=_at("2026-12-22"))
    new = _rows(j)[148:]
    assert [(r["kind"], r["underlying"]) for r in new] == [("spread.gone", "GLD"), ("spread.plan", "GLD"), ("spread.gone", "TLT"),
                                                         ("spread.plan", "TLT"), ("spread.gone", "USO"), ("spread.plan", "USO")]
    gld = new[0]
    assert gld["state"] == {**{k: GLD_340[k] for k in GLD_340}, "closing": ["w-GLD-close-2026-11-05"]} and gld["opening_order"] == "w-GLD-open-2026-11-03"
    assert [a["type"] for a in gld["activities"]] == ["OPEXP", "OPEXP"] and "OPEXP" in gld["end_seen"] and gld["past_expiry"] is True
    assert new[2]["state"]["short"] == TLT_77["short"] and new[4]["state"] == USO_152 and new[4]["end_seen"] == "the expiry day has passed"
    W.phase_options(api, dry=False, now=_at("2026-12-23"))        # written once: later runs add no end row
    assert [r["kind"] for r in _rows(j)[154:]] == ["spread.plan"] * 3 and api.sent == []
    # before its expiry nothing is swept: the spread may be held, and the restore or the orphan rule owns it
    (tmp_path / "early").mkdir()
    j2 = _box(monkeypatch, tmp_path / "early", states={})
    W.phase_options(Acts(positions=STOCKS, acts=[]), dry=False, now=_at("2026-12-17"))
    assert [r["kind"] for r in _of(j2, "GLD")] == ["spread.unknown"] and [r["kind"] for r in _of(j2, "TLT")] == ["spread.unknown"]


def test_no_closing_order_is_priced_without_a_quote_and_never_as_a_debit_on_a_negative_mid(monkeypatch, tmp_path):
    """All three held spreads are inside 21 days of expiry on the first run after the pause, so the exit fires whatever
    the quotes say. Until 2026-12-15 a leg with no quote sent the closing order at the spread's full width: 5.00 on GLD,
    the most the spread can ever cost."""
    j = _box(monkeypatch, tmp_path, states={"TLT": TLT_77})

    class NoQuote(Box):
        def option_snapshots(self, syms):
            return {s: {} for s in syms}
    api = NoQuote()
    W.phase_options(api, dry=False, now=_at("2026-12-14"))
    for u in ("GLD", "TLT"):
        check = _of(j, u)[-1]
        assert check["kind"] == "spread.check" and check["buyback_mid"] is None and "days to expiry" in check["exit"] and "no quote" in check["no_order"]
    assert api.sent == [] and "closing" not in json.loads((tmp_path / "spread-TLT.json").read_text())
    W.phase_options(api, dry=False, now=_at("2026-12-15"))        # asked again next session, still nothing without a price
    assert api.sent == [] and [r["kind"] for r in _of(j, "TLT")] == ["spread.check", "spread.check"]

    class Crossed(Box):                                            # stale quotes: the long leg's mid above the short's
        def option_snapshots(self, syms):
            return {s: {"latestQuote": {"bp": 0.01, "ap": 0.03} if s.endswith(("340000", "077000")) else {"bp": 0.04, "ap": 0.06}} for s in syms}
    api = Crossed()
    W.phase_options(api, dry=False, now=_at("2026-12-16"))
    assert _of(j, "TLT")[-1]["buyback_mid"] == -0.03 and "no_order" not in _of(j, "TLT")[-1]
    assert [(o["client_order_id"], o["limit_price"]) for o in api.sent] == [("w-GLD-close-2026-12-16", "0.00"), ("w-TLT-close-2026-12-16", "0.00")]


def test_a_spread_whose_closing_order_filled_is_closed_even_while_the_account_still_shows_its_legs(monkeypatch, tmp_path, capsys):
    """The closing order of 15:27 fills; next day the positions answer still lists both legs (a lagging read, or the
    account's other user holds the same contract). Until 2026-12-15 a second closing order went out against them."""
    st = {**TLT_77, "closing": ["w-TLT-close-2026-12-14"]}
    j = _box(monkeypatch, tmp_path, states={"TLT": st, "GLD": {**GLD_340, "closing": ["w-GLD-close-2026-11-05"]}})
    api = Box(known={"w-TLT-close-2026-12-14": {"status": "filled", "filled_qty": "1"}})      # BOX: both TLT legs still listed
    W.phase_options(api, dry=True, now=_at("2026-12-15"))
    out = capsys.readouterr().out
    assert '"kind": "spread.closed"' in out and '"kind": "spread.orphan"' in out and "w-TLT-close-2026-12-15" not in out
    assert len(_rows(j)) == 145 and (tmp_path / "spread-TLT.json").exists()
    W.phase_options(api, dry=False, now=_at("2026-12-15"))
    tlt = _of(j, "TLT")
    assert [r["kind"] for r in tlt] == ["spread.closed", "spread.orphan"]
    assert tlt[0]["confirmed_by"] == "broker order" and tlt[0]["closing_order"] == "w-TLT-close-2026-12-14"
    assert tlt[0]["legs_still_shown"] == {"TLT261218P00075000": "1", "TLT261218P00077000": "-1"}
    assert "ended" in tlt[1]["reason"]                             # never restored: the journal records it closed
    assert [o["client_order_id"] for o in api.sent] == ["w-GLD-close-2026-12-15"]    # GLD's own closing order expired: sent again
    assert json.loads((tmp_path / "spread-TLT-closed-2026-12-15.json").read_text()) == st and not (tmp_path / "spread-TLT.json").exists()
    api.pos = [p for p in BOX if not p["symbol"].startswith("TLT")]                  # the legs leave: a new plan, no second end row
    W.phase_options(api, dry=False, now=_at("2026-12-16"))
    assert [r["kind"] for r in _of(j, "TLT")][2:] == ["spread.plan"]

    (tmp_path / "down").mkdir()                                    # the broker cannot be asked: nothing is sent on a guess
    j2 = _box(monkeypatch, tmp_path / "down", states={"TLT": st})
    down = Box()
    down.lookup_error = (503, "GET /v2/orders:by_client_order_id -> 503: unavailable")
    W.phase_options(down, dry=False, now=_at("2026-12-15"))
    assert [r["kind"] for r in _of(j2, "TLT")] == ["spread.unknown"] and not [o for o in down.sent if "TLT" in o["client_order_id"]]


def test_an_emptied_state_file_and_an_unreadable_quantity_never_skip_the_account_look(monkeypatch, tmp_path):
    j = _box(monkeypatch, tmp_path, states={"GLD": {}})            # {} in the file: no state, not "a state that holds nothing"
    api = Box()
    W.phase_options(api, dry=False, now=_at("2026-12-14"))
    assert [r["kind"] for r in _of(j, "GLD")] == ["spread.restored", "spread.check"] and api.sent[0]["client_order_id"] == "w-GLD-close-2026-12-14"
    (tmp_path / "q").mkdir()
    j2 = _box(monkeypatch, tmp_path / "q", states={"TLT": TLT_77})
    odd = Box(positions=[{"symbol": "TLT261218P00077000", "qty": None}, {"symbol": "TLT261218P00075000", "qty": "1"}])
    W.phase_options(odd, dry=False, now=_at("2026-12-14"))
    tlt = _of(j2, "TLT")
    assert [r["kind"] for r in tlt] == ["spread.unknown"] and "cannot be read" in tlt[0]["error"] and tlt[0]["state"] == TLT_77
    assert (tmp_path / "q" / "spread-TLT.json").exists() and not [o for o in odd.sent if "TLT" in o["client_order_id"]]


def test_the_account_checks_name_a_missing_long_leg_another_size_and_shares_an_assignment_left(monkeypatch, tmp_path):
    """Until 2026-12-15 both checks asked one question, "is the short leg short", and passed each of these in silence."""
    _box(monkeypatch, tmp_path, states={"TLT": TLT_77})
    short, long_ = {"symbol": TLT_77["short"], "qty": "-1"}, {"symbol": TLT_77["long"], "qty": "1"}
    assert W.account_report(Box(positions=[short, long_]), date(2026, 12, 15)) == ([], [])
    bad, notes = W.account_report(Box(positions=[short]), date(2026, 12, 15))        # the long leg is gone: a naked short put
    assert len(bad) == 1 and "nothing under it" in bad[0] and TLT_77["long"] in bad[0] and notes == []
    bad, notes = W.account_report(Box(positions=[{**short, "qty": "-2"}, {**long_, "qty": "2"}]), date(2026, 12, 15))
    assert bad == [] and len(notes) == 1 and "-2 TLT261218P00077000 and 2 TLT261218P00075000" in notes[0]   # more than the record: a note
    bad, notes = W.account_report(Box(positions=[short, long_, {"symbol": "TLT", "qty": "100"}, {"symbol": "QQQ", "qty": "-30"}]), date(2026, 12, 15))
    assert bad == [] and len(notes) == 1 and "100 share(s) of TLT" in notes[0] and "assignment" in notes[0]
    # a quantity on the named short leg that cannot be read: a note, as the options run's 'spread.unknown'; it raised here
    # (nothing anchors the account then, so the broker is asked for the newest order the journal saw filled)
    odd = Box(positions=[{**short, "qty": None}, long_], known={ANCHOR: {"status": "filled", "filled_qty": "16"}})
    bad, notes = W.account_report(odd, date(2026, 12, 15))
    assert bad == [] and len(notes) == 1 and "cannot be read" in notes[0] and "keeps any state file" in notes[0]
    assert odd.lookups == [ANCHOR]

    j = _runner(monkeypatch, tmp_path / "r" if (tmp_path / "r").mkdir() is None else tmp_path)
    xsp = {"expiry": "2026-12-18", "short": "XSP261218P00716000", "long": "XSP261218P00713000", "credit": 0.32, "opened": "2026-11-03"}
    legs = [{"symbol": xsp["short"], "qty": "-1"}, {"symbol": xsp["long"], "qty": "1"}]

    class Acct(PaperBox):
        def orders(self, status="all", after=None, limit=500):
            return []
    bad, notes = R.account_report(Acct(positions=legs))            # legs in the account and no spread.json
    assert bad == [] and len(notes) == 1 and "'XSP261218P00716000': -1.0" in notes[0] and "no state file naming them" in notes[0]
    (tmp_path / "r" / "spread.json").write_text(json.dumps(xsp))
    assert R.account_report(Acct(positions=legs)) == ([], [])
    bad, notes = R.account_report(Acct(positions=legs[:1]))
    assert len(bad) == 1 and "nothing under it" in bad[0] and notes == []
    bad, notes = R.account_report(Acct(positions=[{**legs[0], "qty": "?"}, legs[1]]))
    assert bad == [] and len(notes) == 1 and "cannot be read" in notes[0]
    monkeypatch.setattr(R, "_now", lambda: dt.datetime(2026, 12, 19, 11, 0, tzinfo=R.ET))
    bad, notes = R.account_report(Acct(positions=[]))             # the day after its expiry: said, not skipped
    assert bad == [] and len(notes) == 1 and "expired 2026-12-18" in notes[0] and not j.exists()


def test_a_widened_order_run_that_dies_leaves_a_row_and_a_non_zero_exit(monkeypatch, tmp_path, capsys):
    """Until 2026-12-15 a failed widened run left a traceback in the unit's log and nothing in the journal: the day was
    absent, and when the failure came after GLD was decided, GLD's rows looked like the whole run."""
    j = _box(monkeypatch, tmp_path, states={"TLT": TLT_77})
    monkeypatch.setattr(W, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: _at("2026-12-15")),
                                                      "fromisoformat": staticmethod(dt.datetime.fromisoformat)}))

    class Down(Box):                                               # the quotes for TLT cannot be read; GLD came first
        def option_snapshots(self, syms):
            if any(s.startswith("TLT") for s in syms):
                raise A.ApiError(503, "GET /v1beta1/options/snapshots -> 503: unavailable")
            return super().option_snapshots(syms)
    api = Down()
    monkeypatch.setattr(A, "Alpaca", lambda **kw: api)
    assert W.main(["options"]) == 1
    new = _rows(j)[145:]
    assert [(r["kind"], r.get("underlying")) for r in new] == [("spread.restored", "GLD"), ("spread.check", "GLD"), ("order.sent", None),
                                                              ("phase.failed", None)]
    assert new[-1]["phase"] == "options" and new[-1]["day"] == "2026-12-15" and "503" in new[-1]["error"]
    assert "Traceback" in capsys.readouterr().err
    good = Box()
    good.sent = api.sent                                           # the next run in the window takes up what was not decided
    monkeypatch.setattr(A, "Alpaca", lambda **kw: good)
    assert W.main(["options"]) == 0
    assert [(r["kind"], r.get("underlying")) for r in _rows(j)[149:]] == [("spread.check", "TLT"), ("order.sent", None), ("spread.gone", "USO"),
                                                                        ("spread.plan", "USO")]
    assert [o["client_order_id"] for o in good.sent] == ["w-GLD-close-2026-12-15", "w-TLT-close-2026-12-15"]     # GLD once
    from mandel.live import tracker as T
    monkeypatch.setattr(T, "LINODE_CAPTURE", tmp_path / "none", raising=False)
    assert sum(1 for r in _rows(j) if r["kind"] == "phase.failed") == 1
    (tmp_path / "KILL").write_text("")                             # a pause is not a failure: no row, as before
    n = len(_rows(j))
    with pytest.raises(SystemExit):
        W.main(["options"])
    assert len(_rows(j)) == n


def test_legs_still_listed_after_their_expiry_get_a_check_row_and_no_order(monkeypatch, tmp_path):
    """Monday 2026-12-21 with the expired legs still in the positions answer: until 2026-12-15 the exit rule read
    '-3 days to expiry <= 21' and a closing order went out on contracts that no longer trade."""
    j = _box(monkeypatch, tmp_path, states={"TLT": TLT_77})
    api = Box()                                                    # BOX: every 2026-12-18 leg still listed
    W.phase_options(api, dry=False, now=_at("2026-12-21"))
    tlt = _of(j, "TLT")
    assert [r["kind"] for r in tlt] == ["spread.check"] and tlt[0]["exit"] is None and "expired 2026-12-18" in tlt[0]["no_order"]
    assert [r["kind"] for r in _of(j, "GLD")] == ["spread.restored", "spread.check"] and "expired" in _of(j, "GLD")[1]["no_order"]
    assert api.sent == [] and (tmp_path / "spread-TLT.json").exists()
    api.pos = [p for p in BOX if not p["symbol"].startswith(("TLT", "GLD"))]         # the broker removes them: the end is recorded
    W.phase_options(api, dry=False, now=_at("2026-12-22"))
    assert [r["kind"] for r in _of(j, "TLT")][1:] == ["spread.gone", "spread.plan"] and [r["kind"] for r in _of(j, "GLD")][2:] == ["spread.gone", "spread.plan"]

    jr = _runner(monkeypatch, tmp_path / "r" if (tmp_path / "r").mkdir() is None else tmp_path, day="2026-12-21")
    xsp = {"expiry": "2026-12-18", "short": "XSP261218P00716000", "long": "XSP261218P00713000", "credit": 0.32, "opened": "2026-11-03"}
    (tmp_path / "r" / "spread.json").write_text(json.dumps(xsp))
    paper = PaperBox()
    R.phase_options(paper, dry=False)
    rows = _rows(jr)
    assert [r["kind"] for r in rows] == ["spread.check"] and rows[0]["exit"] is None and "expired 2026-12-18" in rows[0]["no_order"] and paper.sent == []


# ------------------------------------------------- found by the second review of the end rules, 2026-12-15 --

def test_a_spread_no_state_names_that_our_own_closing_order_closed_is_recorded_closed_not_gone(monkeypatch, tmp_path):
    """No state file names GLD 340/335 (lost, or a box rebuilt from an older push); the journal shows a closing order
    of ours SENT and the broker shows it filled before the reconcile journaled the fill. The sweep and the look before
    a plan called that 'spread.gone, a fill that bought back': our own close, and a second end row once the fill row
    arrived. The broker is asked about the closing orders first."""
    sent = {"kind": "order.sent", "id": "x", "status": "pending_new",
            "order": {"client_order_id": "w-GLD-close-2026-12-15", "qty": "1", "order_class": "mleg",
                      "legs": [{"symbol": GLD_340["short"], "side": "buy"}, {"symbol": GLD_340["long"], "side": "sell"}]}}
    rows = [json.loads(line) for line in FIXTURE.read_text().splitlines()] + [sent]
    pos = [p for p in BOX if not p["symbol"].startswith("GLD")]
    known = {"w-GLD-close-2026-12-15": {"status": "filled", "filled_qty": "1"}}
    fills = [{"activity_type": "FILL", "symbol": GLD_340["short"], "side": "buy", "qty": "1", "transaction_time": "2026-12-15T20:28:00Z"},
             {"activity_type": "FILL", "symbol": GLD_340["long"], "side": "sell", "qty": "1", "transaction_time": "2026-12-15T20:28:00Z"}]
    for n, day in enumerate(("2026-12-16", "2026-12-21")):            # before its expiry (the look before a plan) and after (the sweep)
        d = tmp_path / str(n); d.mkdir()
        j = _box(monkeypatch, d, states={}, rows=rows)
        api = Acts(positions=pos, known=known, acts=fills)
        W.phase_options(api, dry=False, now=_at(day))
        gld = [r for r in _rows(j)[len(rows):] if r.get("underlying") == "GLD"]
        assert [r["kind"] for r in gld] == ["spread.closed", "spread.plan"], day
        assert gld[0]["closing_order"] == "w-GLD-close-2026-12-15" and gld[0]["confirmed_by"] == "broker order" and gld[0]["swept"]
        assert gld[0]["opening_order"] == "w-GLD-open-2026-11-03" and "w-GLD-close-2026-12-15" in api.lookups
        W.phase_options(api, dry=False, now=_at(str(date.fromisoformat(day) + dt.timedelta(days=1))))
        assert sum(1 for r in _rows(j) if r.get("underlying") == "GLD" and r["kind"] in ("spread.closed", "spread.gone")
                   and (r.get("state") or {}).get("opened") == "2026-11-03") == 1      # recorded once, not again the next day
    # the broker cannot be asked: nothing is called an end, nothing is planned beside it
    d = tmp_path / "down"; d.mkdir()
    j = _box(monkeypatch, d, states={}, rows=rows)
    api = Acts(positions=pos, known=known, acts=fills)
    api.lookup_error = (503, "GET /v2/orders:by_client_order_id -> 503: unavailable")
    W.phase_options(api, dry=False, now=_at("2026-12-16"))
    gld = [r for r in _rows(j)[len(rows):] if r.get("underlying") == "GLD"]
    assert [r["kind"] for r in gld] == ["spread.unknown"] and "503" in gld[0]["error"]
    assert all("GLD" not in o["client_order_id"] for o in api.sent)


def test_a_dry_run_prints_the_rows_the_real_run_writes(monkeypatch, tmp_path, capsys):
    """A dry run could not see the rows it had printed in place of journaling them: after 'spread.closed' or
    'spread.gone' for a named spread it printed a second end for the same spread ('swept: no state file named this
    spread', or 'spread.unknown' and no plan). The installers and the operator read that preview."""
    closing = {**TLT_77, "closing": ["w-TLT-close-2026-12-15"]}
    no_tlt = [p for p in BOX if not p["symbol"].startswith("TLT")]
    asn = [{"activity_type": "OPASN", "symbol": TLT_77["short"], "qty": "1", "date": "2026-12-14"}]
    cases = (("our closing order filled, not yet reconciled", {"TLT": closing}, no_tlt, {"w-TLT-close-2026-12-15": {"status": "filled", "filled_qty": "1"}}, []),
             ("assigned", {"TLT": TLT_77}, STOCKS, {}, asn),
             ("the box as it stands", None, BOX, {}, []))
    for n, (name, states, pos, known, acts) in enumerate(cases):
        d = tmp_path / f"dry{n}"; d.mkdir()
        j = _box(monkeypatch, d, states=states)
        W.phase_options(Acts(positions=pos, known=known, acts=acts), dry=True, now=_at("2026-12-16", "09:00"))
        dry = [(r["kind"], r.get("underlying")) for r in W._DRY_ROWS]
        assert len(_rows(j)) == 145 and all(r["dry_run"] is False for r in W._DRY_ROWS)       # nothing written; held as the journal would
        capsys.readouterr()
        r_ = tmp_path / f"real{n}"; r_.mkdir()
        j = _box(monkeypatch, r_, states=states)
        W.phase_options(Acts(positions=pos, known=known, acts=acts), dry=False, now=_at("2026-12-16"))
        real = [(r["kind"], r.get("underlying")) for r in _rows(j)[145:] if not r["kind"].startswith("order.")]
        assert dry == real, name
    # a later run in the same process starts clean
    j = _box(monkeypatch, tmp_path, states={})
    W.phase_options(Acts(positions=STOCKS, acts=[]), dry=True, now=_at("2026-12-22", "09:00"))
    assert all(r["day"] == "2026-12-22" for r in W._DRY_ROWS if "day" in r)


# ------------------------------------------- the paper runner under the widened sleeve's rules (review 2026-12-15) --

XSP_716 = {"expiry": "2026-12-18", "short": "XSP261218P00716000", "long": "XSP261218P00713000", "credit": 0.32, "opened": "2026-11-03"}
M_ANCHOR = "m-opg-QQQM-2026-11-17-54e55a"   # the last share order the real paper journal holds as filled
XSP_OPENED = [
    {"kind": "spread.plan", "dry_run": False, "day": "2026-11-03", "plan": {"credit_mid": 0.32}},
    {"kind": "order.sent", "dry_run": False, "id": "x", "status": "pending_new",
     "order": A.spread_order(XSP_716["short"], XSP_716["long"], 1, 0.32, True, "m-xsp-open-2026-11-03")},
    {"kind": "order.fill", "dry_run": False, "client_order_id": "m-xsp-open-2026-11-03", "symbol": "", "status": "filled", "filled_qty": "1",
     "order_class": "mleg"},
    {"kind": "order.fill", "dry_run": False, "client_order_id": "m-cls-QQQM-2026-11-16-b2ddc6", "symbol": "QQQM", "side": "buy", "qty": "5",
     "filled_qty": "5", "filled_avg_price": "250.0", "status": "filled", "order_class": ""},
    {"kind": "order.fill", "dry_run": False, "client_order_id": M_ANCHOR, "symbol": "QQQM", "side": "sell", "qty": "5",
     "filled_qty": "5", "filled_avg_price": "251.0", "status": "filled", "order_class": ""}]       # no share lot left open


class PaperActs(Acts):
    def daily_bars(self, syms, start):
        return {s: [] for s in syms}

    def orders(self, status="all", after=None, limit=500):
        return []


def _paper(monkeypatch, tmp_path, name, day, hhmm="15:25", state=None, rows=XSP_OPENED):
    d = tmp_path / name
    d.mkdir()
    j = _runner(monkeypatch, d, day, hhmm)
    j.write_text("".join(json.dumps(r) + "\n" for r in rows))
    if state is not None:
        (d / "spread.json").write_text(json.dumps(state))
    return j


def test_the_paper_runner_opens_nothing_beside_a_spread_its_journal_shows_open_when_the_state_file_is_lost(monkeypatch, tmp_path):
    """spread.json lost and one positions answer without the option rows: until 2026-12-15 the runner planned and sent
    m-xsp-open-<day> beside the held XSP 716/713. The journal still shows that spread opened and nothing records its end."""
    j = _paper(monkeypatch, tmp_path, "a", "2026-12-15")
    api = PaperActs(positions=STOCKS, acts=[])
    R.phase_options(api, dry=False)
    rows = _rows(j)[5:]
    assert [r["kind"] for r in rows] == ["spread.unknown"] and api.sent == []
    assert rows[0]["opening_order"] == "m-xsp-open-2026-11-03" and "may still be held" in rows[0]["error"]
    assert rows[0]["state"]["short"] == XSP_716["short"] and rows[0]["state"]["credit"] == 0.32
    # the broker shows its end (assigned): recorded once, and planning goes on
    j = _paper(monkeypatch, tmp_path, "b", "2026-12-15")
    api = PaperActs(positions=STOCKS, acts=[{"activity_type": "OPASN", "symbol": XSP_716["short"], "qty": "1", "date": "2026-12-14"}])
    R.phase_options(api, dry=False)
    rows = _rows(j)[5:]
    assert [r["kind"] for r in rows] == ["spread.gone", "spread.plan"] and rows[0]["swept"] == A.SWEPT_ENDED
    # the broker cannot be asked about activities: nothing is planned
    j = _paper(monkeypatch, tmp_path, "c", "2026-12-15")
    api = PaperActs(positions=STOCKS, acts=RuntimeError("503"))
    R.phase_options(api, dry=False)
    assert [r["kind"] for r in _rows(j)[5:]] == ["spread.unknown"] and api.sent == []


def test_the_paper_runner_records_the_end_of_a_spread_that_expired_with_no_state_file(monkeypatch, tmp_path, capsys):
    """With spread.json lost the runner journaled 'spread.orphan' daily and XSP 716/713 would have expired on 2026-12-18
    with no end row for m-xsp-open-2026-11-03 anywhere in T-560's record (USO 152/150 went that way in the widened one)."""
    j = _paper(monkeypatch, tmp_path, "a", "2026-12-17")
    held = PaperActs(acts=[])                                      # the box's positions: the XSP legs are there
    R.phase_options(held, dry=False)
    assert [r["kind"] for r in _rows(j)[5:]] == ["spread.orphan"]  # before its expiry: nothing is rebuilt, nothing planned
    monkeypatch.setattr(R, "_now", lambda: dt.datetime(2026, 12, 21, 15, 25, tzinfo=R.ET))
    R.phase_options(held, dry=False)                               # expired and still listed: no end is written yet
    assert [r["kind"] for r in _rows(j)[5:]] == ["spread.orphan", "spread.orphan"]
    monkeypatch.setattr(R, "_now", lambda: dt.datetime(2026, 12, 22, 15, 25, tzinfo=R.ET))
    gone = PaperActs(positions=STOCKS, acts=[{"activity_type": "OPEXP", "symbol": XSP_716["short"], "qty": "1", "date": "2026-12-19"}])
    R.phase_options(gone, dry=False)
    rows = _rows(j)[7:]
    assert [r["kind"] for r in rows] == ["spread.gone", "spread.plan"] and gone.sent == []
    assert rows[0]["opening_order"] == "m-xsp-open-2026-11-03" and rows[0]["swept"] == A.SWEPT_ENDED and rows[0]["end_seen"]
    monkeypatch.setattr(R, "_now", lambda: dt.datetime(2026, 12, 23, 15, 25, tzinfo=R.ET))
    R.phase_options(gone, dry=False)                               # recorded once
    assert [r["kind"] for r in _rows(j)[7:]] == ["spread.gone", "spread.plan", "spread.plan"]
    # a dry run of the same day prints what the real run writes, and writes nothing
    j = _paper(monkeypatch, tmp_path, "b", "2026-12-22", "09:00")
    R.phase_options(gone, dry=True)
    assert [r["kind"] for r in R._DRY_ROWS] == ["spread.gone", "spread.plan"] and len(_rows(j)) == 5
    capsys.readouterr()


def test_the_paper_runner_names_another_account_instead_of_recording_a_fill_as_someone_elses(monkeypatch, tmp_path):
    """A closing order the journal holds as accepted, and a broker that has no such order (404): until 2026-12-15 that
    read as 'not filled', and our own closing fill in the activities then looked like a foreign buy-back ('spread.gone')."""
    closing = {**XSP_716, "closing": ["m-xsp-close-2026-12-15"]}
    sent = {"kind": "order.sent", "dry_run": False, "id": "y", "status": "pending_new",
            "order": A.spread_order(XSP_716["short"], XSP_716["long"], 1, 0.05, False, "m-xsp-close-2026-12-15")}
    buy_back = [{"activity_type": "FILL", "symbol": XSP_716["short"], "side": "buy", "qty": "1", "date": "2026-12-15"}]
    for name, pos in (("legs gone", STOCKS), ("legs still listed", BOX)):
        j = _paper(monkeypatch, tmp_path, name.replace(" ", "-"), "2026-12-16", state=closing, rows=XSP_OPENED + [sent])
        api = PaperActs(positions=pos, acts=buy_back)              # 404 for every client order id
        R.phase_options(api, dry=False)
        rows = _rows(j)[6:]
        assert [r["kind"] for r in rows] == ["spread.unknown"] and "another account" in rows[0]["error"], name
        assert "mandel/OPERATIONS.md" in rows[0]["error"] and api.sent == [] and (j.parent / "spread.json").exists(), name


def test_a_paper_dry_run_prints_one_end_for_a_spread_whose_own_closing_order_filled(monkeypatch, tmp_path, capsys):
    """The runner's dry run decided from the journal alone: after printing 'spread.closed' for the spread spread.json
    names it could not see that row, and printed a second end for the same spread (the sweep's 'no state file named this
    spread', or 'spread.unknown' and no plan). The real run writes one end and plans."""
    closing = {**XSP_716, "closing": ["m-xsp-close-2026-12-15"]}
    sent = {"kind": "order.sent", "dry_run": False, "id": "y", "status": "pending_new",
            "order": A.spread_order(XSP_716["short"], XSP_716["long"], 1, 0.05, False, "m-xsp-close-2026-12-15")}
    known = {"m-xsp-close-2026-12-15": {"status": "filled", "filled_qty": "1"}}      # filled at the broker, not yet reconciled
    kinds = {}
    for dry in (True, False):
        j = _paper(monkeypatch, tmp_path, f"dry-{dry}", "2026-12-16", "09:00" if dry else "15:25", state=closing, rows=XSP_OPENED + [sent])
        api = PaperActs(positions=STOCKS, acts=[], known=known)
        R.phase_options(api, dry=dry)
        rows = R._DRY_ROWS if dry else _rows(j)[6:]
        kinds[dry] = [r["kind"] for r in rows if not r["kind"].startswith("order.")]
        assert api.sent == [] and (j.parent / "spread.json").exists() is dry and len(_rows(j)) == (6 if dry else 6 + len(rows))
    assert kinds[True] == kinds[False] == ["spread.closed", "spread.plan"], kinds
    capsys.readouterr()


def test_runner_verify_asks_the_broker_for_a_filled_order_when_nothing_held_ties_the_account_to_the_journal(monkeypatch, tmp_path, capsys):
    """The notes for 'expires today', 'its closing order filled' and 'its opening order ended unfilled' rested on the
    journal alone: with no share lot open, the keys of ANOTHER account passed the paper installer's check (exit 0)."""
    closed_fill = {"kind": "order.fill", "dry_run": False, "client_order_id": "m-xsp-close-2026-12-15", "status": "filled", "filled_qty": "1",
                   "order_class": "mleg"}
    unfilled = [r for r in XSP_OPENED if r.get("client_order_id") != "m-xsp-open-2026-11-03"] + [
        {"kind": "order.fill", "dry_run": False, "client_order_id": "m-xsp-open-2026-11-03", "status": "expired", "filled_qty": "0", "order_class": "mleg"}]
    cases = (("expires today", "2026-12-18", XSP_716, XSP_OPENED, "it expires today"),
             ("closing fill journaled", "2026-12-15", {**XSP_716, "closing": ["m-xsp-close-2026-12-15"]}, XSP_OPENED + [closed_fill], "filled (order.fill)"),
             ("opening ended unfilled", "2026-12-15", XSP_716, unfilled, "ended unfilled"))
    for n, (name, day, state, rows, note) in enumerate(cases):
        _paper(monkeypatch, tmp_path, f"v{n}", day, "18:00", state=state, rows=rows)
        other = PaperActs(positions=[], acts=[])                   # another account: nothing held, 404 for every id
        bad, notes = R.account_report(other)
        assert len(bad) == 1 and f"no filled order {M_ANCHOR}" in bad[0] and "share order" in bad[0], name
        assert R.phase_verify(other) == R.VERIFY_MISMATCH, name
        ours = PaperActs(positions=[], acts=[], known={M_ANCHOR: {"status": "filled", "filled_qty": "5"}})
        bad, notes = R.account_report(ours)
        assert bad == [] and len(notes) == 1 and note in notes[0], name
        assert R.phase_verify(ours) == 0, name
    # a held, state-named spread ties the account by itself: no lookup is made
    _paper(monkeypatch, tmp_path, "held", "2026-12-15", "18:00", state=XSP_716)
    api = PaperActs(acts=[])
    assert R.account_report(api) == ([], []) and api.lookups == []
    capsys.readouterr()


def test_verify_that_cannot_run_says_so_in_one_plain_line_and_an_incomplete_state_file_is_named(monkeypatch, tmp_path, capsys):
    """Exit 1 is 'the check could not be made', exit 3 'the account contradicts the record': the installers print
    different advice for each, and a traceback alone read as a crash of the installer."""
    class Down(PaperActs):
        def positions(self):
            raise RuntimeError("GET https://paper-api.alpaca.markets/v2/positions -> 503: unavailable")
    _paper(monkeypatch, tmp_path, "r", "2026-12-15", "18:00", state=XSP_716)
    assert R.phase_verify(Down()) == 1
    out = capsys.readouterr()
    assert "verify: the check could NOT be made (RuntimeError: GET https://paper-api" in out.out and "not an account mismatch" in out.out
    assert "Traceback" in out.err
    _box(monkeypatch, tmp_path)
    assert W.phase_verify(Down()) == 1 and "verify: the check could NOT be made" in capsys.readouterr().out
    # a state file edited by hand that lacks a leg: one line and exit 3, where a KeyError and a traceback stopped the install
    no_credit = {k: v for k, v in XSP_716.items() if k != "credit"}
    for broken, lacks in (({"expiry": "2026-12-18", "short": XSP_716["short"], "credit": 0.32}, "it lacks long ("),
                          ({**XSP_716, "expiry": "soon"}, "it lacks expiry (not a date) ("),
                          (no_credit, "it lacks credit ("), ({**XSP_716, "credit": None}, "it lacks credit (not a number) (")):
        (R.SPREAD_STATE).write_text(json.dumps(broken))
        bad, notes = R.account_report(PaperActs(acts=[], known={M_ANCHOR: {"status": "filled", "filled_qty": "5"}}))
        assert len(bad) == 1 and "spread.json is incomplete" in bad[0] and len(notes) == 1 and "no state file naming them" in notes[0]
        assert lacks in bad[0], bad[0]
    assert A.state_incomplete("spread.json", XSP_716) is None and A.state_incomplete("spread.json", {**XSP_716, "credit": "0.32"}) is None
    (tmp_path / "spread-TLT.json").write_text(json.dumps({"expiry": "2026-12-18", "long": TLT_77["long"]}))
    bad, notes = W.account_report(Box(known={ANCHOR: {"status": "filled", "filled_qty": "16"}}), date(2026, 12, 15))
    assert len(bad) == 1 and "spread-TLT.json is incomplete: it lacks short, credit (it holds" in bad[0]
    assert W.phase_verify(Box(known={ANCHOR: {"status": "filled", "filled_qty": "16"}})) == W.VERIFY_MISMATCH
    capsys.readouterr()


def test_a_short_leg_with_no_long_leg_is_the_right_account_and_on_its_expiry_day_a_note(monkeypatch, tmp_path):
    """The stop for a short put with nothing under it said 'the keys of another account?' on an account that is short
    the state's own contract; and on the expiry evening a broker that takes the legs off one at a time stopped the install."""
    naked = [{"symbol": XSP_716["short"], "qty": "-1"}]
    _paper(monkeypatch, tmp_path, "n", "2026-12-15", "18:00", state=XSP_716)
    bad, notes = R.account_report(PaperActs(positions=naked, acts=[]))
    assert len(bad) == 1 and "nothing under it" in bad[0] and "The account is the right one" in bad[0] and "another account" not in bad[0]
    monkeypatch.setattr(R, "_now", lambda: dt.datetime(2026, 12, 18, 18, 0, tzinfo=R.ET))
    bad, notes = R.account_report(PaperActs(positions=naked, acts=[]))
    assert bad == [] and len(notes) == 1 and "It expires today" in notes[0]
    _box(monkeypatch, tmp_path, states={"TLT": TLT_77})
    tlt = [{"symbol": TLT_77["short"], "qty": "-1"}]
    bad, _ = W.account_report(Box(positions=tlt), date(2026, 12, 15))
    assert len(bad) == 1 and "The account is the right one" in bad[0]
    bad, notes = W.account_report(Box(positions=tlt), date(2026, 12, 18))
    assert bad == [] and any("It expires today" in n for n in notes)
