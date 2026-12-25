"""Paper sleeves (T-559, T-560): decision logic and the runner on a fake broker. No network."""

import json
from datetime import date, timedelta

import pytest

from mandel.live import alpaca as A
from mandel.live import sleeves as S


def _sessions(start=date(2026, 9, 1), end=date(2026, 12, 31)):
    d, out = start, []
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def test_turn_of_month_window_is_minus4_to_plus3():
    ss = _sessions()
    oct_days = [d for d in ss if d.month == 10]
    window = [d for d in oct_days if S.in_tom_window(d, ss)]
    assert window == oct_days[:3] + oct_days[-4:]


def test_close_decision_holds_tom_and_skips_the_last_two_days_on_the_monthend_signal():
    ss = _sessions()
    oct_days = [d for d in ss if d.month == 10]
    flat_bar = {"high": 100, "low": 90, "last": 99}            # IBS 0.9: no IBS trade
    day_before_m4 = oct_days[-5]                              # holding over return day -4
    d = S.close_decision(day_before_m4, ss, 1000, flat_bar, 0.05, 0.0)
    assert d.targets["SPYM"] == pytest.approx(300) and d.targets["QQQM"] == pytest.approx(400)
    before_m2 = oct_days[-3]                                  # next session is day -2
    assert S.close_decision(before_m2, ss, 1000, flat_bar, 0.05, 0.0).targets["SPYM"] == 0        # SPY beat TLT: skip
    assert S.close_decision(before_m2, ss, 1000, flat_bar, 0.01, 0.0).targets["SPYM"] == pytest.approx(300)
    last = oct_days[-1]                                        # next session is Nov +1: back in
    assert S.close_decision(last, ss, 1000, flat_bar, 0.05, 0.0).targets["SPYM"] == pytest.approx(300)
    mid = oct_days[10]
    assert S.close_decision(mid, ss, 1000, flat_bar, None, None).targets["SPYM"] == 0
    low_bar = {"high": 100, "low": 90, "last": 91}            # IBS 0.1
    assert S.close_decision(mid, ss, 1000, low_bar, None, None).targets["SPYM"] == pytest.approx(300)


def test_ibs_and_whole_shares():
    assert S.ibs(10, 10, 10) is None and S.ibs(11, 10, 10.1) == pytest.approx(0.1)
    assert S.shares_for(300, 92.4) == 3 and S.shares_for(80, 92.4) == 0


def test_put_spread_plan_trend_filter_dte_and_budget():
    today = date(2026, 10, 21)
    exp = S.third_friday(2026, 11)                            # 2026-11-20, 30 days
    weekly = date(2026, 11, 27)
    book = {exp: {k: (0.30, 0.40) if k == 730.0 else (0.10, 0.20) for k in (720.0, 727.0, 730.0, 740.0)},
            weekly: {730.0: (1.0, 1.1), 727.0: (0.1, 0.2)}}
    plan, why = S.plan_put_spread(today, 770.0, book, 400, True)
    assert plan and plan.expiry == exp and plan.short_strike == 730.0 and plan.long_strike == 727.0
    assert plan.credit_mid == pytest.approx(0.20) and plan.max_loss == pytest.approx(280)
    assert S.plan_put_spread(today, 770.0, book, 400, False)[0] is None
    assert S.plan_put_spread(today, 770.0, book, 100, True)[0] is None          # over the risk budget
    assert S.spread_exit(today, exp, 0.20, 0.09) and S.spread_exit(date(2026, 10, 31), exp, 0.20, 0.19)
    assert S.spread_exit(today, exp, 0.20, 0.15) is None
    assert S.occ_symbol("XSP", exp, "put", 730) == "XSP261120P00730000"
    assert S.trend_ok([100] * 9 + [120]) is True and S.trend_ok([100] * 5) is None


def test_live_is_refused_without_the_users_switch(monkeypatch):
    monkeypatch.setenv("ALPACA_API_KEY_ID", "k"); monkeypatch.setenv("ALPACA_API_SECRET_KEY", "s")
    monkeypatch.delenv("MANDEL_ALPACA_LIVE", raising=False)
    with pytest.raises(A.LiveRefused):
        A.Alpaca(live=True)
    assert A.Alpaca().base == A.PAPER


