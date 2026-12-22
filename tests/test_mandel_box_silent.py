"""Box silence: the Linode's last push per path (import_linode -> box_pushes.json) and the evidence graph's monitor on it.

From 2026-11-16 the box pushed nothing on any path for 24 days (it had been deleted for non-payment) and the only alert
was a capture 'outage' that read as a code problem. Since 2026-12-22 the monitor also watches the Kalshi reader's and
the pool recorder's nightly branches and the pairs journal, each by its own cadence, and reports the age of the remote
stop's file without ever alerting on it. Everything here runs on fakes: dict records, tmp files and local git
repositories; no network, and nothing is written under mandel/state."""

import json
import os
import re
import subprocess
from datetime import date, datetime, timezone
from pathlib import Path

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
    named = {"paper": "paper/journal", "status": "capture/status", "live": "live/journal", "sports": "sports/telemetry",
             "pairs": "pairs/journal", "kalshi": "kalshi/status", "rec": "rec/pmus-pools", "control": "control/desk"}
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
                            "paper/journal 2026-11-16T22:00Z, capture/status 2026-11-17T00:30Z, live/journal not yet seen, "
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


# ------------------------------------------------------------------------------ each branch by its own cadence --

FRESH = {"paper": "2026-12-23T22:00:10+00:00", "status": "2026-12-24T00:30:05+00:00"}
READ = "2026-12-24T01:10:00+00:00"       # Wednesday 20:10 in New York, after that evening's pushes


def test_the_nightly_branches_are_late_by_their_own_clock_and_a_fresh_journal_shows_the_box_is_up():
    """kalshi/status is due after the 00:20 UTC job run and rec/pmus-pools at 03:43 UTC, every night. Neither was watched
    before 2026-12-22, so a recorder that died would have gone unnoticed while its 15 session dates slipped away."""
    p = _pushes(checked=READ, **FRESH, live=None, kalshi="2026-12-22T00:41:00+00:00", rec="2026-12-22T03:43:07+00:00")
    out = {a["node"]: a for a in G.box_alerts(p, _rows())}
    assert sorted(out) == ["box:kalshi/status", "box:rec/pmus-pools"]
    k, r = out["box:kalshi/status"], out["box:rec/pmus-pools"]
    assert k["severity"] == r["severity"] == "warning"
    # 'nothing new pushed', not 'push path broken': a push commits only when a file changed, so a job with nothing new reads the same
    assert k["message"] == ("nothing new pushed, box alive: kalshi/status last pushed 2026-12-22T00:41Z (1 nightly push missed) "
                            "while paper/journal pushed 2026-12-23T22:00Z")
    assert r["message"] == ("nothing new pushed, box alive: rec/pmus-pools last pushed 2026-12-22T03:43Z (1 nightly push missed) "
                            "while paper/journal pushed 2026-12-23T22:00Z")
    assert "-u mandel-kalshi-nightly -u mandel-kalshi-push -n 30" in k["action"]
    assert "a night that changed no file in the summary directory" in k["action"] and "summary/nightly_run.json" in k["action"]
    assert "a run that is still going" in k["action"]             # six hours after the start says late, and a long job is one reason
    assert "mandel-rec-pmus-pools-push" in r["action"] and "stopped writing its summary" in r["action"]
    assert r["affected"] == "T-973" and k["affected"] == ""
    assert (k["cadence"], k["missed"], r["missed"]) == ("nightly", 1, 1) and "sessions_missed" not in k
    # on time: last night's pushes arrived and tonight's are not overdue yet
    ok = _pushes(checked=READ, **FRESH, kalshi="2026-12-23T00:41:00+00:00", rec="2026-12-23T03:43:07+00:00")
    assert G.box_alerts(ok, _rows(), today=date(2026, 12, 24)) == []


