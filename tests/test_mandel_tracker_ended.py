"""Ended option spreads, the missed-close warning, the paper account check, the down-day column and the stage of four
supported results. Ledger seq 7839 (forward.amendment for T-560 and T-568) and the audit of 2026-12-22.

Seq 7839: a spread counts once it has ended, however it ended (our own closing fill, assignment or exercise, expiry, a
close-out by the broker). Its P&L comes from the broker's records in the journal rows; an end those records cannot
price is booked at the spread's maximum loss; the leg "no loss beyond the declared maximum" is judged on every ended
spread; the read is reported pooled and split by the closing rule label (mid, halfway, quoted cost, none).

Every journal here is a list of invented rows shaped like the runners' own. No network, no broker, no account row."""

import json
from datetime import date

import pytest

from mandel.live import conversions as C
from mandel.live import tracker as T

TODAY = date(2027, 3, 22)


@pytest.fixture(autouse=True)
def _no_box_records(tmp_path, monkeypatch):
    """No test here reads what the box has pushed: the tracker is pointed at a capture folder and a pairs journal that do
    not exist, and a test that needs either writes its own."""
    monkeypatch.setattr(T, "LINODE_CAPTURE", tmp_path / "no-capture")
    monkeypatch.setattr(T, "PAIRS_JOURNAL", tmp_path / "no-pairs.jsonl", raising=False)


# ------------------------------------------------------------------------------------------------ row makers --

def _state(root, short_k, long_k, expiry, opened, credit, **kw):
    ymd = expiry[2:4] + expiry[5:7] + expiry[8:10]
    return {"expiry": expiry, "short": f"{root}{ymd}P{int(short_k * 1000):08d}", "long": f"{root}{ymd}P{int(long_k * 1000):08d}",
            "credit": credit, "opened": opened, **kw}


def _mleg(cid, limit, sell, buy):
    return {"kind": "order.sent", "order": {"order_class": "mleg", "qty": "1", "type": "limit", "limit_price": limit, "time_in_force": "day",
                                            "legs": [{"symbol": sell, "ratio_qty": "1", "side": "sell"}, {"symbol": buy, "ratio_qty": "1", "side": "buy"}],
                                            "client_order_id": cid}}


def _outcome(cid, price, at, status="filled"):
    return {"kind": "order.fill", "client_order_id": cid, "symbol": "", "side": "", "qty": "1", "filled_qty": "1" if status == "filled" else "0",
            "filled_avg_price": price, "status": status, "filled_at": at, "order_class": "mleg"}


def _opened(prefix, st, fill_credit):
    """The opening order as sent and its fill as the reconcile journals it: a credit is a negative price."""
    cid = f"{prefix}-open-{st['opened']}"
    return [_mleg(cid, f"-{st['credit']:.2f}", st["short"], st["long"]), _outcome(cid, f"-{fill_credit}", f"{st['opened']}T20:30:00Z")]


def _closing(prefix, st, day, limit, fill=None, status=None):
    """One closing order and its outcome. ``fill`` None is an order that ended unfilled."""
    cid = f"{prefix}-close-{day}"
    return [_mleg(cid, f"{limit:.2f}", st["long"], st["short"]),
            _outcome(cid, None if fill is None else str(fill), None if fill is None else f"{day}T20:27:30Z",
                     status or ("filled" if fill is not None else "expired"))]


def _check(st, day, mid, underlying=None, **kw):
    r = {"kind": "spread.check", "day": day, "state": st, "buyback_mid": mid, "exit": "the exit rule fired", **kw}
    return {**r, "underlying": underlying} if underlying else r


def _closed(st, day, cid, underlying=None, confirmed_by="order.fill"):
    r = {"kind": "spread.closed", "day": day, "state": st, "confirmed_by": confirmed_by, "closing_order": cid}
    return {**r, "underlying": underlying} if underlying else r


def _act(typ, symbol, qty, when, price=None, net=None, side=None):
    r = {"type": typ, "symbol": symbol, "qty": str(qty), "price": None if price is None else str(price), "net_amount": net, "date": when}
    return {**r, "side": side} if side else r


def _open_legs(st, short_px, long_px):
    """The two opening leg fills as the broker's activities list them."""
    at = f"{st['opened']}T20:30:00.123456Z"
    return [_act("FILL", st["long"], 1, at, price=long_px, side="buy"), _act("FILL", st["short"], 1, at, price=short_px, side="sell_short")]


def _gone(st, day, activities, underlying=None, **kw):
    r = {"kind": "spread.gone", "day": day, "today": day, "state": st, "past_expiry": day > st["expiry"], "confirmed_by": "order.fill",
         "legs_held": {}, "activities": activities, **kw}
    return {**r, "underlying": underlying} if underlying else r


def _one(journal, open_marker="-open-", close_marker="-close-"):
    out = T.ended_spreads(journal, open_marker, close_marker)
    assert len(out) == 1, out
    return out[0]


# Three spreads of the widened sleeve that ended with no closing order of ours filling: the three ways seq 7839 names.
OIL = _state("USO", 70, 68, "2027-02-19", "2027-01-20", 0.48)
GOLD = _state("GLD", 300, 295, "2027-02-19", "2027-01-21", 0.79)
BOND = _state("TLT", 80, 78, "2027-02-19", "2027-01-22", 0.09)
OIL_ACTS = _open_legs(OIL, 3.60, 3.10) + [
    _act("OPTRD", "USO", 100, "2027-02-19", price=70, net="-7000"), _act("OPTRD", "USO", -100, "2027-02-19", price=68, net="6800"),
    _act("OPEXC", OIL["long"], -1, "2027-02-19", net="0"), _act("OPASN", OIL["short"], 1, "2027-02-19", net="0")]
