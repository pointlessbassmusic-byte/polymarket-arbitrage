"""Box silence: the Linode's last push per path (import_linode -> box_pushes.json) and the evidence graph's monitor on it.

From 2026-11-16 the box pushed nothing on any path for 24 days (it had been deleted for non-payment) and the only alert
was a capture 'outage' that read as a code problem. Everything here runs on fakes: dict records, tmp files and local git
repositories; no network, and nothing is written under mandel/state."""

import json
import os
import subprocess
from datetime import date, datetime, timezone

import pytest

from mandel.live import evidence_graph as G
from mandel.live import import_linode as I

# the real heads on 2026-12-10: paper journal pushed 17:00 ET and capture status 19:30 ET on Monday 2026-11-16
PAPER, STATUS = "2026-11-16T22:00:14+00:00", "2026-11-17T00:30:07+00:00"
CHECKED = "2026-12-10T01:06:00+00:00"
MANDEL_BOX = ["T-541", "T-542", "T-559", "T-560", "T-565", "T-567", "T-744"]


def _rows(live_state="waiting"):
    def r(i, owner, source, mode="paper", state="running"):
        return {"id": i, "owner": owner, "strategy": i, "mode": mode, "state": state, "source": source, "progress": 0.1}
    return [r("T-559", "Mandel", "paper journal"), r("T-560", "Mandel", "paper journal"),
            r("T-542", "Mandel", "capture box + archive captures", "forward", "stalled"),
            r("T-541", "Mandel", "capture box + archive captures", "forward", "stalled"),
            r("T-543", "Mandel", "archive calendars", "forward"),                      # Mandel's, but not run on the box
            r("T-565", "Mandel", "capture box shadow.jsonl", "forward"), r("T-567", "Mandel", "capture box wide-journal.jsonl"),
            r("T-744", "Mandel", "live journal (branch live/journal)", "live", live_state),
            r("H-orb-qqq", "Hurst", "R-831322fc73; paper journal of the child")]         # a child's row never runs on the box


def _pushes(checked=CHECKED, **paths):
    named = {"paper": "paper/journal", "status": "capture/status", "live": "live/journal", "sports": "sports/telemetry"}
    return {"checked_at": checked, "paths": {named[k]: v for k, v in paths.items()}}


def _stale(fam, latest, severity="warning"):
    a = G._alert(severity, "stream", f"stream:{fam}", f"{fam}: no data since {latest}", ["T-542"], "restart the capture")
    a["latest"] = latest
    return a


def _et(s):
    return datetime.fromisoformat(s).replace(tzinfo=G.ET)


def test_a_weekend_and_a_holiday_are_not_missed_sessions():
    """A push on Wednesday 2026-11-25 evening read on Monday 2026-11-30 morning has missed one session, the Friday:
    Thursday is Thanksgiving, and Monday's session has not ended."""
    push = _et("2026-11-25T19:30:00")
    assert G.sessions_missed(push, _et("2026-11-30T09:00:00")) == [date(2026, 11, 27)]
    assert G.sessions_missed(push, _et("2026-11-30T16:00:00")) == [date(2026, 11, 27), date(2026, 11, 30)]
    assert G.sessions_missed(_et("2026-11-27T17:00:00"), _et("2026-11-30T15:59:00")) == []          # a weekend is nothing
    assert G.sessions_missed(_et("2026-12-24T17:00:00"), _et("2026-12-28T09:00:00")) == []          # Christmas Friday + weekend
    assert G.sessions_missed(_et("2026-11-30T09:00:00"), push) == []                                # a push after the read
    p = _pushes(checked=_et("2026-11-30T09:00:00").isoformat(), paper=_et("2026-11-25T17:00:00").isoformat(), status=push.isoformat())
    assert G.box_alerts(p, _rows()) == []                                                            # one session: not silent