def test_a_late_nightly_branch_with_nothing_pushed_since_does_not_claim_the_box_is_up():
    """Sunday morning. The journals last pushed on Friday evening and no session has ended since, so they are on time and
    say nothing about the weekend. A nightly push that did not arrive is then a warning in its own words: it is not a
    broken push beside a living box (nothing shows the box alive), and one missed night is not a silent box."""
    p = _pushes(checked="2026-12-20T15:00:00+00:00", paper="2026-12-18T22:00:10+00:00", status="2026-12-19T00:30:05+00:00", live=None,
                kalshi="2026-12-19T00:41:00+00:00")
    out = G.box_alerts(p, _rows())
    assert [(a["severity"], a["node"]) for a in out] == [("warning", "box:kalshi/status")]
    assert out[0]["message"] == ("no push when one was due: kalshi/status last pushed 2026-12-19T00:41Z (1 nightly push missed); no branch "
                                 "that is on time now has pushed since 2026-12-20T00:20Z, so this does not show whether the box is up")
    assert out[0]["action"].startswith("check the Linode is running in the Cloud Manager; if it is, on the Linode: journalctl -u mandel-kalshi-nightly ")
    # the recorder's 03:43 push of the same night did arrive: the box was up after the Kalshi push was due
    p["paths"]["rec/pmus-pools"] = "2026-12-20T03:43:07+00:00"
    out = G.box_alerts(p, _rows())
    assert [a["node"] for a in out] == ["box:kalshi/status"]
    assert out[0]["message"].startswith("nothing new pushed, box alive: kalshi/status") and out[0]["message"].endswith("while rec/pmus-pools pushed 2026-12-20T03:43Z")
    assert "Cloud Manager" not in out[0]["action"]                                   # the box was up three hours after that push was owed


def test_dark_journals_stay_one_critical_line_whatever_the_nightly_branches_did():
    """The floor. Every journal two ended sessions behind was one critical line before the nightly branches were watched,
    and it still is, at the same moment: watching more branches must never make this line later or milder. What the
    nightly branches change is what the line can truthfully say about the box."""
    old = dict(paper="2026-12-11T22:00:10+00:00", status="2026-12-12T00:30:05+00:00", kalshi="2026-12-15T00:30:00+00:00", rec="2026-12-15T03:43:07+00:00")
    # Wednesday 03:00 in New York: the journals missed Monday and Tuesday; the nightly branches pushed on Monday night and missed Tuesday night
    a = G.box_alerts(_pushes(checked="2026-12-16T08:00:00+00:00", **old), _rows())
    assert [(x["severity"], x["node"]) for x in a] == [("critical", "box:linode")]
    assert a[0]["message"] == ("the Linode's journals have pushed nothing since 2026-12-12T00:30Z (2 weekday sessions missed) and no other branch is "
                               "on time; last push per path: paper/journal 2026-12-11T22:00Z, capture/status 2026-12-12T00:30Z, "
                               "kalshi/status 2026-12-15T00:30Z, rec/pmus-pools 2026-12-15T03:43Z")
    assert "Cloud Manager" in a[0]["action"] and a[0]["sessions_missed"] == 2 and a[0]["status_day"] == "2026-12-11"
    assert a[0]["affected"] == ", ".join(sorted(MANDEL_BOX + ["T-973"]))                  # the recorder's branch is late too: its test is named
    # the same journals with no nightly branch on the record are the same one critical line, as before 2026-12-22
    bare = G.box_alerts(_pushes(checked="2026-12-16T08:00:00+00:00", paper=old["paper"], status=old["status"]), _rows())
    assert [(x["severity"], x["node"], x["sessions_missed"]) for x in bare] == [("critical", "box:linode", 2)]
    # nightly branches that stopped when the journals did: the old sentence, word for word
    same = dict(old, kalshi="2026-12-11T00:41:00+00:00", rec="2026-12-11T03:43:07+00:00")
    b = G.box_alerts(_pushes(checked="2026-12-16T08:00:00+00:00", **same), _rows())
    assert [x["node"] for x in b] == ["box:linode"]
    assert b[0]["message"].startswith("the Linode has pushed nothing since 2026-12-12T00:30Z (2 weekday sessions missed); last push per path: ")


