"""The closing price of the two option sleeves after the review of 2026-12-22: one test of what a quote is, no closing
order without one, the step toward the quoted cost bounded by how wide the legs are quoted, the width cap on the record,
a missed close written down by the reconcile, and the commit on every journal row. Fake broker, no network."""

import datetime as dt
import json
import re
from datetime import date

import pytest

from mandel.live import alpaca as A
from mandel.live import runner as R
from mandel.live import sleeves as S
from mandel.live import wide as W

GLD = {"expiry": "2026-12-18", "short": "GLD261218P00340000", "long": "GLD261218P00335000", "credit": 0.84, "opened": "2026-11-03"}
TLT = {"expiry": "2026-12-18", "short": "TLT261218P00077000", "long": "TLT261218P00075000", "credit": 0.07, "opened": "2026-11-04"}
EXP = date(2026, 12, 18)


def _head_limit(today, expiry, mid, ask_side, width):
    """sleeves.closing_limit as it stood before this change (commit 8438a9a), kept here to prove no limit rose."""
    if mid is None:
        return None
    days = (expiry - today).days
    lim = max(mid, 0.0)
    if days <= 10 and ask_side is not None:
        lim = max(ask_side, mid, 0.0) if days <= 5 else max((mid + max(ask_side, mid)) / 2, 0.0)
    return round(min(lim, width), 2)


def _one_prefix(label):
    return sum(label.startswith(p) for p in S.RULE_PREFIXES) == 1


# ------------------------------------------------------------------------------------------- what a quote is --

def test_one_quote_test_for_both_sleeves_and_wide_still_exports_it():
    legs, fault = S.leg_quotes((1.00, 1.10), (0.40, 0.48))
    assert legs == ((1.00, 1.10), (0.40, 0.48)) and fault is None
    assert S.leg_quotes((0.05, 0.07), (0.0, 0.02)) == (((0.05, 0.07), (0.0, 0.02)), None)       # a zero LONG bid is a quote
    bad = {"missing": (None, (0.4, 0.5)), "no numbers": ((None, None), (0.4, 0.5)), "one side": ((1.0, None), (0.4, 0.5)),
           "ask zero": ((0.0, 0.0), (0.4, 0.5)), "ask negative": ((1.0, 1.1), (0.0, -0.01)), "crossed": ((1.2, 1.1), (0.4, 0.5)),
           "long crossed": ((1.0, 1.1), (0.5, 0.4)), "long bid negative": ((1.0, 1.1), (-0.01, 0.4)),
           "short bid zero": ((0.0, 0.02), (0.0, 0.05)), "short bid negative": ((-0.01, 0.02), (0.0, 0.05)),
           "text": (("1.0", "1.1"), (0.4, 0.5)), "not a number": ((float("nan"), 1.1), (0.4, 0.5)),
           "infinite": ((1.0, float("inf")), (0.4, 0.5)), "a flag": ((True, 1.1), (0.4, 0.5)), "too short": ((1.0,), (0.4, 0.5))}
    for name, (s, l) in bad.items():
        legs, fault = S.leg_quotes(s, l)
        assert legs is None and isinstance(fault, str) and fault, name
        for opening, col in ((True, "credit_bid_side"), (False, "buyback_ask_side")):
            assert W.quoted_sides(s, l, opening=opening) == {"quotes": None, "quoted_width": None, col: None}, name
            assert S.quoted_sides(s, l, opening=opening) == W.quoted_sides(s, l, opening=opening)
    assert "no quote" in S.leg_quotes(None, (0.4, 0.5))[1] and "short" in S.leg_quotes(None, (0.4, 0.5))[1]
    assert "no quote" in S.leg_quotes((1.0, 1.1), (None, None))[1] and "long" in S.leg_quotes((1.0, 1.1), (None, None))[1]
    assert "no bid" in S.leg_quotes((0.0, 0.02), (0.0, 0.05))[1]
    assert "crossed" in S.leg_quotes((1.2, 1.1), (0.4, 0.5))[1]
    assert S.leg_quote({"X": {"latestQuote": {"bp": 1.0, "ap": 1.1}}}, "X") == (1.0, 1.1) and S.leg_quote(None, "X") is None
    assert W.quoted_sides((1.00, 1.10), (0.40, 0.48), opening=False) == {
        "quotes": {"short": [1.0, 1.1], "long": [0.4, 0.48], "feed": "indicative"}, "quoted_width": 0.18, "buyback_ask_side": 0.70}


def test_the_closing_columns_send_nothing_when_the_legs_fail_the_quote_test():
    for s, l in (((0.0, 0.02), (0.0, 0.05)), ((0.0, 12.0), (0.0, 0.05)), ((1.0, 1.2), (0.0, 0.0)), (None, (0.1, 0.2)), ((0.5, 0.3), (0.04, 0.06))):
        for day in (date(2026, 11, 20), date(2026, 12, 9), date(2026, 12, 15), EXP):
            got = S.closing_columns(day, EXP, s, l, 5.0)
            assert got["closing_limit"] is None and got["closing_price_rule"].startswith("none") and _one_prefix(got["closing_price_rule"])
            assert got["quote_fault"] and got["quote_fault"] in got["no_order"] and "no closing order is sent" in got["no_order"]
            assert got["cap_binds"] is False and got["uncapped_price"] is None and got["quoted_cost"] is None