def test_the_holiday_table_is_ten_weekday_closures_a_year():
    """Verified against https://www.nyse.com/markets/hours-calendars on 2026-12-10; this pins the transcription."""
    assert all(d.weekday() < 5 for d in G.NYSE_HOLIDAYS)
    assert {y: sum(d.year == y for d in G.NYSE_HOLIDAYS) for y in (2026, 2027, 2028)} == {2026: 10, 2027: 10, 2028: 9}
    for d in ("2026-11-26", "2026-12-25", "2027-06-18", "2027-07-05", "2027-12-24"):
        assert date.fromisoformat(d) in G.NYSE_HOLIDAYS
    assert date(2026, 11, 27) not in G.NYSE_HOLIDAYS and date(2026, 12, 24) not in G.NYSE_HOLIDAYS   # early closes are sessions


def test_silent_on_every_path_is_one_critical_and_the_capture_outage_is_demoted_under_it():
    rows = _rows()
    fams = ("options-chain-SPX", "options-chain-SPY", "options-chain-VIX", "social-reddit", "deribit-book-BTC", "polymarket-books")
    alerts = G.collapse_outage([_stale(f, "2026-11-16") for f in fams] + [_stale("finra-short-interest", "2026-09-30")])
    assert [a["severity"] for a in alerts if a["kind"] == "outage"] == ["critical"]
    box = G.box_alerts(_pushes(paper=PAPER, status=STATUS, live=None, sports="2026-11-17T03:02:00+00:00"), rows)
    assert len(box) == 1
    b = box[0]
    assert (b["severity"], b["kind"], b["node"], b["id"]) == ("critical", "box", "box:linode", "box:box:linode")
    # 17-20 Nov, 23-25 and 27 Nov (the 26th is Thanksgiving), 30 Nov - 4 Dec, 7-9 Dec: sixteen sessions ended since 19:30 ET on the 16th
    assert b["message"] == ("the Linode has pushed nothing since 2026-11-17T00:30Z (16 weekday sessions missed); last push per path: "
                            "paper/journal 2026-11-16T22:00Z, capture/status 2026-11-17T00:30Z, live/journal never pushed, "
                            "sports/telemetry 2026-11-17T03:02Z (as of the sibling checkout's last fetch)")
    assert b["affected"] == ", ".join(MANDEL_BOX) and b["n_affected"] == 7 and b["sessions_missed"] == 16
    assert b["action"] == 'check the Linode is running in the Cloud Manager; see OPERATIONS.md, "When the box goes silent"'
    assert b["last_push"]["live/journal"] is None and b["status_day"] == "2026-11-16"
    out = G.demote_box_consequences(alerts, b) + box
    assert [a["id"] for a in out if a["severity"] == "critical"] == ["box:box:linode"]              # one event, one critical line
    outage = next(a for a in out if a["kind"] == "outage")
    assert outage["severity"] == "info" and outage["message"].endswith("(consequence of the box being silent)")
    same_day = [a for a in out if a.get("latest") == "2026-11-16"]
    assert len(same_day) == 6 and all(a["severity"] == "info" and "(consequence of the box being silent)" in a["message"] for a in same_day)
    old = next(a for a in out if a.get("latest") == "2026-09-30")                                   # stopped before the box did
    assert old["severity"] == "warning" and "consequence" not in old["message"] and old["action"] == "restart the capture"


def test_an_outage_older_than_the_silence_and_a_live_feed_keep_their_own_severity():
    """Families already behind on the day of the last status push stopped before the box did: a separate cause, still
    critical. A stale feed a live strategy reads says whose event it is but stays critical (pausing is its own action)."""
    b = G.box_alerts(_pushes(paper=PAPER, status=STATUS), _rows())[0]
    old = G.collapse_outage([_stale(f, "2026-11-12") for f in "abcde"])
    live = _stale("options-chain-SPX", "2026-11-16", severity="critical")
    out = G.demote_box_consequences(old + [live], b)
    assert next(a for a in out if a["kind"] == "outage")["severity"] == "critical"
    assert not any("consequence" in a["message"] for a in out if a.get("latest") == "2026-11-12" or a["kind"] == "outage")
    assert live["severity"] == "critical" and live["message"].endswith("(consequence of the box being silent)")
    assert live["action"] == "restart the capture"


