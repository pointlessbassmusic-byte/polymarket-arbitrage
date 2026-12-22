"""import_linode and the branches the box-silence monitor watches.

Every watched branch gets its last push time recorded, from one listing and one fetch. A branch that origin does not
hold is recorded as null (not yet seen). The local mirror drops the state files the box itself has dropped, so it stops
showing spreads that have ended. Local git repositories stand in for GitHub: no network, nothing under mandel/state."""

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from mandel.live import evidence_graph as G
from mandel.live import import_linode as I
from tests.test_mandel_box_silent import PAPER, STATUS, _g, _origin, _rows, plain_git  # noqa: F401  (plain_git is a fixture)

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 23, 1, 10, tzinfo=timezone.utc)
KALSHI, CONTROL = "2026-12-22T06:53:38+00:00", "2026-12-22T07:47:10+00:00"


def _fetch(tmp_path, clone, **kw):
    rec = tmp_path / "tracker" / "box_pushes.json"
    got = I.fetch(repo=clone, dest=tmp_path / "linode", pushes_path=rec, sports_repo=tmp_path / "no-sibling", now=NOW, **kw)
    return got, json.loads(rec.read_text())


def test_the_watched_set_is_every_monitored_branch_and_the_control_file():
    assert set(I.WATCHED) == set(G.BOX_PATHS) | set(G.WRITTEN_HERE)
    assert set(I.BRANCHES) | set(I.TIME_ONLY) == set(I.WATCHED) and not set(I.BRANCHES) & set(I.TIME_ONLY)
    assert "pairs/journal" in I.BRANCHES                      # mirrored for the tracker (state/linode/pairs_journal)
    assert set(I.TIME_ONLY) == {"kalshi/status", "rec/pmus-pools", "control/desk"}
    assert not hasattr(I, "OPTIONAL_BRANCHES") and not hasattr(I, "fetch_optional")     # one path, no second fetch loop


def test_every_watched_branch_gets_its_push_time_and_a_branch_origin_lacks_is_null(tmp_path, plain_git):
    _, clone = _origin(tmp_path, {"paper/journal": (PAPER, {"journal.jsonl": "{}\n"}), "capture/status": (STATUS, {"status.json": "{}"}),
                                  "kalshi/status": (KALSHI, {"probe.json": "{}"}), "control/desk": (CONTROL, {"control.json": "{}"})})
    got, rec = _fetch(tmp_path, clone)
    assert got == {"paper/journal": ["journal.jsonl"], "capture/status": ["status.json"], "live/journal": [], "pairs/journal": []}
    assert rec == {"checked_at": "2026-12-23T01:10:00+00:00",
                   "paths": {"paper/journal": PAPER, "capture/status": STATUS, "live/journal": None, "pairs/journal": None,
                             "kalshi/status": KALSHI, "rec/pmus-pools": None, "control/desk": CONTROL}}
    # only the push time of a time-only branch is kept: its files are not copied into the mirror
    assert sorted(p.name for p in (tmp_path / "linode").iterdir()) == ["capture_status", "paper_journal"]


def test_the_pairs_journal_is_mirrored_and_timed_once_the_box_has_pushed_it(tmp_path, plain_git):
    when = "2026-12-22T22:10:07+00:00"
    _, clone = _origin(tmp_path, {"paper/journal": (PAPER, {"journal.jsonl": "{}\n"}),
                                  "pairs/journal": (when, {"journal.jsonl": '{"kind": "pairs.decision", "action": "none"}\n'}),
                                  "rec/pmus-pools": ("2026-12-23T03:43:06+00:00", {"summary.json": "{}"})})
    got, rec = _fetch(tmp_path, clone)
    assert got["pairs/journal"] == ["journal.jsonl"] and rec["paths"]["pairs/journal"] == when
    assert "pairs.decision" in (tmp_path / "linode" / "pairs_journal" / "journal.jsonl").read_text()
    assert rec["paths"]["rec/pmus-pools"] == "2026-12-23T03:43:06+00:00" and not (tmp_path / "linode" / "rec_pmus-pools").exists()


def test_one_listing_and_one_fetch_are_all_that_origin_is_asked(tmp_path, plain_git, monkeypatch):
    """Seven branches are watched where three were. The import asks origin less often than before, not more: one
    ls-remote for the lot and one fetch for the branches that exist."""
    _, clone = _origin(tmp_path, {"paper/journal": (PAPER, {"journal.jsonl": "{}\n"}), "capture/status": (STATUS, {"status.json": "{}"}),
                                  "kalshi/status": (KALSHI, {"probe.json": "{}"})})
    real, seen = subprocess.run, []

    def spy(cmd, *a, **kw):
        seen.append([str(c) for c in cmd])
        return real(cmd, *a, **kw)
    monkeypatch.setattr(I.subprocess, "run", spy)
    _fetch(tmp_path, clone)
    remote = [c for c in seen if any(w in c for w in ("fetch", "ls-remote", "pull", "clone", "push"))]
    assert [next(w for w in c if w in ("fetch", "ls-remote")) for c in remote] == ["ls-remote", "fetch"]
    assert not [c for c in seen if "push" in c or "pull" in c]                       # read-only on the remote
    fetched = [w for w in remote[1] if w.startswith("+refs/heads/")]
    assert fetched == [f"+refs/heads/{b}:refs/remotes/origin/{b}" for b in ("paper/journal", "capture/status", "kalshi/status")]