def test_dark_journals_beside_an_on_time_nightly_branch_are_critical_and_the_box_is_up():
    """The paper and capture units dark for weeks while the Kalshi reader still pushes. The box is up, so nobody should
    look for it in the Cloud Manager; Mandel is as blind on its trading arms as with the box gone, so it is still critical
    (two warnings here would be milder than the same journals earned before the reader's branch was watched)."""
    out = G.box_alerts(_pushes(paper=PAPER, status=STATUS, live=None, kalshi="2026-12-10T00:41:00+00:00", rec="2026-12-08T03:43:07+00:00"), _rows())
    assert [(a["severity"], a["node"]) for a in out] == [("critical", "box:linode")]
    assert out[0]["message"] == ("Mandel's journals on the Linode have pushed nothing since 2026-11-17T00:30Z (16 weekday sessions missed) while "
                                 "kalshi/status still arrives, so the box is up; last push per path: paper/journal 2026-11-16T22:00Z, "
                                 "capture/status 2026-11-17T00:30Z, live/journal not yet seen, kalshi/status 2026-12-10T00:41Z, "
                                 "rec/pmus-pools 2026-12-08T03:43Z")
    assert "Cloud Manager" not in out[0]["action"] and "systemctl list-timers" in out[0]["action"]
    assert out[0]["affected"] == ", ".join(sorted(MANDEL_BOX + ["T-973"]))                 # the recorder missed last night as well
    ok = G.box_alerts(_pushes(paper=PAPER, status=STATUS, kalshi="2026-12-10T00:41:00+00:00", rec="2026-12-09T03:43:07+00:00"), _rows())
    assert [a["node"] for a in ok] == ["box:linode"] and ok[0]["affected"] == ", ".join(MANDEL_BOX)   # the recorder on time: its test is not claimed
    # the sports telemetry as the only sign of life, with a nightly branch that pushed after the journals stopped and is late now
    sp = G.box_alerts(_pushes(paper=PAPER, status=STATUS, kalshi="2026-12-01T00:41:00+00:00", sports="2026-12-09T23:10:00+00:00"), _rows())
    assert sp[0]["message"].startswith("Mandel's journals on the Linode have pushed nothing since 2026-11-17T00:30Z (16 weekday sessions missed) "
                                       "while sports/telemetry still arrives, so the box is up")


def test_the_pairs_journals_own_count_never_holds_back_the_critical_line():
    """Read on Monday 2026-12-28 after the close. Every journal last pushed on Wednesday evening; Thursday (a 13:00 close)
    and Monday have ended since. By its own count the pairs journal owes nothing for the early close and is on time,
    and that must not turn a box that has pushed nothing for two sessions into no alert at all."""
    p = _pushes(checked="2026-12-28T21:30:00+00:00", paper="2026-12-23T22:00:10+00:00", status="2026-12-24T00:30:05+00:00", pairs="2026-12-23T22:10:08+00:00")
    assert G.push_lateness("pairs/journal", datetime.fromisoformat(p["paths"]["pairs/journal"]), datetime.fromisoformat(p["checked_at"]))["late"] is False
    out = G.box_alerts(p, _rows())
    assert [(a["severity"], a["node"]) for a in out] == [("critical", "box:linode")]
    assert out[0]["message"].startswith("the Linode has pushed nothing since 2026-12-24T00:30Z (2 weekday sessions missed); last push per path: ")


def test_the_remote_stops_file_is_never_an_alert_and_never_proof_that_the_box_is_up():
    """control/desk is written from a cloud session and only read by the box. A halt asked for during an outage makes it
    the newest branch of all: read as a push from the box it would turn 'the Linode has pushed nothing' into 'the box is
    up', at the one moment that matters."""
    b = G.box_alerts(_pushes(paper=PAPER, status=STATUS, live=None, control="2026-12-09T23:10:00+00:00"), _rows())
    assert [(a["severity"], a["node"]) for a in b] == [("critical", "box:linode")]
    assert b[0]["message"] == ("the Linode has pushed nothing since 2026-11-17T00:30Z (16 weekday sessions missed); last push per path: "
                               "paper/journal 2026-11-16T22:00Z, capture/status 2026-11-17T00:30Z, live/journal not yet seen")
    assert "control/desk" not in b[0]["last_push"] and "Cloud Manager" in b[0]["action"]
    one = G.box_alerts(_pushes(paper="2026-12-09T22:00:10+00:00", status=STATUS, control="2026-12-09T23:10:00+00:00"), _rows())
    assert [a["node"] for a in one] == ["box:capture/status"] and "while paper/journal pushed" in one[0]["message"]
    # a weekend, a late nightly branch, and only the control file newer than its due time: nothing from the box shows the box alive
    lone = G.box_alerts(_pushes(checked="2026-12-20T15:00:00+00:00", paper="2026-12-18T22:00:10+00:00", status="2026-12-19T00:30:05+00:00",
                                kalshi="2026-12-19T00:41:00+00:00", control="2026-12-20T10:00:00+00:00"), _rows())
    assert [a["node"] for a in lone] == ["box:kalshi/status"] and lone[0]["message"].startswith("no push when one was due: ")
    assert "control/desk" not in lone[0]["message"]
    fresh = dict(paper="2026-12-09T22:00:10+00:00", status="2026-12-10T00:30:05+00:00")
    for control in ("2026-08-01T00:00:00+00:00", "soon", None):                   # months old, unreadable, never written
        assert G.box_alerts(_pushes(**fresh, control=control), _rows(), today=date(2026, 12, 10)) == []
    assert G.box_alerts({**_pushes(**fresh), "unreachable": ["control/desk"]}, _rows()) == []
    both = {**_pushes(status="2026-12-10T00:30:05+00:00"), "unreachable": ["control/desk", "paper/journal"]}
    blind = G.box_alerts(both, _rows())
    assert [a["node"] for a in blind] == ["box:fetch"] and "control/desk" not in blind[0]["message"] and "blind on it" in blind[0]["message"]