def test_one_stale_path_beside_a_fresh_one_is_a_broken_push_not_a_dead_box():
    rows = _rows()
    out = G.box_alerts(_pushes(paper="2026-12-09T22:00:10+00:00", status=STATUS, live=None), rows)
    assert len(out) == 1
    a = out[0]
    assert (a["severity"], a["kind"], a["node"]) == ("warning", "box", "box:capture/status")
    assert a["message"] == ("push path broken, box alive: capture/status last pushed 2026-11-17T00:30Z (16 weekday sessions missed) "
                            "while paper/journal pushed 2026-12-09T22:00Z")
    assert a["affected"] == "T-541, T-542, T-565, T-567" and "mandel-capture-push" in a["action"]
    outage = G.collapse_outage([_stale(f, "2026-11-16") for f in "abcde"])
    assert all(x["node"] != G.BOX_NODE for x in out)                                               # no silent-box alert: nothing to demote under
    assert next(x for x in outage if x["kind"] == "outage")["severity"] == "critical"


def test_fresh_on_every_path_raises_nothing():
    p = _pushes(checked="2026-12-10T21:30:00+00:00", paper="2026-12-09T22:00:10+00:00", status="2026-12-10T00:30:05+00:00", live=None)
    assert G.box_alerts(p, _rows()) == []                         # 16:30 ET: today's session has ended, its pushes are not due yet
    assert G.box_alerts(p, _rows(), today=date(2026, 12, 10)) == []
    late = _pushes(checked="2026-12-11T21:30:00+00:00", paper="2026-12-09T22:00:10+00:00", status="2026-12-10T00:30:05+00:00")
    assert [a["severity"] for a in G.box_alerts(late, _rows())] == ["critical"]      # a whole evening of pushes missed, the next close passed


def test_a_live_arms_journal_that_stops_arriving_is_critical_once_it_is_past_waiting():
    p = _pushes(paper="2026-12-09T22:00:10+00:00", status="2026-12-10T00:30:05+00:00", live="2026-12-04T22:00:09+00:00")
    waiting = G.box_alerts(p, _rows("waiting"))
    assert [(a["severity"], a["node"], a["affected"]) for a in waiting] == [("warning", "box:live/journal", "T-744")]
    armed = G.box_alerts(p, _rows("running"))
    assert [(a["severity"], a["node"]) for a in armed] == [("critical", "box:live/journal")]
    assert "a live arm's journal is not arriving" in armed[0]["message"] and "mandel-live-journal" in armed[0]["action"]


def test_mandel_dark_while_the_sports_telemetry_arrives_is_critical_but_does_not_call_the_linode_silent():
    out = G.box_alerts(_pushes(paper=PAPER, status=STATUS, live=None, sports="2026-12-09T23:10:00+00:00"), _rows())
    assert len(out) == 1 and out[0]["severity"] == "critical" and out[0]["node"] == "box:linode"
    assert out[0]["message"].startswith("Mandel's jobs on the Linode have pushed nothing since 2026-11-17T00:30Z (16 weekday sessions missed) "
                                        "while sports/telemetry still arrives, so the box is up")
    assert "the Linode has pushed nothing" not in out[0]["message"] and "Cloud Manager" not in out[0]["action"]
    # the sibling checkout is never fetched from here, so an old telemetry time beside fresh Mandel paths says nothing
    assert G.box_alerts(_pushes(paper="2026-12-09T22:00:10+00:00", status="2026-12-10T00:30:05+00:00", sports=PAPER), _rows()) == []