# ------------------------------------------------------------------------------------- the price and its label --

def test_the_width_cap_is_on_the_record_when_it_binds():
    """GLD 340/335 on its expiry day, 2026-12-18: the mid was 4.88 and the broker's own close-out cost 5.22 on a
    5.00-wide spread. The limit stays capped at the width; the row now says the cap bound and what the book asked."""
    got = S.closing_columns(EXP, EXP, (5.80, 6.10), (0.95, 1.19), 5.0)
    assert got["closing_limit"] == 5.0 and got["cap_binds"] is True and got["uncapped_price"] == 5.15 and got["quoted_cost"] == 5.15
    assert got["closing_price_rule"].startswith("quoted cost") and "capped at the width 5" in got["closing_price_rule"]
    assert "no_order" not in got and "step_skipped" not in got
    got = S.closing_columns(EXP, EXP, (5.80, 5.90), (0.95, 1.00), 5.0)
    assert got["closing_limit"] == 4.95 and got["cap_binds"] is False and got["uncapped_price"] == 4.95 and got["quoted_cost"] == 4.95
    assert "capped" not in got["closing_price_rule"]
    far = S.closing_columns(date(2026, 11, 20), EXP, (5.80, 6.10), (0.95, 1.19), 5.0)             # 28 days out: the mid, no cap
    assert far["closing_limit"] == 4.88 and far["cap_binds"] is False and far["uncapped_price"] == 4.88 and far["quoted_cost"] == 5.15


def test_the_step_is_taken_only_while_the_legs_are_quoted_narrow():
    """Four days out, short leg 0.05 x 4.80 (a stub ask), long 0.00 x 0.05 on a 5-wide spread: the rule of 2026-12-22
    priced the closing order at 4.80, 96% of the width, off one stub quote."""
    day = date(2026, 12, 14)
    got = S.closing_columns(day, EXP, (0.05, 4.80), (0.0, 0.05), 5.0)
    assert got["closing_limit"] == 2.40 and got["closing_price_rule"].startswith("mid") and "step skipped" in got["closing_price_rule"]
    assert got["step_skipped"] == {"short_leg_width": 4.75, "long_leg_width": 0.05, "together": 4.8, "at_most": 1.25, "spread_width": 5.0}
    assert got["quoted_cost"] == 4.8 and got["uncapped_price"] == 2.40 and got["cap_binds"] is False
    half = S.closing_columns(date(2026, 12, 9), EXP, (0.05, 4.80), (0.0, 0.05), 5.0)              # the halfway tier is bounded too
    assert half["closing_limit"] == 2.40 and half["step_skipped"]["together"] == 4.8 and half["closing_price_rule"].startswith("mid")
    # legs as wide as GLD's were deep in the money (0.54 together on a 5-wide) still step
    got = S.closing_columns(date(2026, 12, 15), EXP, (5.80, 6.10), (0.95, 1.19), 5.0)
    assert got["closing_limit"] == 5.0 and "step_skipped" not in got
    # the bound is a quarter of the width, inclusive
    at = S.closing_columns(day, EXP, (1.00, 2.00), (0.50, 0.75), 5.0)                             # 1.00 + 0.25 = 1.25
    over = S.closing_columns(day, EXP, (1.00, 2.00), (0.50, 0.76), 5.0)                           # 1.26
    assert at["closing_limit"] == 1.50 and at["closing_price_rule"].startswith("quoted cost") and "step_skipped" not in at
    assert over["closing_limit"] == 0.87 and over["step_skipped"]["together"] == 1.26 and over["closing_price_rule"].startswith("mid")
    # more than ten days out nothing steps, so nothing is skipped
    assert "step_skipped" not in S.closing_columns(date(2026, 11, 20), EXP, (0.05, 4.80), (0.0, 0.05), 5.0)
    # the old two-number form derives the legs' width from the same two numbers (quoted cost minus mid is half of it)
    assert S.closing_limit(day, EXP, 2.40, 4.80, 5.0)[0] == 2.40 and S.closing_limit(day, EXP, 1.88, 2.30, 5.0)[0] == 2.30


