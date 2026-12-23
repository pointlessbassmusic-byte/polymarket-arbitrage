"""Live evidence graph: wiring, stream health propagation, shared exposure, readiness and checkpoint sizing, and the
cadence each box branch is held to."""

import json
import re
import shutil
import subprocess
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pytest

from mandel.live import evidence_graph as G

TODAY = date(2026, 10, 20)


def _rows():
    return [{"id": "T-559", "owner": "Mandel", "strategy": "cal", "mode": "paper", "state": "running", "progress": 0.1},
            {"id": "T-542", "owner": "Mandel", "strategy": "parity", "mode": "forward", "state": "stalled", "progress": 0.1},
            {"id": "H-orb-qqq", "owner": "Hurst", "strategy": "orb", "mode": "paper", "state": "running", "progress": 1.0,
             "n_now": 60, "n_target": 60, "unit": "sessions"},
            {"id": "H-bounce-short", "owner": "Hurst", "strategy": "bounce", "mode": "live", "state": "running", "progress": None}]


def test_stale_stream_flags_downstream_and_live_is_critical():
    bundles = {"options-chain-SPX-2026-10-14": {}, "options-chain-SPX-2026-10-15": {}}
    g = G.build_graph(_rows(), bundles, TODAY, child_as_of="2026-10-01")
    assert G.downstream(g, "stream:options-chain-SPX") == ["T-542"]
    alerts = {a["node"]: a for a in G.monitors(g, _rows(), TODAY)}
    assert alerts["stream:options-chain-SPX"]["severity"] == "warning"
    # the child's figures are 19 days old: its recorder is stale, and the live bounce-short reads it -> critical
    assert alerts["stream:child:Hurst:kalshi-perp-books"]["severity"] == "critical"
    assert "H-bounce-short" in alerts["stream:child:Hurst:kalshi-perp-books"]["affected"]


def test_shared_account_and_factor_and_checkpoint():
    g = G.build_graph(_rows(), {}, TODAY, child_as_of="2026-10-20")
    alerts = {a["node"]: a for a in G.monitors(g, _rows(), TODAY)}
    assert alerts["account:alpaca-paper-1"]["severity"] == "warning"           # Hurst and Mandel in one account
    assert "T-559" in alerts["factor:us-equity-beta"]["affected"]
    assert alerts["H-orb-qqq"]["kind"] == "checkpoint" and alerts["H-orb-qqq"]["severity"] == "action"
    assert any(a["kind"] == "contradiction" for a in alerts.values())


def test_data_readiness_counts_capture_days_and_prefixes():
    b = {"fred-DTB3": {}, "options-chain-SPX-2026-10-14": {}, "options-chain-SPX-2026-10-15": {}}
    r, miss = G.data_readiness("options-chain-SPX-<date> (daily capture), fred-DTB3", b, "daily chain capture, 30 days")
    assert r == pytest.approx((2 / 30 + 1) / 2) and miss == ["options-chain-SPX-<date> (2/30)"]
    assert G.data_readiness("fred-DTB3, daily-history-SPY", b)[0] == pytest.approx(0.5)
    assert G.data_readiness("a forecast book", b)[0] is None


def test_inconclusive_without_new_data_is_discounted_and_forward_tests_are_not_ranked():
    b = {"daily-history-SPY": {"created_at": "2026-10-14T00:00:00"}}
    reg = [{"id": "T-1", "status": "inconclusive", "trial": {"data": "daily-history-SPY", "min_n": 100}, "results": ["X-1"]},
           {"id": "T-2", "status": "inconclusive", "trial": {"data": "daily-history-SPY", "min_n": 100}, "results": ["X-2"]},
           {"id": "T-3", "status": "blocked", "trial": {"data": "daily-history-SPY", "procedure": "forward test", "min_n": 20}}]
    out = {x["id"]: x for x in G.next_tests(reg, b, result_times={"X-1": "2026-10-15", "X-2": "2026-10-13"})}
    assert out["T-2"]["new_data"] is True and out["T-1"]["new_data"] is False
    assert out["T-2"]["score"] == pytest.approx(out["T-1"]["score"] * 5, abs=0.005)
    assert "T-3" not in out


