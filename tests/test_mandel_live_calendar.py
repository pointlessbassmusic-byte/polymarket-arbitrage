"""Runner behaviour found wanting by the 2026-12-10 audit, before the live arm (T-744) runs unattended: acting windows
taken from the calendar's close (early closes), idempotence by journal, missed and failed phases on the record, the
reconcile's reach, the box clock against Alpaca's, and option spreads that left the account during an outage.
Fake broker, frozen clocks, no network."""

import datetime as dt
import json
from datetime import date, timedelta

import httpx
import pytest

from mandel.live import alpaca as A
from mandel.live import runner as R
from mandel.live import wide as W

EARLY = {date(2026, 12, 24): "13:00"}                              # Christmas Eve 2026: the session closes at 13:00
HOLIDAYS = {date(2026, 12, 25)}


def _cal(start, end):
    d, out = date.fromisoformat(start), []
    while d <= date.fromisoformat(end):
        if d.weekday() < 5 and d not in HOLIDAYS:
            out.append({"date": d.isoformat(), "open": "09:30", "close": EARLY.get(d, "16:00")})
        d += timedelta(days=1)
    return out


class Paper:
    """The broker as the runner sees it. Nothing it is sent ever shows up as an open order or a position: a second run
    is only stopped by the runner's own journal."""
    live = False

    def __init__(self):
        self.sent, self.activity_calls, self.lookups = [], [], []

    def calendar(self, start, end):
        return _cal(start, end)

    def account(self):
        return {"equity": "10000", "cash": "10000"}

    def stock_snapshots(self, syms):
        return {s: {"dailyBar": {"h": 93.0, "l": 92.0}, "latestTrade": {"p": 92.05 if s == "SPYM" else 250.0}} for s in syms}

    def daily_bars(self, syms, start):
        return {s: [] for s in syms}

    def positions(self):
        return []

    def option_contracts(self, *a):
        return []                                                  # nothing to plan: these tests are not about the plan

    def option_snapshots(self, syms):
        return {}

    def submit(self, o):
        self.sent.append(o)
        return {"id": f"id-{len(self.sent)}", "status": "accepted"}


class Live(Paper):
    live = True
    read_only = False
    base = A.LIVE
    skew_s = 0.0                                                   # Alpaca's clock minus the box's
    clock_error = None

    def account(self):
        return {"equity": "1000", "cash": "1000"}

    def orders(self, status="all", after=None, limit=500):
        return []

    def clock(self):
        if self.clock_error:
            raise RuntimeError(self.clock_error)
        return {"timestamp": (R.datetime.now(R.ET) + timedelta(seconds=self.skew_s)).isoformat(), "is_open": True}


def _state(monkeypatch, tmp_path, mod=R):
    for name, leaf in (("STATE", None), ("JOURNAL", "j.jsonl"), ("KILL", "KILL"), ("HALT", "HALT"), ("SPREAD_STATE", "spread.json")):
        if hasattr(mod, name):
            monkeypatch.setattr(mod, name, tmp_path / leaf if leaf else tmp_path)
    if mod is R:
        monkeypatch.setattr(R, "USE_LEDGER", False)                # never the repository's hash-chained ledger
    return tmp_path / "j.jsonl"


def _at(monkeypatch, day, hhmm, mod=R):
    """Freeze the module's clock at ``day`` ``hhmm`` (HH:MM or HH:MM:SS) New York time."""
    t = dt.time.fromisoformat(hhmm)

    class D:
        @staticmethod
        def now(tz=None):
            return dt.datetime.combine(date.fromisoformat(day), t, tzinfo=tz)
    monkeypatch.setattr(mod, "datetime", D)
    if hasattr(mod, "utcnow_iso"):
        # journal rows carry the frozen clock too. The tracker orders decisions against fills by their timestamps, so a
        # row stamped with the real clock lands inside any fixture whose dates straddle the day the test is run on (a
        # 'held: {}' decision stamped between a fixture's purchase and its sale retires the purchase).
        stamp = dt.datetime.combine(date.fromisoformat(day), t, tzinfo=getattr(mod, "ET", dt.timezone.utc)).astimezone(dt.timezone.utc)
        ticks = iter(range(10 ** 9))
        monkeypatch.setattr(mod, "utcnow_iso", lambda: (stamp + dt.timedelta(microseconds=next(ticks))).isoformat(timespec="microseconds"))


def _rows(j):
    return [json.loads(line) for line in j.read_text().splitlines()] if j.exists() else []


def _kinds(j):
    return [r["kind"] for r in _rows(j)]


# ------------------------------------------------------------------------------------ parsers and the client --

def test_session_closes_keeps_each_days_close_and_never_assumes_one():
    s = A.session_closes(_cal("2026-12-23", "2026-12-28") + [{"date": "2026-12-29"}, {"date": "2026-12-30", "close": "1600"}])
    assert s[date(2026, 12, 23)] == dt.time(16, 0) and s[date(2026, 12, 24)] == dt.time(13, 0)
    assert date(2026, 12, 25) not in s
    assert s[date(2026, 12, 29)] is None and s[date(2026, 12, 30)] is None        # absent or not HH:MM: unknown, not 16:00
    assert W.sessions_from(_cal("2026-12-24", "2026-12-24")) == {date(2026, 12, 24): dt.time(13, 0)}   # one parser for both runners


def test_parse_ts_reads_alpacas_nanoseconds_and_refuses_a_naive_time():
    assert A.parse_ts("2026-12-24T12:40:11.674581504-05:00") == dt.datetime(2026, 12, 24, 17, 40, 11, 674581, tzinfo=dt.timezone.utc)
    assert A.parse_ts("2026-12-24T17:40:11Z") == dt.datetime(2026, 12, 24, 17, 40, 11, tzinfo=dt.timezone.utc)
    with pytest.raises(ValueError):
        A.parse_ts("2026-12-24T12:40:11")


def _client(handler):
    return A.Alpaca(client=httpx.Client(transport=httpx.MockTransport(handler)), key="k", secret="s")


def test_client_clock_activities_and_order_lookup_hit_the_documented_paths():
    seen = []

    def handler(req):
        seen.append((req.method, req.url.path, dict(req.url.params)))
        if req.url.path == "/v2/clock":
            return httpx.Response(200, json={"timestamp": "2026-12-10T15:40:00-05:00", "is_open": True})
        if req.url.path == "/v2/orders:by_client_order_id":
            return httpx.Response(200, json={"client_order_id": req.url.params["client_order_id"], "status": "filled"})
        token = req.url.params.get("page_token")                   # activities: two pages of two, then a short one
        page = {None: [{"id": "a1"}, {"id": "a2"}], "a2": [{"id": "a3"}, {"id": "a4"}], "a4": [{"id": "a5"}]}[token]
        return httpx.Response(200, json=page)
    api = _client(handler)
    assert api.clock()["timestamp"] == "2026-12-10T15:40:00-05:00"
    assert api.order_by_client_id("m-xsp-open-2026-10-20")["status"] == "filled"
    assert [a["id"] for a in api.activities("2026-10-19", page_size=2)] == ["a1", "a2", "a3", "a4", "a5"]
    assert seen[0][:2] == ("GET", "/v2/clock") and seen[1][2] == {"client_order_id": "m-xsp-open-2026-10-20"}
    acts = [s for s in seen if s[1] == "/v2/account/activities"]
    assert all(s[0] == "GET" and s[2]["after"] == "2026-10-19" and s[2]["direction"] == "asc" and "activity_types" not in s[2] for s in acts)
    assert [s[2].get("page_token") for s in acts] == [None, "a2", "a4"]
    with pytest.raises(RuntimeError):                              # a read that does not end is never returned as complete
        api.activities("2026-10-19", page_size=2, max_pages=2)


def test_client_orders_pages_forward_so_a_14_day_read_is_not_cut_at_one_page():
    book = [{"id": f"o{i}", "client_order_id": f"m-{i}", "submitted_at": f"2026-12-0{i}T20:40:00Z"} for i in range(1, 6)]
    asked = []

    def handler(req):
        q = dict(req.url.params)
        asked.append(q)
        rows = [o for o in book if o["submitted_at"] > q["after"]] if q.get("after") else list(book)
        return httpx.Response(200, json=rows[:int(q["limit"])])
    api = _client(handler)
    assert [o["id"] for o in api.orders("closed", after="2026-12-01T00:00:00Z", limit=2)] == ["o1", "o2", "o3", "o4", "o5"]
    assert all(q["direction"] == "asc" and q["status"] == "closed" for q in asked)
    assert [q["after"] for q in asked] == ["2026-12-01T00:00:00Z", "2026-12-02T20:40:00Z", "2026-12-04T20:40:00Z"]
    with pytest.raises(RuntimeError):
        api.orders("closed", limit=2, max_pages=2)


# ------------------------------------------------------------------------------- windows from the calendar --

def test_live_close_on_the_early_close_day_acts_at_1240_and_the_1540_run_is_silent(monkeypatch, tmp_path, capsys):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-24", "12:40")                        # 13:00 close: the 'cls' window is 12:30 <= now < 12:50
    api = Live()
    R.phase_close(api, dry=False)
    assert [(o["symbol"], o["qty"], o["side"], o["time_in_force"]) for o in api.sent] == \
        [("QQQM", "1", "buy", "cls"), ("SPYM", "1", "buy", "cls")]
    assert _kinds(j) == ["live.armed", "close.decision", "order.sent", "order.sent"]
    before = j.read_text()
    _at(monkeypatch, "2026-12-24", "15:40")                        # the normal slot, after today's window: decided already
    api2 = Live()
    R.phase_close(api2, dry=False)
    assert api2.sent == [] and j.read_text() == before
    assert "already decided" in capsys.readouterr().out


def test_live_close_missed_on_the_early_close_day_is_journaled_once(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-24", "15:40")                        # no 12:40 run happened
    api = Live()
    R.phase_close(api, dry=False)
    assert api.sent == []                                          # a 'cls' order now would be rejected by Alpaca
    rows = _rows(j)
    assert [r["kind"] for r in rows] == ["phase.missed"]
    assert rows[0]["phase"] == "close" and rows[0]["day"] == "2026-12-24" and "12:30" in rows[0]["window"] and "12:50" in rows[0]["window"]
    assert rows[0]["now"].startswith("2026-12-24T15:40")
    R.phase_close(api, dry=False)                                  # a manual re-run: still exactly one row
    assert _kinds(j) == ["phase.missed"] and api.sent == []


def test_live_close_on_a_normal_day_is_silent_at_1240_and_acts_at_1540(monkeypatch, tmp_path, capsys):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "12:40")
    api = Live()
    R.phase_close(api, dry=False)
    assert api.sent == [] and not j.exists()                       # early: one printed line, nothing journaled
    assert capsys.readouterr().out.count("\n") == 1
    _at(monkeypatch, "2026-12-23", "15:40")
    R.phase_close(api, dry=False)
    assert [o["time_in_force"] for o in api.sent] == ["cls", "cls"] and "close.decision" in _kinds(j)


def test_live_close_window_ends_before_alpacas_cutoff_not_on_it(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "15:50")                        # Alpaca rejects 'cls' from 15:50:00: the bound is exclusive
    api = Live()
    R.phase_close(api, dry=False)
    assert api.sent == [] and _kinds(j) == ["phase.missed"]
    j2 = _state(monkeypatch, tmp_path / "b")
    _at(monkeypatch, "2026-12-23", "15:49:59")
    R.phase_close(api, dry=False)
    assert len(api.sent) == 2 and "close.decision" in _kinds(j2)
    j3 = _state(monkeypatch, tmp_path / "c")
    _at(monkeypatch, "2026-12-23", "15:29:59")                     # and it opens at close - 30 min, not before
    api3 = Live()
    R.phase_close(api3, dry=False)
    assert api3.sent == [] and not j3.exists()


def test_live_open_window_is_0700_to_0928_exclusive(monkeypatch, tmp_path):
    class Holding(Live):
        def positions(self):
            return [{"symbol": "QQQM", "qty": "1", "unrealized_pl": "0"}]
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "06:59")
    api = Holding()
    R.phase_open(api, dry=False)
    assert api.sent == [] and not j.exists()                       # early: silent
    _at(monkeypatch, "2026-12-23", "09:28")                        # Alpaca rejects 'opg' from 09:28:00
    R.phase_open(api, dry=False)
    assert api.sent == [] and _kinds(j) == ["phase.missed"]
    j2 = _state(monkeypatch, tmp_path / "b")
    _at(monkeypatch, "2026-12-23", "09:27")
    R.phase_open(api, dry=False)
    assert [(o["symbol"], o["side"], o["time_in_force"]) for o in api.sent] == [("QQQM", "sell", "opg")]
    R.phase_open(api, dry=False)                                   # a second run the same morning: the journal stops it
    assert len(api.sent) == 1 and _kinds(j2).count("open.decision") == 1