GOLD_ACTS = _open_legs(GOLD, 4.20, 3.40) + [
    _act("FILL", GOLD["long"], 1, "2027-02-19T20:50:04.1Z", price=0.40, side="sell"),
    _act("FILL", GOLD["short"], 1, "2027-02-19T20:50:04.2Z", price=5.60, side="buy")]
BOND_ACTS = _open_legs(BOND, 0.21, 0.11) + [_act("OPEXP", BOND["long"], -1, "2027-02-19", net="0"), _act("OPEXP", BOND["short"], 1, "2027-02-19", net="0")]
# ... and three that one of our own closing orders ended, one under each closing rule label.
GOLD2 = _state("GLD", 310, 305, "2027-03-19", "2027-02-22", 0.60)
OIL2 = _state("USO", 72, 70, "2027-03-19", "2027-02-23", 0.40)
BOND2 = _state("TLT", 82, 80, "2027-03-19", "2027-02-24", 0.20)
HALFWAY, CROSS = "halfway to the quoted cost, 9 days to expiry <= 10", "quoted cost, 3 days to expiry <= 5; capped at the width 2"

WIDE = (
    _opened("w-USO", OIL, "0.5") + _opened("w-GLD", GOLD, "0.8") + _opened("w-TLT", BOND, "0.1")
    + [_check(GOLD, "2027-02-17", 2.10, "GLD", closing_limit=2.10, closing_price_rule="quoted cost, 2 days to expiry <= 5")]
    + _closing("w-GLD", GOLD, "2027-02-17", 2.10)                                  # expired unfilled: the spread stayed
    + [_gone(OIL, "2027-02-22", OIL_ACTS, "USO"), _gone(GOLD, "2027-02-22", GOLD_ACTS, "GLD"), _gone(BOND, "2027-02-22", BOND_ACTS, "TLT")]
    + _opened("w-GLD", GOLD2, "0.62") + _opened("w-USO", OIL2, "0.41") + _opened("w-TLT", BOND2, "0.2")
    + [_check(BOND2, "2027-03-01", 0.10, "TLT", closing_limit=0.10, closing_price_rule="mid")] + _closing("w-TLT", BOND2, "2027-03-01", 0.10, fill=0.10)
    + [_closed(BOND2, "2027-03-02", "w-TLT-close-2027-03-01", "TLT")]
    + [_check(GOLD2, "2027-03-10", 0.20, "GLD", closing_limit=0.25, closing_price_rule=HALFWAY)] + _closing("w-GLD", GOLD2, "2027-03-10", 0.25, fill=0.25)
    + [_closed(GOLD2, "2027-03-11", "w-GLD-close-2027-03-10", "GLD")]
    + [_check(OIL2, "2027-03-16", 1.30, "USO", closing_limit=1.50, closing_price_rule=CROSS)] + _closing("w-USO", OIL2, "2027-03-16", 1.50, fill=1.50)
    + [_closed(OIL2, "2027-03-17", "w-USO-close-2027-03-16", "USO")])


# ------------------------------------------------------------------ 1. every ended spread, however it ended --

def test_every_ended_spread_counts_with_how_it_ended_and_the_brokers_own_figures():
    by = {e["label"]: e for e in T.ended_spreads(WIDE, "-open-", "-close-")}
    assert list(by) == ["USO 70/68", "GLD 300/295", "TLT 80/78", "TLT 82/80", "GLD 310/305", "USO 72/70"]   # by the day they ended

    oil = by["USO 70/68"]                        # assigned and exercised: 100 shares in at 70 and out at 68, the full width
    assert (oil["how"], oil["ended"], oil["row"]) == ("assigned or exercised", "2027-02-19", "spread.gone")
    assert (oil["credit"], oil["credit_from"], oil["width"], oil["debit"]) == (0.5, "opening fill", 2.0, 2.0)
    assert (oil["pnl_usd"], oil["max_loss_usd"], oil["beyond_max"], oil["at_max_loss"]) == (-150.0, 150.0, False, False)

    gold = by["GLD 300/295"]                     # both legs closed by fills that no order of ours made: 5.20 on a 5-wide
    assert (gold["how"], gold["ended"]) == ("closed out by fills that were not ours", "2027-02-19")
    assert gold["debit"] == pytest.approx(5.20) and (gold["pnl_usd"], gold["max_loss_usd"]) == (-440.0, 420.0)
    assert gold["beyond_max"] is True and gold["closing_sent"] == 1 and gold["closing_order"] is None
    assert "5.60" in gold["how_text"] and "0.40" in gold["how_text"]

    bond = by["TLT 80/78"]                       # expired worthless: the whole credit is kept
    assert (bond["how"], bond["debit"], bond["pnl_usd"], bond["beyond_max"]) == ("expired", 0.0, 10.0, False)
    for e in (oil, gold, bond):                  # no closing rule priced these ends
        assert e["rule"] == "none" and e["priced"] is True and e["outage"] is False

    assert [(by[k]["how"], by[k]["rule"], by[k]["pnl_usd"]) for k in ("TLT 82/80", "GLD 310/305", "USO 72/70")] == [
        ("closed by our order", "mid", 10.0), ("closed by our order", "halfway", 37.0), ("closed by our order", "quoted cost", -109.0)]
    assert by["USO 72/70"]["rule_label"] == CROSS and by["USO 72/70"]["closing_order"] == "w-USO-close-2027-03-16"
    assert by["GLD 310/305"]["ended"] == "2027-03-10" and by["GLD 310/305"]["row"] == "spread.closed"