def test_order_shapes():
    o = A.auction_order("SPYM", 3, "buy", "cls", "m-1")
    assert o["time_in_force"] == "cls" and o["qty"] == "3"
    assert A.auction_order("SPYM", 3, "buy", "cls", "m-1", paper=True)["time_in_force"] == "day"   # paper runs no auction
    sp = A.spread_order("XSP261120P00730000", "XSP261120P00727000", 1, 0.2, True, "m-2")
    assert sp["order_class"] == "mleg" and sp["legs"][0]["position_intent"] == "sell_to_open"


class FakeApi:
    live = False

    def __init__(self, today):
        self.today = today; self.sent = []

    def calendar(self, start, end):                               # "close" as /v2/calendar serves it: the runner's windows hang on it
        return [{"date": d.isoformat(), "close": "16:00"} for d in _sessions(date.fromisoformat(start), date.fromisoformat(end))]

    def account(self):
        return {"equity": "750", "cash": "750"}

    def stock_snapshots(self, syms):
        return {s: {"dailyBar": {"h": 93.0, "l": 92.0}, "latestTrade": {"p": 92.05 if s == "SPYM" else 250.0}} for s in syms}

    def daily_bars(self, syms, start):
        return {s: [] for s in syms}

    def positions(self):
        return []

    def submit(self, o):
        self.sent.append(o); return {"id": "x", "status": "accepted"}


def test_runner_close_dry_run_places_nothing(monkeypatch, tmp_path, capsys):
    from mandel.live import runner as R
    monkeypatch.setattr(R, "STATE", tmp_path); monkeypatch.setattr(R, "KILL", tmp_path / "KILL")
    monkeypatch.setattr(R, "JOURNAL", tmp_path / "j.jsonl")

    class D:  # freeze "today" to a session
        @staticmethod
        def now(tz=None):
            import datetime as dt
            return dt.datetime(2026, 10, 14, 15, 45, tzinfo=tz)
    monkeypatch.setattr(R, "datetime", D)
    api = FakeApi(date(2026, 10, 14))
    R.phase_close(api, dry=True)
    assert api.sent == [] and not (tmp_path / "j.jsonl").exists()
    out = capsys.readouterr().out
    assert "DRY RUN" in out and "QQQM" in out                 # 450 x 0.4 = 180 < 250: no QQQM share; SPYM IBS 0.05
    (tmp_path / "KILL").write_text("stop")
    with pytest.raises(SystemExit):
        R.phase_close(api, dry=True)


def test_tracker_counts_journal_sessions_fills_and_round_trip_pnl(tmp_path):
    from mandel.live import tracker as T
    j = tmp_path / "journal.jsonl"
    recs = [{"kind": "close.decision", "day": "2026-10-21"}, {"kind": "close.decision", "day": "2026-10-22"},
            {"kind": "close.decision", "day": "2026-10-23", "dry_run": True},
            {"kind": "order.fill", "client_order_id": "m-cls-QQQM-1", "symbol": "QQQM", "side": "buy", "filled_qty": "2",
             "filled_avg_price": "250.0", "filled_at": "2026-10-21T20:00:00Z"},
            {"kind": "order.fill", "client_order_id": "m-opg-QQQM-2", "symbol": "QQQM", "side": "sell", "filled_qty": "2",
             "filled_avg_price": "251.5", "filled_at": "2026-10-22T13:30:00Z"}]
    j.write_text("".join(json.dumps(r) + "\n" for r in recs))
    c = T.calendar_progress(T._journal(j))
    assert c == {"n_now": 2, "fills": 2, "rejected": 0, "expired": 0, "old_code": False, "pnl_usd": 3.0, "round_trips": 1, "auction_fill_share": 1.0,
                 "shadow_pnl_usd": None, "slippage_usd": None, "shadowed_trips": 0,
                 "cross_gap_bp_mean": None, "cross_gap_bp_upper95": None, "cross_gap_n": 0,
                 "fill_gap_bp_mean": None, "fill_gap_bp_upper95": None, "fill_gap_n": 0,   # no print.official rows: no shadow
                 # added 2026-12-10 (tests/test_mandel_tracker_outage.py): what went wrong, counted; nothing did here
                 "rejected_auction": 0, "unfilled": 0, "outage_trips": 0, "outage_pnl_usd": None, "outage_trip_list": [],
                 "realised_pnl_usd": 3.0, "sessions_undecided": 0, "phase_missed": 0, "phase_failed": 0, "print_official_missing": 0,
                 "lots_retired": 0, "lots_retired_list": [],                              # nothing left the account unsold
                 "live_skipped": 0, "fills_without_print": 2}                             # both fills are scored by no print
    rows = T.build(date(2026, 10, 23), j)
    t559 = next(r for r in rows if r["id"] == "T-559")
    assert t559["state"] == "running" and t559["progress"] == pytest.approx(2 / 60, abs=1e-4)
    assert {r["owner"] for r in rows} >= {"Mandel", "Hurst", "Kelly", "Brier", "Shannon"}