def test_the_label_names_the_price_that_was_used():
    day, far, mid_tier = date(2026, 12, 14), date(2026, 11, 20), date(2026, 12, 9)
    assert S.closing_limit(far, EXP, 1.00, 1.40, 5.0) == (1.00, "mid")
    assert S.closing_limit(mid_tier, EXP, 1.00, 1.40, 5.0)[1].startswith("halfway")
    assert S.closing_limit(day, EXP, 1.00, 1.40, 5.0)[1].startswith("quoted cost")
    # until this change the label said 'quoted cost' when the limit was the mid (a quoted cost below it)
    lim, how = S.closing_limit(day, EXP, 0.35, 0.26, 3.0)
    assert lim == 0.35 and how.startswith("mid") and "quoted cost" in how
    lim, how = S.closing_limit(mid_tier, EXP, 0.35, 0.26, 3.0)
    assert lim == 0.35 and how.startswith("mid")
    lim, how = S.closing_limit(day, EXP, -0.03, -0.01, 3.0)
    assert lim == 0.0 and how.startswith("mid")
    assert S.closing_limit(day, EXP, 1.88, None, 5.0) == (1.88, "mid (no two-sided quote to step toward)")
    assert S.closing_limit(day, EXP, None, 2.0, 5.0) == (None, "none: no quote")
    seen = set()
    for today in (far, mid_tier, day, EXP):
        for mid in (None, -0.05, 0.0, 0.10, 1.0, 4.88, 6.0):
            for ask in (None, -0.02, 0.0, 0.11, 0.105, 1.4, 5.22, 7.0):
                for width in (2.0, 3.0, 5.0):
                    lim, how = S.closing_limit(today, EXP, mid, ask, width)
                    assert _one_prefix(how), (today, mid, ask, width, how)
                    assert (lim is None) == how.startswith("none")
                    seen.add(next(p for p in S.RULE_PREFIXES if how.startswith(p)))
                    if how.startswith("mid") and lim is not None:
                        assert lim == round(min(max(mid, 0.0), width), 2)
                    if how.startswith("quoted cost") and "capped" not in how:
                        assert lim == round(ask, 2)
    assert seen == set(S.RULE_PREFIXES) == {"mid", "halfway", "quoted cost", "none"}


def test_no_closing_limit_is_above_the_one_the_rule_of_2026_12_22_gave():
    """Every change here removes an order or lowers a limit. Replayed on a grid of leg quotes, each sleeve's new limit is
    never above what the same quotes gave at commit 8438a9a (wide: the ask side only from quoted_sides' test; XSP: from
    any two positive asks)."""
    grid = (0.0, 0.01, 0.05, 0.30, 1.00, 2.75, 4.80, 6.10)
    n = lower = none = 0
    for today in (date(2026, 11, 20), date(2026, 12, 8), date(2026, 12, 12), date(2026, 12, 13), date(2026, 12, 15), EXP):
        for width in (2.0, 3.0, 5.0):
            for sb in grid:
                for sa in grid:
                    for lb in grid[:5]:
                        for la in grid[:6]:
                            mid = round((sb + sa) / 2 - (lb + la) / 2, 2)
                            wide_ask = round(sa - lb, 2) if not (min(sb, sa, la) <= 0 or lb < 0 or sa < sb or la < lb) else None
                            xsp_ask = round(sa - lb, 2) if sa > 0 and la > 0 else None
                            for cash, head in ((False, _head_limit(today, EXP, mid, wide_ask, width)), (True, _head_limit(today, EXP, mid, xsp_ask, width))):
                                new = S.closing_columns(today, EXP, (sb, sa), (lb, la), width, cash_settled=cash)["closing_limit"]
                                n += 1
                                if new is None:
                                    none += 1
                                    continue
                                assert new <= head + 1e-9, (today, width, sb, sa, lb, la, cash, new, head)
                                assert 0.0 <= new <= width
                                lower += new < head - 1e-9
    assert n > 10000 and none > 0 and lower > 0


def test_a_cash_settled_spread_gets_no_order_within_five_cents_of_its_width():
    """XSP 716/713 on 2026-12-15: buy-back mid 2.75 on a 3.00 width, three days out. The rule of 2026-12-22 offered the
    full 3.00, which a cash settlement can never exceed. Held to the mid orders it had, it closed at 0.73 two days later."""
    day = date(2026, 12, 15)
    got = S.closing_columns(day, EXP, (25.60, 25.90), (22.85, 23.15), 3.0, cash_settled=True)     # quoted cost 3.05, legs 0.60 wide
    assert got["closing_limit"] is None and got["closing_price_rule"].startswith("none") and got["withheld_limit"] == 3.0
    assert "width 3" in got["no_order"] and "cash settlement" in got["no_order"]
    assert got["cap_binds"] is True and got["uncapped_price"] == 3.05 and got["quoted_cost"] == 3.05
    etf = S.closing_columns(day, EXP, (25.60, 25.90), (22.85, 23.15), 3.0)                        # an assignable spread still gets its order
    assert etf["closing_limit"] == 3.0 and "no_order" not in etf
    for sa, limit in ((25.79, 2.94), (25.80, None), (25.81, None)):                               # 2.94 goes out; 2.95 and 2.96 do not
        got = S.closing_columns(day, EXP, (25.60, sa), (22.85, 23.15), 3.0, cash_settled=True)
        assert got["closing_limit"] == limit, (sa, got)
    far = S.closing_columns(date(2026, 11, 20), EXP, (25.95, 26.05), (22.99, 23.01), 3.0, cash_settled=True)   # the mid 3.00, 28 days out
    assert far["closing_limit"] is None and far["withheld_limit"] == 3.0 and far["cap_binds"] is False
    wide_legs = S.closing_columns(day, EXP, (24.0, 27.5), (21.2, 24.8), 3.0, cash_settled=True)   # the legs as they were quoted that day
    assert wide_legs["closing_limit"] == 2.75 and wide_legs["closing_price_rule"].startswith("mid") and wide_legs["step_skipped"]["together"] == 7.1


