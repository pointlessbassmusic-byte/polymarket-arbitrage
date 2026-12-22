"""T-958: the FOMC pairs paper arm."""
from __future__ import annotations

import datetime as dt
import json
from datetime import date, timedelta

import pytest

from mandel.live import pairs as P


def _cal(start, end):
    d, out = date.fromisoformat(start), []
    while d <= date.fromisoformat(end):
        if d.weekday() < 5:
            out.append({"date": d.isoformat(), "close": "16:00"})
        d += timedelta(days=1)
    return out


class Api:
    live = False

    def __init__(self, positions=None, reject=()):
        self.pos, self.reject, self.sent = dict(positions or {}), set(reject), []

    def calendar(self, start, end):
        return _cal(start, end)

    def positions(self):
        return [{"symbol": s, "qty": str(q)} for s, q in self.pos.items()]

    def stock_snapshots(self, syms):
        return {s: {"latestTrade": {"p": 700.0 if s == "SPY" else 100.0}} for s in syms}

    def submit(self, o):
        if o["symbol"] in self.reject and o["side"] == "sell":
            raise RuntimeError("not shortable")
        self.sent.append(o); return {"id": "x", "status": "accepted"}


@pytest.fixture(autouse=True)
def _state(monkeypatch, tmp_path):
    for k, v in (("STATE", tmp_path), ("JOURNAL", tmp_path / "j.jsonl"), ("KILL", tmp_path / "KILL"), ("HELD", tmp_path / "pairs.json")):
        monkeypatch.setattr(P, k, v)
    return tmp_path


def _at(y, m, d, hh=15, mm=50):
    return dt.datetime(y, m, d, hh, mm, tzinfo=P.ET)


def test_decision_days_match_the_stored_calendar():
    from mandel.archive import Archive
    stored = {date.fromisoformat(r["value"]["decision_day"]) for r in Archive().load("fomc-meetings")
              if r["value"].get("scheduled") and r["value"]["decision_day"] >= "2027"}
    assert stored == P.DECISION_DAYS


def test_action_by_day():
    s = [date(2027, 1, 25), date(2027, 1, 26), date(2027, 1, 27), date(2027, 1, 28)]
    assert P.action(date(2027, 1, 25), s, False) == "none" and P.action(date(2027, 1, 26), s, False) == "enter"
    assert P.action(date(2027, 1, 27), s, True) == "exit" and P.action(date(2027, 1, 28), s, True) == "stale"
    assert P.action(date(2027, 1, 27), s, False) == "none"          # never enters on the decision day itself


def test_entry_sends_short_first_then_exit_closes_only_what_it_holds(_state):
    api = Api()
    P.phase_close(api, False, _at(2027, 1, 26))
    assert [o["side"] for o in api.sent[:2]] == ["sell", "buy"] and len(api.sent) == 10
    spy = next(o for o in api.sent if o["symbol"] == "SPY")
    assert spy["qty"] == "1" and next(o for o in api.sent if o["symbol"] == "EFA")["qty"] == "3"   # 300 // 700 -> the 1-share floor
    legs = json.loads((_state / "pairs.json").read_text())["legs"]
    assert legs["SPY"] == -1 and legs["EFA"] == 3

    P.phase_close(Api(), False, _at(2027, 1, 26))                    # a second run the same day decides nothing
    nxt = Api({**legs, "GLD": 0})                                   # the GLD short was bought back by hand
    P.phase_close(nxt, False, _at(2027, 1, 27))
    assert {o["symbol"] for o in nxt.sent} == set(legs) - {"GLD"} and not (_state / "pairs.json").exists()
    assert next(o for o in nxt.sent if o["symbol"] == "SPY")["side"] == "buy"


def test_rejected_short_voids_the_pair_and_a_held_symbol_is_skipped(_state):
    api = Api({"XLK": 5}, reject={"GLD"})
    P.phase_close(api, False, _at(2027, 1, 26))
    syms = {o["symbol"] for o in api.sent}
    assert "SLV" not in syms and "GLD" not in syms and "XLK" not in syms and "XLU" not in syms
    rows = [json.loads(x) for x in (_state / "j.jsonl").read_text().splitlines()]
    assert any(r["kind"] == "pairs.void" for r in rows) and "XLK-XLU" in rows[0]["skipped"]


def test_refuses_live_kill_and_the_wrong_time(_state):
    class Live(Api):
        live = True
    with pytest.raises(SystemExit):
        P.phase_close(Live(), False, _at(2027, 1, 26))
    api = Api()
    P.phase_close(api, False, _at(2027, 1, 26, 11, 0))
    assert api.sent == []
    (_state / "KILL").write_text("x")
    with pytest.raises(SystemExit):
        P.phase_close(api, False, _at(2027, 1, 26))