def test_sleeve_trades_fixed_capital_and_never_borrows():
    from mandel.live import runner as R
    assert R.sleeve_capital(97176.97) == R.SLEEVE_CAPITAL == 5000
    assert R.calendar_capital(97176.97, 1341.92, 0.0) == pytest.approx(1341.92)      # shared account, little cash
    assert R.calendar_capital(97176.97, 50000, 0.0) == pytest.approx(3000)            # 60% of the fixed 5,000
    assert R.calendar_capital(97176.97, 100, 2900) == pytest.approx(3000)             # own holdings count back in
    assert R.calendar_capital(750, 750, 0.0) == pytest.approx(450)                    # small account: equity binds


def test_spread_held_reads_the_short_leg():
    pos = [{"symbol": "XSP261120P00729000", "qty": "-1"}, {"symbol": "XLF", "qty": "6"}]
    assert A.spread_held(pos, "XSP261120P00729000")
    assert not A.spread_held(pos, "XSP261120P00726000")       # the long leg alone is not the spread
    assert not A.spread_held([], "XSP261120P00729000")
    assert not A.spread_held([{"symbol": "XSP261120P00729000", "qty": "0"}], "XSP261120P00729000")
    # LONG that contract (it is the long leg of another spread on the same underlying) is not short it: 2026-11-12, GLD
    assert not A.spread_held([{"symbol": "GLD261218P00335000", "qty": "1"}], "GLD261218P00335000")


def test_runner_options_discards_an_unfilled_spread_instead_of_closing_it(monkeypatch, tmp_path):
    """2026-10-21: the XSP opening order of 10-20 expired unfilled, state still said 'open', and a close against it
    would be rejected (the wide sleeve's TLT close was: 'position intent mismatch'). The runner must notice the
    position is not held, journal it, drop the state and plan again."""
    from mandel.live import runner as R
    monkeypatch.setattr(R, "STATE", tmp_path); monkeypatch.setattr(R, "KILL", tmp_path / "KILL")
    monkeypatch.setattr(R, "JOURNAL", tmp_path / "j.jsonl"); monkeypatch.setattr(R, "SPREAD_STATE", tmp_path / "spread.json")
    monkeypatch.setattr(R, "USE_LEDGER", False)                 # the test must not write the repo's hash-chained ledger

    class D:
        @staticmethod
        def now(tz=None):
            import datetime as dt
            return dt.datetime(2026, 10, 21, 15, 25, tzinfo=tz)
    monkeypatch.setattr(R, "datetime", D)
    st = {"expiry": "2026-11-20", "short": "XSP261120P00729000", "long": "XSP261120P00726000", "credit": 0.22, "opened": "2026-10-20"}
    (tmp_path / "spread.json").write_text(json.dumps(st))

    class Api(FakeApi):
        def option_snapshots(self, syms):
            assert st["short"] not in syms, "an unheld spread must not be quoted for exit"
            return {}                                           # the planning pass quotes the (empty) chain

        def option_contracts(self, *a):
            return []                                           # nothing to plan today: the test is about the discard
    api = Api(date(2026, 10, 21))
    R.phase_options(api, dry=False)
    assert api.sent == []
    assert not (tmp_path / "spread.json").exists() and (tmp_path / "spread-unfilled-2026-10-21.json").exists()
    kinds = [json.loads(l)["kind"] for l in (tmp_path / "j.jsonl").read_text().splitlines()]
    assert kinds[0] == "spread.unfilled" and "spread.plan" in kinds

    # held: the spread is managed, not discarded
    (tmp_path / "spread.json").write_text(json.dumps(st))

    class Held(Api):
        def positions(self):
            return [{"symbol": st["short"], "qty": "-1"}, {"symbol": st["long"], "qty": "1"}]

        def option_snapshots(self, syms):
            return {st["short"]: {"latestQuote": {"bp": 0.5, "ap": 0.6}}, st["long"]: {"latestQuote": {"bp": 0.3, "ap": 0.4}}}
    R.phase_options(Held(date(2026, 10, 21)), dry=False)                 # buyback 0.20 > 50% of the 0.22 credit: keep
    assert (tmp_path / "spread.json").exists()