# ------------------------------------------------------------------------------------- the wide sleeve's run --

class Wide:
    """The wide sleeve's paper account: it holds the spreads in ``held``, quotes come from ``quotes`` ({OCC symbol: (bid,
    ask)}; a symbol left out has no quote), nothing sent ever fills, ``closed`` is what /v2/orders?status=closed answers."""
    live = False

    def __init__(self, held=(), quotes=None, closed=()):
        self.held, self.quotes, self.closed = list(held), dict(quotes or {}), list(closed)
        self.sent, self.requests = [], []

    def calendar(self, a, b):
        self.requests.append("calendar")
        out, d = [], date.fromisoformat(a)
        while d <= date.fromisoformat(b):
            if d.weekday() < 5:
                out.append({"date": d.isoformat(), "close": "16:00"})
            d += dt.timedelta(days=1)
        return out

    def account(self):
        self.requests.append("account")
        return {"equity": "100000", "cash": "100000"}

    def positions(self):
        self.requests.append("positions")
        return [p for st in self.held for p in ({"symbol": st["short"], "qty": "-1"}, {"symbol": st["long"], "qty": "1"})]

    def stock_snapshots(self, syms):
        self.requests.append("stock_snapshots")
        return {s: {"latestTrade": {"p": 100.0}} for s in syms}

    def option_contracts(self, *a):
        self.requests.append("option_contracts")
        return []

    def option_snapshots(self, syms):
        self.requests.append("option_snapshots")
        return {s: ({"latestQuote": {"bp": self.quotes[s][0], "ap": self.quotes[s][1]}} if s in self.quotes else {}) for s in syms}

    def submit(self, o):
        self.sent.append(o)
        return {"id": f"id-{len(self.sent)}", "status": "pending_new"}

    def order_by_client_id(self, cid):
        self.requests.append("order_by_client_id")
        if any(o.get("client_order_id") == cid for o in self.sent):
            return {"status": "expired", "filled_qty": "0", "client_order_id": cid}
        raise A.ApiError(404, f"GET /v2/orders:by_client_order_id -> 404: {cid}")

    def activities(self, after, until=None):
        self.requests.append("activities")
        return []

    def orders(self, status="all", after=None, limit=500):
        self.requests.append("orders")
        return list(self.closed) if status == "closed" else []


def _wide(monkeypatch, tmp_path, states):
    monkeypatch.setattr(W, "STATE", tmp_path)
    monkeypatch.setattr(W, "JOURNAL", tmp_path / "journal.jsonl")
    monkeypatch.setattr(W, "KILL", tmp_path / "KILL")
    for u, st in states.items():
        (tmp_path / f"spread-{u}.json").write_text(json.dumps(st))
    return tmp_path / "journal.jsonl"


def _rows(j):
    return [json.loads(line) for line in j.read_text().splitlines()] if j.exists() else []


def _check(j, u):
    return [r for r in _rows(j) if r["kind"] == "spread.check" and r.get("underlying") == u]


def _at(day, hhmm="15:27"):
    return dt.datetime.fromisoformat(f"{day}T{hhmm}:00").replace(tzinfo=W.ET)


def test_wide_journals_the_cap_and_the_quoted_cost_on_the_closing_row(monkeypatch, tmp_path):
    j = _wide(monkeypatch, tmp_path, {"GLD": GLD})
    api = Wide([GLD], {GLD["short"]: (5.80, 6.10), GLD["long"]: (0.95, 1.19)})
    W.phase_options(api, dry=False, now=_at("2026-12-18"))
    row = _check(j, "GLD")[0]
    assert [o["limit_price"] for o in api.sent] == ["5.00"] and row["buyback_mid"] == 4.88
    assert row["cap_binds"] is True and row["uncapped_price"] == 5.15 and row["quoted_cost"] == 5.15 and row["buyback_ask_side"] == 5.15
    assert row["closing_limit"] == 5.0 and row["closing_price_rule"].startswith("quoted cost") and "capped at the width 5" in row["closing_price_rule"]
    j2 = _wide(monkeypatch, tmp_path / "b" if (tmp_path / "b").mkdir() is None else tmp_path, {"GLD": GLD})
    api = Wide([GLD], {GLD["short"]: (5.80, 5.90), GLD["long"]: (0.95, 1.00)})
    W.phase_options(api, dry=False, now=_at("2026-12-18"))
    row = _check(j2, "GLD")[0]
    assert [o["limit_price"] for o in api.sent] == ["4.95"] and row["cap_binds"] is False and row["uncapped_price"] == 4.95