def test_the_read_is_pooled_and_split_by_the_closing_rule_label():
    read = T.ended_read(T.ended_spreads(WIDE, "-open-", "-close-"))
    assert read["counted"] == {"n": 6, "pnl_usd": -642.0, "mean_usd": -107.0, "at_max_loss": 0, "no_figure": 0, "beyond_max": 1}
    assert set(read["by_rule"]) == {"mid", "halfway", "quoted cost", "none"}
    assert {g: (p["n"], p["pnl_usd"]) for g, p in read["by_rule"].items()} == {
        "mid": (1, 10.0), "halfway": (1, 37.0), "quoted cost": (1, -109.0), "none": (3, -580.0)}
    assert read["by_rule"]["none"]["mean_usd"] == pytest.approx(-193.33) and read["by_rule"]["none"]["beyond_max"] == 1
    assert read["outage"]["n"] == 0 and read["all"] == read["counted"]
    assert read["by_how"] == {"assigned or exercised": 1, "closed out by fills that were not ours": 1, "expired": 1, "closed by our order": 3}
    assert len(read["beyond_max"]) == 1 and "GLD 300/295" in read["beyond_max"][0] and "-440.00" in read["beyond_max"][0]
    for label, group in (("mid", "mid"), ("mid (no two-sided quote to step toward)", "mid"), (HALFWAY, "halfway"), (CROSS, "quoted cost"),
                         ("none: a leg has no quote", "none"), ("no quote", "none"), (None, "none"), ("", "none")):
        assert T.closing_rule_group(label) == group, label
    # the groups are the prefixes the sleeves write on a 'spread.check' row (sleeves.RULE_PREFIXES, where that name exists)
    from mandel.live import sleeves
    assert T.SPREAD_RULE_GROUPS == getattr(sleeves, "RULE_PREFIXES", T.SPREAD_RULE_GROUPS) == ("mid", "halfway", "quoted cost", "none")


def test_the_widened_sleeve_counts_every_ended_spread_and_shows_them(tmp_path, monkeypatch):
    (tmp_path / "wide-journal.jsonl").write_text("".join(json.dumps(r) + "\n" for r in WIDE))
    p = T.linode_progress(tmp_path)["T-568"]
    assert p["n_now"] == 6 and p["gone"] == 3 and p["outage_closed"] == []       # before: 3, the closes our own orders filled
    assert [e["label"] for e in p["ended"]][:3] == ["USO 70/68", "GLD 300/295", "TLT 80/78"] and p["read"]["counted"]["pnl_usd"] == -642.0
    monkeypatch.setattr(T, "LINODE_CAPTURE", tmp_path)
    row = {r["id"]: r for r in T.build(TODAY, tmp_path / "no-paper.jsonl", out=tmp_path, live_journal_path=tmp_path / "no-live.jsonl")}["T-568"]
    assert (row["n_now"], row["pnl_usd"], row["beyond_max"], row["outage_trips"]) == (6, -642.0, 1, 0)
    assert [e["label"] for e in row["ended_spreads"]] == [e["label"] for e in p["ended"]] and row["spread_read"] == p["read"]
    assert row["read_verdict"] == "fail"         # a loss beyond the declared maximum: the pass cannot be reached as registered
    for part in ("6 spread(s) ended (1 assigned or exercised, 1 closed out by fills that were not ours, 1 expired, 3 closed by our order)",
                 "6 counted at -642.00 USD", "1 lost more than the declared maximum loss (GLD 300/295: -440.00 USD against 420.00)"):
        assert part in row["status"], row["status"]
    assert "no P&L booked" not in row["status"] and "unwatched" not in row["status"]


# ------------------------------------------------------------------------ 2. ends the records cannot price --

def test_an_end_the_brokers_records_cannot_price_is_booked_at_the_maximum_loss():
    opened = _opened("w-USO", OIL, "0.5")
    cases = {
        "empty": _gone(OIL, "2027-02-22", [], "USO"),                                         # past expiry, nothing on either leg
        "unread": _gone(OIL, "2027-02-22", None, "USO", error="RuntimeError: GET /v2/account/activities -> 503"),
        "opening only": _gone(OIL, "2027-02-22", _open_legs(OIL, 3.60, 3.10), "USO"),
        "assigned alone": _gone(OIL, "2027-02-10", _open_legs(OIL, 3.60, 3.10) + [_act("OPASN", OIL["short"], 1, "2027-02-09", net="0")], "USO"),
        "one leg": _gone(OIL, "2027-02-22", [_act("FILL", OIL["short"], 1, "2027-02-19T20:50:04Z", price=1.90, side="buy")], "USO"),
        "two contracts": _gone(OIL, "2027-02-22", [_act("FILL", OIL["short"], 2, "2027-02-19T20:50:04Z", price=1.90, side="buy"),
                                                  _act("FILL", OIL["long"], 2, "2027-02-19T20:50:04Z", price=0.10, side="sell")], "USO"),
    }
    for name, row in cases.items():
        e = _one(opened + [row])
        assert (e["pnl_usd"], e["max_loss_usd"], e["at_max_loss"], e["priced"]) == (-150.0, 150.0, True, False), name
        assert e["beyond_max"] is None and e["debit"] is None and e["why_unpriced"], name     # not judged, and the row says why
        assert e["rule"] == "none" and e["outage"] is False, name
    assert _one(opened + [cases["empty"]])["how"] == "gone with no record of how"
    assert _one(opened + [cases["empty"]])["ended"] == "2027-02-19"                           # its expiry: the day it ceased to exist
    assert _one(opened + [cases["assigned alone"]])["how"] == "assigned or exercised"
    assert _one(opened + [cases["assigned alone"]])["ended"] == "2027-02-09"
    read = T.ended_read(T.ended_spreads(opened + [cases["unread"]], "-open-", "-close-"))
    assert read["counted"] == {"n": 1, "pnl_usd": -150.0, "mean_usd": -150.0, "at_max_loss": 1, "no_figure": 0, "beyond_max": 0}
    assert read["not_judged"] == ["USO 70/68"]