def test_a_branch_that_has_never_been_pushed_is_not_yet_seen_and_never_silent():
    fresh = dict(paper="2026-12-09T22:00:10+00:00", status="2026-12-10T00:30:05+00:00")
    p = _pushes(**fresh, live=None, pairs=None, kalshi=None, rec=None)
    assert G.box_alerts(p, _rows(), today=date(2026, 12, 10)) == []
    msg = G.box_report(p)["message"]
    for b in ("live/journal", "pairs/journal", "kalshi/status", "rec/pmus-pools"):
        assert f"{b} not yet seen" in msg
    assert "silent" not in msg and "never pushed" not in msg
    # with every seen branch silent, the unseen ones are listed as not yet seen in the one critical line and do not count
    dark = G.box_alerts(_pushes(paper=PAPER, status=STATUS, live=None, pairs=None, kalshi=None, rec=None), _rows())
    assert [a["node"] for a in dark] == ["box:linode"]
    assert dark[0]["message"].endswith("live/journal not yet seen, pairs/journal not yet seen, kalshi/status not yet seen, rec/pmus-pools not yet seen")
    assert dark[0]["affected"] == ", ".join(MANDEL_BOX)                  # T-973 is not claimed for a recorder never seen


def test_the_pairs_journal_is_due_after_every_full_session_and_skips_early_closes():
    rows = _rows() + [{"id": "T-958", "owner": "Mandel", "strategy": "T-958", "mode": "paper", "state": "running", "source": "pairs journal",
                       "progress": 0.0}]
    out = G.box_alerts(_pushes(checked="2026-12-19T01:06:00+00:00", paper="2026-12-18T22:00:10+00:00", status="2026-12-19T00:30:05+00:00",
                               pairs="2026-12-16T22:10:08+00:00"), rows)
    assert [(a["severity"], a["node"], a["affected"]) for a in out] == [("warning", "box:pairs/journal", "T-958")]
    assert out[0]["message"] == ("push path broken, box alive: pairs/journal last pushed 2026-12-16T22:10Z (2 full weekday sessions missed) "
                                 "while paper/journal pushed 2026-12-18T22:00Z")
    assert "mandel-pairs-journal" in out[0]["action"] and out[0]["sessions_missed"] == 2 and out[0]["cadence"] == "session"
    # Thursday 2026-12-24 closes at 13:00 and the arm's one slot is 15:44, so it writes nothing that day; Friday is Christmas.
    # Read on Monday 12-28 at 16:30 New York, after the close and before the 17:10 push: one full session missed, not two.
    after_holiday = _pushes(checked="2026-12-28T21:30:00+00:00", paper="2026-12-24T22:00:10+00:00", status="2026-12-25T00:30:05+00:00",
                            pairs="2026-12-23T22:10:08+00:00")
    assert G.box_alerts(after_holiday, rows) == []
    assert "T-958" in G.box_tests(rows) and G.box_tests(rows, ["pairs/journal"]) == ["T-958"]