def test_tracker_dedupes_rejournaled_fills_and_marks_round_trips_at_official_prints(tmp_path):
    """Reconcile re-journaled every fill for three sessions (2026-10-22..24): a duplicate buy must not become a second lot.
    With print.official rows, each closed trip is also marked at the official close/open the rules are defined on."""
    from mandel.live import tracker as T
    j = tmp_path / "journal.jsonl"
    buy = {"kind": "order.fill", "client_order_id": "m-cls-QQQM-2026-10-22-aaaaaa", "symbol": "QQQM", "side": "buy",
           "filled_qty": "4", "filled_avg_price": "289.26", "filled_at": "2026-10-22T19:44:01Z"}
    sell = {"kind": "order.fill", "client_order_id": "m-opg-QQQM-2026-10-23-bbbbbb", "symbol": "QQQM", "side": "sell",
            "filled_qty": "4", "filled_avg_price": "289.4675", "filled_at": "2026-10-23T13:32:57Z"}
    recs = [{"kind": "close.decision", "day": "2026-10-22"}, buy, buy, sell, buy,          # the buy journaled three times
            {"kind": "print.official", "day": "2026-10-22", "symbol": "QQQM", "open": 288.0, "close": 289.50, "source": "yahoo"},
            {"kind": "print.official", "day": "2026-10-23", "symbol": "QQQM", "open": 289.90, "close": 290.10, "source": "yahoo"}]
    j.write_text("".join(json.dumps(r) + "\n" for r in recs))
    c = T.calendar_progress(T._journal(j))
    assert c["fills"] == 2 and c["round_trips"] == 1 and c["pnl_usd"] == pytest.approx(0.83, abs=0.01)
    assert c["shadow_pnl_usd"] == pytest.approx(4 * (289.90 - 289.50), abs=1e-6)       # official close -> official open
    assert c["slippage_usd"] == pytest.approx(0.83 - 1.60, abs=0.01) and c["shadowed_trips"] == 1
    # T-559 criterion (a): per-side |fill - official print| in bp over every filled order (buy vs close, sell vs open)
    g1, g2 = abs(289.26 - 289.50) / 289.50 * 1e4, abs(289.4675 - 289.90) / 289.90 * 1e4
    assert c["fill_gap_n"] == 2 and c["fill_gap_bp_mean"] == pytest.approx((g1 + g2) / 2, abs=0.01)
    assert c["fill_gap_bp_upper95"] > c["fill_gap_bp_mean"]


def test_runner_reconcile_skips_journaled_fills_and_journals_official_prints(monkeypatch, tmp_path):
    from mandel.live import runner as R
    monkeypatch.setattr(R, "STATE", tmp_path); monkeypatch.setattr(R, "JOURNAL", tmp_path / "j.jsonl")
    monkeypatch.setattr(R, "SPREAD_STATE", tmp_path / "spread.json")      # the reconcile reads it since 2026-12-22 (missed closes)
    monkeypatch.setattr(R, "USE_LEDGER", False)
    closed = [{"client_order_id": "m-cls-SPYM-2026-10-22-0bac70", "symbol": "SPYM", "side": "buy", "qty": "10", "filled_qty": "10",
               "filled_avg_price": "89.68", "time_in_force": "day", "status": "filled", "filled_at": "2026-10-22T19:44:02Z", "order_class": ""},
              {"client_order_id": "m-xsp-open-2026-10-20", "symbol": "", "status": "expired", "order_class": "mleg"},
              {"client_order_id": "w-USO-open-2026-10-20", "symbol": "", "status": "filled", "order_class": "mleg"}]

    class Api(FakeApi):
        def orders(self, status, after=None):
            return closed
    fetched = []

    def fetch(syms):
        fetched.append(list(syms))
        return {"SPYM": {"2026-10-21": {"open": 89.0, "close": 89.2}, "2026-10-22": {"open": 89.9, "close": 89.7}}}
    _jop = R.journal_official_prints
    monkeypatch.setattr(R, "journal_official_prints", lambda fills, prefix: _jop(fills, prefix, fetch))
    R.phase_reconcile(Api(date(2026, 10, 22)))
    rows = [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines()]
    assert [r["kind"] for r in rows] == ["order.fill", "order.fill", "print.official", "print.official"]
    assert fetched == [["SPYM"]]                                   # mleg legs carry no symbol; the w- order is not Mandel's
    assert {(r["symbol"], r["day"]) for r in rows if r["kind"] == "print.official"} == {("SPYM", "2026-10-21"), ("SPYM", "2026-10-22")}
    # second reconcile over the same window: nothing new, and exit status 0 (no closing order of a held spread was missed)
    assert R.phase_reconcile(Api(date(2026, 10, 22))) == 0
    rows2 = [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines()]
    assert len(rows2) == len(rows)
    assert all(r["commit"] == R.COMMIT for r in rows2) and all(list(r)[:4] == ["ts", "kind", "dry_run", "commit"] for r in rows2)