def test_checkpoint_size_is_fractional_kelly_shrunk_by_dsr():
    fw = {"in_sample": False}
    assert G.checkpoint_size(0.001, 0.0001, dsr=0.4, cap_usd=5000, **fw) == 0           # DSR below 0.5: nothing
    assert G.checkpoint_size(-0.001, 0.0001, dsr=0.99, cap_usd=5000, **fw) == 0
    assert G.checkpoint_size(0.0001, 0.0001, dsr=1.0, cap_usd=5000, **fw) == pytest.approx(1250)   # 0.25 x 1 x 5000
    assert G.checkpoint_size(0.0001, 0.0001, dsr=0.75, cap_usd=5000, **fw) == pytest.approx(625)
    assert G.checkpoint_size(0.01, 0.0001, dsr=1.0, cap_usd=5000, **fw) == 5000         # capped


def test_checkpoint_size_discounts_in_sample_evidence_by_default():
    assert G.checkpoint_size(0.0001, 0.0001, dsr=1.0, cap_usd=5000) == pytest.approx(550)    # 0.44 x 1250


def test_posterior_edge_moves_from_the_discounted_prior_to_the_forward_mean():
    assert G.posterior_edge(0.1) == pytest.approx(0.044)                                # no forward data: k d_is
    n0 = 1 / (0.0558 * 0.1) ** 2
    assert G.posterior_edge(0.1, round(n0), -0.044) == pytest.approx(0.0, abs=1e-5)     # equal weight at n0
    assert G.posterior_edge(2.0, 30, 0.0) == pytest.approx(0.44 * 2.0 * n_floor(2.0) / (n_floor(2.0) + 30))
    assert G.posterior_edge(0.0, 50, 0.3) == 0.0
    with pytest.raises(ValueError):
        G.posterior_edge(0.1, -1)


def n_floor(d):
    return max(30.0, 1 / (0.0558 * d) ** 2)


def test_capture_status_freshens_streams():
    b = {"options-chain-SPX-2026-10-15": {}, "fred-DTB3": {"created_at": "2026-10-15T00:00:00"}}
    st = {"families": {"options-chain-SPX": {"latest": "2026-10-19", "count": 3}}, "undated": {"fred-DTB3": "2026-10-19T22:00:00"}}
    m = G.apply_capture_status(b, st)
    assert G.stream_health("options-chain-SPX", m, TODAY, None)["state"] == "ok"
    assert G.stream_health("fred-DTB3", m, TODAY, None)["state"] == "ok"
    assert G.stream_health("options-chain-SPX", b, TODAY, None)["state"] == "stale"


def test_stale_family_alerts_respect_each_streams_publication_cadence():
    """FINRA short interest settles twice a month and publishes 8 business days later: 23 quiet days are normal and were a
    false 'restart the capture' alert on 2026-10-22. A daily capture family still alerts after 3 days."""
    reg = [{"id": "T-636", "status": "blocked", "trial": {"data": "finra-short-interest-<date>"}},
           {"id": "T-999", "status": "blocked", "trial": {"data": "options-chain-VIX-<date>"}}]
    b = {"finra-short-interest-2026-09-30": {}, "options-chain-VIX-2026-10-14": {}}
    out = {a["node"]: a for a in G.stale_family_alerts(b, reg, date(2026, 10, 23), set())}
    assert "stream:finra-short-interest" not in out and "stream:options-chain-VIX" in out      # 23 days: within cadence
    out2 = {a["node"]: a for a in G.stale_family_alerts(b, reg, date(2026, 11, 2), set())}
    assert "stream:finra-short-interest" in out2                                                # 33 days: late
    assert not G.stale_family_alerts(b, [], date(2026, 11, 2), set())                           # no blocked theory needs it


def test_many_families_stale_from_one_date_collapse_into_one_critical_outage():
    """2026-10-21..23: the capture box's options-fetch died at import and fourteen 'no data since 2026-10-20' warnings read
    as noise. Five or more families stale from the same date are one event: a critical outage, the rest demoted to info."""
    def st(fam, latest):
        a = G._alert("warning", "stream", f"stream:{fam}", f"{fam}: no data since {latest}", ["T-54"], "restart the capture")
        a["latest"] = latest
        return a
    alerts = [st(f, "2026-10-20") for f in ("options-chain-SPX", "options-chain-SPY", "options-chain-VIX", "social-reddit",
                                             "deribit-book-BTC", "polymarket-books")] + [st("finra-short-interest", "2026-09-30")]
    alerts.append(G._alert("warning", "account", "account:x", "shared", [], ""))
    out = G.collapse_outage(alerts)
    o = [a for a in out if a["kind"] == "outage"]
    assert len(o) == 1 and o[0]["severity"] == "critical" and o[0]["node"] == "capture:2026-10-20" and len(o[0]["families"]) == 6
    assert "T-54" in o[0]["affected"]
    assert all(a["severity"] == "info" for a in out if a.get("latest") == "2026-10-20")
    assert next(a for a in out if a.get("latest") == "2026-09-30")["severity"] == "warning"     # a lone stale stream is not an outage
    assert len(G.collapse_outage(alerts[:4])) == 4                                             # fewer than 5: unchanged