def test_the_pairs_arm_writes_a_row_on_every_full_session_which_is_why_its_branch_is_due_then(tmp_path, monkeypatch):
    """The cadence above rests on this. On an ordinary session the 15:44 run journals one decision row (action none), so
    the 17:10 push has something to commit on every full-session evening, not only around FOMC days. On a 13:00 close
    the same run is outside the close window and decides nothing. A pin that writes other rows as well (a heartbeat on
    every run) only adds pushes, so the monitor keeps the lenient count. If the arm stops writing the decision row,
    change BOX_CADENCE['pairs/journal'] with it."""
    pytest.importorskip("httpx")
    import datetime as dt
    from mandel.live import pairs as P

    class Api:
        live = False

        def calendar(self, start, end):
            d, out = date.fromisoformat(start), []
            while d <= date.fromisoformat(end):
                if d.weekday() < 5 and d != date(2026, 12, 25):
                    out.append({"date": d.isoformat(), "close": "13:00" if d == date(2026, 12, 24) else "16:00"})
                d += dt.timedelta(days=1)
            return out

        def positions(self):
            return []

    for k, v in (("STATE", tmp_path), ("JOURNAL", tmp_path / "j.jsonl"), ("KILL", tmp_path / "KILL"), ("HELD", tmp_path / "pairs.json")):
        monkeypatch.setattr(P, k, v)
    P.phase_close(Api(), False, dt.datetime(2026, 12, 22, 15, 44, 5, tzinfo=P.ET))
    rows = [json.loads(line) for line in (tmp_path / "j.jsonl").read_text().splitlines()]
    decided = [(r["action"], r["day"], r["dry_run"]) for r in rows if r["kind"] == "pairs.decision"]
    assert decided == [("none", "2026-12-22", False)]              # rows of another kind (a heartbeat) are not this test's business
    P.phase_close(Api(), False, dt.datetime(2026, 12, 24, 15, 44, 5, tzinfo=P.ET))
    rows = [json.loads(line) for line in (tmp_path / "j.jsonl").read_text().splitlines()]
    assert [r["day"] for r in rows if r["kind"] == "pairs.decision"] == ["2026-12-22"]   # the early close: no decision, so no push is owed
    assert date(2026, 12, 24) in G.NYSE_EARLY_CLOSES and G.BOX_CADENCE["pairs/journal"] == {"kind": "session", "full_only": True}


def test_the_report_line_gives_every_branch_as_read_and_is_not_an_alert():
    p = _pushes(paper="2026-12-09T22:00:10+00:00", status="2026-12-10T00:30:05+00:00", live=None, pairs=None, kalshi="2026-12-08T00:41:00+00:00",
                rec=None, control="2026-12-09T23:10:00+00:00", sports="2026-12-09T23:00:00+00:00")
    r = G.box_report(p)
    assert (r["severity"], r["kind"], r["node"], r["id"]) == ("info", "box-report", "box:paths", "box-report:box:paths")
    assert r["message"] == ("box branches as read 2026-12-10T01:06Z: paper/journal 2026-12-09T22:00Z; capture/status 2026-12-10T00:30Z; "
                            "live/journal not yet seen; pairs/journal not yet seen; kalshi/status 2026-12-08T00:41Z (late: 1 nightly push missed); "
                            "rec/pmus-pools not yet seen; sports/telemetry 2026-12-09T23:00Z (as of the sibling checkout's last fetch); "
                            "control/desk last written 2026-12-09T23:10Z, 2 hours before this read (written from here and only read by the "
                            "box: its age is reported and it is never an alert)")
    assert r["n_affected"] == 0 and r["action"].startswith("none")
    assert r["paths"]["live/journal"] == {"last_push": None, "state": "not yet seen"}
    assert r["paths"]["kalshi/status"] == {"last_push": "2026-12-08T00:41:00+00:00", "state": "late"}
    assert r["paths"]["paper/journal"]["state"] == "on time" and r["paths"]["control/desk"]["state"] == "written from here"
    assert r["paths"]["sports/telemetry"]["state"] == "not watched"
    # ages: under an hour, hours, then days
    assert "control/desk last written 2026-12-10T00:30Z, under an hour before" in G.box_report(_pushes(control="2026-12-10T00:30:00+00:00"))["message"]
    assert ", 1 hour before this read" in G.box_report(_pushes(control="2026-12-10T00:06:00+00:00"))["message"]
    assert ", 25 hours before this read" in G.box_report(_pushes(control="2026-12-09T00:06:00+00:00"))["message"]
    assert ", 9.0 days before this read" in G.box_report(_pushes(control="2026-12-01T01:06:00+00:00"))["message"]
    # unknown is said as unknown, and a record that cannot be read has no report (box_alerts says the monitor is blind)
    blind = G.box_report({"checked_at": CHECKED, "paths": {"capture/status": "soon", "control/desk": None}, "unreachable": ["paper/journal"]})
    assert blind["message"] == ("box branches as read 2026-12-10T01:06Z: paper/journal unknown (the fetch failed); "
                                "capture/status unknown (the time does not parse); control/desk not yet seen")
    for bad in ({}, None, {"checked_at": "not a time", "paths": {}}, {"checked_at": CHECKED, "paths": None}):
        assert G.box_report(bad) is None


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


