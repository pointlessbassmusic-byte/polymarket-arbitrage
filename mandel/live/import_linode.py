"""
Pull the Linode's results into the tracker: the paper runner's journal (branch paper/journal) and the capture box's
summaries (branch capture/status: status.json, scores.json, calibration.json, shadow.jsonl, wide-journal.jsonl).

    python -m mandel.live.import_linode [--today YYYY-MM-DD]

Fetches both branches, copies their files to state/linode/<branch>/, writes state/tracker/capture_status.json and
calibration.json for the evidence graph, then rebuilds the tracker (with the paper journal) and the evidence graph.
Read-only on GitHub; the files hold no raw market data.

It also writes state/tracker/box_pushes.json: when each branch was last pushed, as read at this fetch. The evidence
graph's box-silence monitor works from that record; from 2026-11-16 the box pushed nothing on any branch for 24 days
and no file said so.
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
BRANCHES = ("paper/journal", "capture/status", "live/journal")
# Journals of arms that are not installed yet. Copied when the branch exists; absent is not an alert and they are not
# part of the box-silent check until the arm has run (then move the branch into BRANCHES and evidence_graph.BOX_PATHS).
OPTIONAL_BRANCHES = ("pairs/journal",)
BOX_PUSHES = TRACKER / "box_pushes.json"
SPORTS_REPO = REPO.parent / "pointless-repo"       # sibling checkout of the sports repo: the same Linode pushes its telemetry branch
SPORTS_PATH = "sports/telemetry"


def _git(*args: str, repo: Optional[Path] = None) -> str:
    return subprocess.run(["git", "-C", str(repo or REPO), *args], check=True, capture_output=True, text=True).stdout


def head_commit_time(ref: str, repo: Optional[Path] = None) -> Optional[str]:
    """Committer time (ISO 8601, git's %cI) of the commit `ref` points at; None when the ref does not exist or git cannot
    read it. The box commits and pushes in one script (deploy/*/push_*.sh), so a branch head's commit time is the time of
    its last push to within seconds."""
    try:
        return _git("log", "-1", "--format=%cI", ref, "--", repo=repo).strip() or None
    except (subprocess.CalledProcessError, OSError):
        return None


def _branch_absent(branch: str, repo: Path) -> bool:
    """True only when origin answered and has no such branch: `git ls-remote --exit-code` exits 2 when no ref matches
    (git-ls-remote(1), https://git-scm.com/docs/git-ls-remote) and with another status when it could not ask. A fetch
    that failed for any other reason leaves the push time unknown, which is not the same as 'never pushed'."""
    try:
        return subprocess.run(["git", "-C", str(repo), "ls-remote", "--exit-code", "origin", f"refs/heads/{branch}"],
                              capture_output=True, text=True).returncode == 2
    except OSError:
        return False


def record_box_pushes(pushed: dict, unreachable: list, path: Optional[Path] = None, sports_repo: Optional[Path] = None,
                      now: Optional[datetime] = None) -> dict:
    """Write {"checked_at": iso, "paths": {branch: iso or null}} for the evidence graph's box-silence monitor (null: the
    branch does not exist yet). Branches whose fetch failed are listed under "unreachable" and left out of "paths": the
    remote-tracking ref of an earlier fetch would give an old time, and an unreachable GitHub would then read as a
    silent box. The sports repo's telemetry branch is added from the sibling checkout when it is there, read only and
    never fetched from here, so its time is as old as that checkout's last fetch; nothing about it can fail the import."""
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
    repo, dest = repo or REPO, dest or DEST
    out, pushed, unreachable = {}, {}, []
    for b in BRANCHES:
        try:
            _git("fetch", "-q", "origin", b, repo=repo)
        except subprocess.CalledProcessError:
            out[b] = []
            if _branch_absent(b, repo):
                pushed[b] = None                       # no such branch (live/journal before the live install)
            else:
                unreachable.append(b)                  # could not ask: unknown, and the files under dest are the last import's
            continue
        files = [f for f in _git("ls-tree", "--name-only", f"origin/{b}", repo=repo).split() if f]
        d = dest / b.replace("/", "_")
        d.mkdir(parents=True, exist_ok=True)
        for f in files:
            (d / f).write_text(_git("show", f"origin/{b}:{f}", repo=repo))
        out[b] = files
        t = head_commit_time(f"origin/{b}", repo)
        if t:
            pushed[b] = t
        else:
            unreachable.append(b)                      # fetched yet unreadable: unknown, never 'no such branch'
    record_box_pushes(pushed, unreachable, pushes_path, sports_repo, now)
    return out


def fetch_optional(repo: Optional[Path] = None, dest: Optional[Path] = None) -> dict:
    repo, dest = repo or REPO, dest or DEST
    out = {}
    for b in OPTIONAL_BRANCHES:
        try:
            _git("fetch", "-q", "origin", b, repo=repo)
            files = [f for f in _git("ls-tree", "--name-only", f"origin/{b}", repo=repo).split() if f]
        except subprocess.CalledProcessError:
            out[b] = None
            continue
        d = dest / b.replace("/", "_")
        d.mkdir(parents=True, exist_ok=True)
        for f in files:
            (d / f).write_text(_git("show", f"origin/{b}:{f}", repo=repo))
        out[b] = files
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
    fetch_optional()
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