def test_official_prints_parse_yahoo_chart_by_exchange_date():
    from mandel.live import prints as P
    body = {"chart": {"result": [{"meta": {"exchangeTimezoneName": "America/New_York"},
                                   "timestamp": [1792675800, 1792762200],              # 2026-10-22 and 10-23 09:30 ET
                                   "indicators": {"quote": [{"open": [289.0, 290.0], "close": [289.5, None]}]}}]}}
    out = P._parse(body)
    assert out == {"2026-10-22": {"open": 289.0, "close": 289.5}}      # a bar without a close is skipped


# ------------------------------------------------------------------------------- live arm (T-744) --

def test_live_client_is_read_only_without_the_switch_and_refuses_orders(monkeypatch):
    monkeypatch.setenv("ALPACA_API_KEY_ID", "k"); monkeypatch.setenv("ALPACA_API_SECRET_KEY", "s")
    monkeypatch.delenv("MANDEL_ALPACA_LIVE", raising=False)
    api = A.Alpaca(live=True, read_only=True)                      # dry runs and reads before the user types the switch
    assert api.base == A.LIVE and api.read_only
    with pytest.raises(A.LiveRefused):
        api.submit({"symbol": "QQQM"})
    monkeypatch.setenv("MANDEL_ALPACA_LIVE", "I-UNDERSTAND")
    assert not A.Alpaca(live=True).read_only                      # armed: orders allowed


class LiveFake(FakeApi):
    live = True
    read_only = False
    base = A.LIVE
    open_orders: list = []
    closed_orders: list = []
    held: dict = {}

    def account(self):
        return {"equity": "1000", "cash": "1000"}

    def orders(self, status="all", after=None, limit=200):
        return list(self.open_orders) if status == "open" else list(self.closed_orders)

    def positions(self):
        return [{"symbol": s, "qty": str(q), "unrealized_pl": "0"} for s, q in self.held.items()]

    def clock(self):                                              # /v2/clock: the server agrees with the (frozen) box clock
        from mandel.live import runner as R
        return {"timestamp": R.datetime.now(R.ET).isoformat()}


def _freeze(monkeypatch, R, tmp_path, hour=15, minute=40):
    monkeypatch.setattr(R, "STATE", tmp_path); monkeypatch.setattr(R, "KILL", tmp_path / "KILL")
    monkeypatch.setattr(R, "HALT", tmp_path / "HALT"); monkeypatch.setattr(R, "JOURNAL", tmp_path / "j.jsonl")
    monkeypatch.setattr(R, "USE_LEDGER", False)

    class D:
        @staticmethod
        def now(tz=None):
            import datetime as dt
            return dt.datetime(2026, 10, 14, hour, minute, tzinfo=tz)
    monkeypatch.setattr(R, "datetime", D)


def test_live_close_places_one_share_auction_orders_and_journals_the_arming(monkeypatch, tmp_path):
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path)
    api = LiveFake(date(2026, 10, 14))
    R.phase_close(api, dry=False)
    assert [(o["symbol"], o["qty"], o["side"], o["time_in_force"]) for o in api.sent] == \
        [("QQQM", "1", "buy", "cls"), ("SPYM", "1", "buy", "cls")]           # IBS 0.05 fired: one share each, real MOC orders
    rows = [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines()]
    kinds = [r["kind"] for r in rows]
    assert kinds[0] == "live.armed" and rows[0]["shares_per_symbol"] == 1 and rows[0]["max_loss_usd"] == 40.0
    assert "close.decision" in kinds and rows[kinds.index("close.decision")]["live"] is True


def test_live_close_never_borrows(monkeypatch, tmp_path):
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path)

    class Poor(LiveFake):
        def account(self):
            return {"equity": "300", "cash": "300"}             # one QQQM share at 250, then SPYM at 92 is not covered
    api = Poor(date(2026, 10, 14))
    R.phase_close(api, dry=False)
    assert [o["symbol"] for o in api.sent] == ["QQQM"]
    dec = [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines() if '"close.decision"' in l][0]
    assert "SPYM" in dec["skipped"] and "never borrow" in dec["skipped"]["SPYM"]