def test_an_unreadable_record_or_a_failed_fetch_is_a_blind_monitor_never_a_silent_box():
    """GitHub unreachable at the import leaves the old remote-tracking refs behind: read as push times they would call a
    healthy box silent. Unknown is said out loud instead."""
    p = {"checked_at": CHECKED, "paths": {"live/journal": None}, "unreachable": ["capture/status", "paper/journal"]}
    out = G.box_alerts(p, _rows())
    assert [(a["severity"], a["node"]) for a in out] == [("warning", "box:fetch")]
    assert "capture/status, paper/journal could not be read" in out[0]["message"] and "blind on them" in out[0]["message"]
    half = {"checked_at": CHECKED, "paths": {"capture/status": STATUS, "live/journal": None}, "unreachable": ["paper/journal"]}
    both = {a["node"]: a for a in G.box_alerts(half, _rows())}
    assert both["box:linode"]["severity"] == "critical" and "paper/journal unknown (fetch failed)" in both["box:linode"]["message"]
    assert both["box:fetch"]["affected"] == "T-559, T-560"
    for bad in ({}, {"checked_at": "not a time", "paths": {}}, {"checked_at": CHECKED, "paths": None}, None):
        blind = G.box_alerts(bad, _rows())
        assert [(a["severity"], a["node"]) for a in blind] == [("warning", "box:fetch")] and "blind" in blind[0]["message"]
    garbled = G.box_alerts({"checked_at": CHECKED, "paths": {"paper/journal": "soon", "capture/status": "2026-12-09T00:30:00+00:00"}}, _rows())
    assert [a["node"] for a in garbled] == ["box:fetch"] and "paper/journal" in garbled[0]["message"]
    assert G.box_alerts({"checked_at": CHECKED, "paths": {"paper/journal": None, "capture/status": None, "live/journal": None}}, _rows()) == []


def test_a_record_nobody_has_refreshed_for_two_sessions_says_so():
    p = _pushes(checked="2026-12-07T15:00:00+00:00", paper="2026-12-04T22:00:10+00:00", status="2026-12-05T00:30:05+00:00")
    assert G.box_alerts(p, _rows(), today=date(2026, 12, 8)) == []                    # Monday's session only
    out = G.box_alerts(p, _rows(), today=date(2026, 12, 9))
    assert [(a["severity"], a["node"]) for a in out] == [("warning", "box:check-age")]
    assert "2 weekday sessions have ended since" in out[0]["message"] and "import_linode" in out[0]["action"]


# ------------------------------------------------------------------------------------------- wiring into run() --

def _tracker_dir(tmp_path, monkeypatch, box_pushes):
    out = tmp_path / "tracker"
    out.mkdir()
    (out / "strategies.json").write_text(json.dumps(_rows()))
    # six families whose source is still open (a box that stops takes these with it), and one whose source is closed for
    # good under ledger seq 6994: that one is a recorded end, never part of an outage (evidence_graph.CLOSED_SOURCES)
    fams = {f: {"latest": "2026-11-16", "count": 13} for f in ("deribit-book-BTC", "deribit-book-ETH", "polymarket-books",
                                                               "social-stocktwits", "social-crypto", "social-prices",
                                                               "options-chain-SPX")}
    (out / "capture_status.json").write_text(json.dumps({"families": fams, "undated": {}}))
    if box_pushes is not None:
        (out / "box_pushes.json").write_text(json.dumps(box_pushes))
    daily = tmp_path / "daily.jsonl"
    daily.write_text(json.dumps({"ts": "2026-11-16T23:51:21+00:00", "steps": [{"step": "options-fetch", "rc": 0, "tail": []}]}) + "\n")
    reg = tmp_path / "registry.json"
    reg.write_text(json.dumps({"theories": [{"id": f"T-9{i}", "status": "blocked", "trial": {"data": f"{f}-<date>"}} for i, f in enumerate(fams)]}))
    (tmp_path / "ledger.jsonl").write_text("")
    monkeypatch.setattr(G, "DAILY_LOG", daily)
    monkeypatch.setattr(G, "LEDGER_PATH", tmp_path / "ledger.jsonl")
    monkeypatch.setattr(G, "REGISTRY", reg)
    monkeypatch.setattr(G, "ARCHIVE_INDEX", tmp_path / "no-index.json")
    monkeypatch.setattr(G, "CHILD_TESTS", tmp_path / "no-children.json")
    return out