def test_paper_close_acts_before_the_early_close_and_sends_nothing_after_it(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-24", "12:44")
    api = Paper()
    R.phase_close(api, dry=False)
    assert api.sent and all(o["time_in_force"] == "day" for o in api.sent)
    n, before = len(api.sent), j.read_text()
    _at(monkeypatch, "2026-12-24", "15:44")                        # a 'day' order now would be queued for Monday's session
    R.phase_close(api, dry=False)
    assert len(api.sent) == n and j.read_text() == before
    # with no 12:44 run the 15:44 run still sends nothing, and says the day was missed
    j2 = _state(monkeypatch, tmp_path / "b")
    api2 = Paper()
    R.phase_close(api2, dry=False)
    assert api2.sent == [] and _kinds(j2) == ["phase.missed"] and "12:59" in _rows(j2)[0]["window"]
    # the window's ends on a normal day: 15:30 and 15:59 act, 15:29 is early, 16:00 is late
    for hhmm, acts in (("15:29", False), ("15:30", True), ("15:59", True), ("16:00", False)):
        _state(monkeypatch, tmp_path / hhmm.replace(":", ""))
        _at(monkeypatch, "2026-12-23", hhmm)
        api3 = Paper()
        R.phase_close(api3, dry=False)
        assert bool(api3.sent) is acts, hhmm


def test_paper_options_window_follows_the_close(monkeypatch, tmp_path):
    for day, hhmm, kinds in (("2026-12-23", "12:25", []),                     # early for a 16:00 close: silent
                             ("2026-12-23", "15:15", ["spread.plan"]), ("2026-12-23", "15:45", ["spread.plan"]),
                             ("2026-12-23", "15:46", ["phase.missed"]),
                             ("2026-12-24", "12:25", ["spread.plan"]),        # 13:00 close: 12:15 <= now <= 12:45
                             ("2026-12-24", "15:25", ["phase.missed"])):
        j = _state(monkeypatch, tmp_path / f"{day}-{hhmm.replace(':', '')}")
        _at(monkeypatch, day, hhmm)
        R.phase_options(Paper(), dry=False)
        assert _kinds(j) == kinds, (day, hhmm)


def test_a_calendar_row_without_a_close_time_places_nothing(monkeypatch, tmp_path):
    class NoClose(Live):
        def calendar(self, start, end):
            return [{"date": c["date"]} for c in _cal(start, end)]
    _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "15:40")
    api = NoClose()
    with pytest.raises(RuntimeError, match="no close time"):
        R.phase_close(api, dry=False)
    assert api.sent == []
    # the widened sleeves' close phase used to assume 16:00 for such a row
    jw = _state(monkeypatch, tmp_path / "w", W)

    class WideNoClose(Paper):
        def calendar(self, start, end):
            return [{"date": c["date"]} for c in _cal(start, end)]
    wapi = WideNoClose()
    for phase in (W.phase_close, W.phase_options):                 # raised, as the runner does: main records 'phase.failed'
        with pytest.raises(RuntimeError, match="no close time"):
            phase(wapi, dry=False, now=dt.datetime(2026, 12, 30, 15, 46, tzinfo=W.ET))        # IEF's month-end buy day
    assert wapi.sent == [] and not jw.exists()


# -------------------------------------------------------------------------------------------- dry runs, twice --

def test_dry_run_outside_every_window_prints_the_orders_and_sends_none(monkeypatch, tmp_path, capsys):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "20:00")                        # the installer runs these at whatever hour it is installed
    for api in (Live(), Paper()):
        R.phase_close(api, dry=True)
        out = capsys.readouterr().out
        assert "DRY RUN, not sent" in out and '"close.decision"' in out and "QQQM" in out
        assert api.sent == [] and not j.exists()
        assert ("clock is within 0.0 s" in out) is api.live       # the live dry run shows the clock check; paper has none

    class Holding(Live):
        def positions(self):
            return [{"symbol": "QQQM", "qty": "1", "unrealized_pl": "0"}]
    api = Holding()
    R.phase_open(api, dry=True)
    out = capsys.readouterr().out
    assert "DRY RUN, not sent" in out and '"opg"' in out and api.sent == [] and not j.exists()
    # a dry run inside the window after the real one still shows the decision (and still sends nothing)
    _at(monkeypatch, "2026-12-23", "15:40")
    real = Live()
    R.phase_close(real, dry=False)
    before = j.read_text()
    R.phase_close(real, dry=True)
    assert "DRY RUN, not sent" in capsys.readouterr().out and len(real.sent) == 2 and j.read_text() == before


def test_a_second_run_inside_the_window_does_not_place_again(monkeypatch, tmp_path):
    for api in (Live(), Paper()):                                  # the fake never reports open orders or positions:
        j = _state(monkeypatch, tmp_path / ("live" if api.live else "paper"))   # only the journal can stop the second run
        _at(monkeypatch, "2026-12-23", "15:40")
        R.phase_close(api, dry=False)
        n, before = len(api.sent), j.read_text()
        assert n > 0
        _at(monkeypatch, "2026-12-23", "15:44")
        R.phase_close(api, dry=False)
        assert len(api.sent) == n and j.read_text() == before


def test_the_journal_read_survives_a_damaged_line_but_not_an_unreadable_journal(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "15:40")
    api = Live()
    R.phase_close(api, dry=False)
    with j.open("ab") as f:                                        # a torn write after a crash: bytes that are not UTF-8, not JSON
        f.write(b'{"kind": "order.se\xff\xfe\n')
    R.phase_close(api, dry=False)                                  # today's decision is still found: nothing placed again
    assert len(api.sent) == 2
    rows = [json.loads(line) for line in j.read_text(errors="replace").splitlines() if line.startswith('{"ts"')]
    assert [r["close_time"] for r in rows if r["kind"] == "close.decision"] == ["16:00:00"]      # the close the window was measured from
    j.unlink()
    j.mkdir()                                                      # exists and cannot be read: the phase stops, it does not guess
    with pytest.raises(OSError):
        R.phase_close(api, dry=False)
    assert len(api.sent) == 2


def test_a_run_that_refused_is_not_a_decision_and_the_window_can_still_be_used(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "15:35")

    class Busy(Live):
        def orders(self, status="all", after=None, limit=500):
            return [{"client_order_id": "m-cls-QQQM-2026-12-23-zz"}] if status == "open" else []
    R.phase_close(Busy(), dry=False)
    assert _kinds(j)[-1] == "live.skipped"
    _at(monkeypatch, "2026-12-23", "15:45")
    api = Live()
    R.phase_close(api, dry=False)
    assert len(api.sent) == 2


# ---------------------------------------------------------------------------------------------- clock sanity --

def test_live_refuses_when_the_box_clock_disagrees_with_alpacas(monkeypatch, tmp_path, capsys):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "15:40")

    class Skewed(Live):
        skew_s = 45.0
    api = Skewed()
    R.phase_close(api, dry=False)
    assert api.sent == []
    rows = _rows(j)
    assert [r["kind"] for r in rows] == ["live.armed", "live.skipped"] and "clock" in rows[-1]["reason"] and rows[-1]["clock_skew_s"] == 45.0

    class Holding(Skewed):
        skew_s = -31.0

        def positions(self):
            return [{"symbol": "QQQM", "qty": "1", "unrealized_pl": "0"}]
    _at(monkeypatch, "2026-12-23", "08:30")
    api = Holding()
    R.phase_open(api, dry=False)                                   # the sale waits too: an 'opg' at the wrong time is rejected
    assert api.sent == [] and _rows(j)[-1]["kind"] == "live.skipped" and "clock" in _rows(j)[-1]["reason"]

    class Unreadable(Live):
        clock_error = "GET https://api.alpaca.markets/v2/clock -> 503"
    _at(monkeypatch, "2026-12-23", "15:40")
    api = Unreadable()
    R.phase_close(api, dry=False)
    assert api.sent == [] and "could not be read" in _rows(j)[-1]["reason"] and _rows(j)[-1]["clock_skew_s"] is None

    class NoClock(Paper):                                          # a client with no clock() at all: unverified, so refused
        live, read_only, base = True, False, A.LIVE

        def orders(self, status="all", after=None, limit=500):
            return []
    api = NoClock()
    R.phase_close(api, dry=False)
    assert api.sent == [] and _rows(j)[-1]["kind"] == "live.skipped"

    class Close(Live):
        skew_s = 29.0
    j2 = _state(monkeypatch, tmp_path / "b")
    api = Close()
    R.phase_close(api, dry=False)                                  # within 30 s: acts
    assert len(api.sent) == 2 and "live.skipped" not in _kinds(j2)
    capsys.readouterr()
    R.phase_close(Skewed(), dry=True)                              # a dry run says so and still shows the decision
    out = capsys.readouterr().out
    assert "DRY RUN note" in out and "45 s" in out and "DRY RUN, not sent" in out


def test_the_paper_arm_never_asks_for_the_clock(monkeypatch, tmp_path):
    _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "15:44")

    class NoClock(Paper):
        def clock(self):
            raise AssertionError("the clock check is for live order phases only")
    api = NoClock()
    R.phase_close(api, dry=False)
    assert api.sent


# ------------------------------------------------------------------------------------------- reconcile reach --

def _fill(cid, sym, side, px, at, status="filled"):
    return {"id": cid, "client_order_id": cid, "symbol": sym, "side": side, "qty": "1", "filled_qty": "1", "filled_avg_price": px,
            "time_in_force": "cls", "status": status, "filled_at": at, "submitted_at": at, "order_class": ""}


class Book(Live):
    """Closed orders filtered by 'after' the way /v2/orders does (exclusive, on the submission time)."""
    closed: list = []

    def orders(self, status="all", after=None, limit=500):
        if status == "open":
            return []
        at = lambda ts: dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))              # noqa: E731
        return [o for o in self.closed if after is None or at(o["submitted_at"]) > at(after)]