@pytest.mark.parametrize("day,state,short_q,long_q,head_sent,word", [
    ("2026-12-15", TLT, (0.0, 0.02), (0.0, 0.05), "0.00", "no bid"),            # the four dead TLT orders of 2026-12-15..18
    ("2026-12-03", GLD, (0.0, 12.0), (0.0, 0.05), "5.00", "no bid"),            # 15 days out: the full width, off a one-sided stub
    ("2026-12-14", GLD, (1.00, 1.20), (0.0, 0.0), "1.10", "ask"),               # a leg quoted 0 x 0 was priced as worth nothing
    ("2026-12-14", GLD, (0.50, 0.30), (0.04, 0.06), "0.35", "crossed"),
])
def test_wide_sends_no_closing_order_when_a_leg_fails_the_quote_test(monkeypatch, tmp_path, day, state, short_q, long_q, head_sent, word):
    u = state["short"][:3]
    j = _wide(monkeypatch, tmp_path, {u: state})
    api = Wide([state], {state["short"]: short_q, state["long"]: long_q})
    W.phase_options(api, dry=False, now=_at(day))
    row = _check(j, u)[0]
    assert api.sent == [], f"until this change a closing order went out at {head_sent}"
    assert "days to expiry" in row["exit"] and word in row["no_order"] and "no closing order is sent" in row["no_order"]
    assert row["closing_limit"] is None and row["closing_price_rule"].startswith("none") and row["quote_fault"] in row["no_order"]
    assert row["quotes"] is None and row["buyback_ask_side"] is None
    assert "closing" not in json.loads((tmp_path / f"spread-{u}.json").read_text())           # no id for an order that was never sent
    assert "order.sent" not in [r["kind"] for r in _rows(j)]
    W.phase_options(api, dry=False, now=_at(day, "15:40"))        # the row is the day's decision: a second run does nothing
    assert api.sent == [] and len(_check(j, u)) == 1


def test_wide_stays_at_the_mid_on_a_stub_ask_and_says_why(monkeypatch, tmp_path):
    j = _wide(monkeypatch, tmp_path, {"GLD": GLD})
    api = Wide([GLD], {GLD["short"]: (0.05, 4.80), GLD["long"]: (0.0, 0.05)})
    W.phase_options(api, dry=False, now=_at("2026-12-14"))        # four days out: 4.80 went out until this change
    row = _check(j, "GLD")[0]
    assert [o["limit_price"] for o in api.sent] == ["2.40"] and row["closing_limit"] == 2.40
    assert row["closing_price_rule"].startswith("mid") and row["step_skipped"]["together"] == 4.8 and row["step_skipped"]["at_most"] == 1.25
    assert row["quoted_width"] == 4.8 and row["quoted_cost"] == 4.8 and row["cap_binds"] is False


def test_a_check_that_closes_nothing_carries_no_closing_columns(monkeypatch, tmp_path):
    far = {**GLD, "expiry": "2027-01-15", "short": "GLD270115P00340000", "long": "GLD270115P00335000"}
    j = _wide(monkeypatch, tmp_path, {"GLD": far})
    api = Wide([far], {far["short"]: (1.00, 1.10), far["long"]: (0.40, 0.48)})                  # 32 days out, mid 0.61: no exit
    W.phase_options(api, dry=False, now=_at("2026-12-14"))
    row = _check(j, "GLD")[0]
    assert row["exit"] is None and api.sent == [] and row["buyback_ask_side"] == 0.70 and row["quoted_width"] == 0.18
    assert not {"closing_limit", "closing_price_rule", "cap_binds", "uncapped_price", "quoted_cost", "no_order"} & set(row)


# ----------------------------------------------------------------------------------- a close that was missed --

def _sent(cid, limit, st=GLD):
    return {"ts": f"{cid[-10:]}T15:27:06-05:00", "kind": "order.sent", "dry_run": False, "status": "pending_new",
            "order": {"client_order_id": cid, "limit_price": limit, "order_class": "mleg",
                      "legs": [{"symbol": st["short"], "side": "buy"}, {"symbol": st["long"], "side": "sell"}]}}


def _ended(cid, status="expired"):
    return {"client_order_id": cid, "symbol": "", "side": None, "qty": "1", "filled_qty": "0", "filled_avg_price": None,
            "time_in_force": "day", "status": status, "filled_at": None, "order_class": "mleg"}