def test_the_credit_is_the_brokers_fill_and_never_our_own_limit():
    # no opening fill row in the journal (the reconcile never ran): the broker's leg fills in the activities price it
    e = _one([_gone(BOND, "2027-02-22", BOND_ACTS, "TLT")])
    assert (e["credit"], e["credit_from"], e["pnl_usd"], e["priced"]) == (pytest.approx(0.10), "broker activities", 10.0, True)
    # neither: the state's credit is the limit we sent, not a fill. The end is booked at the maximum loss it implies.
    ends_only = [a for a in BOND_ACTS if a["type"] == "OPEXP"]
    e = _one([_gone(BOND, "2027-02-22", ends_only, "TLT")])
    assert (e["credit"], e["credit_from"], e["priced"], e["at_max_loss"]) == (0.09, "state", False, True)
    assert (e["max_loss_usd"], e["pnl_usd"], e["beyond_max"]) == (191.0, -191.0, None)
    # no credit anywhere: the whole width
    e = _one([_gone({k: v for k, v in BOND.items() if k != "credit"}, "2027-02-22", ends_only, "TLT")])
    assert (e["credit"], e["max_loss_usd"], e["pnl_usd"]) == (None, 200.0, -200.0)
    # a row that does not name both legs cannot even be booked at a maximum: counted, and flagged as having no figure
    e = _one([{"kind": "spread.gone", "day": "2027-02-22", "today": "2027-02-22", "state": {"short": BOND["short"]}, "activities": []}])
    assert (e["pnl_usd"], e["max_loss_usd"], e["width"], e["at_max_loss"]) == (None, None, None, False) and e["label"] == "TLT 80/?"
    assert T.ended_read([e])["counted"] == {"n": 1, "pnl_usd": None, "mean_usd": None, "at_max_loss": 0, "no_figure": 1, "beyond_max": 0}


def test_a_closing_fill_without_a_price_or_a_label_is_never_given_one():
    st = OIL2
    sent = _opened("w-USO", st, "0.41") + [_check(st, "2027-03-16", 1.30, "USO")] + [_closing("w-USO", st, "2027-03-16", 1.30, fill=1.30)[0]]
    # the broker says the order filled; the reconcile has not journaled the fill yet
    e = _one(sent + [_closed(st, "2027-03-17", "w-USO-close-2027-03-16", "USO", confirmed_by="broker order")])
    assert (e["how"], e["priced"], e["at_max_loss"], e["pnl_usd"]) == ("closed by our order", False, True, -159.0)
    # ... and once it has, the same spread is one row with the fill's own figure. Its check row carries no rule label
    # (a row written before 2026-12-22): the limit sent equals that day's mid, so it is the mid rule.
    fill = _closing("w-USO", st, "2027-03-16", 1.30, fill=1.30)[1]
    e = _one(sent + [_closed(st, "2027-03-17", "w-USO-close-2027-03-16", "USO", confirmed_by="broker order"), fill, fill])
    assert (e["priced"], e["pnl_usd"], e["rule"]) == (True, -89.0, "mid") and "no label" in e["rule_label"]
    # a limit that is not that day's mid cannot be called the mid rule
    off = _opened("w-USO", st, "0.41") + [_check(st, "2027-03-16", 0.90, "USO")] + _closing("w-USO", st, "2027-03-16", 1.30, fill=1.30)
    assert _one(off)["rule"] == "none" and _one(off)["row"] == "order.fill"      # no spread.closed row yet: still one ended spread
    # a dry run wrote nothing to the account
    assert T.ended_spreads([{**_gone(OIL, "2027-02-22", OIL_ACTS, "USO"), "dry_run": True}], "-open-", "-close-") == []
    # two rows for one spread are one spread, and the row the records can price is the one kept
    twice = _opened("w-USO", OIL, "0.5") + [_gone(OIL, "2027-02-22", None, "USO"), _gone(OIL, "2027-02-23", OIL_ACTS, "USO")]
    assert (_one(twice)["priced"], _one(twice)["pnl_usd"]) == (True, -150.0)


# ------------------------------------------------------- 3. the outage rule and the beyond-maximum leg --

# Opened before the outage and ended after it (ledger seq 6985): reported apart, not a cycle. The beyond-maximum leg is
# judged on it all the same (seq 7839: "on every ended spread").
OLD = _state("GLD", 320, 315, "2026-12-18", "2026-11-03", 0.84)
OLD_ACTS = _open_legs(OLD, 4.30, 3.45) + [_act("FILL", OLD["long"], 1, "2026-12-18T20:50:04.1Z", price=0.50, side="sell"),
                                          _act("FILL", OLD["short"], 1, "2026-12-18T20:50:04.2Z", price=5.75, side="buy")]
OLD_OIL = _state("USO", 90, 88, "2026-11-20", "2026-10-20", 0.54)             # ended inside the outage: not "closed after 2026-12-10"
OLD_OIL_ACTS = _open_legs(OLD_OIL, 4.65, 4.10) + [_act("OPEXC", OLD_OIL["long"], -1, "2026-11-20", net="0"),
                                                  _act("OPASN", OLD_OIL["short"], 1, "2026-11-20", net="0")]