def test_reconcile_recovers_a_fill_from_ten_days_back(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-10", "16:20")
    monkeypatch.setattr(R, "journal_official_prints", lambda fills, prefix: 0)

    class Api(Book):
        closed = [_fill("m-cls-QQQM-2026-11-30-aaaaaa", "QQQM", "buy", "300.0", "2026-11-30T21:00:00Z"),      # 10 days back
                  _fill("m-opg-QQQM-2026-12-01-bbbbbb", "QQQM", "sell", "255.0", "2026-12-01T14:30:00Z"),
                  _fill("m-cls-QQQM-2026-11-20-cccccc", "QQQM", "buy", "290.0", "2026-11-20T21:00:00Z"),      # 20 days: out of reach
                  _fill("w-cls-IWM-2026-12-01-dddddd", "IWM", "buy", "200.0", "2026-12-01T21:00:00Z")]       # not this sleeve's
    R.phase_reconcile(Api())
    got = [r["client_order_id"] for r in _rows(j) if r["kind"] == "order.fill"]
    assert got == ["m-cls-QQQM-2026-11-30-aaaaaa", "m-opg-QQQM-2026-12-01-bbbbbb"]
    R.phase_reconcile(Api())                                       # the long reach is deduped by the journal
    assert len(_rows(j)) == 2
    # the loss guard reads the same reach: the -45 round trip above counts before any reconcile has journaled it
    assert R.realised_loss(tmp_path / "none.jsonl", Api()) == pytest.approx(-45.0)
    # the widened sleeves' reconcile reads 14 days too
    jw = _state(monkeypatch, tmp_path / "w", W)
    W.phase_reconcile(Api(), now=dt.datetime(2026, 12, 10, 16, 22, tzinfo=W.ET))
    assert [r["client_order_id"] for r in _rows(jw)] == ["w-cls-IWM-2026-12-01-dddddd"]


def test_prints_are_journaled_for_every_fill_day_and_a_hole_is_flagged_once(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-10", "16:20")
    days = ["2026-11-13", "2026-11-16", "2026-11-30", "2026-12-01", "2026-12-02", "2026-12-09"]     # fills journaled, no prints yet
    j.write_text("".join(json.dumps({"kind": "order.fill", **_fill(f"m-cls-QQQM-{d}-aaaaaa", "QQQM", "buy", "290.0", f"{d}T21:00:00Z")}) + "\n"
                         for d in days))
    fetched_today = [_fill("m-opg-SPYM-2026-12-10-bbbbbb", "SPYM", "sell", "92.0", "2026-12-10T14:30:00Z")]
    span = [(date(2026, 11, 16) + timedelta(days=i)).isoformat() for i in range(25)]                # the fetch starts one day too late
    by_day = {d: {"open": 289.0, "close": 290.0} for d in span if date.fromisoformat(d).weekday() < 5}
    asked = []

    def fetch(syms):
        asked.append(list(syms))
        return {"QQQM": dict(by_day), "SPYM": {"2026-12-09": {"open": 91.0, "close": 92.0}, "2026-12-10": {"open": 92.1, "close": 92.4}}}
    assert R.journal_official_prints(fetched_today, "m-", fetch) == 7            # five QQQM fill days in range, two SPYM days
    rows = _rows(j)
    prints = {(r["symbol"], r["day"]) for r in rows if r["kind"] == "print.official"}
    assert asked == [["QQQM", "SPYM"]]                             # QQQM has no fill in today's fetch: the journal's fills ask for it
    assert {d for s, d in prints if s == "QQQM"} == set(days[1:])  # every fill day returned, however old; no other day
    assert {d for s, d in prints if s == "SPYM"} == {"2026-12-09", "2026-12-10"}    # as before: the last days of a symbol filled today
    missing = [r for r in rows if r["kind"] == "print.official.missing"]
    assert [(r["symbol"], r["day"]) for r in missing] == [("QQQM", "2026-11-13")] and missing[0]["returned"] == ["2026-11-16", "2026-12-10"]
    n = len(rows)
    assert R.journal_official_prints(fetched_today, "m-", fetch) == 0 and len(_rows(j)) == n      # nothing twice, the flag included
    by_day["2026-11-13"] = {"open": 288.0, "close": 288.5}        # a later fetch does return the day: the print is journaled
    assert R.journal_official_prints([], "m-", fetch) == 1
    assert _rows(j)[-1]["kind"] == "print.official" and _rows(j)[-1]["day"] == "2026-11-13"
    calls = len(asked)
    assert R.journal_official_prints([], "m-", fetch) == 0 and len(asked) == calls                # nothing lacking: no fetch at all


def test_prints_fetch_reaches_back_to_the_oldest_fill_without_one_and_waits_for_todays_close(monkeypatch, tmp_path):
    from mandel.live import prints as P
    j = _state(monkeypatch, tmp_path)
    j.write_text(json.dumps({"kind": "order.fill", **_fill("m-cls-QQQM-2026-11-16-aaaaaa", "QQQM", "buy", "290.0", "2026-11-16T21:00:00Z")}) + "\n")
    asked = []

    def official(syms, days=10):
        asked.append((list(syms), days))
        return {"QQQM": {"2026-11-16": {"open": 1.0, "close": 2.0}, "2026-12-10": {"open": 3.0, "close": 3.5}}}
    monkeypatch.setattr(P, "official_prints", official)
    today_sale = [_fill("m-opg-QQQM-2026-12-10-bbbbbb", "QQQM", "sell", "291.0", "2026-12-10T14:30:00Z")]
    _at(monkeypatch, "2026-12-10", "12:00")                        # a manual reconcile at noon: today's "close" is the last trade
    assert R.journal_official_prints(today_sale, "m-") == 1
    assert asked == [(["QQQM"], 29)]                               # 24 calendar days back to 2026-11-16, and a margin
    assert [(r["day"], r["close"]) for r in _rows(j) if r["kind"] == "print.official"] == [("2026-11-16", 2.0)]
    _at(monkeypatch, "2026-12-10", "16:20")                        # the reconcile's own slot: today's bar is final
    assert R.journal_official_prints(today_sale, "m-") == 1
    assert [(r["day"], r["close"]) for r in _rows(j) if r["kind"] == "print.official"][-1] == ("2026-12-10", 3.5)
    assert not [r for r in _rows(j) if r["kind"] == "print.official.missing"]


# ------------------------------------------------------------------------- spreads that left during an outage --

ST = {"expiry": "2026-11-20", "short": "XSP261120P00729000", "long": "XSP261120P00726000", "credit": 0.22, "opened": "2026-10-20"}
ACTIVITIES = [
    {"id": "1", "activity_type": "FILL", "symbol": ST["short"], "side": "sell", "qty": "1", "price": "0.61", "transaction_time": "2026-10-20T19:27:03Z"},
    {"id": "2", "activity_type": "FILL", "symbol": ST["long"], "side": "buy", "qty": "1", "price": "0.39", "transaction_time": "2026-10-20T19:27:03Z"},
    {"id": "3", "activity_type": "FILL", "symbol": "QQQM", "side": "buy", "qty": "4", "price": "289.2", "transaction_time": "2026-10-22T19:44:01Z"},
    {"id": "4", "activity_type": "FILL", "symbol": ST["short"], "side": "sell", "qty": "1", "price": "0.50", "transaction_time": "2026-10-19T19:27:03Z"},
    {"id": "5", "activity_type": "OPEXP", "symbol": ST["short"], "qty": "1", "net_amount": "0", "date": "2026-11-20"},
    {"id": "6", "activity_type": "OPEXP", "symbol": ST["long"], "qty": "-1", "net_amount": "0", "date": "2026-11-20"},
    {"id": "7", "activity_type": "OPASN", "symbol": "XSP", "qty": "1", "net_amount": "-120.00", "per_share_amount": "1.2", "date": "2026-11-20"},
    {"id": "8", "activity_type": "DIV", "symbol": "XSP", "net_amount": "1.0", "date": "2026-11-20"},
]


class Gone(Paper):
    """The account after an outage: the legs are no longer held, the activities say what happened to them."""
    acts = ACTIVITIES
    acts_error = None
    open_order = None                                              # what /v2/orders:by_client_order_id answers; None = 404
    lookup_error = None                                            # (status, text): the lookup fails with another status

    def activities(self, after, until=None):
        self.activity_calls.append(after)
        if self.acts_error:
            raise RuntimeError(self.acts_error)
        return list(self.acts)

    def order_by_client_id(self, cid):
        self.lookups.append(cid)
        if self.lookup_error:
            raise A.ApiError(*self.lookup_error)
        if self.open_order is None:
            if any(o.get("client_order_id") == cid for o in self.sent):     # an order this broker accepted: a day limit that did not fill
                return {"status": "expired", "filled_qty": "0", "client_order_id": cid}
            raise A.ApiError(404, f"GET /v2/orders:by_client_order_id -> 404: {cid}")
        return dict(self.open_order, client_order_id=cid)


def _check_row(st=ST, day="2026-11-14"):
    return {"ts": f"{day}T20:27:00+00:00", "kind": "spread.check", "dry_run": False, "day": day, "state": st, "buyback_mid": 0.2, "exit": None}


def test_runner_journals_spread_gone_with_the_brokers_activities_when_a_held_spread_expired_in_an_outage(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-10", "15:25")
    (tmp_path / "spread.json").write_text(json.dumps(ST))
    j.write_text(json.dumps(_check_row()) + "\n")                 # the box saw the spread held before it went down

    class Api(Gone):                                               # its fill was never journaled; the broker's order record has it
        open_order = {"status": "filled", "filled_qty": "1"}
    api = Api()
    R.phase_options(api, dry=False)
    rows = _rows(j)
    assert [r["kind"] for r in rows][1:] == ["spread.gone", "spread.plan"] and api.sent == []
    gone = rows[1]
    assert gone["state"] == ST and gone["today"] == "2026-12-10" and gone["day"] == "2026-12-10" and gone["past_expiry"] is True
    assert gone["confirmed_by"] == "broker order" and gone["legs_held"] == {} and "error" not in gone   # a check row alone proves nothing
    assert api.activity_calls == ["2026-10-19"] and api.lookups == ["m-xsp-open-2026-10-20"]   # read from a day before the open, filtered here
    assert [(a["type"], a["symbol"]) for a in gone["activities"]] == [
        ("FILL", ST["short"]), ("FILL", ST["long"]), ("OPEXP", ST["short"]), ("OPEXP", ST["long"]), ("OPASN", "XSP")]
    assert gone["activities"][0] == {"type": "FILL", "symbol": ST["short"], "qty": "1", "price": "0.61", "net_amount": None,
                                     "date": "2026-10-20T19:27:03Z", "side": "sell"}
    assert gone["activities"][2] == {"type": "OPEXP", "symbol": ST["short"], "qty": "1", "price": None, "net_amount": "0", "date": "2026-11-20"}
    assert gone["activities"][4]["price"] == "1.2" and not any(k in gone for k in ("pnl", "pnl_usd"))   # the rows, never a P&L
    assert not (tmp_path / "spread.json").exists() and json.loads((tmp_path / "spread-gone-2026-12-10.json").read_text()) == ST
    assert not (tmp_path / "spread-unfilled-2026-12-10.json").exists()


def test_runner_spread_gone_by_a_journaled_fill_or_the_brokers_order_and_never_guesses_when_activities_fail(monkeypatch, tmp_path):
    # (a) the opening order's fill is in the journal; the activities read fails
    j = _state(monkeypatch, tmp_path / "a")
    _at(monkeypatch, "2026-12-10", "15:25")
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "spread.json").write_text(json.dumps(ST))
    j.write_text(json.dumps({"kind": "order.fill", "client_order_id": "m-xsp-open-2026-10-20", "symbol": "", "status": "filled",
                             "order_class": "mleg"}) + "\n")

    class Down(Gone):
        acts_error = "GET https://paper-api.alpaca.markets/v2/account/activities -> 503: " + "x" * 400
    R.phase_options(Down(), dry=False)
    gone = _rows(j)[1]
    assert gone["kind"] == "spread.gone" and gone["confirmed_by"] == "order.fill"
    assert gone["activities"] is None and "503" in gone["error"] and len(gone["error"]) <= 300
    assert (tmp_path / "a" / "spread-gone-2026-12-10.json").exists()
    # (b) nothing in the journal (the box died before that evening's reconcile): the broker's own order record decides
    j = _state(monkeypatch, tmp_path / "b")
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "spread.json").write_text(json.dumps(ST))

    class Filled(Gone):
        open_order = {"status": "filled", "filled_qty": "1"}

        def positions(self):
            return [{"symbol": ST["long"], "qty": "1"}]             # the short leg was assigned early, the long is still there
    api = Filled()
    R.phase_options(api, dry=False)
    gone = _rows(j)[0]
    assert gone["kind"] == "spread.gone" and gone["confirmed_by"] == "broker order" and api.lookups == ["m-xsp-open-2026-10-20"]
    assert gone["legs_held"] == {ST["long"]: "1"} and len(gone["activities"]) == 5
    # (c) a check row for the same short leg of an EARLIER spread (another open date) confirms nothing about this one
    j = _state(monkeypatch, tmp_path / "c")
    (tmp_path / "c").mkdir()
    (tmp_path / "c" / "spread.json").write_text(json.dumps(ST))
    j.write_text(json.dumps(_check_row(dict(ST, opened="2026-10-13"), "2026-10-14")) + "\n")

    class Expired(Gone):
        open_order = {"status": "expired", "filled_qty": "0"}
    R.phase_options(Expired(), dry=False)
    assert _kinds(j)[1:] == ["spread.unfilled", "spread.plan"] and (tmp_path / "c" / "spread-unfilled-2026-12-10.json").exists()


def test_runner_keeps_spread_unfilled_for_a_spread_never_held_and_manages_one_that_is(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-10-21", "15:25")
    st = dict(ST, opened="2026-10-20")
    (tmp_path / "spread.json").write_text(json.dumps(st))
    j.write_text(json.dumps({"kind": "order.fill", "client_order_id": "m-xsp-open-2026-10-20", "symbol": "", "status": "expired",
                             "order_class": "mleg"}) + "\n")
    api = Gone()                                                   # the broker lookup fails too: no evidence it was held
    R.phase_options(api, dry=False)
    rows = _rows(j)
    assert [r["kind"] for r in rows][1:] == ["spread.unfilled", "spread.plan"] and rows[1] == dict(rows[1], day="2026-10-21", state=st)
    assert api.activity_calls == [] and (tmp_path / "spread-unfilled-2026-10-21.json").exists()
    assert not (tmp_path / "spread-gone-2026-10-21.json").exists()
    # held: checked, kept, and the second run that day changes nothing
    j2 = _state(monkeypatch, tmp_path / "held")
    (tmp_path / "held").mkdir()
    (tmp_path / "held" / "spread.json").write_text(json.dumps(st))

    class Held(Gone):
        def positions(self):
            return [{"symbol": st["short"], "qty": "-1"}, {"symbol": st["long"], "qty": "1"}]

        def option_snapshots(self, syms):
            return {st["short"]: {"latestQuote": {"bp": 0.5, "ap": 0.6}}, st["long"]: {"latestQuote": {"bp": 0.3, "ap": 0.4}}}
    api = Held()
    R.phase_options(api, dry=False)                                # buy-back 0.20 > 50% of the 0.22 credit: keep
    assert _kinds(j2) == ["spread.check"] and (tmp_path / "held" / "spread.json").exists() and api.sent == []
    R.phase_options(api, dry=False)
    assert _kinds(j2) == ["spread.check"]


def test_wide_journals_spread_gone_for_a_held_spread_and_unfilled_for_one_never_held(monkeypatch, tmp_path):
    jw = _state(monkeypatch, tmp_path, W)
    gld = {"expiry": "2026-11-20", "short": "GLD261120P00380000", "long": "GLD261120P00375000", "credit": 0.8, "opened": "2026-10-20"}
    tlt = {"expiry": "2026-11-20", "short": "TLT261120P00085000", "long": "TLT261120P00083000", "credit": 0.3, "opened": "2026-11-13"}
    (tmp_path / "spread-GLD.json").write_text(json.dumps(gld))
    (tmp_path / "spread-TLT.json").write_text(json.dumps(tlt))
    jw.write_text("".join(json.dumps(r) + "\n" for r in [
        {"kind": "order.fill", "client_order_id": "w-GLD-open-2026-10-20", "status": "filled", "order_class": "mleg"},
        {"kind": "order.fill", "client_order_id": "w-TLT-open-2026-11-13", "status": "expired", "order_class": "mleg"}]))

    class Api(Gone):
        acts = [{"id": "1", "activity_type": "OPASN", "symbol": gld["short"], "qty": "1", "net_amount": "0", "date": "2026-11-20"},
                {"id": "2", "activity_type": "OPEXP", "symbol": gld["long"], "qty": "-1", "net_amount": "0", "date": "2026-11-20"},
                {"id": "3", "activity_type": "OPEXP", "symbol": tlt["short"], "qty": "1", "net_amount": "0", "date": "2026-11-20"}]

        def stock_snapshots(self, syms):
            return {s: {"latestTrade": {"p": 100.0}} for s in syms}
    api = Api()
    W.phase_options(api, dry=False, now=dt.datetime(2026, 12, 10, 15, 27, tzinfo=W.ET))
    rows = _rows(jw)[2:]
    assert [(r["kind"], r.get("underlying")) for r in rows] == [
        ("spread.gone", "GLD"), ("spread.plan", "GLD"), ("spread.unfilled", "TLT"), ("spread.plan", "TLT"), ("spread.plan", "USO")]
    gone = rows[0]
    assert gone["state"] == gld and gone["today"] == "2026-12-10" and gone["past_expiry"] is True and gone["confirmed_by"] == "order.fill"
    assert [(a["type"], a["symbol"]) for a in gone["activities"]] == [("OPASN", gld["short"]), ("OPEXP", gld["long"])]
    assert api.activity_calls == ["2026-10-19"] and api.sent == []
    assert (tmp_path / "spread-GLD-gone-2026-12-10.json").exists() and (tmp_path / "spread-TLT-unfilled-2026-12-10.json").exists()
    assert not (tmp_path / "spread-GLD.json").exists() and not (tmp_path / "spread-TLT.json").exists()
    # the activities read failing is journaled, not guessed around
    (tmp_path / "spread-GLD.json").write_text(json.dumps(gld))

    class Down(Api):
        acts_error = "activities -> 500"
    W.phase_options(Down(), dry=False, now=dt.datetime(2026, 12, 11, 15, 27, tzinfo=W.ET))
    last = [r for r in _rows(jw) if r["kind"] == "spread.gone"][-1]
    assert last["activities"] is None and "500" in last["error"] and (tmp_path / "spread-GLD-gone-2026-12-11.json").exists()


# --------------------------------------------------------------------------------------------- failed phases --

def test_an_order_phase_that_dies_journals_phase_failed_and_exits_non_zero(monkeypatch, tmp_path, capsys):
    _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "15:44")

    class Broken(Paper):
        def calendar(self, start, end):
            raise RuntimeError("GET https://paper-api.alpaca.markets/v2/calendar -> 503: " + "x" * 400)

        def orders(self, status="all", after=None, limit=500):
            raise RuntimeError("GET https://paper-api.alpaca.markets/v2/orders -> 503")
    monkeypatch.setattr(A, "Alpaca", lambda **kw: Broken())
    j = tmp_path / "journal.jsonl"                                 # main() points the journal at <state>/journal.jsonl
    for n, phase in enumerate(("close", "open", "options"), 1):
        assert R.main([phase]) == 1                                # systemd marks the unit failed
        rows = _rows(j)
        assert len(rows) == n and rows[-1]["kind"] == "phase.failed" and rows[-1]["phase"] == phase
        assert rows[-1]["error"].startswith("RuntimeError: GET https://paper-api") and len(rows[-1]["error"]) == 300
    assert "Traceback" in capsys.readouterr().err
    with pytest.raises(RuntimeError):                              # not an order phase: fails as before, no such row
        R.main(["reconcile"])
    assert len(_rows(j)) == 3
    (tmp_path / "KILL").write_text("stop")                         # a KILL is the user's stop, not a failure
    with pytest.raises(SystemExit):
        R.main(["close"])
    assert len(_rows(j)) == 3


def test_a_missing_close_time_through_main_is_a_failed_phase_and_a_good_run_returns_zero(monkeypatch, tmp_path):
    _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "15:44")

    class NoClose(Paper):
        def calendar(self, start, end):
            return [{"date": c["date"]} for c in _cal(start, end)]
    api = NoClose()
    monkeypatch.setattr(A, "Alpaca", lambda **kw: api)
    assert R.main(["close"]) == 1 and api.sent == []
    j = tmp_path / "journal.jsonl"
    assert _kinds(j) == ["phase.failed"] and "no close time" in _rows(j)[0]["error"]
    good = Paper()
    monkeypatch.setattr(A, "Alpaca", lambda **kw: good)
    assert R.main(["close"]) == 0 and good.sent and "close.decision" in _kinds(j)