def test_the_wide_reconcile_writes_one_row_for_a_closing_order_that_ended_unfilled(monkeypatch, tmp_path, capsys):
    """2026-12-15..18: each evening the journal held 'order.fill w-GLD-close-<day> expired' and no row said a spread due
    to be closed was still open, one day from its expiry."""
    cid = "w-GLD-close-2026-12-17"
    j = _wide(monkeypatch, tmp_path, {"GLD": {**GLD, "closing": [cid]}})
    j.write_text(json.dumps(_sent(cid, "1.54")) + "\n")
    api = Wide([GLD], closed=[_ended(cid)])
    assert W.phase_reconcile(api, now=_at("2026-12-17", "16:22")) == W.CLOSE_MISSED_EXIT != 0
    rows = _rows(j)
    assert [r["kind"] for r in rows] == ["order.sent", "order.fill", "spread.close_missed"]     # the fill is journaled first
    missed = rows[-1]
    assert {k: missed[k] for k in ("underlying", "expiry", "short", "long", "days_to_expiry", "closing_id", "last_limit")} == {
        "underlying": "GLD", "expiry": "2026-12-18", "short": GLD["short"], "long": GLD["long"], "days_to_expiry": 1,
        "closing_id": cid, "last_limit": 1.54}
    assert "expired" in missed["reason"] and missed["day"] == "2026-12-17"
    assert "still open" in capsys.readouterr().out
    assert api.requests == ["orders"]                              # the journal and the state file settle it: no further request
    assert W.phase_reconcile(api, now=_at("2026-12-17", "16:40")) == W.CLOSE_MISSED_EXIT        # once per closing id; the unit stays failed
    assert [r["kind"] for r in _rows(j)].count("spread.close_missed") == 1
    assert "spread.close_missed" not in W.DECIDED_KINDS and "spread.close_missed" not in sum(R.DECISION_KINDS.values(), ())
    # a morning reconcile on the expiry day writes nothing new, and the afternoon's options run still acts
    assert W.phase_reconcile(api, now=_at("2026-12-18", "10:00")) == W.CLOSE_MISSED_EXIT
    api.quotes = {GLD["short"]: (1.50, 1.60), GLD["long"]: (0.10, 0.14)}
    W.phase_options(api, dry=False, now=_at("2026-12-18"))
    assert [o["client_order_id"] for o in api.sent] == ["w-GLD-close-2026-12-18"]


def test_a_missed_close_fails_the_unit_only_with_a_day_or_less_left(monkeypatch, tmp_path):
    cid = "w-GLD-close-2026-12-14"
    j = _wide(monkeypatch, tmp_path, {"GLD": {**GLD, "closing": [cid]}})
    j.write_text(json.dumps(_sent(cid, "0.30")) + "\n")
    api = Wide([GLD], closed=[_ended(cid, "canceled")])
    assert W.phase_reconcile(api, now=_at("2026-12-14", "16:22")) == 0                          # four days left: a row, exit 0
    missed = [r for r in _rows(j) if r["kind"] == "spread.close_missed"]
    assert len(missed) == 1 and missed[0]["days_to_expiry"] == 4 and "canceled" in missed[0]["reason"] and missed[0]["last_limit"] == 0.30
    assert W.phase_reconcile(api, now=_at("2026-12-16", "16:22")) == 0                          # two days: still 0
    assert W.phase_reconcile(api, now=_at("2026-12-17", "16:22")) == W.CLOSE_MISSED_EXIT        # one day, still open
    assert W.phase_reconcile(api, now=_at("2026-12-21", "16:22")) == 0                          # past its expiry: the options run records the end
    assert len([r for r in _rows(j) if r["kind"] == "spread.close_missed"]) == 1


def test_a_closing_order_that_filled_or_is_still_working_is_not_a_missed_close(monkeypatch, tmp_path):
    cid = "w-GLD-close-2026-12-17"
    j = _wide(monkeypatch, tmp_path, {"GLD": {**GLD, "closing": ["w-GLD-close-2026-12-16", cid]}})
    j.write_text(json.dumps(_sent("w-GLD-close-2026-12-16", "3.32")) + "\n" + json.dumps(_sent(cid, "1.54")) + "\n")
    filled = {**_ended(cid, "filled"), "filled_qty": "1", "filled_avg_price": "1.50"}
    api = Wide([], closed=[_ended("w-GLD-close-2026-12-16"), filled])
    assert W.phase_reconcile(api, now=_at("2026-12-17", "16:22")) == 0                          # it is closed: nothing was missed
    assert "spread.close_missed" not in [r["kind"] for r in _rows(j)]

    (tmp_path / "w").mkdir()
    j = _wide(monkeypatch, tmp_path / "w", {"GLD": {**GLD, "closing": [cid]}})
    j.write_text(json.dumps(_sent(cid, "1.54")) + "\n")
    assert W.phase_reconcile(Wide([GLD]), now=_at("2026-12-17", "15:40")) == 0                  # sent, no end on record yet
    assert "spread.close_missed" not in [r["kind"] for r in _rows(j)]


def test_a_closing_order_that_never_reached_the_broker_is_a_missed_close_once_its_day_is_over(monkeypatch, tmp_path):
    cid = "w-GLD-close-2026-12-17"
    j = _wide(monkeypatch, tmp_path, {"GLD": {**GLD, "closing": [cid]}})
    timeout = {"ts": "2026-12-17T15:27:36-05:00", "kind": "order.rejected", "dry_run": False, "error": "ReadTimeout: timed out",
               "order": {"client_order_id": cid, "limit_price": "1.54"}}
    j.write_text(json.dumps(timeout) + "\n")
    api = Wide([GLD])
    assert W.phase_reconcile(api, now=_at("2026-12-17", "15:40")) == 0                          # it may have landed and still be working
    assert "spread.close_missed" not in [r["kind"] for r in _rows(j)]
    assert W.phase_reconcile(api, now=_at("2026-12-17", "16:22")) == W.CLOSE_MISSED_EXIT
    missed = [r for r in _rows(j) if r["kind"] == "spread.close_missed"]
    assert len(missed) == 1 and "ReadTimeout" in missed[0]["reason"] and missed[0]["last_limit"] == 1.54

    (tmp_path / "r").mkdir()
    j = _wide(monkeypatch, tmp_path / "r", {"TLT": {**TLT, "closing": ["w-TLT-close-2026-12-16"]}})
    refused = {"kind": "order.rejected", "dry_run": False, "order": {"client_order_id": "w-TLT-close-2026-12-16", "limit_price": "0.02"},
               "error": 'POST https://paper-api.alpaca.markets/v2/orders -> 422: {"message":"position intent mismatch"}'}
    j.write_text(json.dumps(refused) + "\n")
    assert W.phase_reconcile(Wide([TLT]), now=_at("2026-12-16", "15:40")) == 0                  # a refusal is final at once; two days left
    missed = [r for r in _rows(j) if r["kind"] == "spread.close_missed"]
    assert len(missed) == 1 and missed[0]["underlying"] == "TLT" and "refused" in missed[0]["reason"] and missed[0]["days_to_expiry"] == 2