class MarkApi(Api):
    def __init__(self, bars=None, boom=False):
        super().__init__(); self.bars, self.boom, self.calls = bars or {}, boom, 0

    def minute_bars(self, syms, start, end):
        self.calls += 1
        if self.boom:
            raise RuntimeError("503")
        return self.bars

    def orders(self, status, after=None):
        return []


def test_1400_mark_is_recorded_once_on_a_decision_day_and_never_peeks(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "STATE", tmp_path); monkeypatch.setattr(P, "JOURNAL", tmp_path / "journal.jsonl")
    bars = {"SPY": [{"t": "2027-01-27T18:58:00Z", "c": 700.0}, {"t": "2027-01-27T18:59:00Z", "c": 701.0},
                    {"t": "2027-01-27T19:00:00Z", "c": 799.0}]}                      # the 14:00 bar closes at 14:01: not used
    api = MarkApi(bars)
    now = dt.datetime(2027, 1, 27, 16, 20, tzinfo=P.ET)
    P.phase_reconcile(api, now); P.phase_reconcile(api, now)
    rows = [json.loads(x) for x in (tmp_path / "journal.jsonl").read_text().splitlines()]
    marks = [r for r in rows if r["kind"] == "pairs.mark1400"]
    assert len(marks) == 1 and api.calls == 1
    assert marks[0]["marks"]["SPY"]["p"] == 701.0 and marks[0]["marks"]["GLD"] is None


def test_1400_mark_skips_other_days_and_a_failed_read_is_one_row(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "STATE", tmp_path); monkeypatch.setattr(P, "JOURNAL", tmp_path / "journal.jsonl")
    api = MarkApi(boom=True)
    P.phase_reconcile(api, dt.datetime(2027, 1, 26, 16, 20, tzinfo=P.ET))
    assert api.calls == 0
    now = dt.datetime(2027, 1, 27, 16, 20, tzinfo=P.ET)
    P.phase_reconcile(api, now); P.phase_reconcile(api, now)
    rows = [json.loads(x) for x in (tmp_path / "journal.jsonl").read_text().splitlines()]
    assert [r["kind"] for r in rows] == ["mark.failed"] and api.calls == 1


# ------------------------------------------------------------------------------------------------- heartbeat --

class _Clock(dt.datetime):
    """The module's clock frozen at ``at`` (New York time); everything else a datetime does still works."""
    at = dt.datetime(2027, 1, 25, 15, 50)

    @classmethod
    def now(cls, tz=None):
        return cls.at.replace(tzinfo=tz)


def _main(monkeypatch, api, at, argv):
    from mandel.live import alpaca as A
    monkeypatch.setattr(A, "Alpaca", lambda **kw: api)
    monkeypatch.setattr(_Clock, "at", at)
    monkeypatch.setattr(P, "datetime", _Clock)
    return P.main(argv)