def test_live_halt_stops_buys_but_still_sells_and_refuses_options(monkeypatch, tmp_path):
    """Review 2026-11-04 item 1: a halt that exits before the open phase strands the QQQM bought the night before. A
    halt forbids buys; every sell its rule calls for still goes out."""
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path)
    j = tmp_path / "j.jsonl"
    fill = lambda cid, side, px, at: json.dumps({"kind": "order.fill", "client_order_id": cid, "symbol": "QQQM", "side": side,  # noqa: E731
                                                "qty": "1", "filled_qty": "1", "filled_avg_price": px, "status": "filled", "filled_at": at})
    j.write_text("\n".join([fill("m-cls-QQQM-2026-10-12-a", "buy", 300.0, "2026-10-12T20:00:00Z"),
                            fill("m-opg-QQQM-2026-10-13-b", "sell", 255.0, "2026-10-13T13:30:00Z")]) + "\n")   # -45 realised

    class Holding(LiveFake):
        held = {"QQQM": 1}
    api = Holding(date(2026, 10, 14))
    R.phase_close(api, dry=False)                                 # 15:40: halt written, SPYM buy (IBS fired) refused, QQQM kept
    assert (tmp_path / "HALT").exists() and api.sent == []
    rows = [json.loads(l) for l in j.read_text().splitlines()]
    assert any(r["kind"] == "live.halted" for r in rows)
    dec = [r for r in rows if r["kind"] == "close.decision"][-1]
    assert dec["halted"] is True and "HALT" in dec["skipped"]["SPYM"]
    _freeze(monkeypatch, R, tmp_path, hour=8, minute=30)
    api = Holding(date(2026, 10, 14))
    R.phase_open(api, dry=False)                                  # 08:30 next day: the sale still goes out under HALT
    assert [(o["symbol"], o["side"], o["qty"], o["time_in_force"]) for o in api.sent] == [("QQQM", "sell", "1", "opg")]
    with pytest.raises(SystemExit):                               # the options sleeve never runs live
        R.phase_options(api, dry=False)
    _freeze(monkeypatch, R, tmp_path)
    paper = FakeApi(date(2026, 10, 14))                           # the paper arm never sees the live guard
    R.phase_close(paper, dry=True)


def test_live_loss_cap_sees_unjournaled_fills_and_unrealised_loss(monkeypatch, tmp_path):
    """Review item 5: the journal is written by the 16:20 reconcile, so the 15:40 guard must fold in today's fills from the
    broker and the unrealised P&L of what is held."""
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path)

    class Bleeding(LiveFake):
        closed_orders = [{"client_order_id": "m-cls-QQQM-2026-10-13-a", "symbol": "QQQM", "side": "buy", "qty": "1", "filled_qty": "1",
                          "filled_avg_price": "300.0", "status": "filled", "filled_at": "2026-10-13T20:00:00Z"},
                         {"client_order_id": "m-opg-QQQM-2026-10-14-b", "symbol": "QQQM", "side": "sell", "qty": "1", "filled_qty": "1",
                          "filled_avg_price": "270.0", "status": "filled", "filled_at": "2026-10-14T13:30:00Z"}]     # -30 today, unjournaled
        held = {"SPYM": 1}

        def positions(self):
            return [{"symbol": "SPYM", "qty": "1", "unrealized_pl": "-15.0"}]                                     # -15 marked
    api = Bleeding(date(2026, 10, 14))
    R.phase_close(api, dry=False)
    assert (tmp_path / "HALT").exists() and api.sent == []       # -45 marked: no QQQM buy; SPYM (IBS fires) is kept, not re-bought
    halted = [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines() if '"live.halted"' in l][0]
    assert halted["realised_pnl_usd"] == -30.0 and halted["unrealised_pnl_usd"] == -15.0


def test_live_refuses_a_second_run_with_open_orders_and_an_oversized_position(monkeypatch, tmp_path):
    """Review items 2 and 3: a second close run inside the window must not double the position, and a position larger than
    the sleeve's size is not the sleeve's to sell."""
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path)

    class Busy(LiveFake):
        open_orders = [{"client_order_id": "m-cls-QQQM-2026-10-14-zz", "symbol": "QQQM", "side": "buy", "qty": "1", "status": "accepted"}]
    api = Busy(date(2026, 10, 14))
    R.phase_close(api, dry=False)
    assert api.sent == []
    rows = [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines()]
    assert rows[-1]["kind"] == "live.skipped" and "double" in rows[-1]["reason"]

    class Big(LiveFake):
        held = {"QQQM": 3}
    api = Big(date(2026, 10, 14))
    R.phase_close(api, dry=False)
    assert api.sent == []
    _freeze(monkeypatch, R, tmp_path, hour=8, minute=30)
    api = Big(date(2026, 10, 14))
    R.phase_open(api, dry=False)                                  # never sells the user's 3 shares
    assert api.sent == []
    rows = [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines()]
    assert sum(1 for r in rows if r["kind"] == "live.skipped" and "exceeds" in r["reason"]) == 2