def test_missed_closes_reads_only_what_the_state_file_and_the_journal_show():
    now = _at("2026-12-17", "16:22")
    cid = "w-GLD-close-2026-12-16"
    rows = [_sent(cid, "3.32"), {"kind": "order.fill", **_ended(cid)}]
    st = {**GLD, "closing": [cid]}
    new, urgent = S.missed_closes(rows, st, now)
    assert urgent is True and [p["closing_id"] for p in new] == [cid]
    assert new[0]["last_limit"] == 3.32 and new[0]["days_to_expiry"] == 1 and new[0]["closing_price_rule"] is None
    assert S.missed_closes(rows, {**GLD, "closing": cid}, now)[0][0]["closing_id"] == cid       # one id held as text, not a list
    assert len(S.missed_closes(rows, {**GLD, "closing": [cid, cid]}, now)[0]) == 1               # an id listed twice is one order
    for nothing in (None, {}, GLD, {**GLD, "closing": []}, "text"):                              # no state, or no closing order yet
        assert S.missed_closes(rows, nothing, now) == ([], False)
    for kind in ("spread.closed", "spread.gone"):                 # the journal already records this spread's end
        assert S.missed_closes(rows + [{"kind": kind, "state": st}], st, now) == ([], False)
    earlier = {**GLD, "short": "GLD261120P00330000", "opened": "2026-10-01"}                     # another cycle's end hides nothing
    assert S.missed_closes(rows + [{"kind": "spread.gone", "state": earlier}], st, now)[1] is True
    assert S.missed_closes([{**r, "dry_run": True} for r in rows], st, now) == ([], False)       # dry-run rows are not the record
    # a row already written for this id: nothing new, and the state of things is still urgent
    done = rows + [{"kind": "spread.close_missed", "closing_id": cid}]
    assert S.missed_closes(done, st, now) == ([], True)
    # an id that does not end in a day, whose submit failed: its day cannot be read, so it is not called missed
    odd = "w-GLD-close-by-hand"
    failed = {"kind": "order.rejected", "order": {"client_order_id": odd, "limit_price": "1.00"}, "error": "ReadTimeout: timed out"}
    assert S.missed_closes([failed], {**GLD, "closing": [odd]}, now) == ([], False)
    # the rule that priced the order is carried when the day's check row holds it
    check = {"kind": "spread.check", "day": "2026-12-16", "state": GLD, "closing_price_rule": "quoted cost, 2 days to expiry <= 5"}
    assert S.missed_closes(rows + [check], st, now)[0][0]["closing_price_rule"].startswith("quoted cost")
    with pytest.raises(ValueError):                               # a state whose expiry cannot be read: the caller says so, exit 1
        S.missed_closes(rows, {**GLD, "closing": [cid], "expiry": "soon"}, now)
    said = []
    assert S.report_missed_closes({"GLD": {**GLD, "closing": [cid], "expiry": "soon"}}, rows, now, lambda k, p: said.append((k, p))) == 1
    assert said == []


def test_the_reconcile_finishes_its_other_work_before_it_reports_a_missed_close(monkeypatch, tmp_path):
    cid = "w-GLD-close-2026-12-17"
    j = _wide(monkeypatch, tmp_path, {"GLD": {**GLD, "closing": [cid]}})
    j.write_text(json.dumps(_sent(cid, "1.54")) + "\n")
    share = {"client_order_id": "w-cls-IWM-2026-12-17-abcdef", "symbol": "IWM", "side": "buy", "qty": "10", "filled_qty": "10",
             "filled_avg_price": "200.0", "time_in_force": "day", "status": "filled", "filled_at": "2026-12-17T21:00:00Z", "order_class": ""}
    api = Wide([GLD], closed=[_ended(cid), share])
    monkeypatch.setattr(A, "Alpaca", lambda **kw: api)
    monkeypatch.setattr(W, "datetime", type("D", (), {"now": staticmethod(lambda tz=None: _at("2026-12-17", "16:22"))}))
    assert W.main(["reconcile"]) == W.CLOSE_MISSED_EXIT
    assert [r["kind"] for r in _rows(j)] == ["order.sent", "order.fill", "order.fill", "spread.close_missed"]
    # a state file nothing can read fails the check, in words, after the fills are journaled; the other underlyings are still looked at
    (tmp_path / "t").mkdir()
    j = _wide(monkeypatch, tmp_path / "t", {"TLT": {**TLT, "closing": ["w-TLT-close-2026-12-17"]}})
    (tmp_path / "t" / "spread-GLD.json").write_text("{not json")
    j.write_text(json.dumps(_sent("w-TLT-close-2026-12-17", "0.02", TLT)) + "\n")
    api = Wide([TLT], closed=[_ended("w-TLT-close-2026-12-17"), share])
    assert W.phase_reconcile(api, now=_at("2026-12-17", "16:22")) == W.CLOSE_MISSED_EXIT
    kinds = [r["kind"] for r in _rows(j)]
    assert kinds.count("order.fill") == 2 and kinds[-1] == "spread.close_missed"
    (tmp_path / "t" / "spread-TLT.json").unlink()
    assert W.phase_reconcile(api, now=_at("2026-12-17", "16:30")) == 1                          # only the unreadable file is left: 1, not 0