def test_no_branch_on_origin_means_no_fetch_and_every_branch_not_yet_seen(tmp_path, plain_git, monkeypatch):
    _, clone = _origin(tmp_path, {})
    real, seen = subprocess.run, []
    monkeypatch.setattr(I.subprocess, "run", lambda cmd, *a, **kw: (seen.append(list(cmd)), real(cmd, *a, **kw))[1])
    got, rec = _fetch(tmp_path, clone)
    assert got == {b: [] for b in I.BRANCHES} and rec["paths"] == {b: None for b in I.WATCHED} and "unreachable" not in rec
    assert not [c for c in seen if "fetch" in c]
    assert G.box_alerts(rec, _rows()) == []                                          # nothing seen yet is not a silent box


def test_spread_state_the_box_dropped_leaves_the_local_mirror(tmp_path, plain_git):
    """2026-12-22: the mirror still held spread.json (the XSP spread closed on 12-18) and the GLD and TLT wide spreads
    (gone on 12-21) as if they were open. The box renames a spread's state file when the spread ends and its push
    script deletes the old name from the branch; the import copied the new names and never removed the old ones."""
    paper = {"journal.jsonl": "{}\n", "spread-closed-2026-12-18.json": "{}", "spread-unfilled-2026-10-23.json": "{}"}
    capture = {"status.json": "{}", "wide-journal.jsonl": "{}\n", "wide-spread-GLD-gone-2026-12-21.json": "{}",
               "wide-spread-TLT-gone-2026-12-21.json": "{}", "wide-spread-USO.json": '{"short": "new"}'}
    _, clone = _origin(tmp_path, {"paper/journal": (PAPER, paper), "capture/status": (STATUS, capture)})
    pj, cs = tmp_path / "linode" / "paper_journal", tmp_path / "linode" / "capture_status"
    pj.mkdir(parents=True); cs.mkdir(parents=True)
    for d, names in ((pj, ("journal.jsonl", "spread.json", "spread-unfilled-2026-10-23.json")),
                     (cs, ("status.json", "wide-spread-GLD.json", "wide-spread-TLT.json", "wide-spread-USO.json", "weekly.jsonl", "notes.txt"))):
        for n in names:
            (d / n).write_text('{"short": "old"}')
    got, _ = _fetch(tmp_path, clone)
    assert sorted(p.name for p in pj.iterdir()) == ["journal.jsonl", "spread-closed-2026-12-18.json", "spread-unfilled-2026-10-23.json"]
    assert not (cs / "wide-spread-GLD.json").exists() and not (cs / "wide-spread-TLT.json").exists()
    assert (cs / "wide-spread-GLD-gone-2026-12-21.json").exists() and (cs / "wide-spread-TLT-gone-2026-12-21.json").exists()
    assert json.loads((cs / "wide-spread-USO.json").read_text()) == {"short": "new"}          # still open on the box: kept, refreshed
    # only the state files the box mirrors are ever removed: a record or a note the branch does not hold stays
    assert (cs / "weekly.jsonl").exists() and (cs / "notes.txt").exists()
    assert got["removed"] == {"paper/journal": ["spread.json"], "capture/status": ["wide-spread-GLD.json", "wide-spread-TLT.json"]}
    again, _ = _fetch(tmp_path, clone)
    assert "removed" not in again                                                              # nothing left to drop


def test_a_halt_and_the_pairs_state_the_box_cleared_leave_the_mirror_too(tmp_path, plain_git):
    _, clone = _origin(tmp_path, {"live/journal": (PAPER, {"journal.jsonl": "{}\n"}), "pairs/journal": (STATUS, {"journal.jsonl": "{}\n"})})
    lj, pr = tmp_path / "linode" / "live_journal", tmp_path / "linode" / "pairs_journal"
    lj.mkdir(parents=True); pr.mkdir(parents=True)
    (lj / "HALT").write_text("marked loss"); (pr / "pairs.json").write_text('{"legs": {"SPY": -1}}'); (pr / "pairs-note.json").write_text("{}")
    got, _ = _fetch(tmp_path, clone)
    assert not (lj / "HALT").exists() and not (pr / "pairs.json").exists() and (pr / "pairs-note.json").exists()
    assert got["removed"] == {"live/journal": ["HALT"], "pairs/journal": ["pairs.json"]}