def test_live_refuses_orders_outside_alpaca_acceptance_windows_and_blocked_accounts(monkeypatch, tmp_path):
    """Review item 7: a 'cls' order after 19:00 ET is queued for TOMORROW's auction; 'opg' after 09:28 is rejected. Since
    2026-12-10 a run after its window with no decision journaled that day records one 'phase.missed' row (the windows come
    from the calendar's close; tests/test_mandel_live_calendar.py), where it used to record 'live.skipped'."""
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path, hour=19, minute=5)
    api = LiveFake(date(2026, 10, 14))
    R.phase_close(api, dry=False)
    assert api.sent == []
    _freeze(monkeypatch, R, tmp_path, hour=9, minute=45)
    class Holding(LiveFake):
        held = {"QQQM": 1}
    api = Holding(date(2026, 10, 14))
    R.phase_open(api, dry=False)
    assert api.sent == []
    rows = [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines()]
    assert [(r["kind"], r["phase"]) for r in rows] == [("phase.missed", "close"), ("phase.missed", "open")] and all(r["window"] for r in rows)
    _freeze(monkeypatch, R, tmp_path)

    class Blocked(LiveFake):
        def account(self):
            return {"equity": "1000", "cash": "1000", "trading_blocked": True}
    with pytest.raises(SystemExit):
        R.phase_close(Blocked(date(2026, 10, 14)), dry=False)
    assert any('"live.blocked"' in l for l in (tmp_path / "j.jsonl").read_text().splitlines())


def test_read_only_client_stays_read_only_once_armed(monkeypatch):
    monkeypatch.setenv("ALPACA_API_KEY_ID", "k"); monkeypatch.setenv("ALPACA_API_SECRET_KEY", "s")
    monkeypatch.setenv("MANDEL_ALPACA_LIVE", "I-UNDERSTAND")
    api = A.Alpaca(live=True, read_only=True)                     # review item 9: the reconcile's client must never be able to submit
    assert api.read_only
    with pytest.raises(A.LiveRefused):
        api.submit({"symbol": "QQQM"})


def test_tracker_counts_canceled_and_rejected_auction_orders_as_unfilled():
    from mandel.live import tracker as T
    j = [{"kind": "order.fill", "client_order_id": "m-cls-QQQM-2026-11-05-a", "symbol": "QQQM", "side": "buy", "qty": "1", "filled_qty": "1",
          "filled_avg_price": 290.0, "status": "filled", "filled_at": "2026-11-05T20:00:00Z"},
         {"kind": "order.fill", "client_order_id": "m-opg-QQQM-2026-11-06-b", "symbol": "QQQM", "side": "sell", "qty": "1", "filled_qty": "0",
          "filled_avg_price": None, "status": "canceled", "filled_at": None},
         {"kind": "order.fill", "client_order_id": "m-cls-SPYM-2026-11-06-c", "symbol": "SPYM", "side": "buy", "qty": "1", "filled_qty": "0",
          "filled_avg_price": None, "status": "rejected", "filled_at": None}]
    p = T.calendar_progress(j)
    assert p["fills"] == 1 and p["expired"] == 2 and p["auction_fill_share"] == round(1 / 3, 4)


def test_configure_separates_live_state(monkeypatch, tmp_path):
    from mandel.live import runner as R
    monkeypatch.setenv("MANDEL_LIVE_STATE", str(tmp_path / "live"))
    monkeypatch.setenv("MANDEL_PAPER_STATE", str(tmp_path / "paper"))
    R.configure(live=True)
    assert R.STATE == tmp_path / "live" and R.JOURNAL == tmp_path / "live" / "journal.jsonl" and R.HALT == tmp_path / "live" / "HALT"
    monkeypatch.setattr(R, "STATE", tmp_path / "paper")
    R.configure(live=False)
    assert R.JOURNAL == tmp_path / "paper" / "journal.jsonl"