def test_need_count_prefers_the_stated_requirement_and_out_of_reach_data_is_never_ready():
    """2026-10-29: T-376 ('Needs at least 60 daily SPX chain captures; 1 day exists') scored data-ready on the '1 day', and
    T-717 (paid CME DataMine settlements) scored ready because its bundle names matched."""
    assert G._need_count("Needs at least 60 daily SPX chain captures; 1 day exists (2026-10-14)") == 60
    assert G._need_count("daily chain capture, 30 days") == 30
    assert G._need_count("12 intraday 0DTE capture days; 3 so far") == 12
    assert G._need_count("the user's fee tier") is None
    b = {"options-surface-2026-10-14": {}, "fred-DTB3": {}}
    r, miss = G.data_readiness("options-surface-<day> for _SPX, fred-DTB3", b, "Needs at least 60 daily SPX chain captures; 1 day exists")
    assert r == pytest.approx((1 / 60 + 1) / 2) and miss == ["options-surface-<day> (1/60)"]
    r2, miss2 = G.data_readiness("cme-fx-option-settlements-<ccy> (DataMine, paid), fred-DTB3", b, "")
    assert r2 == 0.0 and "out of reach" in miss2[0]


def test_blocked_theory_with_its_data_present_ranks_like_an_inconclusive_one():
    b = {"daily-history-SPY": {"created_at": "2026-10-14T00:00:00"}}
    reg = [{"id": "T-1", "status": "inconclusive", "trial": {"data": "daily-history-SPY", "min_n": 100}, "results": ["X-1"]},
           {"id": "T-2", "status": "blocked", "blocked_on": "", "trial": {"data": "daily-history-SPY", "min_n": 100}},
           {"id": "T-3", "status": "blocked", "blocked_on": "", "trial": {"data": "daily-history-SPY, daily-history-QQQ", "min_n": 100}}]
    out = {x["id"]: x for x in G.next_tests(reg, b, result_times={"X-1": "2026-10-15"})}
    assert out["T-2"]["unblocked"] is True and out["T-2"]["score"] > out["T-1"]["score"]        # data arrived: full weight; T-1 has no new data
    assert out["T-3"]["score"] == pytest.approx(out["T-2"]["score"] * 0.5 * 0.5, abs=0.01)     # half the data, blocked weight


def test_a_named_fetch_or_refetch_keeps_a_blocked_theory_from_reading_ready():
    b = {"sec-submissions-b1": {}, "fja-sp500-components": {}}
    r, miss = G.data_readiness("sec-submissions-b* (re-fetched with items), fja-sp500-components", b, "8-K acceptance datetimes (free submissions re-fetch with 'items')")
    assert r == 0.5 and "fetch" in miss[0]
    r2, _ = G.data_readiness("sec-submissions-b*, fja-sp500-components", b, "")
    assert r2 == 1.0


def _daily(tmp_path, runs):
    p = tmp_path / "daily.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in runs) + "\n")
    return p


def _ledger(tmp_path, rows):
    p = tmp_path / "ledger.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return p


FAIL = {"step": "options-fetch", "rc": 1, "tail": ["  import pandas as pd", "ModuleNotFoundError: No module named 'pandas'"]}
OK = {"step": "options-fetch", "rc": 0, "tail": []}


