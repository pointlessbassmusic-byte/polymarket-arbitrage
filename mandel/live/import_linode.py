"""
Pull the Linode's results into the tracker: the paper runner's journal (branch paper/journal), the capture box's
summaries (branch capture/status: status.json, scores.json, calibration.json, shadow.jsonl, wide-journal.jsonl), the
live arm's journal (live/journal) and the pairs arm's journal (pairs/journal).

    python -m mandel.live.import_linode [--today YYYY-MM-DD]

Fetches those branches, copies their files to state/linode/<branch>/, writes state/tracker/capture_status.json and
calibration.json for the evidence graph, then rebuilds the tracker (with the paper journal) and the evidence graph.
Read-only on GitHub; the files hold no raw market data.

The copy is a mirror for the state files the box itself mirrors (MIRRORED_STATE): a spread's state file is renamed on
the box when the spread ends, the box's push script deletes the old name from the branch, and the import deletes it
here too. Until 2026-12-22 it only copied, so state/linode went on showing spreads that had ended as if they were open.

It also writes state/tracker/box_pushes.json: when each watched branch was last pushed, as read at this fetch. That
covers the mirrored branches and three whose push time alone is recorded (TIME_ONLY: the Kalshi reader's summaries,
the pool recorder's summary, and the remote stop's control file, which is written from here). The evidence graph's
box-silence monitor works from that record; from 2026-11-16 the box pushed nothing on any branch for 24 days and no
file said so. A branch origin does not hold is recorded as null: not yet seen, which is not the same as silent.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

from mandel.paths import MANDEL_ROOT

REPO = MANDEL_ROOT.parent
DEST = MANDEL_ROOT / "state" / "linode"
TRACKER = MANDEL_ROOT / "state" / "tracker"
# Mirrored into state/linode/<branch with _ for />/ and timed. A branch that does not exist yet (live/journal before the
# live install, pairs/journal before the arm's first push) copies nothing and is recorded as null.
BRANCHES = ("paper/journal", "capture/status", "live/journal", "pairs/journal")
# Timed only: nothing on this side reads their files from state/linode. control/desk is written from a cloud session
# (mandel.live.control) and only read by the box, so the monitor reports its age and never alerts on it.
TIME_ONLY = ("kalshi/status", "rec/pmus-pools", "control/desk")
WATCHED = BRANCHES + TIME_ONLY
# The state files each push script on the box mirrors: it deletes them from its clone of the branch and copies the
# current ones (deploy/paper/push_journal.sh, deploy/capture/push_status.sh, deploy/live/push_journal.sh,
# deploy/pairs/push_journal.sh; a test pins this table to those lines). A local file that matches and that the branch
# tip no longer holds is one the box dropped. Append-only records (*.jsonl) are never in this table.
MIRRORED_STATE = {"paper/journal": ("spread*.json",), "capture/status": ("wide-spread*.json",),
                  "live/journal": ("HALT",), "pairs/journal": ("pairs.json",)}
BOX_PUSHES = TRACKER / "box_pushes.json"
SPORTS_REPO = REPO.parent / "pointless-repo"       # sibling checkout of the sports repo: the same Linode pushes its telemetry branch
SPORTS_PATH = "sports/telemetry"


def _git(*args: str, repo: Optional[Path] = None) -> str:
    return subprocess.run(["git", "-C", str(repo or REPO), *args], check=True, capture_output=True, text=True).stdout


def head_commit_time(ref: str, repo: Optional[Path] = None) -> Optional[str]:
    """Committer time (ISO 8601, git's %cI) of the commit `ref` points at; None when the ref does not exist or git cannot
    read it. The box commits and pushes in one script (deploy/*/push_*.sh), so a branch head's commit time is the time of
    its last push to within seconds. A push makes a commit only when a file changed, so it is also the last time that
    job had something new."""
    try:
        return _git("log", "-1", "--format=%cI", ref, "--", repo=repo).strip() or None
    except (subprocess.CalledProcessError, OSError):
        return None


def remote_heads(repo: Path, branches) -> Optional[set]:
    """The branches among `branches` that origin holds, from one `git ls-remote`; None when origin could not be asked.
    Without --exit-code, ls-remote exits 0 whether or not a ref matches and with another status when it could not ask
    (git-ls-remote(1), https://git-scm.com/docs/git-ls-remote), so 'origin answered and has no such branch' and 'could
    not ask' stay two answers. The second leaves a push time unknown, which is not the same as 'not yet seen'."""
    try:
        r = subprocess.run(["git", "-C", str(repo), "ls-remote", "origin", *(f"refs/heads/{b}" for b in branches)],
                           capture_output=True, text=True)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    have = {line.split("\t", 1)[1].strip() for line in r.stdout.splitlines() if "\t" in line}
    return {b for b in branches if f"refs/heads/{b}" in have}


def mirror_branch(repo: Path, branch: str, dest: Path) -> tuple:
    """Copy the files at the fetched tip of `branch` into dest/<branch>/ and delete the mirrored state files the tip no
    longer holds. Returns (files copied, state files removed). Only names matching MIRRORED_STATE[branch] are ever
    removed, and only after the tip was read: a record, a note or any other local file stays."""
    files = [f for f in _git("ls-tree", "--name-only", f"origin/{branch}", repo=repo).splitlines() if f.strip()]
    d = dest / branch.replace("/", "_")
    d.mkdir(parents=True, exist_ok=True)
    for f in files:
        (d / f).write_text(_git("show", f"origin/{branch}:{f}", repo=repo))
    gone = []
    for pattern in MIRRORED_STATE.get(branch, ()):
        for p in sorted(d.glob(pattern)):
            if p.is_file() and p.name not in files:
                p.unlink()
                gone.append(p.name)
    return files, sorted(gone)


def record_box_pushes(pushed: dict, unreachable: list, path: Optional[Path] = None, sports_repo: Optional[Path] = None,
                      now: Optional[datetime] = None) -> dict:
    """Write {"checked_at": iso, "paths": {branch: iso or null}} for the evidence graph's box-silence monitor (null: the
    branch does not exist yet, so it has not been seen). Branches whose fetch failed are listed under "unreachable" and
    left out of "paths": the remote-tracking ref of an earlier fetch would give an old time, and an unreachable GitHub
    would then read as a silent box. The sports repo's telemetry branch is added from the sibling checkout when it is
    there, read only and never fetched from here, so its time is as old as that checkout's last fetch; nothing about it
    can fail the import."""
    rec = {"checked_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"), "paths": dict(pushed)}
    if unreachable:
        rec["unreachable"] = sorted(unreachable)
    try:
        sports = SPORTS_REPO if sports_repo is None else sports_repo
        t = head_commit_time("origin/telemetry", sports) if (sports / ".git").exists() else None    # its own checkout, never a parent's
        if t:
            rec["paths"][SPORTS_PATH] = t
    except Exception:                                    # corroboration only
        pass
    path = BOX_PUSHES if path is None else path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1))
    return rec


def fetch(repo: Optional[Path] = None, dest: Optional[Path] = None, pushes_path: Optional[Path] = None,
          sports_repo: Optional[Path] = None, now: Optional[datetime] = None) -> dict:
    """Bring every watched branch up to date, mirror the BRANCHES into `dest` and record each branch's last push time.
    Returns {branch: files copied} for the mirrored branches, plus "removed": {branch: state files dropped} when the
    mirror dropped any.

    Origin is asked twice at most, however many branches are watched: one ls-remote says which exist, one fetch brings
    those. When the listing fails every branch is unknown; when the fetch fails the branches origin holds are unknown.
    Nothing is copied or removed for a branch that is absent or unknown: the files under `dest` are the last import's."""
    repo, dest = repo or REPO, dest or DEST
    out: dict = {b: [] for b in BRANCHES}
    times, unreachable, removed = {}, [], {}
    heads = remote_heads(repo, WATCHED)
    if heads is None:
        unreachable = list(WATCHED)                    # could not ask: unknown, never 'no such branch'
    else:
        present = [b for b in WATCHED if b in heads]
        times.update({b: None for b in WATCHED if b not in heads})      # origin answered and has no such branch: not yet seen
        try:
            if present:                                # explicit refspecs: the tracking refs move whatever the clone's own fetch config says
                _git("fetch", "-q", "origin", *(f"+refs/heads/{b}:refs/remotes/origin/{b}" for b in present), repo=repo)
        except (subprocess.CalledProcessError, OSError):
            unreachable, present = present, []         # the tracking refs of an earlier import would give old times
        for b in present:
            t = head_commit_time(f"origin/{b}", repo)
            if not t:
                unreachable.append(b)                  # fetched yet unreadable: unknown, never 'no such branch'
                continue
            if b in BRANCHES:
                out[b], gone = mirror_branch(repo, b, dest)
                if gone:
                    removed[b] = gone
            times[b] = t
    record_box_pushes({b: times[b] for b in WATCHED if b in times}, unreachable, pushes_path, sports_repo, now)
    if removed:
        out["removed"] = removed
    return out


def mirror_live_arming(journal: Path, ledger=None) -> int:
    """Copy the live runner's 'live.armed' and 'live.halted' rows into Mandel's ledger, once each, as the BOX's report
    (actor "box"): the switch they record exists only because the user wrote it into /etc/mandel-live.env, but a row on
    branch live/journal is the box's self-report, not a witnessed act, and anyone who can push that branch could forge
    one (review 2026-11-04, item 6). The ledger therefore never claims actor "human" for these; the payload says what the
    row attests. Returns rows added."""
    from mandel.ledger import Ledger
    if not journal.exists():
        return 0
    led = Ledger() if ledger is None else ledger        # an empty Ledger is falsy: never `ledger or Ledger()`
    seen = {(e.kind, (e.payload or {}).get("box_ts")) for e in led._iter_raw() if e.kind in ("live.armed", "live.halted")}
    n = 0
    for line in journal.read_text().splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("kind") not in ("live.armed", "live.halted") or r.get("dry_run"):
            continue
        if r["kind"] == "live.armed" and not r.get("switch"):
            continue                                   # a read-only run before the switch is not an arming
        if (r["kind"], r.get("ts")) in seen:
            continue
        payload = {k: v for k, v in r.items() if k not in ("ts", "kind", "dry_run")}
        payload["box_ts"] = r.get("ts")
        payload["source"] = "live journal (branch live/journal): the box's own report"
        payload["attests"] = "MANDEL_ALPACA_LIVE=I-UNDERSTAND was present in the box's environment; only the user writes it"
        led.append(r["kind"], payload, actor="box")
        seen.add((r["kind"], r.get("ts")))
        n += 1
    return n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m mandel.live.import_linode")
    ap.add_argument("--today", type=date.fromisoformat, default=date.today())
    a = ap.parse_args(argv)
    got = fetch()
    cap = DEST / "capture_status"
    for name, target in (("status.json", "capture_status.json"), ("calibration.json", "calibration.json")):
        if (cap / name).exists():
            TRACKER.mkdir(parents=True, exist_ok=True)
            shutil.copy(cap / name, TRACKER / target)
    from mandel.live import evidence_graph, tracker
    journal = DEST / "paper_journal" / "journal.jsonl"
    live_journal = DEST / "live_journal" / "journal.jsonl"
    mirrored = mirror_live_arming(live_journal)
    tracker.main(["--today", a.today.isoformat(), "--journal", str(journal), "--live-journal", str(live_journal)])
    print(json.dumps(evidence_graph.run(a.today)))
    print(json.dumps({**got, "live_rows_mirrored_to_ledger": mirrored}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