def test_tracker_live_row_and_ledger_mirror_of_arming(tmp_path):
    from mandel.live import tracker as T
    from mandel.live import import_linode as I
    from mandel.ledger import Ledger
    live = tmp_path / "live.jsonl"
    live.write_text("\n".join(json.dumps(r) for r in [
        {"ts": "2026-11-04T19:40:00+00:00", "kind": "live.armed", "phase": "close", "switch": False, "read_only": True, "shares_per_symbol": 1, "max_loss_usd": 40.0},
        {"ts": "2026-11-05T19:40:00+00:00", "kind": "live.armed", "phase": "close", "switch": True, "read_only": False, "shares_per_symbol": 1, "max_loss_usd": 40.0},
        {"kind": "order.fill", "client_order_id": "m-cls-QQQM-2026-11-05-a", "symbol": "QQQM", "side": "buy", "qty": "1", "filled_qty": "1",
         "filled_avg_price": 290.0, "status": "filled", "filled_at": "2026-11-05T20:00:00Z"},
        {"kind": "print.official", "symbol": "QQQM", "day": "2026-11-05", "close": 290.1, "open": 289.0},
    ]) + "\n")
    p = T.live_progress(T._journal(live))
    assert p["fill_days"] == 1 and p["switch_on"] and p["first_armed"] == "2026-11-05" and not p["halted"]
    assert p["fill_gap_n"] == 1 and p["fill_gap_bp_mean"] == round(abs(290 - 290.1) / 290.1 * 1e4, 2)
    rows = {r["id"]: r for r in T.build(date(2026, 11, 6), tmp_path / "none.jsonl", out=tmp_path, live_journal_path=live)}
    assert rows["T-744"]["mode"] == "live" and rows["T-744"]["n_now"] == 1 and rows["T-744"]["status"].startswith("running")
    rows = {r["id"]: r for r in T.build(date(2026, 11, 6), tmp_path / "none.jsonl", out=tmp_path, live_journal_path=tmp_path / "no.jsonl")}
    assert rows["T-744"]["status"].startswith("waiting on the user")
    led = Ledger(tmp_path / "ledger.jsonl")
    assert I.mirror_live_arming(live, led) == 1                   # the read-only run is not an arming; the armed one is
    ev = list(led._iter_raw())[-1]
    assert ev.kind == "live.armed" and ev.actor == "box" and ev.payload["box_ts"] == "2026-11-05T19:40:00+00:00"
    assert "only the user writes it" in ev.payload["attests"]       # the ledger never claims a human act it did not witness
    assert I.mirror_live_arming(live, led) == 0                   # once


def test_live_timer_before_the_switch_exits_cleanly_and_journals_not_armed(monkeypatch, tmp_path):
    from mandel.live import runner as R
    monkeypatch.setenv("ALPACA_API_KEY_ID", "k"); monkeypatch.setenv("ALPACA_API_SECRET_KEY", "s")
    monkeypatch.delenv("MANDEL_ALPACA_LIVE", raising=False)
    monkeypatch.setenv("MANDEL_LIVE_STATE", str(tmp_path))
    monkeypatch.setattr(R, "USE_LEDGER", False)
    assert R.main(["close", "--live"]) == 0                        # the systemd unit on install day: no traceback, no order
    rows = [json.loads(l) for l in (tmp_path / "journal.jsonl").read_text().splitlines()]
    assert rows[-1]["kind"] == "live.not_armed" and rows[-1]["phase"] == "close"
    from mandel.live import tracker as T
    p = T.live_progress(T._journal(tmp_path / "journal.jsonl"))
    assert p["armed_rows"] == 1 and not p["switch_on"] and p["fills"] == 0
    rows = {r["id"]: r for r in T.build(date(2026, 11, 6), tmp_path / "none.jsonl", out=tmp_path, live_journal_path=tmp_path / "journal.jsonl")}
    assert rows["T-744"]["status"].startswith("installed, not armed")


def test_live_arming_row_is_written_only_on_sessions(monkeypatch, tmp_path):
    from mandel.live import runner as R
    _freeze(monkeypatch, R, tmp_path)

    class Weekend(LiveFake):
        def calendar(self, start, end):                               # sessions on both sides, none today: a holiday
            return [c for c in super().calendar(start, end) if c["date"] != "2026-10-14"]
    R.phase_close(Weekend(date(2026, 10, 14)), dry=False)
    R.phase_open(Weekend(date(2026, 10, 14)), dry=False)
    assert not (tmp_path / "j.jsonl").exists()