def test_outage_alert_reads_the_box_log_and_the_ledgered_remediation(tmp_path):
    """The alert used to say 'tail the log on the Linode'; the log is imported, so the alert names the failing step and
    cause itself. A ledgered fix is unverified until a run after deployed_at is clean; severity stays critical."""
    daily = _daily(tmp_path, [{"ts": "2026-10-20T22:30:00+00:00", "steps": [OK]},
                              {"ts": "2026-10-21T22:30:00+00:00", "steps": [FAIL]},
                              {"ts": "2026-10-22T22:30:00+00:00", "steps": [FAIL]}])
    empty = _ledger(tmp_path, [])
    d = G.outage_diagnosis("2026-10-20", daily, empty)
    assert d["runs_failed"] == 2 and d["failing_steps"] == ["options-fetch"] and d["cause"].startswith("ModuleNotFoundError")
    assert d["remediation"] is None and not d["verified"]
    a = G.annotate_outage(G._alert("critical", "outage", "capture:2026-10-20", "capture outage", ["T-541"], "old"), d)
    assert "cause: ModuleNotFoundError" in a["message"] and "re-pin" in a["action"] and a["severity"] == "critical"
    # fix ledgered after the last run: deployed but unverified, the next run decides
    led = _ledger(tmp_path, [{"kind": "capture.remediation", "payload": {"outage": "capture:2026-10-20", "commit": "e1ab912",
                                                                          "deployed_at": "2026-10-23T01:37:00Z", "next_run": "2026-10-23T23:30Z"}}])
    d = G.outage_diagnosis("2026-10-20", daily, led)
    assert d["remediation"]["commit"] == "e1ab912" and not d["after_fix"] and not d["verified"]
    a = G.annotate_outage(G._alert("critical", "outage", "capture:2026-10-20", "capture outage", [], "old"), d)
    assert "unverified" in a["message"] and "2026-10-23T23:30Z" in a["action"] and a["severity"] == "critical"
    # a run after the fix that fails again
    daily2 = _daily(tmp_path, [{"ts": "2026-10-22T22:30:00+00:00", "steps": [FAIL]}, {"ts": "2026-10-23T22:30:00+00:00", "steps": [FAIL]}])
    d = G.outage_diagnosis("2026-10-20", daily2, led)
    assert d["after_fix"] and not d["verified"]
    assert "did not hold" in G.annotate_outage(G._alert("critical", "outage", "capture:2026-10-20", "m", [], "old"), d)["message"]
    # a clean run after the fix
    daily3 = _daily(tmp_path, [{"ts": "2026-10-22T22:30:00+00:00", "steps": [FAIL]}, {"ts": "2026-10-23T22:30:00+00:00", "steps": [OK]}])
    d = G.outage_diagnosis("2026-10-20", daily3, led)
    assert d["verified"] and d["runs_failed"] == 0 and d["cause"] == ""


def test_a_clean_last_run_with_no_run_after_it_means_the_box_stopped(tmp_path):
    """From 2026-11-16 the box was gone. Its last recorded run was clean and had captured the families now stale, so
    nothing failed: the log just ends. The alert asked for a code fix (no remediation ledgered) or, with one ledgered,
    said 'the run was clean, yet these families are still stale', as if a clean run had captured nothing."""
    def outage(d):
        return G.annotate_outage(G._alert("critical", "outage", "capture:2026-11-16", "capture outage: 13 families last captured 2026-11-16",
                                          ["T-541"], "old"), d)
    daily = _daily(tmp_path, [{"ts": "2026-11-13T23:51:17+00:00", "steps": [OK]}, {"ts": "2026-11-16T23:51:21+00:00", "steps": [OK]}])
    d = G.outage_diagnosis("2026-11-16", daily, _ledger(tmp_path, []))
    assert d["no_run_since"] and d["runs_failed"] == 0 and not d["cause"]
    a = outage(d)
    assert a["message"] == ("capture outage: 13 families last captured 2026-11-16; no run recorded since 2026-11-16T23:51Z: "
                            "the box stopped running or stopped pushing")
    assert "fix the code" not in a["action"] and "re-pin" not in a["action"] and "When the box goes silent" in a["action"]
    assert a["severity"] == "critical"                                       # annotation never changes severity
    # the same log with a fix ledgered before that run: the old 'verified' branch and its misleading sentence
    fixed = [{"kind": "capture.remediation", "payload": {"outage": "capture:2026-11-16", "commit": "abc1234", "deployed_at": "2026-11-16T12:00:00Z"}}]
    d = G.outage_diagnosis("2026-11-16", daily, _ledger(tmp_path, fixed))
    assert d["verified"] and d["no_run_since"]
    m = outage(d)["message"]
    assert "no run recorded since 2026-11-16T23:51Z: the box stopped running or stopped pushing" in m and "yet these families" not in m
    # a fix (or a rebuilt box) ledgered AFTER the last run is still 'deployed, unverified: the next run decides'
    later = [{"kind": "capture.remediation", "payload": {"outage": "capture:2026-11-16", "commit": "abc1234", "deployed_at": "2026-12-11T15:00:00Z",
                                                         "next_run": "2026-12-11T23:30Z"}}]
    a = outage(G.outage_diagnosis("2026-11-16", daily, _ledger(tmp_path, later)))
    assert "unverified" in a["message"] and "2026-12-11T23:30Z" in a["action"]
    # the 18:30 ET run is stamped in UTC when it ends: one that finishes past UTC midnight still belongs to the 16th
    late = _daily(tmp_path, [{"ts": "2026-11-17T00:04:00+00:00", "steps": [OK]}])
    assert G.outage_diagnosis("2026-11-16", late, _ledger(tmp_path, []))["no_run_since"]
    # a clean run AFTER the families' last day did capture nothing for them: there the old sentence is the true one
    after = _daily(tmp_path, [{"ts": "2026-11-16T23:51:21+00:00", "steps": [OK]}, {"ts": "2026-11-17T23:51:00+00:00", "steps": [OK]}])
    d = G.outage_diagnosis("2026-11-16", after, _ledger(tmp_path, fixed))
    assert d["verified"] and not d["no_run_since"]
    assert "the run at 2026-11-17T23:51Z was clean, yet these families are still stale" in outage(d)["message"]
    # and a failing last run is a failure, whatever came after it
    failing = _daily(tmp_path, [{"ts": "2026-11-16T23:51:21+00:00", "steps": [FAIL]}])
    d = G.outage_diagnosis("2026-11-16", failing, _ledger(tmp_path, []))
    assert not d["no_run_since"] and "cause: ModuleNotFoundError" in outage(d)["message"]