# =================================================================== the review of 2026-12-10, second pass ==
# Each test below is a defect three reviewers reproduced on the first pass of the fixes above.

class Holding(Live):
    """The live account with sleeve shares in it; ``found`` is what /v2/orders:by_client_order_id knows (None: 404)."""
    held = {"QQQM": 1}
    found: dict = {}
    lookup_error = None

    def __init__(self):
        super().__init__()
        self.held, self.found = dict(type(self).held), dict(type(self).found)

    def positions(self):
        return [{"symbol": s, "qty": str(q), "unrealized_pl": "0"} for s, q in self.held.items()]

    def order_by_client_id(self, cid):
        self.lookups.append(cid)
        if self.lookup_error:
            raise A.ApiError(*self.lookup_error)
        if cid not in self.found:
            raise A.ApiError(404, f"GET {A.LIVE}/v2/orders:by_client_order_id -> 404: order not found")
        return dict(self.found[cid], client_order_id=cid)


class FailsOnce(Holding):
    """POST /v2/orders fails ``failures`` times (an HTTP 500, a reset connection), then works."""
    failures = 1

    def submit(self, o):
        if self.failures > 0:
            self.failures -= 1
            raise RuntimeError(f"POST {A.LIVE}/v2/orders -> 500: internal server error")
        return super().submit(o)


# ------------------------------------------------------------------------ the loss halt and outage trips --

def test_the_live_close_halts_on_a_loss_realised_by_a_trip_the_tracker_books_apart(monkeypatch, tmp_path):
    """One QQQM bought at Monday's close at 300; Tuesday's opening sale never went out; sold at Wednesday's open at 245.
    The tracker books that as an outage trip and leaves it out of pnl_usd, which is what the guard used to read: armed
    row 'realised 0.0', no HALT, two more buys after a realised loss of 55 against the 40 cap."""
    j = _state(monkeypatch, tmp_path)
    j.write_text("".join(json.dumps(r) + "\n" for r in [
        {"kind": "order.fill", **_fill("m-cls-QQQM-2026-12-14-aaaaaa", "QQQM", "buy", "300.0", "2026-12-14T21:00:00Z")},
        {"kind": "order.fill", **_fill("m-opg-QQQM-2026-12-16-bbbbbb", "QQQM", "sell", "245.0", "2026-12-16T14:30:00Z")}]))
    _at(monkeypatch, "2026-12-16", "15:40")
    api = Live()
    R.phase_close(api, dry=False)
    rows = _rows(j)[2:]
    assert [r["kind"] for r in rows] == ["live.halted", "live.armed", "close.decision"]
    assert rows[0]["realised_pnl_usd"] == -55.0 and rows[1]["realised_pnl_usd"] == -55.0 and rows[1]["halted"] is True
    assert (tmp_path / "HALT").exists() and api.sent == []          # no buy after the cap; nothing is held, so nothing to sell
    assert set(rows[2]["skipped"]) == {"QQQM", "SPYM"}
    (tmp_path / "HALT").unlink()                                   # the user lifts the halt: the loss still counts, it halts again
    _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-17", "15:40")
    R.phase_close(api, dry=False)
    assert (tmp_path / "HALT").exists() and api.sent == []


# ----------------------------------------------------------------------- a sale that did not reach the broker --

def test_an_opening_sale_whose_submit_failed_is_sent_again_by_the_next_slot_and_only_once(monkeypatch, tmp_path, capsys):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "08:30")
    api = FailsOnce()
    R.phase_open(api, dry=False)
    assert api.sent == [] and _kinds(j) == ["live.armed", "open.decision", "order.rejected"]
    order = _rows(j)[1]["orders"][0]
    _at(monkeypatch, "2026-12-23", "08:50")                        # the retry slot used to print 'already decided' and stop
    R.phase_open(api, dry=False)
    assert api.sent == [order] and api.lookups == [order["client_order_id"]]   # the SAME order, after the broker said it has none
    assert _kinds(j)[3:] == ["live.armed", "order.sent"] and _rows(j)[-1]["retry"] is True
    before = j.read_text()
    _at(monkeypatch, "2026-12-23", "09:10")
    R.phase_open(api, dry=False)
    assert api.sent == [order] and j.read_text() == before and "already decided" in capsys.readouterr().out


def test_a_sale_that_reached_the_broker_although_the_submit_raised_is_not_sent_again(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "08:30")

    class TimedOut(Holding):
        def submit(self, o):                                       # the POST landed; the answer never came back
            self.found[o["client_order_id"]] = {"id": "abc", "status": "accepted"}
            raise RuntimeError("ReadTimeout: timed out")
    api = TimedOut()
    R.phase_open(api, dry=False)
    cid = _rows(j)[1]["orders"][0]["client_order_id"]
    _at(monkeypatch, "2026-12-23", "08:50")
    R.phase_open(api, dry=False)
    assert api.sent == [] and _kinds(j)[3:] == ["order.found"]     # one row, no arming row: nothing was about to be placed
    assert _rows(j)[-1]["order"]["client_order_id"] == cid and _rows(j)[-1]["status"] == "accepted"
    before = j.read_text()
    _at(monkeypatch, "2026-12-23", "09:10")
    R.phase_open(api, dry=False)
    assert api.sent == [] and j.read_text() == before