def test_an_outage_spread_is_reported_apart_and_still_judged_on_the_beyond_maximum_leg(tmp_path, monkeypatch):
    wide = (_opened("w-GLD", OLD, "0.85") + _opened("w-USO", OLD_OIL, "0.55")
            + [_gone(OLD_OIL, "2026-12-15", OLD_OIL_ACTS, "USO", swept="no state file named this spread when it ended"),
               _gone(OLD, "2026-12-21", OLD_ACTS, "GLD")])
    ended = T.ended_spreads(wide, "-open-", "-close-")
    assert [(e["label"], e["outage"], e["pnl_usd"], e["beyond_max"]) for e in ended] == [
        ("USO 90/88", False, -145.0, False), ("GLD 320/315", True, -440.0, True)]
    read = T.ended_read(ended)
    assert (read["counted"]["n"], read["counted"]["pnl_usd"], read["counted"]["beyond_max"]) == (1, -145.0, 0)
    assert (read["outage"]["n"], read["outage"]["pnl_usd"], read["outage"]["beyond_max"]) == (1, -440.0, 1)
    assert (read["all"]["n"], read["all"]["pnl_usd"]) == (2, -585.0) and len(read["beyond_max"]) == 1
    (tmp_path / "wide-journal.jsonl").write_text("".join(json.dumps(r) + "\n" for r in wide))
    monkeypatch.setattr(T, "LINODE_CAPTURE", tmp_path)
    row = {r["id"]: r for r in T.build(date(2026, 12, 22), tmp_path / "none.jsonl", out=tmp_path, live_journal_path=tmp_path / "none.jsonl")}["T-568"]
    assert (row["n_now"], row["pnl_usd"], row["outage_trips"], row["outage_pnl_usd"], row["beyond_max"]) == (1, -145.0, 1, -440.0, 1)
    assert row["read_verdict"] == "fail"
    assert "1 counted at -145.00 USD, 1 outage trip(s) reported apart at -440.00 USD" in row["status"]
    assert "GLD 320/315: -440.00 USD against 415.00" in row["status"]


def test_the_paper_spread_counts_a_cycle_however_it_ended(tmp_path):
    """T-560 on the paper journal: the outage spread our own order closed late, then one that expired with nobody
    closing it. Before seq 7839 the second was 'gone ... no P&L booked' and no cycle."""
    late = _state("XSP", 700, 697, "2026-12-18", "2026-11-03", 0.30)
    feb = _state("XSP", 690, 687, "2027-02-19", "2027-01-05", 0.35)
    j = (_opened("m-xsp", late, "0.31") + [_check(late, "2026-12-17", 0.75)] + _closing("m-xsp", late, "2026-12-16", 2.70)
         + _closing("m-xsp", late, "2026-12-17", 0.75, fill=0.75) + [_closed(late, "2026-12-18", "m-xsp-close-2026-12-17")]
         + _opened("m-xsp", feb, "0.36")
         + [_gone(feb, "2027-02-22", _open_legs(feb, 2.00, 1.64) + [_act("OPEXP", feb["long"], -1, "2027-02-19", net="0"),
                                                                    _act("OPEXP", feb["short"], 1, "2027-02-19", net="0")])])
    p = T.spread_progress(j)
    assert p["n_now"] == 1 and p["outage_closed"] == ["m-xsp-close-2026-12-17"] and p["gone"] == 1 and p["closing_sent"] == 2
    assert [(e["label"], e["how"], e["outage"], e["pnl_usd"], e["rule"]) for e in p["ended"]] == [
        ("XSP 700/697", "closed by our order", True, -44.0, "mid"), ("XSP 690/687", "expired", False, 36.0, "none")]
    assert p["ended"][0]["max_loss_usd"] == 269.0 and p["ended"][0]["beyond_max"] is False
    (tmp_path / "paper.jsonl").write_text("".join(json.dumps(r) + "\n" for r in j))
    row = {r["id"]: r for r in T.build(TODAY, tmp_path / "paper.jsonl", out=tmp_path, live_journal_path=tmp_path / "none.jsonl")}["T-560"]
    assert (row["n_now"], row["pnl_usd"], row["outage_trips"], row["outage_pnl_usd"], row["beyond_max"]) == (1, 36.0, 1, -44.0, 0)
    assert "read_verdict" not in row
    assert row["status"] == ("running: 2 opening order(s), 2 filled, 0 expired at the mid; 2 spread(s) ended (1 closed by our order, 1 expired): "
                             "1 counted at +36.00 USD, 1 outage trip(s) reported apart at -44.00 USD")


# ------------------------------------------------------------------------------------- 4. a missed close --

def _missed(st, underlying, day, days, limit, **kw):
    """A 'spread.close_missed' row as the reconcile writes it (sleeves.missed_closes), one per closing id."""
    return {"kind": "spread.close_missed", "underlying": underlying, "day": day, "expiry": st["expiry"], "short": st["short"],
            "long": st["long"], "days_to_expiry": days, "closing_id": f"w-{underlying}-close-{day}", "last_limit": limit,
            "reason": "the closing order ended unfilled and the spread is still held",
            "closing_price_rule": "quoted cost, 2 days to expiry <= 5" if days <= 2 else "halfway from the mid to the quoted cost", **kw}