def test_run_adds_the_report_line_and_no_alert_for_the_control_file_or_an_unseen_branch(tmp_path, monkeypatch):
    out = _tracker_dir(tmp_path, monkeypatch, _pushes(paper="2026-12-09T22:00:10+00:00", status="2026-12-10T00:30:05+00:00", live=None, pairs=None,
                                                    rec=None, control="2026-12-09T23:10:00+00:00"))
    G.run(date(2026, 12, 10), out)
    alerts = json.loads((out / "alerts.json").read_text())
    assert not [a for a in alerts if a["kind"] == "box"]
    rep = [a for a in alerts if a["kind"] == "box-report"]
    assert len(rep) == 1 and rep[0]["severity"] == "info"
    assert "control/desk last written 2026-12-09T23:10Z" in rep[0]["message"] and "rec/pmus-pools not yet seen" in rep[0]["message"]
    assert alerts.index(rep[0]) > max(i for i, a in enumerate(alerts) if a["severity"] != "info")      # below everything that asks for action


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
    assert got == {"paper/journal": ["journal.jsonl"], "capture/status": ["status.json"], "live/journal": [], "pairs/journal": []}
    assert (tmp_path / "linode" / "capture_status" / "status.json").read_text() == "{}"
    rec = json.loads(rec_path.read_text())
    assert rec == {"checked_at": "2026-12-10T01:06:00+00:00",                                           # no sibling: no sports key
                   "paths": {"paper/journal": PAPER, "capture/status": STATUS, "live/journal": None, "pairs/journal": None,
                             "kalshi/status": None, "rec/pmus-pools": None, "control/desk": None}}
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
    assert got == {"paper/journal": [], "capture/status": [], "live/journal": [], "pairs/journal": []}
    rec = json.loads(rec_path.read_text())
    assert rec["paths"] == {} and rec["unreachable"] == ["capture/status", "control/desk", "kalshi/status", "live/journal", "pairs/journal",
                                                         "paper/journal", "rec/pmus-pools"]
    assert [(a["severity"], a["node"]) for a in G.box_alerts(rec, _rows())] == [("warning", "box:fetch")]    # blind, not 'silent since Nov 16'


# ------------------------------------------------------------- the operator document and the box diagnostic --

ROOT = Path(__file__).resolve().parents[1]
OPS, DIAG = ROOT / "mandel" / "OPERATIONS.md", ROOT / "deploy" / "box_diag.sh"


def _section(text, heading):
    """The body of one markdown section: from its heading line to the next heading of the same or a higher level. Lines
    inside a fenced block are never headings (a shell comment starts with '#' too)."""
    lines = text.splitlines()
    start = next(n for n, line in enumerate(lines) if line.startswith(heading))
    level, out, fenced = len(heading) - len(heading.lstrip("#")), [], False
    for line in lines[start + 1:]:
        if line.startswith("```"):
            fenced = not fenced
        hashes = len(line) - len(line.lstrip("#"))
        if not fenced and 0 < hashes <= level and line[hashes:hashes + 1] == " ":
            break
        out.append(line)
    return "\n".join(out)