def test_a_sale_decided_by_a_run_that_died_before_the_submit_is_sent_by_the_next_slot(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-23", "08:30")

    def killed(api, order, dry, retry=False):
        raise KeyboardInterrupt
    real_send = R._send
    monkeypatch.setattr(R, "_send", killed)
    api = Holding()
    with pytest.raises(KeyboardInterrupt):
        R.phase_open(api, dry=False)
    assert _kinds(j) == ["live.armed", "open.decision"] and api.sent == []
    monkeypatch.setattr(R, "_send", real_send)
    _at(monkeypatch, "2026-12-23", "09:10")
    R.phase_open(api, dry=False)
    assert [(o["symbol"], o["side"], o["time_in_force"]) for o in api.sent] == [("QQQM", "sell", "opg")]
    assert api.sent[0] == _rows(j)[1]["orders"][0]


def test_a_closing_sale_is_sent_again_and_a_buy_that_failed_never_is(monkeypatch, tmp_path):
    """15:40, one SPYM held that the rule sells tonight (IBS high, outside the turn of the month) and the nightly QQQM
    buy: both submits fail. 15:45 sends the sale again and leaves the buy alone: a sale of held shares cannot double,
    a buy could."""
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-10", "15:40")

    class Api(FailsOnce):
        held = {"SPYM": 1}
        failures = 2

        def stock_snapshots(self, syms):                           # IBS 0.9: the SPYM rule is flat tonight
            return {s: {"dailyBar": {"h": 93.0, "l": 92.0}, "latestTrade": {"p": 92.9 if s == "SPYM" else 250.0}} for s in syms}
    api = Api()
    R.phase_close(api, dry=False)
    dec = _rows(j)[1]
    assert [(o["symbol"], o["side"]) for o in dec["orders"]] == [("QQQM", "buy"), ("SPYM", "sell")]
    assert _kinds(j) == ["live.armed", "close.decision", "order.rejected", "order.rejected"] and api.sent == []
    _at(monkeypatch, "2026-12-10", "15:45")
    R.phase_close(api, dry=False)
    assert api.sent == [dec["orders"][1]] and api.lookups == [dec["orders"][1]["client_order_id"]]
    assert _kinds(j)[4:] == ["live.armed", "order.sent"]
    assert len([r for r in _rows(j) if r["kind"] == "close.decision"]) == 1


def test_the_nightly_buy_resting_for_the_auction_does_not_block_the_sale_that_failed_beside_it(monkeypatch, tmp_path):
    """The likely shape of a failed closing sale: the QQQM buy went through and rests until the auction, the SPYM sale got
    the HTTP 500. 'No order while a sleeve order is open' would then refuse the one resend that matters."""
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-10", "15:40")

    class Api(Holding):
        held = {"SPYM": 1}
        fail_sells = 1

        def stock_snapshots(self, syms):                           # IBS 0.9: the SPYM rule is flat tonight
            return {s: {"dailyBar": {"h": 93.0, "l": 92.0}, "latestTrade": {"p": 92.9 if s == "SPYM" else 250.0}} for s in syms}

        def submit(self, o):
            if o["side"] == "sell" and self.fail_sells > 0:
                self.fail_sells -= 1
                raise RuntimeError(f"POST {A.LIVE}/v2/orders -> 500: internal server error")
            return super().submit(o)

        def orders(self, status="all", after=None, limit=500):     # what was sent rests at the broker until the auction
            return [{"client_order_id": o["client_order_id"]} for o in self.sent] if status == "open" else []
    api = Api()
    R.phase_close(api, dry=False)
    assert [(o["symbol"], o["side"]) for o in api.sent] == [("QQQM", "buy")] and _kinds(j)[-2:] == ["order.sent", "order.rejected"]
    _at(monkeypatch, "2026-12-10", "15:45")
    R.phase_close(api, dry=False)
    assert [(o["symbol"], o["side"]) for o in api.sent] == [("QQQM", "buy"), ("SPYM", "sell")]
    assert _kinds(j)[-2:] == ["live.armed", "order.sent"] and "live.skipped" not in _kinds(j)
    # an open order on the SAME symbol does stop it (the first submit landed after all and the lookup has not caught up)
    j2 = _state(monkeypatch, tmp_path / "b")
    _at(monkeypatch, "2026-12-23", "08:30")
    api = FailsOnce()
    R.phase_open(api, dry=False)
    cid = _rows(j2)[1]["orders"][0]["client_order_id"]
    api.orders = lambda status="all", after=None, limit=500: [{"client_order_id": cid}] if status == "open" else []
    _at(monkeypatch, "2026-12-23", "08:50")
    R.phase_open(api, dry=False)
    assert api.sent == [] and _kinds(j2)[-1] == "live.skipped" and "on QQQM" in _rows(j2)[-1]["reason"]


def test_the_resend_is_refused_when_the_broker_cannot_be_asked_the_share_is_gone_or_the_window_has_shut(monkeypatch, tmp_path):
    # (a) the lookup fails with a 503: nothing is sent on a guess, the phase fails loudly
    j = _state(monkeypatch, tmp_path / "a")
    _at(monkeypatch, "2026-12-23", "08:30")
    api = FailsOnce()
    R.phase_open(api, dry=False)
    api.lookup_error = (503, f"GET {A.LIVE}/v2/orders:by_client_order_id -> 503: unavailable")
    _at(monkeypatch, "2026-12-23", "08:50")
    monkeypatch.setattr(A, "Alpaca", lambda **kw: api)
    monkeypatch.setattr(R, "configure", lambda live: None)         # keep the state this test set up
    assert R.main(["open", "--live"]) == 1
    assert api.sent == [] and _kinds(j)[-1] == "phase.failed" and "503" in _rows(j)[-1]["error"]
    # (b) the account no longer holds the share (sold by hand since): one row, nothing sent, and the next run is quiet
    j = _state(monkeypatch, tmp_path / "b")
    _at(monkeypatch, "2026-12-23", "08:30")
    api = FailsOnce()
    R.phase_open(api, dry=False)
    api.held = {}
    _at(monkeypatch, "2026-12-23", "08:50")
    R.phase_open(api, dry=False)
    assert api.sent == [] and _kinds(j)[3:] == ["live.armed", "order.unsent"] and "holds 0 QQQM" in _rows(j)[-1]["reason"]
    before = j.read_text()
    R.phase_open(api, dry=False)
    assert j.read_text() == before
    # (c) 09:28 and later: an 'opg' order would be rejected, so nothing is sent and nothing more is journaled
    j = _state(monkeypatch, tmp_path / "c")
    _at(monkeypatch, "2026-12-23", "08:30")
    api = FailsOnce()
    R.phase_open(api, dry=False)
    before = j.read_text()
    _at(monkeypatch, "2026-12-23", "09:28")
    R.phase_open(api, dry=False)
    assert api.sent == [] and api.lookups == [] and j.read_text() == before
    # (d) the clock check still stands before a resend
    j = _state(monkeypatch, tmp_path / "d")
    _at(monkeypatch, "2026-12-23", "08:30")
    api = FailsOnce()
    R.phase_open(api, dry=False)
    api.skew_s = 50.0
    _at(monkeypatch, "2026-12-23", "08:50")
    R.phase_open(api, dry=False)
    assert api.sent == [] and _kinds(j)[-1] == "live.skipped" and "clock" in _rows(j)[-1]["reason"]
    # (e) the paper arm has one slot per phase and never resends
    j = _state(monkeypatch, tmp_path / "e")
    _at(monkeypatch, "2026-12-23", "08:30")

    class PaperFails(Paper):
        def positions(self):
            return [{"symbol": "QQQM", "qty": "4"}]

        def submit(self, o):
            raise RuntimeError("POST -> 500")
    api = PaperFails()
    R.phase_open(api, dry=False)
    before = j.read_text()
    R.phase_open(api, dry=False)
    assert j.read_text() == before and _kinds(j) == ["open.decision", "order.rejected"]


def test_order_or_none_reads_only_a_404_as_no_such_order():
    def handler(req):
        return httpx.Response(int(req.url.params["client_order_id"]), json={"code": 40410000, "message": "order not found"})
    api = _client(handler)
    assert A.order_or_none(api, "404") is None
    for status in ("401", "422", "429", "500", "503"):
        with pytest.raises(A.ApiError) as e:
            A.order_or_none(api, status)
        assert e.value.status == int(status) and str(e.value).startswith(f"GET {A.PAPER}/v2/orders:by_client_order_id -> {status}: ")

    class Down:
        def order_by_client_id(self, cid):
            raise httpx.ConnectTimeout("timed out")
    with pytest.raises(httpx.ConnectTimeout):                      # "could not ask" is never "no such order"
        A.order_or_none(Down(), "x")


# --------------------------------------------------------------------------- an answer that is not a calendar --

NOT_A_CALENDAR = {"an empty list": lambda start, end: [], "an empty body": lambda start, end: None,
                  "rows without a date": lambda start, end: [{"open": "09:30", "close": "16:00"} for _ in _cal(start, end)],
                  "a date in another format": lambda start, end: [{**c, "date": c["date"].replace("-", "/")} for c in _cal(start, end)],
                  "nothing after today": lambda start, end: [c for c in _cal(start, end) if c["date"] < "2026-12-23"],
                  "nothing before today": lambda start, end: [c for c in _cal(start, end) if c["date"] > "2026-12-23"]}


@pytest.mark.parametrize("body", list(NOT_A_CALENDAR))
def test_a_calendar_answer_that_is_not_a_calendar_fails_the_phase_instead_of_reading_as_a_holiday(monkeypatch, tmp_path, capsys, body):
    """/v2/calendar answering 200 with an empty list read as 'today is not a session': both live phases printed that,
    exited 0 and journaled nothing while the QQQM share went unsold, for as long as the fault lasted."""
    class Api(Holding):
        def calendar(self, start, end):
            return NOT_A_CALENDAR[body](start, end)
    api = Api()
    monkeypatch.setattr(A, "Alpaca", lambda **kw: api)
    for n, (phase, hhmm) in enumerate((("open", "08:30"), ("close", "15:40")), 1):
        _state(monkeypatch, tmp_path)
        _at(monkeypatch, "2026-12-23", hhmm)
        assert R.main([phase]) == 1 and api.sent == []
        rows = _rows(tmp_path / "journal.jsonl")
        assert len(rows) == n and rows[-1]["kind"] == "phase.failed" and rows[-1]["phase"] == phase and "/v2/calendar" in rows[-1]["error"]
    assert "not a session" not in capsys.readouterr().out
    wapi = type("WideApi", (Paper,), {"calendar": lambda self, start, end: NOT_A_CALENDAR[body](start, end)})()
    jw = _state(monkeypatch, tmp_path / "w", W)
    for phase in (W.phase_close, W.phase_options):                 # the widened sleeves read the calendar the same way
        with pytest.raises(RuntimeError, match="/v2/calendar"):
            phase(wapi, dry=False, now=dt.datetime(2026, 12, 23, 15, 27, tzinfo=W.ET))
    assert wapi.sent == [] and not jw.exists()


def test_a_real_holiday_is_still_just_not_a_session(monkeypatch, tmp_path, capsys):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-25", "08:30")                        # sessions on both sides, none today
    api = Holding()
    R.phase_open(api, dry=False)
    R.phase_close(api, dry=False)
    assert api.sent == [] and not j.exists() and "not a" in capsys.readouterr().out
    assert A.sessions_around(_cal("2026-12-20", "2026-12-30"), date(2026, 12, 25))[date(2026, 12, 24)] == dt.time(13, 0)


# ------------------------------------------------------------------ a spread's closing order that did not fill --

XSP = {"expiry": "2026-12-18", "short": "XSP261218P00716000", "long": "XSP261218P00713000", "credit": 0.32, "opened": "2026-11-03"}
OPEN_FILL = {"kind": "order.fill", "client_order_id": "m-xsp-open-2026-11-03", "symbol": "", "status": "filled", "filled_qty": "1",
             "order_class": "mleg"}


class Spread(Gone):
    """The paper account holding (or no longer holding) the XSP spread; ``orders_known`` is the broker's order record."""
    legs = True
    orders_known: dict = {}

    def positions(self):
        return [{"symbol": XSP["short"], "qty": "-1"}, {"symbol": XSP["long"], "qty": "1"}] if self.legs else []

    def option_snapshots(self, syms):
        return {XSP["short"]: {"latestQuote": {"bp": 0.10, "ap": 0.14}}, XSP["long"]: {"latestQuote": {"bp": 0.04, "ap": 0.06}}}

    def order_by_client_id(self, cid):
        self.lookups.append(cid)
        if cid not in self.orders_known:
            if any(o.get("client_order_id") == cid for o in self.sent):     # an order this broker accepted: a day limit that did not fill
                return {"status": "expired", "filled_qty": "0", "client_order_id": cid}
            raise A.ApiError(404, f"GET /v2/orders:by_client_order_id -> 404: {cid}")
        return dict(self.orders_known[cid], client_order_id=cid)


def test_runner_keeps_the_spread_state_until_a_closing_order_fills_and_sends_it_again_while_held(monkeypatch, tmp_path):
    """Both closing orders in the real record expired unfilled (USO 2026-10-30, GLD 2026-11-05). The state file was
    renamed 'closed' when the order was SENT, so the spread stayed in the account with no state naming it, a second one
    was planned beside it, and its expiry would have been journaled nowhere."""
    j = _state(monkeypatch, tmp_path)
    (tmp_path / "spread.json").write_text(json.dumps(XSP))
    j.write_text(json.dumps(OPEN_FILL) + "\n")
    api = Spread()
    _at(monkeypatch, "2026-12-14", "15:25")                        # 4 days to expiry: the exit rule fires
    R.phase_options(api, dry=False)
    assert _kinds(j)[1:] == ["spread.check", "order.sent"] and api.sent[0]["client_order_id"] == "m-xsp-close-2026-12-14"
    st = json.loads((tmp_path / "spread.json").read_text())        # still the open spread, and it names the closing order
    assert st == {**XSP, "closing": ["m-xsp-close-2026-12-14"]} and not list(tmp_path.glob("spread-closed-*"))
    _at(monkeypatch, "2026-12-15", "15:25")                        # that order expired: the legs are still there
    R.phase_options(api, dry=False)
    assert [o["client_order_id"] for o in api.sent] == ["m-xsp-close-2026-12-14", "m-xsp-close-2026-12-15"]
    assert json.loads((tmp_path / "spread.json").read_text())["closing"] == ["m-xsp-close-2026-12-14", "m-xsp-close-2026-12-15"]
    assert "spread.plan" not in _kinds(j)                          # nothing is planned beside a spread that is still held
    api.legs = False                                               # the second closing order filled
    api.orders_known = {"m-xsp-close-2026-12-15": {"status": "filled", "filled_qty": "1"}, "m-xsp-close-2026-12-14": {"status": "expired", "filled_qty": "0"}}
    _at(monkeypatch, "2026-12-16", "15:25")
    R.phase_options(api, dry=False)
    rows = _rows(j)
    closed = next(r for r in rows if r["kind"] == "spread.closed")
    assert closed["closing_order"] == "m-xsp-close-2026-12-15" and closed["confirmed_by"] == "broker order" and closed["state"]["short"] == XSP["short"]
    assert [r["kind"] for r in rows][-2:] == ["spread.closed", "spread.plan"] and "spread.gone" not in _kinds(j)
    assert not (tmp_path / "spread.json").exists() and (tmp_path / "spread-closed-2026-12-16.json").exists()
    from mandel.live import tracker as T
    p = T.spread_progress(rows)                                    # T-560's cycles: two closing orders SENT are not two cycles
    assert (p["n_now"], p["closing_sent"]) == (0, 2)
    rows.append({"kind": "order.fill", "client_order_id": "m-xsp-close-2026-12-15", "status": "filled", "filled_qty": "1"})
    rows.append({"kind": "order.fill", "client_order_id": "m-xsp-close-2026-12-14", "status": "expired", "filled_qty": "0"})
    # Once the reconcile has journaled the fill it is one closed spread. This one was opened 2026-11-03 and closed after
    # the outage, three weeks past its exit date: an OUTAGE trip, reported apart and not a cycle (ledger seq 6985).
    p = T.spread_progress(rows)
    assert p["n_now"] == 0 and p["outage_closed"] == ["m-xsp-close-2026-12-15"]
    later = {**XSP, "expiry": "2027-01-15", "short": "XSP270115P00700000", "long": "XSP270115P00697000", "opened": "2026-12-16"}
    rows += [{"kind": "spread.check", "day": "2027-01-04", "state": later, "exit": "x"},
             {"kind": "order.sent", "order": {"client_order_id": "m-xsp-close-2027-01-04", "legs": [{"symbol": later["short"], "side": "buy"}, {"symbol": later["long"], "side": "sell"}]}},
             {"kind": "order.fill", "client_order_id": "m-xsp-close-2027-01-04", "status": "filled", "filled_qty": "1"}]
    p = T.spread_progress(rows)                                    # a spread opened and closed after the outage is a cycle
    assert p["n_now"] == 1 and p["outage_closed"] == ["m-xsp-close-2026-12-15"]


def test_runner_records_a_spread_whose_closing_orders_all_expired_as_gone_at_expiry_not_as_nothing(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    (tmp_path / "spread.json").write_text(json.dumps(XSP))
    j.write_text(json.dumps(OPEN_FILL) + "\n")
    api = Spread()
    api.acts = [{"id": "1", "activity_type": "OPEXP", "symbol": XSP["short"], "qty": "1", "net_amount": "0", "date": "2026-12-18"}]
    _at(monkeypatch, "2026-12-14", "15:25")
    R.phase_options(api, dry=False)                                # closing order sent; it expires
    api.legs = False                                               # the box is down until after the expiry
    api.orders_known = {"m-xsp-close-2026-12-14": {"status": "expired", "filled_qty": "0"}}
    _at(monkeypatch, "2026-12-21", "15:25")
    R.phase_options(api, dry=False)
    gone = next(r for r in _rows(j) if r["kind"] == "spread.gone")
    assert gone["past_expiry"] is True and gone["confirmed_by"] == "order.fill" and gone["state"]["closing"] == ["m-xsp-close-2026-12-14"]
    assert [a["type"] for a in gone["activities"]] == ["OPEXP"] and "spread.closed" not in _kinds(j)
    assert (tmp_path / "spread-gone-2026-12-21.json").exists() and not (tmp_path / "spread.json").exists()


# -------------------------------------------------------- what the broker's order record can and cannot say --

def test_runner_does_not_record_a_held_spread_gone_on_one_positions_answer_without_it(monkeypatch, tmp_path):
    """XSP 716/713 is in spread.json, its opening order filled, its expiry (2026-12-18) has not passed and the broker's
    activities show no end. A positions answer without the leg is not an end: until 2026-12-15 it was journaled
    'spread.gone', the state set aside, and a new spread planned in the same run."""
    j = _state(monkeypatch, tmp_path)
    (tmp_path / "spread.json").write_text(json.dumps(XSP))
    j.write_text(json.dumps(OPEN_FILL) + "\n")
    api = Spread()
    api.legs, api.acts = False, []
    _at(monkeypatch, "2026-12-15", "15:25")
    R.phase_options(api, dry=False)
    rows = _rows(j)
    assert [r["kind"] for r in rows[1:]] == ["spread.unknown"] and "not recorded as gone" in rows[1]["error"] and rows[1]["state"] == XSP
    assert json.loads((tmp_path / "spread.json").read_text()) == XSP and api.sent == []
    api.acts_error = "503 unavailable"                             # activities that cannot be read change nothing
    R.phase_options(api, dry=False)
    assert _kinds(j)[1:] == ["spread.unknown"] * 2 and "could not be read" in _rows(j)[2]["error"]
    api.acts_error = None
    api.legs = True                                                # the next answer is whole: the spread is checked as held
    _at(monkeypatch, "2026-12-16", "15:25")
    R.phase_options(api, dry=False)
    assert _kinds(j)[3:] == ["spread.check", "order.sent"] and api.sent[0]["client_order_id"] == "m-xsp-close-2026-12-16"

    j2 = _state(monkeypatch, tmp_path / "b" if (tmp_path / "b").mkdir() is None else tmp_path)
    (tmp_path / "b" / "spread.json").write_text(json.dumps(XSP))
    j2.write_text(json.dumps(OPEN_FILL) + "\n")
    api = Spread()                                                 # the broker shows an assignment on the short leg: an end
    api.legs = False
    api.acts = [{"id": "9", "activity_type": "OPASN", "symbol": XSP["short"], "qty": "1", "net_amount": "-300.00", "date": "2026-12-14"}]
    _at(monkeypatch, "2026-12-15", "15:25")
    R.phase_options(api, dry=False)
    assert _kinds(j2)[1:] == ["spread.gone", "spread.plan"] and "OPASN" in _rows(j2)[1]["end_seen"]
    assert (tmp_path / "b" / "spread-gone-2026-12-15.json").exists()


def test_runner_sends_no_closing_order_without_a_quote_and_none_against_a_spread_already_closed(monkeypatch, tmp_path, capsys):
    j = _state(monkeypatch, tmp_path)
    (tmp_path / "spread.json").write_text(json.dumps(XSP))
    j.write_text(json.dumps(OPEN_FILL) + "\n")

    class NoQuote(Spread):
        def option_snapshots(self, syms):
            return {XSP["short"]: {"latestQuote": {"bp": 0.10, "ap": 0.14}}, XSP["long"]: {}}
    api = NoQuote()
    _at(monkeypatch, "2026-12-14", "15:25")                        # 4 days to expiry: the exit fires whatever the quotes say
    R.phase_options(api, dry=False)
    check = _rows(j)[1]
    assert _kinds(j)[1:] == ["spread.check"] and check["buyback_mid"] is None and "no quote" in check["no_order"] and "days to expiry" in check["exit"]
    assert api.sent == [] and json.loads((tmp_path / "spread.json").read_text()) == XSP          # until 2026-12-15: a 3.00 limit

    class Crossed(Spread):
        def option_snapshots(self, syms):
            return {XSP["short"]: {"latestQuote": {"bp": 0.01, "ap": 0.03}}, XSP["long"]: {"latestQuote": {"bp": 0.04, "ap": 0.06}}}
    api = Crossed()
    _at(monkeypatch, "2026-12-15", "15:25")
    R.phase_options(api, dry=False)
    assert api.sent[0]["limit_price"] == "0.00" and _rows(j)[2]["buyback_mid"] == -0.03       # never 0.03 as a debit

    # that order filled at the broker (the reconcile has not journaled it) and the account still lists both legs next day
    api = Spread()
    api.orders_known = {"m-xsp-close-2026-12-15": {"status": "filled", "filled_qty": "1"}}
    _at(monkeypatch, "2026-12-16", "15:25")
    R.phase_options(api, dry=False)
    rows = _rows(j)
    assert [r["kind"] for r in rows[4:]] == ["spread.closed", "spread.orphan"] and api.sent == []
    assert rows[4]["confirmed_by"] == "broker order" and rows[4]["legs_still_shown"] == {XSP["short"]: "-1", XSP["long"]: "1"}
    assert (tmp_path / "spread-closed-2026-12-16.json").exists() and not (tmp_path / "spread.json").exists()

    # the account check on the evening a closing order filled: a note, and the installer goes on (exit 0)
    (tmp_path / "v").mkdir()
    jv = _state(monkeypatch, tmp_path / "v")
    jv.write_text(json.dumps(OPEN_FILL) + "\n")
    (tmp_path / "v" / "spread.json").write_text(json.dumps({**XSP, "closing": ["m-xsp-close-2026-12-15"]}))

    class Evening(Spread):
        legs = False
        orders_known = {"m-xsp-close-2026-12-15": {"status": "filled", "filled_qty": "1"},
                        "m-xsp-open-2026-11-03": {"status": "filled", "filled_qty": "1"}}     # the order the check asks this account for

        def orders(self, status="all", after=None, limit=500):
            return []
    _at(monkeypatch, "2026-12-15", "18:00")
    bad, notes = R.account_report(Evening())
    assert bad == [] and len(notes) == 1 and "closing order m-xsp-close-2026-12-15 filled (broker order)" in notes[0]
    capsys.readouterr()
    assert R.phase_verify(Evening()) == 0
    out = capsys.readouterr().out
    assert "verify: note:" in out and "(1 note(s))" in out
    (tmp_path / "v" / "spread.json").write_text(json.dumps(XSP))  # no closing order of ours, the opening filled, the leg is not there
    bad, notes = R.account_report(Evening())
    assert len(bad) == 1 and "its opening order FILLED (order.fill)" in bad[0] and notes == [] and R.phase_verify(Evening()) == R.VERIFY_MISMATCH
    _at(monkeypatch, "2026-12-18", "18:00")                        # on its expiry day that is what expiry looks like
    bad, notes = R.account_report(Evening())
    assert bad == [] and len(notes) == 1 and "expires today" in notes[0]


# --------------------------------------------------------- the XSP closing price after the review of 2026-12-22 --

def _xsp_run(monkeypatch, tmp_path, day, short_q, long_q, name="x"):
    """One options run of the paper sleeve holding XSP 716/713 with these leg quotes: (broker, the check row, state dir)."""
    d = tmp_path / name
    d.mkdir()
    j = _state(monkeypatch, d)
    (d / "spread.json").write_text(json.dumps(XSP))
    j.write_text(json.dumps(OPEN_FILL) + "\n")

    class Quoted(Spread):
        def option_snapshots(self, syms):
            return {XSP["short"]: {"latestQuote": {"bp": short_q[0], "ap": short_q[1]}},
                    XSP["long"]: {"latestQuote": {"bp": long_q[0], "ap": long_q[1]}}}
    api = Quoted()
    _at(monkeypatch, day, "15:25")
    R.phase_options(api, dry=False)
    return api, _rows(j)[1], d


def test_runner_prices_the_xsp_closing_order_by_the_same_quote_test_as_the_wide_sleeve(monkeypatch, tmp_path):
    """Until 2026-12-22 the XSP caller stepped toward the quoted cost on any two positive asks, and when the legs failed
    even that it sent a mid computed from them: 0.05 for a spread quoted worthless, 3.00 (the full width) off a stub."""
    api, row, d = _xsp_run(monkeypatch, tmp_path, "2026-12-14", (0.10, 0.14), (0.04, 0.06))         # four days out
    assert [o["limit_price"] for o in api.sent] == ["0.10"]
    assert row["closing_limit"] == 0.10 and row["closing_price_rule"].startswith("quoted cost") and row["cap_binds"] is False
    assert row["quoted_cost"] == row["buyback_ask_side"] == row["uncapped_price"] == 0.10
    assert row["quotes"] == {"short": [0.10, 0.14], "long": [0.04, 0.06], "feed": "indicative"} and row["quoted_width"] == 0.06
    assert row["commit"] == R.COMMIT
    for n, (short_q, long_q, head) in enumerate((((0.0, 0.05), (0.0, 0.02), "0.05"), ((0.0, 4.80), (0.0, 0.05), "3.00"),
                                                  ((0.50, 0.30), (0.04, 0.06), "0.35"), ((1.00, 1.20), (0.0, 0.0), "1.10"))):
        api, row, d = _xsp_run(monkeypatch, tmp_path, "2026-12-14", short_q, long_q, f"bad{n}")
        assert api.sent == [], f"until this change a closing order went out at {head}"
        assert row["closing_limit"] is None and row["closing_price_rule"].startswith("none") and "no closing order is sent" in row["no_order"]
        assert row["quote_fault"] in row["no_order"] and row["quotes"] is None and row["buyback_ask_side"] is None
        assert json.loads((d / "spread.json").read_text()) == XSP                                  # no closing id for an order never sent
        assert _kinds(d / "j.jsonl")[1:] == ["spread.check"]                                       # still the day's decision


def test_runner_sends_no_xsp_closing_order_within_five_cents_of_the_width(monkeypatch, tmp_path):
    """XSP is cash settled and European: letting it settle can never cost more than the width, and nothing is delivered.
    On 2026-12-15 (716/713, three days out, both legs deep in the money) the rule of 2026-12-22 offered the full 3.00."""
    api, row, d = _xsp_run(monkeypatch, tmp_path, "2026-12-15", (25.60, 25.90), (22.85, 23.15))
    assert api.sent == [], "until this change the full width 3.00 was offered"
    assert "width 3" in row["no_order"] and "cash settlement" in row["no_order"] and row["closing_price_rule"].startswith("none")
    assert row["closing_limit"] is None and row["withheld_limit"] == 3.0 and row["cap_binds"] is True and row["uncapped_price"] == 3.05
    assert json.loads((d / "spread.json").read_text()) == XSP and _kinds(d / "j.jsonl")[1:] == ["spread.check"]
    # the legs as wide as they were quoted that day (3.5 and 3.6): no step, and the mid 2.75 goes out as it did before
    api, row, d = _xsp_run(monkeypatch, tmp_path, "2026-12-15", (24.0, 27.5), (21.2, 24.8), "wide")
    assert [o["limit_price"] for o in api.sent] == ["2.75"] and row["closing_price_rule"].startswith("mid")
    assert row["step_skipped"]["together"] == 7.1 and row["step_skipped"]["at_most"] == 0.75 and row["cap_binds"] is False
    assert json.loads((d / "spread.json").read_text())["closing"] == ["m-xsp-close-2026-12-15"]


def test_the_paper_reconcile_writes_a_missed_close_and_fails_the_unit_a_day_from_expiry(monkeypatch, tmp_path, capsys):
    """The closing orders of 2026-12-15 and 12-16 expired and the only trace was 'order.fill ... expired'. One row now
    says a spread due to be closed is still open, and with a day or less left the reconcile exits non-zero, after it has
    journaled the fills and the official prints."""
    j = _state(monkeypatch, tmp_path)
    cid = "m-xsp-close-2026-12-17"
    (tmp_path / "spread.json").write_text(json.dumps({**XSP, "closing": [cid]}))
    sent = {"ts": "2026-12-17T20:25:04+00:00", "kind": "order.sent", "dry_run": False,
            "order": {"client_order_id": cid, "limit_price": "2.75", "order_class": "mleg"}}
    j.write_text(json.dumps(OPEN_FILL) + "\n" + json.dumps(sent) + "\n")
    seen_at = []
    monkeypatch.setattr(R, "journal_official_prints", lambda fills, prefix: seen_at.append(_kinds(j)[2:]) or 0)

    class Evening(Spread):
        def orders(self, status="all", after=None, limit=500):
            return [{"client_order_id": cid, "symbol": "", "status": "expired", "filled_qty": "0", "order_class": "mleg"}] if status == "closed" else []
    api = Evening()
    _at(monkeypatch, "2026-12-17", "16:20")
    assert R.phase_reconcile(api) == R.CLOSE_MISSED_EXIT != 0
    rows = _rows(j)
    assert [r["kind"] for r in rows[2:]] == ["order.fill", "spread.close_missed"] and seen_at == [["order.fill"]]   # the prints came first
    missed = rows[-1]
    assert {k: missed[k] for k in ("underlying", "expiry", "short", "long", "days_to_expiry", "closing_id", "last_limit")} == {
        "underlying": "XSP", "expiry": "2026-12-18", "short": XSP["short"], "long": XSP["long"], "days_to_expiry": 1,
        "closing_id": cid, "last_limit": 2.75}
    assert "expired" in missed["reason"] and missed["commit"] == R.COMMIT and "still open" in capsys.readouterr().out
    assert R.phase_reconcile(api) == R.CLOSE_MISSED_EXIT and _kinds(j).count("spread.close_missed") == 1      # once per closing id
    monkeypatch.setattr(A, "Alpaca", lambda **kw: api)
    monkeypatch.setattr(R, "configure", lambda live: None)
    assert R.main(["reconcile"]) == R.CLOSE_MISSED_EXIT            # systemd marks the unit failed
    assert "spread.close_missed" not in R.DECISION_KINDS["options"]
    _at(monkeypatch, "2026-12-18", "10:00")                        # a reconcile on the expiry morning writes a row dated today
    assert R.phase_reconcile(api) == R.CLOSE_MISSED_EXIT and _kinds(j).count("spread.close_missed") == 1
    _at(monkeypatch, "2026-12-18", "15:25")                        # not a decision: the afternoon's options run still acts
    R.phase_options(api, dry=False)
    assert [o["client_order_id"] for o in api.sent] == ["m-xsp-close-2026-12-18"]

    # three days out the row is written and the unit stays green; the live arm (shares only) is never scanned
    (tmp_path / "far").mkdir()
    j2 = _state(monkeypatch, tmp_path / "far")
    (tmp_path / "far" / "spread.json").write_text(json.dumps({**XSP, "closing": ["m-xsp-close-2026-12-15"]}))
    j2.write_text(json.dumps(OPEN_FILL) + "\n" + json.dumps({**sent, "ts": "2026-12-15T20:25:04+00:00",
                                                             "order": {"client_order_id": "m-xsp-close-2026-12-15", "limit_price": "2.75"}}) + "\n")

    class Earlier(Spread):
        def orders(self, status="all", after=None, limit=500):
            return [{"client_order_id": "m-xsp-close-2026-12-15", "symbol": "", "status": "expired", "filled_qty": "0", "order_class": "mleg"}] if status == "closed" else []
    _at(monkeypatch, "2026-12-15", "16:20")
    assert R.phase_reconcile(Earlier()) == 0 and _rows(j2)[-1]["kind"] == "spread.close_missed" and _rows(j2)[-1]["days_to_expiry"] == 3
    live = type("LiveBook", (Earlier,), {"live": True})()
    _at(monkeypatch, "2026-12-17", "16:20")
    assert R.phase_reconcile(live) == 0


def test_runner_fails_the_options_phase_when_the_broker_cannot_be_asked_about_the_opening_order(monkeypatch, tmp_path):
    """A state file from the box's last afternoon: no fill row, no check row, so the broker's order record is the only
    evidence. A 503 on that lookup used to read as 'no such order': spread.unfilled, state renamed, a second spread
    planned in the same run."""
    _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-10", "15:25")
    (tmp_path / "spread.json").write_text(json.dumps(ST))

    class Down(Gone):
        lookup_error = (503, "GET https://paper-api.alpaca.markets/v2/orders:by_client_order_id -> 503: unavailable")
    api = Down()
    monkeypatch.setattr(A, "Alpaca", lambda **kw: api)
    assert R.main(["options"]) == 1
    j = tmp_path / "journal.jsonl"
    assert _kinds(j) == ["phase.failed"] and "503" in _rows(j)[0]["error"] and api.sent == []
    assert json.loads((tmp_path / "spread.json").read_text()) == ST and not list(tmp_path.glob("spread-*"))   # asked again tomorrow


def test_a_spread_the_journal_saw_held_that_this_account_never_ordered_is_another_accounts(monkeypatch, tmp_path):
    """The rebuild's key mix-up at run time: check rows say held, the broker these keys open answers 404 for the opening
    order. Neither 'gone' nor 'unfilled' is true of the spread: 'spread.unknown' says what was found, the state file is
    kept and nothing is planned (until 2026-12-15 the paper runner raised here and the day's row was 'phase.failed')."""
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-10", "15:25")
    (tmp_path / "spread.json").write_text(json.dumps(ST))
    j.write_text(json.dumps(_check_row()) + "\n")
    api = Gone()                                                   # 404 for every client order id
    R.phase_options(api, dry=False)
    rows = _rows(j)
    assert [r["kind"] for r in rows] == ["spread.check", "spread.unknown"] and "another account" in rows[1]["error"]
    assert api.sent == [] and (tmp_path / "spread.json").exists()
    # the same question in the widened sleeves stops that underlying only
    jw = _state(monkeypatch, tmp_path / "w", W)
    (tmp_path / "w").mkdir()
    tlt = {"expiry": "2026-12-18", "short": "TLT261218P00077000", "long": "TLT261218P00075000", "credit": 0.07, "opened": "2026-11-04"}
    (tmp_path / "w" / "spread-TLT.json").write_text(json.dumps(tlt))
    jw.write_text(json.dumps({"kind": "spread.check", "underlying": "TLT", "day": "2026-11-16", "state": tlt, "exit": None}) + "\n")

    class WApi(Gone):
        def stock_snapshots(self, syms):
            return {s: {"latestTrade": {"p": 100.0}} for s in syms}
    wapi = WApi()
    W.phase_options(wapi, dry=False, now=dt.datetime(2026, 12, 10, 15, 27, tzinfo=W.ET))
    rows = _rows(jw)[1:]
    assert [(r["kind"], r["underlying"]) for r in rows] == [("spread.plan", "GLD"), ("spread.unknown", "TLT"), ("spread.plan", "USO")]
    assert "another account" in rows[1]["error"] and (tmp_path / "w" / "spread-TLT.json").exists() and wapi.sent == []

    class Down(WApi):
        lookup_error = (503, "GET https://paper-api.alpaca.markets/v2/orders:by_client_order_id -> 503: unavailable")
    jw.write_text("")                                              # no evidence in the journal: only the broker could say
    W.phase_options(Down(), dry=False, now=dt.datetime(2026, 12, 11, 15, 27, tzinfo=W.ET))
    rows = _rows(jw)
    assert [(r["kind"], r["underlying"]) for r in rows] == [("spread.plan", "GLD"), ("spread.unknown", "TLT"), ("spread.plan", "USO")]
    assert "503" in rows[1]["error"] and (tmp_path / "w" / "spread-TLT.json").exists()


def test_an_opening_order_that_is_still_working_is_left_alone(monkeypatch, tmp_path):
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-10", "15:25")
    (tmp_path / "spread.json").write_text(json.dumps(ST))

    class Working(Gone):
        open_order = {"status": "new", "filled_qty": "0"}
    api = Working()
    R.phase_options(api, dry=False)
    assert _kinds(j) == ["spread.pending"] and _rows(j)[0]["status"] == "new" and api.sent == []
    assert (tmp_path / "spread.json").exists()                     # no second opening order beside one that can still fill


# The widened journal's GLD rows from 2026-11-03 to 2026-11-12, as the box wrote them (mandel/state/linode/capture_status).
GLD_340 = {"expiry": "2026-12-18", "short": "GLD261218P00340000", "long": "GLD261218P00335000", "credit": 0.84, "opened": "2026-11-03"}
GLD_335 = {"expiry": "2026-12-18", "short": "GLD261218P00335000", "long": "GLD261218P00330000", "credit": 0.8, "opened": "2026-11-12"}
REJECT_422 = ('POST https://paper-api.alpaca.markets/v2/orders -> 422: {"code":42210000,"message":"position intent mismatch, inferred: '
              'sell_to_close, specified: sell_to_open"}')
GLD_ROWS = [
    {"kind": "spread.plan", "underlying": "GLD", "day": "2026-11-03", "reason": "open"},
    {"kind": "order.sent", "order": {"client_order_id": "w-GLD-open-2026-11-03"}, "status": "pending_new"},
    {"kind": "order.fill", "client_order_id": "w-GLD-open-2026-11-03", "status": "filled", "filled_qty": "1", "order_class": "mleg"},
    {"kind": "spread.check", "underlying": "GLD", "day": "2026-11-04", "state": GLD_340, "exit": None},
    {"kind": "spread.check", "underlying": "GLD", "day": "2026-11-05", "state": GLD_340, "exit": "buy-back mid 0.41 <= 50% of the credit 0.84"},
    {"kind": "order.sent", "order": {"client_order_id": "w-GLD-close-2026-11-05"}, "status": "pending_new"},
    {"kind": "order.fill", "client_order_id": "w-GLD-close-2026-11-05", "status": "expired", "filled_qty": "0", "order_class": "mleg"},
    {"kind": "spread.plan", "underlying": "GLD", "day": "2026-11-12", "reason": "open"},
    {"kind": "order.rejected", "order": {"client_order_id": "w-GLD-open-2026-11-12"}, "error": REJECT_422},
]
GLD_ACCOUNT = [{"symbol": GLD_340["short"], "qty": "-1"}, {"symbol": GLD_340["long"], "qty": "1"}]   # the 340/335 spread, still held


def test_a_long_leg_of_another_spread_does_not_make_a_rejected_spread_look_held(monkeypatch, tmp_path):
    """2026-11-13, the real record: the GLD 335/330 opening order had been rejected (422), and the account was LONG the
    335 put as the long leg of the GLD 340/335 spread whose closing order had expired. 'Any quantity' read that as the
    335/330 spread being held and wrote spread.check rows for a spread that never existed; after the expiry those rows
    would have turned into a spread.gone in T-568's forward record."""
    assert not A.spread_held(GLD_ACCOUNT, GLD_335["short"]) and A.spread_held(GLD_ACCOUNT, GLD_340["short"])
    jw = _state(monkeypatch, tmp_path, W)
    (tmp_path / "spread-GLD.json").write_text(json.dumps(GLD_335))  # written when the rejected order was sent
    jw.write_text("".join(json.dumps(r) + "\n" for r in GLD_ROWS))

    class Api(Gone):
        def positions(self):
            return GLD_ACCOUNT

        def stock_snapshots(self, syms):
            return {s: {"latestTrade": {"p": 100.0}} for s in syms}
    api = Api()
    W.phase_options(api, dry=False, now=dt.datetime(2026, 11, 13, 15, 27, tzinfo=W.ET))
    rows = [r for r in _rows(jw)[len(GLD_ROWS):] if r["underlying"] == "GLD"]
    # Not a spread.check for the rejected spread. And, since 2026-12-14, not a spread.plan either: the account holds the
    # 340/335 legs with no state naming them, and a second GLD spread is never planned beside them. These shortened rows
    # carry no order legs, so the journal cannot prove the legs ours: 'spread.orphan' (with the real rows it is
    # 'spread.restored'; tests/test_mandel_orphan_spreads.py replays those).
    assert [r["kind"] for r in rows] == ["spread.unfilled", "spread.orphan"] and rows[0]["state"] == GLD_335
    assert not [o for o in api.sent if "GLD" in o["client_order_id"]]
    assert "w-GLD-open-2026-11-12" not in api.lookups              # a POST the broker refused (422) needs no lookup
    assert (tmp_path / "spread-GLD-unfilled-2026-11-13.json").exists() and not (tmp_path / "spread-GLD.json").exists()
    # and the check rows the old code did write on 11-13 and 11-16 are not proof, before or after the expiry
    checks = [{"kind": "spread.check", "underlying": "GLD", "day": d, "state": GLD_335, "exit": None} for d in ("2026-11-13", "2026-11-16")]
    assert A.spread_opening(GLD_ROWS + checks, GLD_335, "w-GLD-open-2026-11-12", Gone()) == ("unfilled", None)
    assert A.spread_opening(GLD_ROWS + checks, GLD_340, "w-GLD-open-2026-11-03", Gone()) == ("held", "order.fill")
    assert A.spread_closing(GLD_ROWS, {**GLD_340, "closing": ["w-GLD-close-2026-11-05"]}, Gone()) is None   # it expired: still held


def test_wide_keeps_the_state_after_a_closing_order_and_books_it_closed_only_when_it_filled(monkeypatch, tmp_path):
    jw = _state(monkeypatch, tmp_path, W)
    (tmp_path / "spread-GLD.json").write_text(json.dumps(GLD_340))
    jw.write_text("".join(json.dumps(r) + "\n" for r in GLD_ROWS[:3]))

    class Api(Gone):
        legs = True

        def positions(self):
            return GLD_ACCOUNT if self.legs else []

        def option_snapshots(self, syms):
            return {GLD_340["short"]: {"latestQuote": {"bp": 0.5, "ap": 0.6}}, GLD_340["long"]: {"latestQuote": {"bp": 0.1, "ap": 0.2}}}

        def stock_snapshots(self, syms):
            return {s: {"latestTrade": {"p": 100.0}} for s in syms}
    api = Api()
    W.phase_options(api, dry=False, now=dt.datetime(2026, 11, 5, 15, 27, tzinfo=W.ET))        # buy-back 0.40 <= half the 0.84 credit
    assert [o["client_order_id"] for o in api.sent] == ["w-GLD-close-2026-11-05"]
    assert json.loads((tmp_path / "spread-GLD.json").read_text()) == {**GLD_340, "closing": ["w-GLD-close-2026-11-05"]}
    W.phase_options(api, dry=False, now=dt.datetime(2026, 11, 6, 15, 27, tzinfo=W.ET))        # it expired: checked and sent again
    assert [o["client_order_id"] for o in api.sent] == ["w-GLD-close-2026-11-05", "w-GLD-close-2026-11-06"]
    assert not [r for r in _rows(jw) if r["kind"] == "spread.plan" and r["underlying"] == "GLD" and r["day"] != "2026-11-03"]
    api.legs = False
    with jw.open("a") as f:                                        # the reconcile journals the second closing order's fill
        f.write(json.dumps({"kind": "order.fill", "client_order_id": "w-GLD-close-2026-11-06", "status": "filled", "filled_qty": "1"}) + "\n")
    W.phase_options(api, dry=False, now=dt.datetime(2026, 11, 9, 15, 27, tzinfo=W.ET))
    gld = [r for r in _rows(jw) if r.get("underlying") == "GLD" and r.get("day") == "2026-11-09"]
    assert [r["kind"] for r in gld] == ["spread.closed", "spread.plan"]
    assert gld[0]["closing_order"] == "w-GLD-close-2026-11-06" and gld[0]["confirmed_by"] == "order.fill"
    assert (tmp_path / "spread-GLD-closed-2026-11-09.json").exists() and not (tmp_path / "spread-GLD.json").exists()


# -------------------------------------------------------------- the widened spreads' window and idempotence --

def test_wide_options_act_once_inside_a_window_that_follows_the_close(monkeypatch, tmp_path, capsys):
    """2026-12-24 closes at 13:00 and the only options timer fired at 15:27: day orders sent then are queued for Monday
    and the state file said a spread was opened on 12-24."""
    class Api(Paper):
        def stock_snapshots(self, syms):
            return {s: {"latestTrade": {"p": 100.0}} for s in syms}
    for day, hhmm, acts in (("2026-12-24", "15:27", False), ("2026-12-24", "12:27", True), ("2026-12-24", "12:14", False),
                            ("2026-12-24", "12:46", False), ("2026-12-23", "12:27", False), ("2026-12-23", "15:27", True),
                            ("2026-12-23", "15:14", False), ("2026-12-23", "15:46", False)):
        jw = _state(monkeypatch, tmp_path / f"{day}-{hhmm.replace(':', '')}", W)
        api = Api()
        now = dt.datetime.combine(date.fromisoformat(day), dt.time.fromisoformat(hhmm), tzinfo=W.ET)
        W.phase_options(api, dry=False, now=now)
        assert ([r["kind"] for r in _rows(jw)] == ["spread.plan"] * 3) is acts, (day, hhmm)
        assert jw.exists() is acts and ("outside the options window" in capsys.readouterr().out) is not acts
        if acts:                                                   # a second run in the window: the journal stops each underlying
            before = jw.read_text()
            W.phase_options(api, dry=False, now=now + timedelta(minutes=5))
            assert jw.read_text() == before and capsys.readouterr().out.count("already decided") == 3
    jw = _state(monkeypatch, tmp_path / "dry", W)                   # a dry run shows the plan at any hour and writes nothing
    W.phase_options(Api(), dry=True, now=dt.datetime(2026, 12, 24, 20, 0, tzinfo=W.ET))
    assert '"spread.plan"' in capsys.readouterr().out and not jw.exists()


# ------------------------------------------------------------------- the account against the restored state --

def test_verify_names_what_the_account_does_not_hold_and_exits_3(monkeypatch, tmp_path, capsys):
    """A rebuilt box, the restored paper journal (4 QQQM and 10 SPYM open since 2026-11-16) and spread.json, and keys
    typed at a prompt. With another account's keys nothing compared the two before the timers ran."""
    j = _state(monkeypatch, tmp_path)
    j.write_text("".join(json.dumps(r) + "\n" for r in [
        {"kind": "order.fill", **_fill("m-cls-QQQM-2026-11-16-aaaaaa", "QQQM", "buy", "272.23", "2026-11-16T20:44:09Z"), "qty": "4", "filled_qty": "4"},
        {"kind": "order.fill", **_fill("m-cls-SPYM-2026-11-16-bbbbbb", "SPYM", "buy", "86.95", "2026-11-16T20:44:11Z"), "qty": "10", "filled_qty": "10"},
        OPEN_FILL]))                                               # the spread's opening order filled: a state file alone proves nothing
    (tmp_path / "spread.json").write_text(json.dumps(XSP))
    _at(monkeypatch, "2026-12-10", "11:00")

    class Right(Paper):
        closed: list = []

        def orders(self, status="all", after=None, limit=500):
            return list(self.closed) if status == "closed" else []

        def positions(self):
            return [{"symbol": "QQQM", "qty": "4"}, {"symbol": "SPYM", "qty": "10"}, {"symbol": "QQQ", "qty": "133"},
                    {"symbol": XSP["short"], "qty": "-1"}, {"symbol": XSP["long"], "qty": "1"}]
    assert R.account_mismatches(Right()) == []

    class SoldThisMorning(Right):                                  # an installer re-run at midday: the 09:30 sale is at the broker,
        closed = [{**_fill("m-opg-QQQM-2026-12-10-cccccc", "QQQM", "sell", "280.0", "2026-12-10T14:30:00Z"), "qty": "4", "filled_qty": "4"}]

        def positions(self):                                       # and the 16:20 reconcile has not journaled it yet
            return [p for p in super().positions() if p["symbol"] != "QQQM"]
    assert R.account_mismatches(SoldThisMorning()) == []

    class Unreadable(Right):
        def orders(self, status="all", after=None, limit=500):
            raise RuntimeError("GET https://paper-api.alpaca.markets/v2/orders -> 503")
    with pytest.raises(RuntimeError):                              # "could not ask" is not "matches"
        R.account_mismatches(Unreadable())
    monkeypatch.setattr(A, "Alpaca", lambda **kw: Right())
    monkeypatch.setattr(R, "configure", lambda live: None)
    assert R.main(["verify"]) == 0 and "holds what the journal" in capsys.readouterr().out

    class Other(Right):                                            # another paper account: valid keys, none of the positions
        def positions(self):
            return [{"symbol": "QQQM", "qty": "1"}, {"symbol": XSP["short"], "qty": "1"}]
    bad = R.account_mismatches(Other())
    assert len(bad) == 3 and "4 QQQM" in bad[0] and "holds 1" in bad[0] and "10 SPYM" in bad[1] and XSP["short"] in bad[2]
    assert "its opening order FILLED (order.fill)" in bad[2]
    monkeypatch.setattr(A, "Alpaca", lambda **kw: Other())
    assert R.main(["verify"]) == R.VERIFY_MISMATCH == 3
    out = capsys.readouterr().out
    assert "does NOT hold" in out and "another account" in out and not (tmp_path / "journal.jsonl").exists()   # read-only
    _at(monkeypatch, "2026-12-21", "11:00")                        # past the expiry a missing spread is what expiry looks like
    assert len(R.account_mismatches(Other())) == 2
    # the widened sleeves: spreads only
    jw = _state(monkeypatch, tmp_path / "w", W)
    (tmp_path / "w").mkdir()
    (tmp_path / "w" / "spread-GLD.json").write_text(json.dumps(GLD_340))
    jw.write_text(json.dumps({"kind": "order.fill", "client_order_id": "w-GLD-open-2026-11-03", "status": "filled", "filled_qty": "1"}) + "\n")
    held = type("Held", (Paper,), {"positions": lambda self: GLD_ACCOUNT})()
    assert W.account_mismatches(held, date(2026, 12, 10)) == [] and W.phase_verify(held) == 0
    long_only = type("LongOnly", (Paper,), {"positions": lambda self: [{"symbol": GLD_340["short"], "qty": "1"}]})()
    assert len(W.account_mismatches(long_only, date(2026, 12, 10))) == 1 and W.account_mismatches(long_only, date(2026, 12, 21)) == []
    assert W.phase_verify(Paper()) in (0, W.VERIFY_MISMATCH)        # by today's date; the dated calls above are the test


def test_reconcile_reaches_back_across_an_outage_to_the_last_journaled_order(monkeypatch, tmp_path):
    """The box stopped on 2026-11-17 after sending that morning's opening sale; the sale filled at the broker and was
    never journaled. On 2026-12-10 it is 23 days old: a fixed 14-day reach would lose it for good."""
    j = _state(monkeypatch, tmp_path)
    _at(monkeypatch, "2026-12-10", "16:20")
    monkeypatch.setattr(R, "journal_official_prints", lambda fills, prefix: 0)
    j.write_text("".join(json.dumps(r) + "\n" for r in [
        {"ts": "2026-11-16T20:44:05+00:00", "kind": "order.sent", "order": {"client_order_id": "m-cls-QQQM-2026-11-16-aaaaaa"}},
        {"ts": "2026-11-16T21:20:07+00:00", "kind": "order.fill", **_fill("m-cls-QQQM-2026-11-16-aaaaaa", "QQQM", "buy", "272.0", "2026-11-16T21:00:00Z")},
        {"ts": "2026-11-17T13:30:04+00:00", "kind": "order.sent", "order": {"client_order_id": "m-opg-QQQM-2026-11-17-bbbbbb"}}]))
    assert R.reconcile_days(R._rows(), R._now()) == 26            # 23 days since the last order row, plus 3
    seen_after = []

    class Api(Book):
        closed = [_fill("m-opg-QQQM-2026-11-17-bbbbbb", "QQQM", "sell", "270.0", "2026-11-17T14:30:00Z")]

        def orders(self, status="all", after=None, limit=200):
            seen_after.append(after)
            return [o for o in self.closed if o["filled_at"] >= str(after)[:19]] if status == "closed" else []
    R.phase_reconcile(Api())
    assert seen_after and seen_after[0][:10] == "2026-11-14"      # reached back past the outage
    assert [r["client_order_id"] for r in _rows(j) if r["kind"] == "order.fill"][-1] == "m-opg-QQQM-2026-11-17-bbbbbb"
    assert R.reconcile_days([], R._now()) == R.RECONCILE_DAYS      # an empty journal keeps the normal reach
    old = [{"ts": "2025-01-01T00:00:00+00:00", "kind": "order.fill"}]
    assert R.reconcile_days(old, R._now()) == R.RECONCILE_MAX_DAYS  # and a very old one is capped


def test_live_journal_carries_no_account_totals(monkeypatch, tmp_path):
    """Branch live/journal is in a public repository: the live decision row must not publish equity, cash or the capital
    derived from them, and a skipped buy must not quote the cash it lacked. The paper row keeps them."""
    from tests.test_mandel_live import FakeApi, LiveFake, _freeze
    _freeze(monkeypatch, R, tmp_path)

    class Poor(LiveFake):
        def account(self):
            return {"equity": "300", "cash": "300"}
    R.phase_close(Poor(date(2026, 10, 14)), dry=False)
    row = [json.loads(l) for l in (tmp_path / "j.jsonl").read_text().splitlines() if '"close.decision"' in l][0]
    assert row["equity"] is None and row["cash"] is None and row["capital"] is None
    assert "never borrow" in row["skipped"]["SPYM"] and "300" not in json.dumps(row["skipped"])
    text = (tmp_path / "j.jsonl").read_text()
    assert '"equity": 300' not in text and '"cash": 300' not in text