def test_run_reads_box_pushes_and_leaves_one_critical_line_for_the_silent_box(tmp_path, monkeypatch):
    out = _tracker_dir(tmp_path, monkeypatch, _pushes(paper=PAPER, status=STATUS, live=None))
    G.run(date(2026, 12, 10), out)
    alerts = json.loads((out / "alerts.json").read_text())
    mandel_critical = [a for a in alerts if a["severity"] == "critical" and not a["node"].startswith("stream:child:")]
    assert [a["id"] for a in mandel_critical] == ["box:box:linode"]
    assert mandel_critical[0]["message"].startswith("the Linode has pushed nothing since 2026-11-17T00:30Z (16 weekday sessions missed)")
    outage = next(a for a in alerts if a["kind"] == "outage")
    assert outage["severity"] == "info" and outage["node"] == "capture:2026-11-16"
    assert "no run recorded since 2026-11-16T23:51Z: the box stopped running or stopped pushing (consequence of the box being silent)" in outage["message"]
    assert outage["families"] == ["deribit-book-BTC", "deribit-book-ETH", "polymarket-books", "social-crypto", "social-prices",
                                  "social-stocktwits"]
    btc = next(a for a in alerts if a["node"] == "stream:deribit-book-BTC")
    assert btc["severity"] == "info" and "(consequence of the box being silent); it also holds back 1 blocked theory" in btc["message"]
    spx = next(a for a in alerts if a["node"] == "stream:options-chain-SPX")
    assert spx["kind"] == "closed" and spx["severity"] == "info" and "ledger seq 6994" in spx["message"]
    assert "consequence of the box being silent" not in spx["message"]        # its end is the source's, not the box's


def test_run_without_a_box_record_raises_no_box_alert(tmp_path, monkeypatch):
    out = _tracker_dir(tmp_path, monkeypatch, None)
    G.run(date(2026, 12, 10), out)
    alerts = json.loads((out / "alerts.json").read_text())
    assert not [a for a in alerts if a["kind"] == "box"]
    outage = next(a for a in alerts if a["kind"] == "outage")
    assert outage["severity"] == "critical" and "consequence" not in outage["message"]
    assert "no run recorded since 2026-11-16T23:51Z" in outage["message"] and "fix the code" not in outage["action"]


# ------------------------------------------------------------------- import_linode: recording the push times --

def _g(cwd, *args, when=None):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "GIT_TERMINAL_PROMPT": "0"}
    if when:
        env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    subprocess.run(["git", "-C", str(cwd), "-c", "user.name=box", "-c", "user.email=box@localhost", "-c", "commit.gpgsign=false", *args],
                   check=True, capture_output=True, text=True, env=env)


def _origin(tmp_path, branches):
    """A local bare 'origin' holding one commit per branch at a known time, and a clone of it: the fake GitHub."""
    seed, bare, clone = tmp_path / "seed", tmp_path / "origin.git", tmp_path / "clone"
    seed.mkdir()
    _g(seed, "init", "-q", "-b", "main")
    (seed / "README").write_text("main\n")
    _g(seed, "add", "-A")
    _g(seed, "commit", "-qm", "main", when="2026-10-01T12:00:00+00:00")
    for b, (when, files) in branches.items():
        _g(seed, "checkout", "-q", "--orphan", b)
        _g(seed, "rm", "-rfq", ".")
        for name, text in files.items():
            (seed / name).write_text(text)
        _g(seed, "add", "-A")
        _g(seed, "commit", "-qm", b, when=when)
    _g(seed, "checkout", "-q", "main")
    _g(tmp_path, "clone", "-q", "--bare", str(seed), str(bare))
    _g(tmp_path, "clone", "-q", str(bare), str(clone))
    return bare, clone