def test_a_due_close_that_went_unfilled_is_a_warning_on_the_row(tmp_path, monkeypatch):
    rows = (_opened("w-GLD", GOLD, "0.8") + _closing("w-GLD", GOLD, "2027-02-16", 1.40) + _closing("w-GLD", GOLD, "2027-02-17", 2.10)
            + [_missed(GOLD, "GLD", "2027-02-16", 3, 1.40), _missed(GOLD, "GLD", "2027-02-16", 3, 1.40),          # written twice: one order
               _missed(GOLD, "GLD", "2027-02-17", 2, 2.10), {**_missed(GOLD, "GLD", "2027-02-18", 1, 9.99), "dry_run": True}])
    m = T.close_missed(rows, T.ended_spreads(rows, "-open-", "-close-"))
    assert m["n"] == 2 and [x["closing_id"] for x in m["rows"]] == ["w-GLD-close-2027-02-16", "w-GLD-close-2027-02-17"]
    assert [(x["label"], x["days_to_expiry"], x["last_limit"], x["day"]) for x in m["open"]] == [("GLD 300/295", 2, 2.10, "2027-02-17")]   # the newest per spread
    assert [x["rule"] for x in m["rows"]] == ["halfway", "quoted cost"]                # the rule that priced each order that missed
    (tmp_path / "wide-journal.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    monkeypatch.setattr(T, "LINODE_CAPTURE", tmp_path)

    def row():
        return {r["id"]: r for r in T.build(TODAY, tmp_path / "none.jsonl", out=tmp_path, live_journal_path=tmp_path / "none.jsonl")}["T-568"]
    r = row()
    assert (r["close_missed"], r["close_missed_open"]) == (2, 1) and [x["closing_id"] for x in r["close_missed_rows"]] == [x["closing_id"] for x in m["rows"]]
    assert ("WARNING: 1 spread(s) with a due close still open (GLD 300/295 expiring 2027-02-19: 2 day(s) left on 2027-02-17, "
            "last limit 2.10)") in r["status"]
    assert "2 closing order(s) missed in all (spread.close_missed rows)" in r["status"]
    # once the spread has ended the rows stay in the count and nothing is still open
    (tmp_path / "wide-journal.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows + [_gone(GOLD, "2027-02-22", GOLD_ACTS, "GLD")]))
    r = row()
    assert (r["close_missed"], r["close_missed_open"]) == (2, 0)
    assert "WARNING" not in r["status"] and "2 closing order(s) that were due went unfilled" in r["status"]
    # a row with fields missing is still surfaced, never dropped
    bare = T.close_missed([{"kind": "spread.close_missed", "closing_id": "m-xsp-close-2027-02-17"}], [])
    assert bare["n"] == 1 and bare["open"][0]["label"] == "?" and bare["open"][0]["day"] == "2027-02-17"
    assert T.missed_words(bare) == ("; WARNING: 1 spread(s) with a due close still open (? expiring ?: days left not on the row, "
                                    "last limit not on the row); 1 closing order(s) missed in all (spread.close_missed rows)")
    assert T.spread_progress([_missed(GOLD, "XSP", "2027-02-17", 2, 2.10)])["close_missed"]["n"] == 1
    assert T.close_missed([], [])["n"] == 0 and T.spread_progress([])["close_missed"]["open"] == []


# --------------------------------------------------------------------------------- 5. the paper account --

def _share(cid, sym, side, qty, at):
    return {"kind": "order.fill", "client_order_id": cid, "symbol": sym, "side": side, "qty": str(qty), "filled_qty": str(qty),
            "filled_avg_price": 100.0, "status": "filled", "filled_at": at}


def _snapshot(day, held, **kw):
    return {"kind": "open.decision", "day": day, "ts": f"{day}T13:30:06+00:00", "held": held, "orders": [], "live": False, **kw}


SPREAD = _state("USO", 70, 68, "2027-02-19", "2027-01-11", 0.48)
PAPER = [{"kind": "close.decision", "day": "2027-01-11", "equity": 98765.43, "cash": 91234.56, "targets": {"QQQM": 1200.0}},
         _share("m-cls-QQQM-2027-01-11-aaaaaa", "QQQM", "buy", 4, "2027-01-11T20:44:08Z"),
         _snapshot("2027-01-12", {"QQQM": 4, "IEF": 16, "XLF": -2, "ABC": 3, SPREAD["short"]: -1, SPREAD["long"]: 1})]
WIDE_SIDE = [_share("w-cls-IEF-2027-01-11", "IEF", "buy", 16, "2027-01-11T20:46:00Z")] + _opened("w-USO", SPREAD, "0.5")


def test_the_account_check_lists_each_holding_no_journal_row_explains_by_symbol_and_side_only():
    c = T.account_check(PAPER, WIDE_SIDE)
    assert (c["sessions_checked"], c["first"], c["last"]) == (1, "2027-01-12", "2027-01-12")
    assert [(r["day"], r["symbol"], r["side"]) for r in c["rows"]] == [("2027-01-12", "ABC", "long"), ("2027-01-12", "XLF", "short")]
    assert all(set(r) == {"day", "symbol", "side", "why"} for r in c["rows"]) and c["latest"] == c["rows"]
    text = json.dumps(c)
    for value in ("98765", "91234", "equity", "cash", '"qty"', "-2", "16"):          # symbols and sides: no quantity, no account value
        assert value not in text, value
    # the same shares and legs with no widened journal at hand: nothing explains them, and the check says what it read
    alone = T.account_check(PAPER, [])
    assert [r["symbol"] for r in alone["rows"]] == ["ABC", "IEF", SPREAD["long"], SPREAD["short"], "XLF"]
    assert alone["journals"] == {"paper": len(PAPER), "wide": 0} and c["journals"]["wide"] == len(WIDE_SIDE)


def test_the_account_check_reads_time_side_and_size():
    def syms(paper, wide=()):
        return [(r["symbol"], r["side"], r["why"]) for r in T.account_check(paper, list(wide))["rows"]]
    buy = _share("m-cls-SPYM-2027-01-11-aaaaaa", "SPYM", "buy", 10, "2027-01-11T20:44:08Z")
    assert syms([buy, _snapshot("2027-01-12", {"SPYM": 10})]) == []
    assert syms([buy, _snapshot("2027-01-12", {"SPYM": 11})]) == [("SPYM", "long", "more than the journals' fills explain")]
    assert syms([buy, _snapshot("2027-01-12", {"SPYM": -3})]) == [("SPYM", "short", "the journals' fills are on the other side")]
    assert syms([_snapshot("2027-01-12", {"SPYM": 10})]) == [("SPYM", "long", "no journal fill for this symbol")]
    assert syms([buy, _snapshot("2027-01-12", {"SPYM": 4})]) == []                 # fewer than bought is a lot that left, not a holding
    # a fill after the snapshot explains nothing at the snapshot, and a fill journaled three times is one fill
    late = _share("m-cls-SPYM-2027-01-12-bbbbbb", "SPYM", "buy", 10, "2027-01-12T20:44:08Z")
    assert syms([late, _snapshot("2027-01-12", {"SPYM": 10})]) == [("SPYM", "long", "no journal fill for this symbol")]
    assert syms([buy, buy, buy, _snapshot("2027-01-12", {"SPYM": 10})]) == []
    # sold again before the snapshot: the journals net to nothing
    sold = _share("m-opg-SPYM-2027-01-12-cccccc", "SPYM", "sell", 10, "2027-01-12T14:30:08Z")
    assert syms([buy, sold, _snapshot("2027-01-13", {"SPYM": 10})]) == [("SPYM", "long", "the journals' fills for this symbol net to nothing")]
    # option legs: held after our own closing order filled is not explained, and neither is a second contract
    legs = {SPREAD["short"]: -1, SPREAD["long"]: 1}
    opened = _opened("w-USO", SPREAD, "0.5")
    assert syms([_snapshot("2027-01-12", legs)], opened) == []
    closed = opened + _closing("w-USO", SPREAD, "2027-01-20", 0.20, fill=0.20)
    assert [s[:2] for s in syms([_snapshot("2027-01-21", legs)], closed)] == [(SPREAD["long"], "long"), (SPREAD["short"], "short")]
    assert syms([_snapshot("2027-01-12", {SPREAD["short"]: -2, SPREAD["long"]: 1})], opened) == [
        (SPREAD["short"], "short", "more than the journals' fills explain")]
    # rows that are not a snapshot of the whole paper account are not read as one
    for row in (_snapshot("2027-01-12", {"XLF": -2}, dry_run=True), _snapshot("2027-01-12", {"XLF": -2}, live=True),
                {"kind": "close.decision", "day": "2027-01-12", "ts": "2027-01-12T20:40:00+00:00", "held": {"XLF": -2}},
                {"kind": "open.decision", "day": "2027-01-12", "held": {"XLF": -2}}):                      # no time on the row
        assert T.account_check([row], [])["rows"] == [], row
    assert T.account_check([{"kind": "open.decision", "day": "2027-01-12", "held": {"XLF": -2}}], [])["snapshots_unread"] == 1
    # one row per session it was seen on, and one line per holding saying from when to when
    c = T.account_check([_snapshot("2027-01-12", {"XLF": 6}), _snapshot("2027-01-13", {"XLF": 6}), _snapshot("2027-01-14", {})], [])
    assert [(r["day"], r["symbol"]) for r in c["rows"]] == [("2027-01-12", "XLF"), ("2027-01-13", "XLF")] and c["latest"] == []
    assert c["holdings"] == [{"symbol": "XLF", "side": "long", "why": "no journal fill for this symbol", "first_seen": "2027-01-12",
                              "last_seen": "2027-01-13", "sessions": 2}]
    assert c["sessions_checked"] == 3 and c["last"] == "2027-01-14"


def test_the_tracker_writes_the_account_check_as_its_own_file_and_prints_no_value(tmp_path, monkeypatch, capsys):
    cap = tmp_path / "capture"
    cap.mkdir()
    (cap / "wide-journal.jsonl").write_text("".join(json.dumps(r) + "\n" for r in WIDE_SIDE))
    (tmp_path / "paper.jsonl").write_text("".join(json.dumps(r) + "\n" for r in PAPER))
    monkeypatch.setattr(T, "LINODE_CAPTURE", cap)
    out = tmp_path / "out"
    assert T.main(["--journal", str(tmp_path / "paper.jsonl"), "--live-journal", str(tmp_path / "none.jsonl"), "--out", str(out),
                   "--today", "2027-01-12"]) == 0
    check = json.loads((out / "account_check.json").read_text())
    assert check["as_of"] == "2027-01-12" and [(r["symbol"], r["side"]) for r in check["latest"]] == [("ABC", "long"), ("XLF", "short")]
    said = capsys.readouterr().out
    assert "account check" in said and "ABC long" in said and "XLF short" in said
    for value in ("98765", "91234"):
        assert value not in said and value not in (out / "account_check.json").read_text()
    rows = {r["id"]: r for r in json.loads((out / "strategies.json").read_text())}
    assert rows["T-559"]["account_unexplained"] == 2 and "account_check" not in rows       # a field, and no extra row to grade


# ------------------------------------------------------------------------------ 6. the down-day column --

def _ibs(day, value):
    return {"kind": "close.decision", "day": day, "dry_run": False, "reasons": {},
            "snapshot_splg": {"high": 101.0, "low": 100.0, "last": 100.0 + value}}


def _close(day, px, sym="SPYM"):
    return {"kind": "print.official", "day": day, "symbol": sym, "close": px, "dry_run": False}


SHADOW = ([_close("2026-12-21", 100.0), _ibs("2026-12-22", 0.10), _close("2026-12-22", 99.0),          # entry on a down day
           _ibs("2026-12-23", 0.80), _close("2026-12-23", 100.5),
           _ibs("2026-12-24", 0.20), _close("2026-12-24", 101.0),                                      # entry on an up day
           _ibs("2026-12-28", 0.90), _close("2026-12-28", 100.0),
           _ibs("2026-12-29", 0.50),                                                                   # no print for this session
           _ibs("2026-12-30", 0.10), _close("2026-12-30", 98.0),                                       # entry: yesterday's close is not known
           _ibs("2026-12-31", 0.90), _close("2026-12-31", 99.0)])


def test_the_down_day_column_splits_the_shadow_and_filters_nothing():
    s = T.ibs_conditional_exit_shadow(SHADOW)
    assert [(r["day"], r["exit"], r["down_day"]) for r in s["rows"]] == [
        ("2026-12-22", "2026-12-23", True), ("2026-12-24", "2026-12-28", False), ("2026-12-30", "2026-12-31", None)]
    bp = [r["bp"] for r in s["rows"]]
    assert bp == [pytest.approx(149.52, abs=0.01), pytest.approx(-101.01, abs=0.01), pytest.approx(100.04, abs=0.01)]
    assert s["n_now"] == 3 and s["mean_bp"] == round(sum(bp) / 3, 2)               # the registered read: every entry, as before
    d = s["down_day"]
    assert (d["down"]["n"], d["down"]["mean_bp"]) == (1, bp[0]) and (d["non_down"]["n"], d["non_down"]["mean_bp"]) == (1, bp[1])
    assert d["no_previous_close"] == 1 and d["diff_bp"] == round(bp[0] - bp[1], 2)
    # an unchanged close is not a down day (T-984 split on a return below zero)
    flat = [_close("2026-12-21", 100.0), _ibs("2026-12-22", 0.10), _close("2026-12-22", 100.0), _ibs("2026-12-23", 0.80), _close("2026-12-23", 101.0)]
    assert T.ibs_conditional_exit_shadow(flat)["rows"][0]["down_day"] is False
    none = T.ibs_conditional_exit_shadow([])
    assert none["down_day"]["down"] == {"n": 0, "mean_bp": None, "mean_one_bp": None} and none["down_day"]["diff_bp"] is None


def test_the_shadow_row_reports_the_column_beside_the_unfiltered_figure(tmp_path):
    (tmp_path / "paper.jsonl").write_text("".join(json.dumps(r) + "\n" for r in SHADOW))
    row = {r["id"]: r for r in T.build(date(2027, 1, 4), tmp_path / "paper.jsonl", out=tmp_path, live_journal_path=tmp_path / "none.jsonl")}["T-963"]
    assert row["n_now"] == 3 and row["status"].startswith("recording: 3 entries scored, 0 pending; +49.5 bp a trade")
    assert "down-day entries 1 at +149.5 bp, other entries 1 at -101.0 bp, 1 with no previous close (T-984 column, record only)" in row["status"]
    empty = {r["id"]: r for r in T.build(date(2027, 1, 4), tmp_path / "none.jsonl", out=tmp_path, live_journal_path=tmp_path / "none.jsonl")}["T-963"]
    assert empty["status"] == "recording: 0 entries scored, 0 pending"              # nothing scored: the line is as it was


# ---------------------------------------------------------------------------- 7. the stage of a result --

def test_a_supported_result_with_no_venue_path_is_research_only_and_leaves_the_backlog():
    th = [{"id": "T-1", "slug": "coins", "status": "supported", "kind": "underlying-strategy"},
          {"id": "T-2", "slug": "null", "status": "supported", "kind": "k"},
          {"id": "T-3", "slug": "open", "status": "supported", "kind": "k"},
          {"id": "T-4", "slug": "held", "status": "supported", "kind": "k"},
          {"id": "T-9", "slug": "arm", "status": "untested"}]
    cmap = {"research_only": {"T-1": "no venue quote is in it", "T-4": "an arm already holds it"}, "not_a_trade": {"T-2": "a null"},
            "same_edge_as_arm": {"T-9": {"theories": ["T-4"], "why": "the same rule"}}}
    c = C.conversions(th, {"T-9": {"mode": "paper"}}, cmap)
    assert [r["id"] for r in c["backlog"]] == ["T-3"]
    assert [(r["id"], r["stage"]) for r in c["findings"]] == [("T-1", "research only"), ("T-2", "finding")]
    assert c["research_only"] == [{"id": "T-1", "slug": "coins", "why": "no venue quote is in it", "stage": "research only"}]
    assert [r["id"] for r in c["converted_rows"]] == ["T-4"]                         # an arm wins over the research-only note
    assert c["converted"] + len(c["backlog"]) + len(c["findings"]) == c["supported"] == 4 and c["tradeable"] == 2
    text = C.render(c)
    assert "research only 1" in text and "findings that are not trades 1" in text and "T-1" in text and "no venue quote is in it" in text
    old = C.conversions(th, {"T-9": {"mode": "paper"}})                              # no map: nothing is research only
    assert old["research_only"] == [] and [r["id"] for r in old["backlog"]] == ["T-1", "T-2", "T-3", "T-4"]


def test_the_four_results_the_audit_found_unclassified_have_a_stage():
    cmap = json.loads(C.MAP.read_text())
    assert "T-984" in cmap["same_edge_as_arm"]["T-963"]["theories"]
    assert (cmap["held_by_child"]["T-965"]["arm"], cmap["held_by_child"]["T-965"]["owner"]) == ("T-967", "Kelly")
    assert {"T-966", "T-969"} <= set(cmap["research_only"])
    four = [{"id": i, "slug": i.lower(), "status": "supported", "kind": "k"} for i in ("T-965", "T-966", "T-969", "T-984")]
    c = C.conversions(four, {"T-963": T.MANDEL_TESTS["T-963"]}, cmap)
    assert c["backlog"] == [] and [r["id"] for r in c["research_only"]] == ["T-966", "T-969"]
    assert {r["id"]: (r["arms"], r["modes"]) for r in c["converted_rows"]} == {"T-984": (["T-963"], ["paper"]), "T-965": (["T-967"], ["child"])}
    assert not {r["id"] for r in C.load()["backlog"]} & {"T-965", "T-966", "T-969", "T-984"}


# ------------------------------------------------------------------------------- 8. the pairs arm's line --

def test_the_pairs_arm_no_longer_reads_as_waiting_on_an_account_the_user_reports_installed(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "PAIRS_JOURNAL", tmp_path / "pairs.jsonl")

    def row():
        return {r["id"]: r for r in T.build(TODAY, tmp_path / "none.jsonl", out=tmp_path, live_journal_path=tmp_path / "none.jsonl")}["T-958"]
    r = row()
    assert "waits on its own paper account" not in r["status"] and "installer" not in r["next_step"]
    assert r["status"].startswith("set up by the user's report") and "no pairs journal" in r["status"] and r["n_now"] == 0
    assert r["state"] == "running" and r["started"] is None            # as before: not waiting on a person, and no start date yet
    (tmp_path / "pairs.jsonl").write_text(json.dumps({"kind": "pairs.decision", "day": "2027-01-27", "action": "exit"}) + "\n")
    r = row()
    assert r["status"].startswith("running: 1 decision day(s) closed") and r["n_now"] == 1