def test_the_look_first_line_and_the_diagnostic_measure_the_kalshi_data_directory():
    """The Kalshi reader keeps every raw response and nothing prunes them. A full disk stops every journal on the box
    (the table under the look-first line says so), and neither the line nor the diagnostic measured that directory."""
    look = [line for line in OPS.read_text().splitlines() if line.startswith("ssh USER@HOST '")]
    assert len(look) == 1 and re.search(r"du -sh [^;]*~/mandel-kalshi-data[^;]* 2>/dev/null;", look[0])
    for unit in {u for v in G.BOX_PUSH_UNITS.values() for u in v.split() if u != "-u"} - {"mandel-rec-pmus-pools"}:
        assert f"-u {unit} " in look[0], unit                      # every push unit an alert names is in the one line to run first
    diag = DIAG.read_text()
    disk = [line for line in diag.splitlines() if line.startswith('echo "== 2 disk')]
    assert len(disk) == 1 and re.search(r"du -sh [^;]*~/mandel-kalshi-data[^;]* 2>/dev/null", disk[0])
    assert "~/mandel-capture-data" in disk[0] and "/opt/sportsbot/data" in disk[0]                   # nothing measured before was dropped
    pins = [line for line in diag.splitlines() if line.startswith('echo "== 10 ')]
    assert len(pins) == 1 and "mandel-kalshi" in pins[0] and "mandel-pairs" in pins[0] and "~/mandel-pairs-state" in pins[0]
    # how the reader's last night went: the runner's own record, which holds module names and exit codes and is pushed anyway
    assert "head -n 40 ~/mandel-kalshi-data/summary/nightly_run.json 2>/dev/null ||" in pins[0]
    assert subprocess.run(["bash", "-n", str(DIAG)], capture_output=True).returncode == 0
    # sizes, names and counts only: the reader's key files are never opened, and no env file is ever printed
    assert "mandel-kalshi.env" not in diag and "mandel-kalshi.pem" not in diag and not re.search(r"\bcat\s+/etc/mandel", diag)
    # what was added reads the box's own disk: the script asks GitHub, the data sources and the broker no more often than before
    asks = {w: diag.count(w) for w in ("push --dry-run", "ls-remote", "curl ", "ssh -o", ".venv/bin/python")}
    assert asks == {"push --dry-run": 2, "ls-remote": 2, "curl ": 2, "ssh -o": 1, ".venv/bin/python": 1}


def test_operations_says_what_is_not_in_use_what_ran_once_and_what_was_dropped():
    ops = OPS.read_text()
    cycle = _section(ops, "### The daily cycle timer: not in use")
    assert "mandel-cycle.timer" in cycle and "Do not install it" in cycle
    assert "enable --now mandel-cycle.timer" not in ops and "/etc/systemd/system/mandel-cycle" not in ops and "06:40:00" not in ops
    assert "install the systemd timer" not in ops and "Run it in the daily cycle" not in ops
    quotes = _section(ops, "### One-off quote check")
    assert "deploy/quotes/run.sh" in quotes and "no timer" in quotes and "capture/quotes" in quotes and "one-off" in quotes.lower()
    # the by-hand reset command was never built: the text no longer promises it
    assert "no command yet" not in ops.lower() and "on the list of open items" not in ops
    reset = next(par for par in ops.split("\n\n") if "records a reset by hand" in par)
    assert "dropped" in reset and "mv ~/mandel-paper-state/spread.json" in ops                        # the two set-aside lines stay


def test_operations_states_that_local_only_bundles_do_not_survive_a_container():
    body = _section(OPS.read_text(), "## Local-only bundles do not survive a container")
    assert "in_git" in body and "container" in body and "fetched again" in body and "registration" in body
    assert len(body.split()) < 260                                                                     # one short section


def test_operations_gives_every_branch_its_push_time_and_its_rule():
    ops = OPS.read_text()
    rows = {m.group(1): line for line in ops.splitlines() if (m := re.match(r"\| `([a-z]+/[a-z-]+)` \|", line))}
    assert set(rows) == set(I.WATCHED) | {"capture/quotes"}
    assert "17:00 New York" in rows["paper/journal"] and "17:00 New York" in rows["live/journal"] and "17:10 New York" in rows["pairs/journal"]
    assert "19:30 New York" in rows["capture/status"]
    assert "00:20 UTC" in rows["kalshi/status"] and "19:40 New York" in rows["kalshi/status"] and "03:43 UTC" in rows["rec/pmus-pools"]
    assert "never an alert" in rows["control/desk"] and "not watched" in rows["capture/quotes"]
    for branch, unit in G.BOX_PUSH_UNITS.items():
        assert unit.split()[-1] in rows[branch] or unit.split()[0] in rows[branch], branch
    assert "not yet seen" in ops and "only when a file changed" in ops
    # the pairs journal is watched from the start; the old instruction to add it by hand later is gone
    assert "move `pairs/journal` into" not in ops
    silent = _section(ops, "## When the box goes silent, and rebuilding it")
    assert "### 1. Look" in silent and "kalshi/status" in ops


def test_the_operator_files_keep_to_plain_text_rules():
    for f in (OPS, DIAG, ROOT / "mandel" / "live" / "evidence_graph.py", ROOT / "mandel" / "live" / "import_linode.py"):
        text = f.read_text()
        assert "\u2014" not in text and "\u2013" not in text, f.name                                # no em or en dashes
        assert not re.search(r"/home/[a-z]|/tmp/|/Users/", text), f.name                              # no path of the machine it was written on