def test_families_of_a_closed_source_are_a_recorded_end_not_a_capture_outage():
    """2026-12-14. Cboe's delayed chains and Reddit's RSS feeds are closed for good (ledger seq 6994, 6995). Their five
    families ended 2026-11-16 and read every evening as one critical capture outage asking for a code fix and a re-pin."""
    from mandel.live import evidence_graph as G
    fams = ["options-chain-SPX", "options-chain-SPY", "options-chain-VIX", "options-surface", "social-reddit"]
    alerts = []
    for f in fams:
        a = G._alert("warning", "stream", f"stream:{f}", f"{f}: no data since 2026-11-16 (28 days)", [], "restart the capture")
        a["latest"] = "2026-11-16"
        alerts.append(a)
    live = G._alert("critical", "stream", "stream:spy-smile", "spy-smile: no data since 2026-11-16", ["T-999"], "pause the live strategies")
    live["latest"] = "2026-11-16"
    other = G._alert("warning", "stream", "stream:social-derived-extra", "x: no data since 2026-11-16", [], "restart the capture")
    other["latest"] = "2026-11-16"
    out = G.collapse_outage(G.mark_closed_sources(alerts + [live, other]))
    assert not [a for a in out if a["kind"] == "outage"]                       # five closed families are not a box outage
    closed = [a for a in out if a["kind"] == "closed"]
    assert [a["node"] for a in closed] == [f"stream:{f}" for f in fams] and {a["severity"] for a in closed} == {"info"}
    assert "ledger seq 6994" in closed[0]["message"] and "record ends 2026-11-16" in closed[0]["message"]
    assert "ledger seq 6995" in closed[-1]["message"] and closed[0]["action"].startswith("none")
    assert {a["id"] for a in closed} == {f"closed:stream:{f}" for f in fams}
    assert live["kind"] == "stream" and live["severity"] == "critical"         # a live strategy's feed keeps its alarm
    assert other["kind"] == "stream" and other["severity"] == "warning"        # a name that only starts alike is not closed
    assert G.closed_source("options-chain-GLD")[0] == "cboe-delayed-chains" and G.closed_source("social-derived")[0] == "reddit-rss"
    assert G.closed_source("stocktwits-derived") is None and G.closed_source("deribit-surface-BTC") is None
    # five families that are NOT closed and stopped on one day are still one outage
    live_fams = [G._alert("warning", "stream", f"stream:deribit-book-{i}", "x", [], "restart the capture") | {"latest": "2026-12-11"} for i in range(5)]
    assert [a["kind"] for a in G.collapse_outage(G.mark_closed_sources(live_fams))].count("outage") == 1


# ------------------------------------------------------------------------------- the cadence of each box branch --

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"


def _utc(s):
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


