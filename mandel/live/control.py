"""The desk's halt-only remote switch, Mandel's side.

`control.json` on branch `control/desk` is read every two minutes by deploy/control/poll.sh on the box, which can only
write KILL files. So this module can ask the box to STOP paper or live order phases and nothing else. Clearing a flag
here does not resume anything: the KILL file stays on the box until the user removes it there.

    python3 -m mandel.live.control status
    python3 -m mandel.live.control halt paper --reason "account does not match the records"
    python3 -m mandel.live.control halt live --reason "..."
    python3 -m mandel.live.control clear paper          # stop asking; the user still removes KILL on the box
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

BRANCH = "control/desk"
REPO = Path(__file__).resolve().parents[2]
EMPTY = {"halt_paper": False, "halt_live": False, "reason": "", "at": None, "by": "mandel"}


def _git(*a, cwd=REPO, check=True) -> str:
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=check).stdout.strip()


def read() -> dict:
    """The control file as it is on the remote branch (EMPTY when the branch does not exist yet)."""
    subprocess.run(["git", "fetch", "-q", "origin", BRANCH], cwd=REPO, capture_output=True, check=False)
    r = subprocess.run(["git", "show", f"origin/{BRANCH}:control.json"], cwd=REPO, capture_output=True, text=True, check=False)
    return {**EMPTY, **json.loads(r.stdout)} if r.returncode == 0 else dict(EMPTY)


def apply(state: dict, action: str, arm: str, reason: str, now: str) -> dict:
    """Pure: the next control state. `halt` sets a flag; `clear` unsets it (and never resumes anything by itself)."""
    if arm not in ("paper", "live") or action not in ("halt", "clear"):
        raise ValueError(f"{action} {arm}")
    out = dict(state)
    out[f"halt_{arm}"] = action == "halt"
    if action == "halt":
        out["reason"] = reason[:160]
    out["at"] = now
    return out


def push(state: dict, message: str) -> None:
    url = _git("remote", "get-url", "origin")
    with tempfile.TemporaryDirectory() as td:
        exists = subprocess.run(["git", "ls-remote", "--exit-code", "--heads", "origin", BRANCH], cwd=REPO,
                                capture_output=True, check=False).returncode == 0
        if exists:
            _git("clone", "-q", "--depth", "5", "--branch", BRANCH, url, td, cwd=REPO)
        else:
            _git("init", "-q", td, cwd=REPO)
            _git("checkout", "-q", "--orphan", BRANCH, cwd=td)
            _git("remote", "add", "origin", url, cwd=td)
        (Path(td) / "control.json").write_text(json.dumps(state, indent=1) + "\n")
        _git("add", "control.json", cwd=td)
        _git("-c", "user.name=Mandel", "-c", "user.email=mandel@users.noreply.github.com", "commit", "-q", "-m", message, cwd=td)
        _git("push", "-q", "origin", BRANCH, cwd=td)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m mandel.live.control")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    for name in ("halt", "clear"):
        p = sub.add_parser(name)
        p.add_argument("arm", choices=["paper", "live"])
        p.add_argument("--reason", default="")
    a = ap.parse_args(argv)
    cur = read()
    if a.cmd == "status":
        print(json.dumps(cur, indent=1))
        return 0
    if a.cmd == "halt" and not a.reason:
        sys.exit("halt needs --reason")
    nxt = apply(cur, a.cmd, a.arm, a.reason, datetime.now(timezone.utc).isoformat(timespec="seconds"))
    push(nxt, f"{a.cmd} {a.arm}: {a.reason or 'flag cleared'}")
    from mandel.ledger import Ledger
    Ledger().append("control.requested", {"action": a.cmd, "arm": a.arm, "reason": a.reason, "state": nxt,
                                          "note": "halt-only switch: the box writes KILL; only the user removes it"}, actor="mandel")
    print(json.dumps(nxt, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