def test_nothing_is_removed_for_a_branch_that_is_absent_or_could_not_be_read(tmp_path, plain_git):
    """Removal follows a branch tip that was read at this import. No tip, no removal: an unreachable GitHub or a branch
    that does not exist says nothing about what the box holds."""
    _, clone = _origin(tmp_path, {"capture/status": (STATUS, {"status.json": "{}"})})
    pj, cs = tmp_path / "linode" / "paper_journal", tmp_path / "linode" / "capture_status"
    pj.mkdir(parents=True); cs.mkdir(parents=True)
    (pj / "spread.json").write_text("{}"); (cs / "wide-spread-GLD.json").write_text("{}")
    got, rec = _fetch(tmp_path, clone)
    assert (pj / "spread.json").exists() and rec["paths"]["paper/journal"] is None            # absent branch: kept
    assert not (cs / "wide-spread-GLD.json").exists() and got["removed"] == {"capture/status": ["wide-spread-GLD.json"]}
    (cs / "wide-spread-TLT.json").write_text("{}")
    _g(clone, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    got, rec = _fetch(tmp_path, clone)
    assert (cs / "wide-spread-TLT.json").exists() and (pj / "spread.json").exists() and "removed" not in got
    assert rec["paths"] == {} and rec["unreachable"] == sorted(I.WATCHED)


def test_a_fetch_that_fails_after_the_listing_leaves_those_branches_unknown(tmp_path, plain_git, monkeypatch):
    """The listing answered and the fetch did not: the branches origin holds are unknown (never an old time from the
    tracking refs of an earlier import), the ones it lacks are still 'not yet seen', and no file is touched."""
    _, clone = _origin(tmp_path, {"paper/journal": (PAPER, {"journal.jsonl": "{}\n"}), "capture/status": (STATUS, {"status.json": "{}"})})
    _fetch(tmp_path, clone)                                                                     # tracking refs now exist
    real = subprocess.run

    def flaky(cmd, *a, **kw):
        if "fetch" in cmd:
            raise subprocess.CalledProcessError(128, cmd)
        return real(cmd, *a, **kw)
    monkeypatch.setattr(I.subprocess, "run", flaky)
    got, rec = _fetch(tmp_path, clone)
    assert got == {b: [] for b in I.BRANCHES}
    assert rec["unreachable"] == ["capture/status", "paper/journal"]
    assert rec["paths"] == {b: None for b in I.WATCHED if b not in ("paper/journal", "capture/status")}
    assert [(a["severity"], a["node"]) for a in G.box_alerts(rec, _rows())] == [("warning", "box:fetch")]


def test_the_mirror_rules_are_the_boxs_own_push_scripts():
    """Each pattern here is a file the box's push script deletes from the branch when the box no longer has it. If a
    script changes what it mirrors, this table changes with it."""
    assert I.MIRRORED_STATE == {"paper/journal": ("spread*.json",), "capture/status": ("wide-spread*.json",),
                                "live/journal": ("HALT",), "pairs/journal": ("pairs.json",)}
    deploy = ROOT / "deploy"
    assert 'rm -f "$J"/spread*.json' in (deploy / "paper" / "push_journal.sh").read_text()
    assert 'rm -f "$J"/wide-spread*.json' in (deploy / "capture" / "push_status.sh").read_text()
    assert 'rm -f "$J"/HALT' in (deploy / "live" / "push_journal.sh").read_text()
    assert 'rm -f "$J"/pairs.json' in (deploy / "pairs" / "push_journal.sh").read_text()
    assert set(I.MIRRORED_STATE) <= set(I.BRANCHES)
    # an append-only record is never in a removal pattern
    assert not [p for pats in I.MIRRORED_STATE.values() for p in pats if p.endswith(".jsonl") or p in ("*", "*.json")]


def test_main_runs_one_fetch_and_prints_what_it_dropped(tmp_path, monkeypatch, capsys):
    """main() asks the remote through fetch() and nowhere else. Until 2026-12-22 it ran a second loop for the pairs
    journal after it; here any git call outside the stubbed fetch fails the test instead of reaching a remote."""
    from mandel.live import evidence_graph, tracker
    calls = []

    def no_git(*a, **kw):
        raise AssertionError(f"main() reached git outside fetch(): {a}")
    monkeypatch.setattr(I, "_git", no_git)
    monkeypatch.setattr(I.subprocess, "run", no_git)
    monkeypatch.setattr(I, "DEST", tmp_path / "linode")
    monkeypatch.setattr(I, "TRACKER", tmp_path / "tracker")
    (tmp_path / "linode" / "capture_status").mkdir(parents=True)
    (tmp_path / "linode" / "capture_status" / "status.json").write_text('{"families": {}}')
    monkeypatch.setattr(I, "fetch", lambda: calls.append("fetch") or {"paper/journal": ["journal.jsonl"], "removed": {"paper/journal": ["spread.json"]}})
    monkeypatch.setattr(I, "mirror_live_arming", lambda journal: 0)
    monkeypatch.setattr(tracker, "main", lambda argv: calls.append(("tracker", argv)) or 0)
    monkeypatch.setattr(evidence_graph, "run", lambda today: calls.append(("graph", today.isoformat())) or {"alerts": 0})
    assert I.main(["--today", "2026-12-22"]) == 0
    assert calls[0] == "fetch" and calls[1][0] == "tracker" and calls[2] == ("graph", "2026-12-22") and len(calls) == 3
    assert json.loads((tmp_path / "tracker" / "capture_status.json").read_text()) == {"families": {}}
    last = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert last["removed"] == {"paper/journal": ["spread.json"]} and last["live_rows_mirrored_to_ledger"] == 0