def test_nights_missed_counts_overdue_nightly_pushes_weekends_and_holidays_included():
    """A nightly branch is due every night. A night is missed when its job time is after the last push and the slack
    after it has run out; until then the push is still on its way."""
    at, slack = time(0, 20), timedelta(hours=6)
    since = _utc("2026-12-22T00:41:00")
    assert G.nights_missed(since, _utc("2026-12-23T01:10:00"), at, slack) == []                    # tonight's run is 50 minutes old
    assert G.nights_missed(since, _utc("2026-12-23T06:19:59"), at, slack) == []
    assert G.nights_missed(since, _utc("2026-12-23T06:20:00"), at, slack) == [date(2026, 12, 23)]
    assert G.nights_missed(since, _utc("2026-12-24T01:10:00"), at, slack) == [date(2026, 12, 23)]
    assert G.nights_missed(since, _utc("2026-12-24T06:20:00"), at, slack) == [date(2026, 12, 23), date(2026, 12, 24)]
    # Friday's push, read on Monday morning: Saturday, Sunday and Monday nights, and Christmas Day is a night like any other
    assert G.nights_missed(_utc("2026-12-18T00:30:00"), _utc("2026-12-21T07:00:00"), at, slack) == [date(2026, 12, 19), date(2026, 12, 20), date(2026, 12, 21)]
    assert G.nights_missed(_utc("2026-12-24T00:30:00"), _utc("2026-12-25T07:00:00"), at, slack) == [date(2026, 12, 25)]
    # a push at the job time itself, or any time after it, covers that night; a read before the push is nothing missed
    assert G.nights_missed(_utc("2026-12-23T00:20:00"), _utc("2026-12-23T12:00:00"), at, slack) == []
    assert G.nights_missed(_utc("2026-12-23T00:19:59"), _utc("2026-12-23T12:00:00"), at, slack) == [date(2026, 12, 23)]
    assert G.nights_missed(_utc("2026-12-23T12:00:00"), since, at, slack) == []
    # the recorder: 03:43 UTC with an hour of slack, in whatever zone the stamps arrive
    rec = G.BOX_CADENCE["rec/pmus-pools"]
    assert (rec["at"], rec["slack"]) == (time(3, 43), timedelta(hours=1))
    pushed = datetime.fromisoformat("2026-12-21T22:43:07-05:00")                                 # 03:43:07 UTC on the 22nd
    assert G.nights_missed(pushed, _utc("2026-12-23T04:42:59"), rec["at"], rec["slack"]) == []
    assert G.nights_missed(pushed, _utc("2026-12-23T04:43:00"), rec["at"], rec["slack"]) == [date(2026, 12, 23)]


def test_sessions_missed_can_leave_out_early_closes():
    push = datetime.fromisoformat("2026-12-23T17:10:00").replace(tzinfo=G.ET)
    monday = datetime.fromisoformat("2026-12-28T16:30:00").replace(tzinfo=G.ET)
    assert G.sessions_missed(push, monday) == [date(2026, 12, 24), date(2026, 12, 28)]            # an early close is a session
    assert G.sessions_missed(push, monday, full_only=True) == [date(2026, 12, 28)]
    # the table: five 13:00 closes in 2026-2028, every one a weekday session and none a full-day holiday
    assert sorted(G.NYSE_EARLY_CLOSES) == [date(2026, 11, 27), date(2026, 12, 24), date(2027, 11, 26), date(2028, 7, 3), date(2028, 11, 24)]
    assert all(d.weekday() < 5 and d not in G.NYSE_HOLIDAYS for d in G.NYSE_EARLY_CLOSES)
    from mandel.live import nyse
    assert all(nyse.is_session(d) for d in G.NYSE_EARLY_CLOSES)
    assert all(d.isoformat() in (nyse.__doc__ or "") for d in G.NYSE_EARLY_CLOSES)                # the same dates the tracker's table names


def test_push_lateness_reads_each_branch_by_its_own_cadence():
    now = _utc("2026-12-24T01:10:00")
    paper = G.push_lateness("paper/journal", _utc("2026-12-21T22:00:10"), now)                    # Monday's push: Tuesday and Wednesday ended
    assert (paper["kind"], paper["late"], paper["missed"], paper["unit"]) == ("session", True, [date(2026, 12, 22), date(2026, 12, 23)], "weekday sessions")
    assert paper["due"] == datetime(2026, 12, 22, 16, 0, tzinfo=G.ET)
    one = G.push_lateness("paper/journal", _utc("2026-12-22T22:00:10"), now)
    assert (one["late"], one["missed"]) == (False, [date(2026, 12, 23)])                          # one ended session is the normal gap
    kalshi = G.push_lateness("kalshi/status", _utc("2026-12-22T00:41:00"), now)
    assert (kalshi["kind"], kalshi["late"], kalshi["missed"], kalshi["unit"]) == ("nightly", True, [date(2026, 12, 23)], "nightly push")
    assert kalshi["due"] == _utc("2026-12-23T00:20:00")
    assert G.push_lateness("kalshi/status", _utc("2026-12-21T00:41:00"), now)["unit"] == "nightly pushes"
    assert G.push_lateness("pairs/journal", _utc("2026-12-21T22:10:10"), now)["unit"] == "full weekday sessions"
    # a branch with no cadence of its own (the sports telemetry) is read by the session rule, as before
    assert G.push_lateness("sports/telemetry", _utc("2026-12-21T22:00:10"), now)["late"] is True
    assert G.push_lateness("paper/journal", now, now) == {"kind": "session", "missed": [], "late": False, "due": None, "unit": "weekday sessions"}