@pytest.fixture
def plain_git(monkeypatch):
    for k, v in {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "GIT_TERMINAL_PROMPT": "0"}.items():
        monkeypatch.setenv(k, v)


def test_fetch_records_each_branch_head_time_and_null_for_a_branch_that_does_not_exist(tmp_path, plain_git):
    _, clone = _origin(tmp_path, {"paper/journal": (PAPER, {"journal.jsonl": "{}\n"}), "capture/status": (STATUS, {"status.json": "{}"})})
    rec_path = tmp_path / "tracker" / "box_pushes.json"
    now = datetime(2026, 12, 10, 1, 6, tzinfo=timezone.utc)
    got = I.fetch(repo=clone, dest=tmp_path / "linode", pushes_path=rec_path, sports_repo=tmp_path / "no-sibling", now=now)
    assert got == {"paper/journal": ["journal.jsonl"], "capture/status": ["status.json"], "live/journal": []}
    assert (tmp_path / "linode" / "capture_status" / "status.json").read_text() == "{}"
    rec = json.loads(rec_path.read_text())
    assert rec == {"checked_at": "2026-12-10T01:06:00+00:00",
                   "paths": {"paper/journal": PAPER, "capture/status": STATUS, "live/journal": None}}    # no sibling: no sports key
    assert [a["node"] for a in G.box_alerts(rec, _rows())] == ["box:linode"]                              # the record the monitor reads


def test_the_sports_telemetry_head_is_read_from_the_sibling_checkout_without_fetching_it(tmp_path, plain_git):
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    _, clone = _origin(tmp_path / "a", {"paper/journal": (PAPER, {"journal.jsonl": "{}\n"})})
    sports_origin, sports = _origin(tmp_path / "b", {"telemetry": ("2026-11-17T03:02:00+00:00", {"t.json": "{}"})})
    _g(sports, "fetch", "-q", "origin", "telemetry")
    before = sorted(p.name for p in sports.iterdir())
    rec = I.record_box_pushes({"paper/journal": PAPER}, [], tmp_path / "box_pushes.json", sports,
                              datetime(2026, 12, 10, 1, 6, tzinfo=timezone.utc))
    assert rec["paths"] == {"paper/journal": PAPER, "sports/telemetry": "2026-11-17T03:02:00+00:00"}
    assert sorted(p.name for p in sports.iterdir()) == before
    # a sibling without that ref, a sibling that is not a repository, and no sibling: the key is absent and nothing fails
    for sib in (clone, tmp_path / "a", tmp_path / "missing"):
        assert "sports/telemetry" not in I.record_box_pushes({"paper/journal": PAPER}, [], tmp_path / "box_pushes.json", sib)["paths"]


def test_an_unreachable_origin_is_recorded_as_unknown_not_as_an_old_push(tmp_path, plain_git):
    _, clone = _origin(tmp_path, {"paper/journal": (PAPER, {"journal.jsonl": "{}\n"}), "capture/status": (STATUS, {"status.json": "{}"})})
    rec_path = tmp_path / "box_pushes.json"
    I.fetch(repo=clone, dest=tmp_path / "linode", pushes_path=rec_path, sports_repo=tmp_path / "none")       # tracking refs now exist
    _g(clone, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    got = I.fetch(repo=clone, dest=tmp_path / "linode", pushes_path=rec_path, sports_repo=tmp_path / "none",
                  now=datetime(2026, 12, 10, 1, 6, tzinfo=timezone.utc))
    assert got == {"paper/journal": [], "capture/status": [], "live/journal": []}
    rec = json.loads(rec_path.read_text())
    assert rec["paths"] == {} and rec["unreachable"] == ["capture/status", "live/journal", "paper/journal"]
    assert [(a["severity"], a["node"]) for a in G.box_alerts(rec, _rows())] == [("warning", "box:fetch")]    # blind, not 'silent since Nov 16'