def test_every_run_leaves_one_heartbeat_so_silence_is_not_a_quiet_day(_state, monkeypatch, capsys):
    """A weekend, a holiday, a run outside the window, a second run and a reconcile with nothing new all printed one
    line and wrote nothing: in the pushed journal a box that had stopped looked the same as a quiet week."""
    from mandel.live import sleeves as S
    j = _state / "j.jsonl"

    def rows():
        return [json.loads(x) for x in j.read_text().splitlines()] if j.exists() else []

    def beats():
        return [r for r in rows() if r["kind"] == "pairs.heartbeat"]
    api = MarkApi()
    assert _main(monkeypatch, api, dt.datetime(2027, 1, 23, 15, 50), ["close"]) == 0          # a Saturday
    assert [r["kind"] for r in rows()] == ["pairs.heartbeat"] and "not a session" in beats()[-1]["outcome"]
    assert _main(monkeypatch, api, dt.datetime(2027, 1, 25, 11, 0), ["close"]) == 0           # a session, outside the window
    assert len(rows()) == 2 and "outside the close window" in beats()[-1]["outcome"] and beats()[-1]["day"] == "2027-01-25"
    assert _main(monkeypatch, api, dt.datetime(2027, 1, 25, 15, 50), ["close"]) == 0          # a quiet day: its decision, then the heartbeat
    assert [r["kind"] for r in rows()[2:]] == ["pairs.decision", "pairs.heartbeat"] and "none" in beats()[-1]["outcome"]
    assert _main(monkeypatch, api, dt.datetime(2027, 1, 25, 15, 52), ["close"]) == 0          # a second run decides nothing, and says so
    assert [r["kind"] for r in rows()[4:]] == ["pairs.heartbeat"] and "already decided" in beats()[-1]["outcome"]
    assert _main(monkeypatch, api, dt.datetime(2027, 1, 25, 16, 20), ["reconcile"]) == 0
    assert len(rows()) == 6 and beats()[-1]["phase"] == "reconcile" and "0 pairs orders reconciled" in beats()[-1]["outcome"]
    assert [b["phase"] for b in beats()] == ["close"] * 4 + ["reconcile"]                      # one per run, never two
    assert all(set(b) >= {"ts", "kind", "dry_run", "commit", "phase", "day", "outcome"} for b in beats())
    assert P.COMMIT == S.checkout_commit() and all(r["commit"] == P.COMMIT for r in rows())    # every row names the code that wrote it
    assert all(line.startswith('{"ts"') for line in j.read_text().splitlines())
    assert api.sent == []                                            # a heartbeat never sends anything
    n = len(rows())
    assert _main(monkeypatch, api, dt.datetime(2027, 1, 25, 16, 30), ["status"]) == 0 and len(rows()) == n     # status is not a run
    capsys.readouterr()
    assert _main(monkeypatch, api, dt.datetime(2027, 1, 26, 15, 50), ["close", "--dry-run"]) == 0             # a dry run writes nothing
    assert len(rows()) == n and api.sent == [] and '"pairs.heartbeat"' in capsys.readouterr().out


def test_a_failed_or_stopped_run_still_leaves_its_heartbeat(_state, monkeypatch):
    j = _state / "j.jsonl"

    def rows():
        return [json.loads(x) for x in j.read_text().splitlines()]

    class Down(MarkApi):
        def calendar(self, start, end):
            raise RuntimeError("GET /v2/calendar -> 503")

        def orders(self, status, after=None):
            raise RuntimeError("GET /v2/orders -> 503")
    assert _main(monkeypatch, Down(), dt.datetime(2027, 1, 25, 15, 50), ["close"]) == 1
    assert [r["kind"] for r in rows()] == ["phase.failed", "pairs.heartbeat"] and rows()[-1]["outcome"].startswith("failed")
    with pytest.raises(RuntimeError):                               # the reconcile fails as it did before, and now a row says so
        _main(monkeypatch, Down(), dt.datetime(2027, 1, 25, 16, 20), ["reconcile"])
    assert [r["kind"] for r in rows()][2:] == ["pairs.heartbeat"] and "503" in rows()[-1]["outcome"] and rows()[-1]["phase"] == "reconcile"
    (_state / "KILL").write_text("x")
    with pytest.raises(SystemExit):                                 # the user's stop is not a failure, and not silence either
        _main(monkeypatch, MarkApi(), dt.datetime(2027, 1, 25, 15, 50), ["close"])
    last = rows()[-1]
    assert len(rows()) == 4 and last["kind"] == "pairs.heartbeat" and "KILL" in last["outcome"]
    assert str(_state) not in json.dumps(last)                      # the journal is pushed: no local path in the row


def test_a_run_that_cannot_open_the_broker_client_still_leaves_its_heartbeat(_state, monkeypatch):
    """A box whose env file lost its keys dies before it asks the broker anything. It exits as it did before, and the
    pushed journal now shows that it ran and why it stopped, instead of nothing."""
    from mandel.live import alpaca as A
    j = _state / "j.jsonl"

    def no_keys(**kw):
        raise RuntimeError("ALPACA_API_KEY_ID / ALPACA_API_SECRET_KEY are not set")
    monkeypatch.setattr(A, "Alpaca", no_keys)
    monkeypatch.setattr(_Clock, "at", dt.datetime(2027, 1, 25, 15, 50))
    monkeypatch.setattr(P, "datetime", _Clock)
    for n, phase in enumerate(("close", "reconcile"), 1):
        with pytest.raises(RuntimeError):
            P.main([phase])
        rows = [json.loads(x) for x in j.read_text().splitlines()]
        assert [r["kind"] for r in rows] == ["pairs.heartbeat"] * n
        assert rows[-1]["phase"] == phase and rows[-1]["outcome"] == "failed: RuntimeError: ALPACA_API_KEY_ID / ALPACA_API_SECRET_KEY are not set"
    with pytest.raises(RuntimeError):                               # status is not a run: it fails as before and writes nothing
        P.main(["status"])
    assert len(j.read_text().splitlines()) == 2