def _posix_cksum(data: bytes) -> int:
    """POSIX cksum, written out a second time so the test does not check the function against itself."""
    n, tail = len(data), b""
    while n:
        tail += bytes([n & 0xFF])
        n >>= 8
    crc = 0
    for byte in data + tail:
        crc ^= byte << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
    return crc ^ 0xFFFFFFFF


def test_the_recorders_push_minute_is_the_installers_cksum_of_its_name():
    """deploy/recorder/install.sh sets a recorder's nightly push at 03:MM UTC with MM = cksum(name) % 60. The monitor
    derives the same minute from the name, so a second recorder needs one table entry and no arithmetic by hand."""
    assert _posix_cksum(b"pmus-pools") == 4126108063 and G.recorder_push_minute("pmus-pools") == 43      # 4126108063: `printf pmus-pools | cksum`
    for name in ("pmus-pools", "a", "ttpre", "hello-world"):
        assert G.recorder_push_minute(name) == _posix_cksum(name.encode()) % 60
        if shutil.which("cksum"):
            ref = int(subprocess.run(["cksum"], input=name.encode(), capture_output=True, check=True).stdout.split()[0])
            assert _posix_cksum(name.encode()) == ref
    text = (DEPLOY / "recorder" / "install.sh").read_text()
    assert "OnCalendar=*-*-* 03:%02d:00 UTC" in text and "cksum | cut -d' ' -f1) % 60" in text


def test_each_watched_branch_has_a_cadence_and_the_cadences_are_the_installers_timers():
    """The monitor's clocks are the box's timers. If an installer moves a push, this fails until BOX_CADENCE and the table
    in mandel/OPERATIONS.md move with it."""
    assert set(G.BOX_CADENCE) == set(G.BOX_PATHS) == set(G.BOX_PUSH_UNITS)
    assert G.WRITTEN_HERE == ("control/desk",) and not set(G.WRITTEN_HERE) & set(G.BOX_PATHS)
    assert {p: c["kind"] for p, c in G.BOX_CADENCE.items()} == {
        "paper/journal": "session", "capture/status": "session", "live/journal": "session", "pairs/journal": "session",
        "kalshi/status": "nightly", "rec/pmus-pools": "nightly"}
    assert set(G.BOX_FEEDS) <= set(G.BOX_PATHS) and G.BOX_FEEDS["rec/pmus-pools"] == ("T-973",)

    def timer(script, name, when):
        return re.search(rf'timer {name}\s[^\n]*"{re.escape(when)}"', (DEPLOY / script / "install.sh").read_text())
    assert timer("paper", "mandel-paper-journal", "Mon..Fri 17:00:00") and timer("live", "mandel-live-journal", "Mon..Fri 17:00:00")
    assert timer("pairs", "mandel-pairs-journal", "Mon..Fri 17:10:00") and timer("capture", "mandel-capture-push", "Mon..Fri 19:30:00")
    kalshi = (DEPLOY / "kalshi" / "install.sh").read_text()
    assert "OnCalendar=*-*-* 00:20 UTC" in kalshi and "OnCalendar=*-*-* 19:40 America/New_York" in kalshi
    assert G.BOX_CADENCE["kalshi/status"]["at"] == time(0, 20) and G.BOX_CADENCE["kalshi/status"]["slack"] == timedelta(hours=6)
    # every unit an alert tells the operator to read is one an installer writes
    units = {u for v in G.BOX_PUSH_UNITS.values() for u in v.split() if u != "-u"}
    assert units == {"mandel-paper-journal", "mandel-capture-push", "mandel-live-journal", "mandel-pairs-journal", "mandel-kalshi-nightly",
                     "mandel-kalshi-push", "mandel-rec-pmus-pools", "mandel-rec-pmus-pools-push"}
    assert "mandel-kalshi-nightly.service" in kalshi and "mandel-kalshi-push.service" in kalshi
    assert "UNIT=mandel-rec-$NAME" in (DEPLOY / "recorder" / "install.sh").read_text()


# ------------------------------------------------------------------ a box on schedule, and a box that has died --