# -------------------------------------------------------------------------------------- the commit on each row --

def test_checkout_commit_reads_the_checkout_and_never_raises(tmp_path):
    h1, h2, h3, h4 = "a" * 40, "b" * 40, "c" * 40, "d" * 40
    box = tmp_path / "box"                                         # a box: git checkout --detach <pin>
    (box / ".git").mkdir(parents=True)
    (box / ".git" / "HEAD").write_text(h1 + "\n")
    assert S.checkout_commit(box) == h1
    dev = tmp_path / "dev"                                         # a branch with a loose ref
    (dev / ".git" / "refs" / "heads" / "claude").mkdir(parents=True)
    (dev / ".git" / "HEAD").write_text("ref: refs/heads/claude/work\n")
    (dev / ".git" / "refs" / "heads" / "claude" / "work").write_text(h2 + "\n")
    assert S.checkout_commit(dev) == h2
    packed = tmp_path / "packed"                                   # a branch whose ref is packed
    (packed / ".git").mkdir(parents=True)
    (packed / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    (packed / ".git" / "packed-refs").write_text(f"# pack-refs with: peeled fully-peeled sorted\n{h4} refs/heads/other\n{h3} refs/heads/main\n^{h1}\n")
    assert S.checkout_commit(packed) == h3
    tree = tmp_path / "tree"                                       # a linked worktree: .git is a file
    admin = dev / ".git" / "worktrees" / "tree"
    admin.mkdir(parents=True)
    tree.mkdir()
    (tree / ".git").write_text(f"gitdir: {admin}\n")
    (admin / "HEAD").write_text("ref: refs/heads/claude/work\n")
    (admin / "commondir").write_text("../..\n")
    assert S.checkout_commit(tree) == h2
    (tmp_path / "outside").write_text(h1)                         # a ref that points out of .git is not followed
    for name, head in (("junk", "not a commit\n"), ("gone", "ref: refs/heads/none\n"), ("escape", "ref: ../../outside\n"), ("empty", "")):
        d = tmp_path / name
        (d / ".git").mkdir(parents=True)
        (d / ".git" / "HEAD").write_text(head)
        assert S.checkout_commit(d) is None, name
    assert S.checkout_commit(tmp_path / "nothing-here") is None and S.checkout_commit(tmp_path) is None
    here = S.checkout_commit()                                     # this checkout: a commit, or None where there is no .git
    assert here is None or re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", here)


def test_every_journal_row_of_the_two_option_sleeves_carries_the_commit(monkeypatch, tmp_path, capsys):
    assert W.COMMIT == R.COMMIT == S.checkout_commit()
    monkeypatch.setattr(W, "COMMIT", "f" * 40)
    j = _wide(monkeypatch, tmp_path, {"GLD": GLD})
    api = Wide([GLD], {GLD["short"]: (0.30, 0.40), GLD["long"]: (0.10, 0.20)})
    W.phase_options(api, dry=False, now=_at("2026-12-14"))
    lines = j.read_text().splitlines()
    assert len(lines) >= 4 and all(line.startswith('{"ts"') for line in lines)                 # the readers that filter on the first key
    assert all(json.loads(line)["commit"] == "f" * 40 for line in lines)
    assert {"spread.check", "order.sent", "spread.plan"} <= {json.loads(line)["kind"] for line in lines}
    W._journal("x", {"a": 1}, True)                                # a dry run prints the row it would write, commit included
    assert '"commit": "' + "f" * 40 in capsys.readouterr().out

    monkeypatch.setattr(R, "COMMIT", "e" * 40)
    monkeypatch.setattr(R, "STATE", tmp_path / "paper")
    monkeypatch.setattr(R, "JOURNAL", tmp_path / "paper" / "journal.jsonl")
    monkeypatch.setattr(R, "USE_LEDGER", False)
    R._journal("print.official.error", {"error": "x"}, False)
    row = json.loads((tmp_path / "paper" / "journal.jsonl").read_text())
    assert row["commit"] == "e" * 40 and list(row)[:4] == ["ts", "kind", "dry_run", "commit"]