def _box_schedule(first: date, last: date) -> dict:
    """Every push of a box that runs on schedule between two days, per branch: the journals after each session (17:00,
    17:10 and 19:30 New York; the pairs journal on full sessions only), the Kalshi jobs' push at 00:50 UTC and the pool
    recorder's at 03:43 UTC every night."""
    out = {p: [] for p in G.BOX_PATHS if p != "live/journal"}
    d = first
    while d <= last:
        if d.weekday() < 5 and d not in G.NYSE_HOLIDAYS:
            out["paper/journal"].append(datetime.combine(d, time(17, 0, 8), tzinfo=G.ET))
            out["capture/status"].append(datetime.combine(d, time(19, 30, 5), tzinfo=G.ET))
            if d not in G.NYSE_EARLY_CLOSES:
                out["pairs/journal"].append(datetime.combine(d, time(17, 10, 6), tzinfo=G.ET))
        out["kalshi/status"].append(datetime.combine(d, time(0, 50), tzinfo=timezone.utc))
        out["rec/pmus-pools"].append(datetime.combine(d, time(3, 43, 7), tzinfo=timezone.utc))
        d += timedelta(days=1)
    return out


def _record(schedule: dict, now: datetime, died: datetime = None, only=None) -> dict:
    """box_pushes.json as an import at `now` would write it: each branch's newest push before `now` (and before the box
    died), and live/journal never pushed."""
    stop = min(now, died) if died else now
    paths = {"live/journal": None}
    for branch, times in schedule.items():
        if only is None or branch in only:
            paths[branch] = max((t for t in times if t <= stop), default=None)
            paths[branch] = paths[branch].astimezone(timezone.utc).isoformat() if paths[branch] else None
    return {"checked_at": now.isoformat(), "paths": paths}


BOX_ROWS = [{"id": "T-559", "owner": "Mandel", "mode": "paper", "state": "running", "source": "paper journal"},
            {"id": "T-542", "owner": "Mandel", "mode": "forward", "state": "running", "source": "capture box + archive captures"},
            {"id": "T-958", "owner": "Mandel", "mode": "paper", "state": "running", "source": "pairs journal"}]


def test_a_box_that_pushes_on_schedule_never_raises_an_alert_at_any_hour():
    """Ten weeks read every hour, across Thanksgiving, both 13:00 closes, Christmas, New Year and the March clock change
    of the next block: weekends, holidays, the hours between a close and its evening push, and the hours before a
    nightly push are all inside each branch's own allowance."""
    for first, last in ((date(2026, 11, 16), date(2027, 1, 22)), (date(2027, 3, 1), date(2027, 3, 26))):
        sched = _box_schedule(first - timedelta(days=5), last)
        now = datetime.combine(first, time(0, 30), tzinfo=timezone.utc)
        while now.date() <= last:
            alerts = G.box_alerts(_record(sched, now), BOX_ROWS)
            assert alerts == [], (now.isoformat(), [a["message"] for a in alerts])
            assert "late" not in G.box_report(_record(sched, now))["message"]
            now += timedelta(hours=1)


def test_a_box_that_dies_is_never_called_silent_later_than_before_and_is_noticed_within_thirty_hours():
    """The box stops at a hundred moments spread over two weeks that hold a holiday and a 13:00 close (a step of three
    hours and seven minutes, so every hour of the day comes up). Read every hour for six days after:
      * whenever the two journals alone (all that was watched before 2026-12-22) earn the critical line, the full record
        earns it at that same read: watching more branches never delays it;
      * thirty hours after the box stopped some alert is always up, weekends included. With the journals alone a box
        that died on a Friday evening raised nothing until Tuesday's close."""
    sched = _box_schedule(date(2026, 12, 10), date(2027, 1, 8))
    journals = ("paper/journal", "capture/status")
    died = datetime(2026, 12, 18, 0, 30, tzinfo=timezone.utc)
    quiet_before = 0
    while died < datetime(2027, 1, 1, tzinfo=timezone.utc):
        for hours in range(1, 145):
            now = died + timedelta(hours=hours)
            old = G.box_alerts(_record(sched, now, died, only=journals), BOX_ROWS)
            new = G.box_alerts(_record(sched, now, died), BOX_ROWS)
            was_critical = any(a["node"] == G.BOX_NODE for a in old)
            is_critical = any(a["node"] == G.BOX_NODE and a["severity"] == "critical" for a in new)
            assert is_critical or not was_critical, (died.isoformat(), now.isoformat(), [a["message"] for a in new])
            if hours >= 30:
                assert new, (died.isoformat(), now.isoformat())
                quiet_before += not old
        died += timedelta(hours=3, minutes=7)
    assert quiet_before > 3000        # reads, thirty hours and more after the stop, at which the journals alone still said nothing

