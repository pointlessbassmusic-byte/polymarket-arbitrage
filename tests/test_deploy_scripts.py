"""The box's installers, nightly push scripts, state seeding and the one-command rebuild (deploy/), 2026-12-10.

The Linode was deleted for non-payment after 2026-11-16 and is being rebuilt. A box that starts from nothing has an empty
state directory, and before these fixes its first nightly push would have failed non-fast-forward at best and, from a
fresh clone, replaced months of journal with a few rows; its runner would have forgotten the spreads it holds. The live
installer deleted the key file, switch included, on any failure of a read-only status call.

Everything here runs offline and without sudo: bash, git against a bare repository in tmp_path, and stubs on PATH for
apt-get, timedatectl, ssh-keygen, systemctl, sudo and curl. Nothing is written under mandel/state."""

import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, time as dtime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest

if sys.platform == "win32" or not shutil.which("bash") or not shutil.which("git"):   # the box is Linux; the PC runs the rest
    pytest.skip("deploy scripts need bash, git and a pseudo-terminal", allow_module_level=True)

import fcntl  # noqa: E402
import pty  # noqa: E402
import termios  # noqa: E402

from mandel.live import alpaca as A
from mandel.live import runner as R
from mandel.live import wide as W

ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / "deploy"
ET = ZoneInfo("America/New_York")
BASH = shutil.which("bash")


def rows(n, tag="box"):
    """n journal lines as the runner writes them: one JSON object per line."""
    return "".join(json.dumps({"n": i, "kind": "close.decision", "by": tag}) + "\n" for i in range(n))


class Box:
    """A home directory, a bare 'GitHub' and the three state layouts. No deploy key in the home, so the scripts take
    their HTTPS argument, which here is the bare repository's path."""

    def __init__(self, tmp_path):
        self.tmp = tmp_path
        self.home = tmp_path / "home"
        self.home.mkdir()
        self.origin = tmp_path / "origin.git"
        self.clone = tmp_path / "push-clone"
        self.env = {"PATH": os.environ["PATH"], "HOME": str(self.home), "LC_ALL": "C", "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_CONFIG_SYSTEM": os.devnull, "MANDEL_PUSH_CLONE": str(self.clone),
                    "GIT_ALLOW_PROTOCOL": "file"}          # git itself refuses anything but a local path: no network
        self.git("init", "-q", "--bare", str(self.origin))
        self._n = 0

    def git(self, *args, cwd=None):
        return subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@localhost", *args], cwd=cwd, env=self.env,
                              check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, branch, files, remove=()):
        """Put ``files`` on ``branch`` at origin, on top of whatever it holds (a new orphan branch if absent)."""
        self._n += 1
        work = self.tmp / f"work{self._n}"
        self.git("init", "-q", str(work))
        if self.tip(branch):
            self.git("fetch", "-q", str(self.origin), f"refs/heads/{branch}", cwd=work)
            self.git("checkout", "-q", "-B", "b", "FETCH_HEAD", cwd=work)
        else:
            self.git("checkout", "-q", "--orphan", "b", cwd=work)
        for name, text in files.items():
            (work / name).write_text(text)
        for name in remove:
            (work / name).unlink()
        self.git("add", "-A", cwd=work)
        self.git("commit", "-q", "-m", f"box push {self._n}", cwd=work)
        self.git("push", "-q", str(self.origin), f"HEAD:refs/heads/{branch}", cwd=work)
        return self.tip(branch)

    def tip(self, branch):
        r = subprocess.run(["git", "-C", str(self.origin), "rev-parse", "-q", "--verify", f"refs/heads/{branch}"],
                           env=self.env, capture_output=True, text=True)
        return r.stdout.strip() or None

    def show(self, branch, name):
        return self.git("-C", str(self.origin), "show", f"refs/heads/{branch}:{name}")

    def names(self, branch):
        return sorted(self.git("-C", str(self.origin), "ls-tree", "--name-only", f"refs/heads/{branch}").split())

    def parents(self, branch):
        return self.git("-C", str(self.origin), "log", "-1", "--format=%P", f"refs/heads/{branch}").split()

    def run(self, script, *args, **env):
        return subprocess.run([BASH, str(DEPLOY / script), *map(str, args)], env={**self.env, **env}, capture_output=True,
                              text=True, timeout=120)


@pytest.fixture
def box(tmp_path):
    return Box(tmp_path)


# script, branch, the append-only file's name on the branch, its path under the local root, another file the push carries
PUSH = {
    "pairs": ("pairs/push_journal.sh", "pairs/journal", "journal.jsonl", "journal.jsonl"),
    "paper": ("paper/push_journal.sh", "paper/journal", "journal.jsonl", "journal.jsonl"),
    "live": ("live/push_journal.sh", "live/journal", "journal.jsonl", "journal.jsonl"),
    "capture-shadow": ("capture/push_status.sh", "capture/status", "shadow.jsonl", "capture/shadow.jsonl"),
    "capture-wide": ("capture/push_status.sh", "capture/status", "wide-journal.jsonl", "wide/journal.jsonl"),
}


def _local(box, kind, text):
    script, branch, on_branch, rel = PUSH[kind]
    root = box.home / "state"
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text)
    return script, branch, on_branch, root


def _push(box, script, root):
    return box.run(script, root, box.origin, box.origin)


# ------------------------------------------------------------------------------------------------ syntax --

def test_every_deploy_script_parses():
    scripts = sorted(DEPLOY.rglob("*.sh"))
    names = {str(s.relative_to(DEPLOY)) for s in scripts}
    assert {"bootstrap.sh", "journal_lib.sh", "seed_state.sh", "paper/install.sh", "paper/push_journal.sh",
            "live/install.sh", "live/push_journal.sh", "capture/install.sh", "capture/push_status.sh"} <= names
    for s in scripts:
        r = subprocess.run([BASH, "-n", str(s)], capture_output=True, text=True)
        assert r.returncode == 0, f"{s}: {r.stderr}"


# ------------------------------------------------------------------------------------------- push scripts --

@pytest.mark.parametrize("kind", list(PUSH))
def test_push_refuses_a_journal_shorter_than_the_branch(box, kind):
    """A rebuilt box that was never seeded: two new rows locally, five on the branch. The push exits 2 with one line and
    the branch does not move (the old scripts pushed an orphan commit, or with a stale clone replaced the file)."""
    script, branch, on_branch, root = _local(box, kind, rows(2, "rebuilt"))
    before = box.commit(branch, {on_branch: rows(5)})
    r = _push(box, script, root)
    assert r.returncode == 2
    assert len(r.stderr.strip().splitlines()) == 1 and "refusing to push" in r.stderr and "2 lines" in r.stderr and "5" in r.stderr
    assert box.tip(branch) == before and box.show(branch, on_branch) + "\n" == rows(5)


@pytest.mark.parametrize("kind", list(PUSH))
def test_push_lands_as_a_fast_forward_when_the_local_journal_extends_the_branch(box, kind):
    """The seeded box a day later: the branch's five rows plus one. There is no push clone yet (the box is new), and the
    push must still land on top of the branch tip, not beside it."""
    script, branch, on_branch, root = _local(box, kind, rows(6))
    before = box.commit(branch, {on_branch: rows(5), "kept-by-the-branch.json": "{}"})
    r = _push(box, script, root)
    assert r.returncode == 0, r.stderr
    assert box.tip(branch) != before and box.parents(branch) == [before]
    assert box.show(branch, on_branch) + "\n" == rows(6)
    assert "kept-by-the-branch.json" in box.names(branch)          # a file the box does not hold is not deleted
    again = _push(box, script, root)                               # nothing new: no commit, no error
    assert again.returncode == 0 and box.parents(branch) == [before]


@pytest.mark.parametrize("kind", list(PUSH))
def test_first_push_to_a_repository_without_the_branch(box, kind):
    script, branch, on_branch, root = _local(box, kind, rows(2))
    assert box.tip(branch) is None
    r = _push(box, script, root)
    assert r.returncode == 0, r.stderr
    assert box.show(branch, on_branch) + "\n" == rows(2) and box.parents(branch) == []


@pytest.mark.parametrize("kind", list(PUSH))
def test_push_refuses_a_longer_journal_that_does_not_begin_with_the_branch(box, kind):
    """The unseeded box some weeks on: more rows than the branch, none of them the branch's. A line count alone would
    let it replace the record."""
    script, branch, on_branch, root = _local(box, kind, rows(9, "rebuilt"))
    before = box.commit(branch, {on_branch: rows(5)})
    r = _push(box, script, root)
    assert r.returncode == 2 and "does not begin with" in r.stderr and len(r.stderr.strip().splitlines()) == 1
    assert box.tip(branch) == before


def test_push_refuses_when_the_local_journal_is_missing_altogether(box):
    """The 17:00 push on a fresh box before any phase has run: the state directory is empty."""
    before = box.commit("paper/journal", {"journal.jsonl": rows(5), "spread.json": "{}"})
    (box.home / "state").mkdir()
    r = _push(box, "paper/push_journal.sh", box.home / "state")
    assert r.returncode == 2 and "0 lines" in r.stderr and box.tip("paper/journal") == before
    assert box.names("paper/journal") == ["journal.jsonl", "spread.json"]


def test_push_from_a_clone_left_behind_by_a_failed_push_starts_from_the_branch_tip(box):
    """A push that committed and then could not reach GitHub leaves the clone one commit ahead of a branch that may
    since have moved. The next run resets to the tip and pushes one commit on top of it."""
    script, branch, on_branch, root = _local(box, "live", rows(3))
    first = box.commit(branch, {on_branch: rows(2)})
    assert box.run(script, root, box.tmp / "unreachable.git", box.tmp / "unreachable.git").returncode == 1
    assert box.tip(branch) == first                                # origin unreadable: nothing copied, nothing pushed
    assert _push(box, script, root).returncode == 0
    second = box.tip(branch)
    (root / "journal.jsonl").write_text(rows(4))
    box.git("-C", str(box.clone), "commit", "-q", "--allow-empty", "-m", "a commit that never reached origin")
    r = _push(box, script, root)
    assert r.returncode == 0, r.stderr
    assert box.parents(branch) == [second] and box.show(branch, on_branch) + "\n" == rows(4)


def test_push_uses_the_deploy_key_and_only_it_when_the_key_file_exists(box):
    """With ~/.ssh/mandel_journal present the scripts take their SSH argument and tell git to use that key and nothing
    else, without a prompt; nothing depends on an ~/.ssh/config that a rebuilt box does not have."""
    probe = f'. "{DEPLOY}/journal_lib.sh"; mj_remote https-url ssh-url; echo "$MJ_REMOTE|${{GIT_SSH_COMMAND:-unset}}|$GIT_TERMINAL_PROMPT"'
    r = subprocess.run([BASH, "-c", probe], env=box.env, capture_output=True, text=True)
    assert r.stdout.strip() == "https-url|unset|0"
    (box.home / ".ssh").mkdir()
    (box.home / ".ssh" / "mandel_journal").write_text("not a real key\n")
    r = subprocess.run([BASH, "-c", probe], env=box.env, capture_output=True, text=True)
    remote, ssh, prompt = r.stdout.strip().split("|")
    assert remote == "ssh-url" and prompt == "0"
    assert f"-i '{box.home}/.ssh/mandel_journal'" in ssh and "IdentitiesOnly=yes" in ssh and "BatchMode=yes" in ssh
    script, branch, on_branch, root = _local(box, "paper", rows(2))            # and the push goes to the SSH argument
    r = box.run(script, root, box.tmp / "the-https-url-is-not-used.git", box.origin)
    assert r.returncode == 0 and box.show(branch, on_branch) + "\n" == rows(2)


def test_push_never_initialises_a_clone_in_a_directory_that_holds_other_files(box):
    script, branch, on_branch, root = _local(box, "paper", rows(2))
    precious = box.tmp / "precious"
    precious.mkdir()
    (precious / "notes.txt").write_text("keep")
    r = box.run(script, root, box.origin, box.origin, MANDEL_PUSH_CLONE=str(precious))
    assert r.returncode == 1 and "not a git clone" in r.stderr
    assert (precious / "notes.txt").read_text() == "keep" and not (precious / ".git").exists() and box.tip(branch) is None


def test_paper_push_takes_a_closed_spread_off_the_branch(box):
    """spread.json is renamed when the spread closes. Copying alone left the old spread.json on the branch (for 11 days in
    October 2026), and a restore from that tip would have handed a rebuilt box a spread that no longer exists."""
    root = box.home / "state"
    root.mkdir()
    box.commit("paper/journal", {"journal.jsonl": rows(5), "spread.json": '{"short": "XSP261120P00729000"}',
                                 "spread-unfilled-2026-10-23.json": "{}"})
    (root / "journal.jsonl").write_text(rows(6))
    (root / "spread-unfilled-2026-10-23.json").write_text("{}")
    (root / "spread-closed-2026-11-02.json").write_text('{"short": "XSP261120P00729000"}')
    assert _push(box, "paper/push_journal.sh", root).returncode == 0
    assert box.names("paper/journal") == ["journal.jsonl", "spread-closed-2026-11-02.json", "spread-unfilled-2026-10-23.json"]


def test_live_push_mirrors_halt_but_a_refused_push_leaves_the_branch_s_halt_alone(box):
    root = box.home / "state"
    root.mkdir()
    (root / "journal.jsonl").write_text(rows(2))
    (root / "HALT").write_text("loss halt 2026-12-11\n")
    assert _push(box, "live/push_journal.sh", root).returncode == 0
    assert box.names("live/journal") == ["HALT", "journal.jsonl"]
    halted = box.tip("live/journal")
    unseeded = box.home / "unseeded"                               # a rebuilt box: one row, no HALT
    unseeded.mkdir()
    (unseeded / "journal.jsonl").write_text(rows(1, "rebuilt"))
    r = box.run("live/push_journal.sh", unseeded, box.origin, box.origin, MANDEL_PUSH_CLONE=str(box.tmp / "clone2"))
    assert r.returncode == 2 and box.tip("live/journal") == halted and "HALT" in box.names("live/journal")
    (root / "HALT").unlink()                                       # the user lifts the halt on the real box
    (root / "journal.jsonl").write_text(rows(3))
    assert _push(box, "live/push_journal.sh", root).returncode == 0
    assert box.names("live/journal") == ["journal.jsonl"]


def test_capture_push_guards_every_log_and_carries_the_widened_spread_state(box):
    root = box.home / "data"
    (root / "capture").mkdir(parents=True)
    (root / "wide").mkdir()
    for name, n in (("shadow.jsonl", 4), ("daily.jsonl", 3), ("calibration.jsonl", 3)):
        (root / "capture" / name).write_text(rows(n))
    (root / "capture" / "status.json").write_text('{"families": {}}')
    (root / "wide" / "journal.jsonl").write_text(rows(5))
    (root / "wide" / "spread-GLD.json").write_text('{"short": "GLD261218P00335000"}')
    (root / "wide" / "KILL").write_text("")
    assert _push(box, "capture/push_status.sh", root).returncode == 0
    assert box.names("capture/status") == ["calibration.jsonl", "daily.jsonl", "shadow.jsonl", "status.json",
                                           "wide-journal.jsonl", "wide-spread-GLD.json"]
    tip = box.tip("capture/status")
    (root / "capture" / "daily.jsonl").write_text(rows(1, "rebuilt"))          # a run log shorter than the branch's
    r = _push(box, "capture/push_status.sh", root)
    assert r.returncode == 2 and "daily.jsonl" in r.stderr and box.tip("capture/status") == tip
    (root / "capture" / "daily.jsonl").write_text(rows(4))
    (root / "wide" / "spread-GLD.json").rename(root / "wide" / "spread-GLD-closed-2026-12-11.json")
    assert _push(box, "capture/push_status.sh", root).returncode == 0
    assert "wide-spread-GLD.json" not in box.names("capture/status")
    assert "wide-spread-GLD-closed-2026-12-11.json" in box.names("capture/status")


# ------------------------------------------------------------------------------------------------ seeding --

SPREAD = {"expiry": "2026-12-18", "short": "XSP261218P00716000", "long": "XSP261218P00713000", "credit": 0.32, "opened": "2026-11-03"}


def _seed(box, kind, root):
    return box.run("seed_state.sh", kind, root, box.origin, box.origin)


def test_seed_restores_the_paper_journal_and_spread_state_once(box):
    box.commit("paper/journal", {"journal.jsonl": rows(5), "spread.json": json.dumps(SPREAD),
                                 "spread-unfilled-2026-10-23.json": "{}"})
    root = box.home / "mandel-paper-state"
    root.mkdir()
    r = _seed(box, "paper", root)
    assert r.returncode == 0, r.stderr
    assert (root / "journal.jsonl").read_text() == rows(5) and json.loads((root / "spread.json").read_text()) == SPREAD
    assert (root / "spread-unfilled-2026-10-23.json").exists()
    assert "restored journal.jsonl (5 lines)" in r.stdout and "XSP261218P00716000" in r.stdout
    (root / "journal.jsonl").write_text(rows(6))                   # the box runs for a day
    (root / "spread.json").unlink()                                # and closes the spread
    again = _seed(box, "paper", root)                              # the installer is re-run
    assert again.returncode == 0 and "nothing restored" in again.stdout
    assert (root / "journal.jsonl").read_text() == rows(6) and not (root / "spread.json").exists()
    assert _push(box, "paper/push_journal.sh", root).returncode == 0           # and the seeded box's push lands
    assert box.show("paper/journal", "journal.jsonl") + "\n" == rows(6)


def test_seed_never_overwrites_a_local_journal_and_restores_nothing_beside_it(box):
    box.commit("paper/journal", {"journal.jsonl": rows(5), "spread.json": json.dumps(SPREAD)})
    root = box.home / "state"
    root.mkdir()
    (root / "journal.jsonl").write_text(rows(2, "local"))
    r = _seed(box, "paper", root)
    assert r.returncode == 0 and (root / "journal.jsonl").read_text() == rows(2, "local")
    assert not (root / "spread.json").exists()                     # a spread.json beside a journal that exists means something


def test_seed_restores_the_live_journal_and_a_halt(box):
    box.commit("live/journal", {"journal.jsonl": rows(7), "HALT": "marked loss 41.20 on 2026-12-15\n"})
    root = box.home / "mandel-live-state"
    r = _seed(box, "live", root)
    assert r.returncode == 0, r.stderr
    assert (root / "journal.jsonl").read_text() == rows(7) and (root / "HALT").read_text().startswith("marked loss")
    assert "restored journal.jsonl (7 lines)" in r.stdout and "HALT restored" in r.stdout


def test_seed_on_a_first_install_starts_empty_and_an_unreadable_origin_stops_the_installer(box):
    root = box.home / "state"
    r = _seed(box, "live", root)                                   # no live/journal on origin: the first live install
    assert r.returncode == 0 and "starting empty" in r.stdout and not (root / "journal.jsonl").exists()
    r = box.run("seed_state.sh", "paper", root, box.tmp / "unreachable.git", box.tmp / "unreachable.git")
    assert r.returncode == 1 and "stopping before any timer is enabled" in r.stderr
    assert not (root / "journal.jsonl").exists()


def _open_rows(u, day, st, status):
    """An opening order as the widened runner journals it: the plan, the order sent and, from that evening's reconcile,
    how it ended ('filled', 'expired'; None = the box stopped before the reconcile)."""
    order = {"order_class": "mleg", "qty": "1", "type": "limit", "limit_price": f"{-st['credit']:.2f}", "time_in_force": "day",
             "legs": [{"symbol": st["short"], "side": "sell"}, {"symbol": st["long"], "side": "buy"}], "client_order_id": f"w-{u}-open-{day}"}
    out = [{"kind": "spread.plan", "dry_run": False, "underlying": u, "day": day, "reason": "open",
            "plan": {"underlying": u, "expiry": st["expiry"], "credit_mid": st["credit"]}},
           {"kind": "order.sent", "dry_run": False, "order": order, "status": "pending_new"}]
    if status:
        out.append({"kind": "order.fill", "dry_run": False, "client_order_id": order["client_order_id"], "status": status,
                    "filled_qty": "1" if status == "filled" else "0", "order_class": "mleg"})
    return out


def _wide_rows():
    """The widened journal as a box can leave it: GLD held (its opening order filled, checked since, no exit), TLT held
    with a closing order sent that expired, USO planned that afternoon with the fill unknown."""
    gld = {"expiry": "2026-12-18", "short": "GLD261218P00340000", "long": "GLD261218P00335000", "credit": 0.84, "opened": "2026-11-03"}
    tlt = {"expiry": "2026-12-18", "short": "TLT261218P00077000", "long": "TLT261218P00075000", "credit": 0.07, "opened": "2026-11-04"}
    uso = {"expiry": "2026-12-18", "short": "USO261218P00138000", "long": "USO261218P00136000", "credit": 0.3, "opened": "2026-11-16"}
    out = _open_rows("GLD", "2026-11-03", gld, "filled") + _open_rows("TLT", "2026-11-04", tlt, "filled") + [
        {"kind": "spread.check", "dry_run": True, "underlying": "GLD", "day": "2026-11-13", "state": gld, "buyback_mid": 0.1, "exit": "profit"},
        {"kind": "spread.check", "dry_run": False, "underlying": "GLD", "day": "2026-11-16", "state": gld, "buyback_mid": 0.9, "exit": None},
        {"kind": "spread.check", "dry_run": False, "underlying": "TLT", "day": "2026-11-13", "state": tlt, "buyback_mid": 0.03, "exit": "profit target"},
        {"kind": "order.sent", "dry_run": False, "order": {"client_order_id": "w-TLT-close-2026-11-13"}, "status": "pending_new"},
        {"kind": "order.fill", "dry_run": False, "client_order_id": "w-TLT-close-2026-11-13", "status": "expired", "filled_qty": "0"},
        {"kind": "spread.unfilled", "dry_run": False, "underlying": "USO", "day": "2026-11-16", "state": {**uso, "opened": "2026-11-13"}},
        *_open_rows("USO", "2026-11-16", uso, None),
        {"kind": "close.decision", "dry_run": False, "day": "2026-11-16", "orders": []}]
    return gld, "".join(json.dumps(r) + "\n" for r in out)


def test_seed_restores_the_capture_records_and_rebuilds_a_held_widened_spread_from_its_journal(box):
    """The capture branch never carried the widened sleeves' spread files before 2026-12-10, so a rebuilt box would open
    a second GLD spread beside the one it holds. The journal's last check row holds the state file's content."""
    gld, wide = _wide_rows()
    box.commit("capture/status", {"shadow.jsonl": rows(4), "calibration.json": "{}", "calibration.jsonl": rows(3),
                                  "calibration_state.json": '{"pending": {}}', "daily.jsonl": rows(2), "weekly.jsonl": rows(1),
                                  "scores.json": '{"T-542": {"n_days": 11}}', "status.json": '{"families": {}}',
                                  "wide-journal.jsonl": wide})
    root = box.home / "mandel-capture-data"
    (root / "capture").mkdir(parents=True)
    (root / "wide").mkdir()
    r = _seed(box, "capture", root)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in (root / "capture").iterdir()) == ["calibration.json", "calibration.jsonl", "calibration_state.json",
                                                                   "daily.jsonl", "scores.json", "shadow.jsonl", "weekly.jsonl"]
    assert (root / "capture" / "shadow.jsonl").read_text() == rows(4) and (root / "wide" / "journal.jsonl").read_text() == wide
    assert sorted(p.name for p in (root / "wide").iterdir()) == ["journal.jsonl", "spread-GLD.json", "spread-TLT.json", "spread-USO.json"]
    assert json.loads((root / "wide" / "spread-GLD.json").read_text()) == gld
    # TLT's closing order expired: the spread is still held, and the state names the closing order so the runner can ask
    assert json.loads((root / "wide" / "spread-TLT.json").read_text())["closing"] == ["w-TLT-close-2026-11-13"]
    # USO's opening order has no fill row: rebuilt from the plan and the order's legs, for the runner to ask the broker
    assert json.loads((root / "wide" / "spread-USO.json").read_text()) == {
        "expiry": "2026-12-18", "short": "USO261218P00138000", "long": "USO261218P00136000", "credit": 0.3, "opened": "2026-11-16"}
    assert "restored shadow.jsonl (4 lines)" in r.stdout and f"restored journal.jsonl ({len(wide.splitlines())} lines)" in r.stdout
    assert "rebuilt spread-GLD.json" in r.stdout and "rebuilt spread-TLT.json" in r.stdout and "closing order(s) sent and not filled" in r.stdout
    assert "rebuilt spread-USO.json" in r.stdout and "the first options run asks the broker" in r.stdout
    assert r.stdout.index("rebuilt spread-GLD.json") < r.stdout.index("restored journal.jsonl")     # the journal goes last
    assert _push(box, "capture/push_status.sh", root).returncode == 0          # the seeded box's first push lands
    assert "wide-spread-GLD.json" in box.names("capture/status") and "status.json" in box.names("capture/status")


def test_seed_takes_pushed_spread_state_over_the_journal_and_keeps_what_is_local(box):
    gld, wide = _wide_rows()
    pushed = {**gld, "credit": 0.81}                               # what the box's own file said, not the journal's row
    box.commit("capture/status", {"shadow.jsonl": rows(4), "daily.jsonl": rows(2), "wide-journal.jsonl": wide,
                                  "wide-spread-GLD.json": json.dumps(pushed), "wide-spread-TLT-closed-2026-11-16.json": "{}"})
    root = box.home / "data"
    (root / "capture").mkdir(parents=True)
    (root / "capture" / "shadow.jsonl").write_text(rows(1, "local"))           # one local row: kept, and flagged
    r = _seed(box, "capture", root)
    assert r.returncode == 0, r.stderr
    assert (root / "capture" / "shadow.jsonl").read_text() == rows(1, "local") and "WARNING: kept local" in r.stdout
    assert (root / "capture" / "daily.jsonl").read_text() == rows(2)
    assert json.loads((root / "wide" / "spread-GLD.json").read_text()) == pushed and "rebuilt" not in r.stdout
    assert (root / "wide" / "spread-TLT-closed-2026-11-16.json").exists()
    held = box.home / "held"                                       # a box whose widened journal exists: its spread state is its own
    (held / "wide").mkdir(parents=True)
    (held / "wide" / "journal.jsonl").write_text(wide)
    assert _seed(box, "capture", held).returncode == 0
    assert sorted(p.name for p in (held / "wide").iterdir()) == ["journal.jsonl"]


# ---------------------------------------------------------------------------------- the live installer's keys --

def _lib(fn, *args, path=None):
    """Call one helper of deploy/live/install.sh, sourced with MANDEL_INSTALL_LIB=1 (the installer body does not run)."""
    env = {"PATH": path or os.environ["PATH"], "HOME": os.environ.get("HOME", "/"), "MANDEL_INSTALL_LIB": "1", "LC_ALL": "C"}
    return subprocess.run([BASH, "-c", f'. "{DEPLOY}/live/install.sh"; "$@"', "lib", fn, *map(str, args)],
                          env=env, capture_output=True, text=True, timeout=60)


def _status_failure(status=None, exc=None, live=True):
    """The text the installer's status step captures when the client fails: the real client, a fake transport."""
    def handler(request):
        if exc:
            raise exc
        return httpx.Response(status, json={"code": 40110000, "message": "request is not authorized"})
    api = A.Alpaca(live=live, read_only=True, key="AKTESTKEYID", secret="not-a-secret", client=httpx.Client(transport=httpx.MockTransport(handler)))
    with pytest.raises(Exception) as e:
        api.account()
    return f"Traceback (most recent call last):\n  File \"runner.py\", line 1, in phase_status\n{type(e.value).__name__}: {e.value}\n"


ENV_PLAIN = "ALPACA_API_KEY_ID=AKTESTKEYID\nALPACA_API_SECRET_KEY=not-a-secret\nMANDEL_LIVE_STATE=/x\n"


@pytest.mark.parametrize("created, env_text, failure, verdict", [
    (1, ENV_PLAIN, dict(status=401), "delete"),                                  # the keys just typed are refused: ask again
    (1, ENV_PLAIN, dict(status=403), "delete"),
    (0, ENV_PLAIN, dict(status=401), "keep"),                                    # a file from an earlier run is the user's
    (1, ENV_PLAIN + "MANDEL_ALPACA_LIVE=I-UNDERSTAND\n", dict(status=401), "keep"),   # never a file that holds the switch
    (1, ENV_PLAIN + "# MANDEL_ALPACA_LIVE=I-UNDERSTAND\n", dict(status=403), "keep"),
    (1, ENV_PLAIN, dict(exc=httpx.ConnectTimeout("timed out")), "keep"),         # the blip that used to delete an armed file
    (1, ENV_PLAIN, dict(exc=httpx.ConnectError("[Errno -3] Temporary failure in name resolution")), "keep"),
    (1, ENV_PLAIN, dict(status=500), "keep"),
    (1, ENV_PLAIN, dict(status=429), "keep"),
    (1, ENV_PLAIN, dict(status=401, live=False), "keep"),                        # a 401 from the paper host says nothing here
    (1, None, dict(status=401), "keep"),                                         # a file that cannot be read may hold the switch
])
def test_live_installer_deletes_the_key_file_only_for_keys_this_run_typed_and_alpaca_refused(tmp_path, created, env_text, failure, verdict):
    env = tmp_path / "mandel-live.env"
    if env_text is not None:
        env.write_text(env_text)
    out = tmp_path / "status.out"
    out.write_text(_status_failure(**failure))
    stubs = tmp_path / "bin"                                       # a sudo that cannot read the file either
    stubs.mkdir()
    (stubs / "sudo").write_text("#!/bin/sh\nexit 1\n")
    (stubs / "sudo").chmod(0o755)
    r = _lib("live_env_verdict", created, env, out, path=f"{stubs}:{os.environ['PATH']}")
    assert r.returncode == 0 and r.stdout.strip() == verdict, r.stderr


def test_live_installer_has_no_other_way_to_delete_the_key_file_and_never_writes_the_switch():
    text = (DEPLOY / "live" / "install.sh").read_text()
    code = [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]
    removals = [ln for ln in code if re.search(r"\brm\b.*(ENV_FILE|mandel-live\.env)", ln)]
    assert len(removals) == 2                                      # the malformed-file branch and the verdict branch
    i = code.index(next(ln for ln in code if "is malformed: asking for the keys again" in ln))
    assert any("env_has_switch" in ln and "refusing" in code[j + 1] for j, ln in enumerate(code[i - 5:i], i - 5))
    j = code.index(next(ln for ln in code if ln.strip() == 'sudo rm -f "$ENV_FILE"'))
    assert any('live_env_verdict "$CREATED_ENV"' in ln and "= delete" in ln for ln in code[j - 6:j])
    written = next(ln for ln in code if ln.lstrip().startswith("printf 'ALPACA_API_KEY_ID="))
    assert "MANDEL_ALPACA_LIVE" not in written                     # the installer writes the keys, never the switch
    for other in ("paper/install.sh", "capture/install.sh", "bootstrap.sh"):
        body = "\n".join(ln for ln in (DEPLOY / other).read_text().splitlines() if not ln.lstrip().startswith("#"))
        assert "--live" not in body and "MANDEL_ALPACA_LIVE=I-UNDERSTAND" not in body


def test_key_check_line_sends_the_secret_on_stdin_and_never_on_a_command_line(tmp_path):
    secret = "s3cr3t/with+odd=chars$HOME;x"
    env = tmp_path / "mandel-live.env"
    env.write_text(f"ALPACA_API_KEY_ID=AKTESTKEYID0000000000000AA\nALPACA_API_SECRET_KEY={secret}\nMANDEL_LIVE_STATE=/x\n")
    line = _lib("key_test_line", env).stdout.strip()
    assert line.startswith("sudo bash -c '") and secret not in line and "AKTESTKEYID" not in line and "-H @-" in line
    stubs, log = tmp_path / "bin", tmp_path / "calls.log"
    stubs.mkdir()
    (stubs / "sudo").write_text('#!/bin/sh\nprintf "SUDO-ARGV: %s\\n" "$*" >> "$CALLS"\nexec "$@"\n')
    (stubs / "curl").write_text('#!/bin/sh\nprintf "CURL-ARGV: %s\\n" "$*" >> "$CALLS"\nsed "s/^/CURL-STDIN: /" >> "$CALLS"\n'
                                'case "$*" in *paper-api*) echo "paper-api.alpaca.markets 401";; *) echo "api.alpaca.markets 200";; esac\n')
    for s in ("sudo", "curl"):
        (stubs / s).chmod(0o755)
    r = subprocess.run([BASH, "-c", line], env={"PATH": f"{stubs}:{os.environ['PATH']}", "CALLS": str(log), "LC_ALL": "C"},
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and r.stdout.split() == ["api.alpaca.markets", "200", "paper-api.alpaca.markets", "401"]
    assert secret not in r.stdout + r.stderr
    calls = log.read_text().splitlines()
    argv = [c for c in calls if c.startswith(("CURL-ARGV", "SUDO-ARGV"))]
    assert len([c for c in argv if c.startswith("CURL-ARGV")]) == 2 and not any(secret in c or "AKTESTKEYID" in c for c in argv)
    assert any("https://api.alpaca.markets/v2/account" in c for c in argv) and any("https://paper-api.alpaca.markets/v2/account" in c for c in argv)
    assert calls.count(f"CURL-STDIN: APCA-API-SECRET-KEY: {secret}") == 2
    assert calls.count("CURL-STDIN: APCA-API-KEY-ID: AKTESTKEYID0000000000000AA") == 2


def test_paper_installer_states_today_s_key_lengths():
    text = (DEPLOY / "paper" / "install.sh").read_text()
    assert "about 20 and 40)" not in text and "key id about 26, secret about 44; older keys 20 and 40" in text


# ------------------------------------------------------------------------------------------------- timers --

def _timers(script):
    """{timer name: [(hour, minute), ...]} from the installer's 'timer' lines; every slot must be a weekday slot."""
    out = {}
    for ln in (DEPLOY / script).read_text().splitlines():
        m = re.match(r'^timer (\S+)\s+(?:\S+\s+"[^"]*"\s+)?"([^"]+)"$', ln)
        if m:
            slots = []
            for spec in m.group(2).split(";"):
                day, hms = spec.split()
                h, mi, s = map(int, hms.split(":"))
                assert s == 0
                slots.append((day, h, mi))
            out[m.group(1)] = slots
    return out


def _in_window(phase, live, slot, close):
    now = datetime(2026, 12, 10, slot[0], slot[1], 5, tzinfo=ET)   # five seconds after the minute: when the unit is running
    opens, shuts, inclusive = R.phase_window(phase, live, now, dtime(*close))
    return opens <= now and (now <= shuts if inclusive else now < shuts)


def test_timer_slots_are_the_registered_ones_and_fall_inside_the_runner_s_windows():
    """Each close-side phase needs one slot inside the window of an ordinary session (16:00) and one inside an early
    close's (13:00, 2026-12-24); the windows are the runner's own (mandel.live.runner.phase_window)."""
    live, paper, capture = _timers("live/install.sh"), _timers("paper/install.sh"), _timers("capture/install.sh")
    hm = lambda slots: [(h, m) for _, h, m in slots]  # noqa: E731
    assert {k: hm(v) for k, v in live.items()} == {
        "mandel-live-open": [(8, 30), (8, 50), (9, 10)], "mandel-live-close": [(12, 40), (12, 45), (15, 40), (15, 45)],
        "mandel-live-reconcile": [(16, 20)], "mandel-live-journal": [(17, 0)]}
    assert {k: hm(v) for k, v in paper.items()} == {
        "mandel-paper-open": [(8, 30)], "mandel-paper-options": [(12, 25), (15, 25)], "mandel-paper-close": [(12, 44), (15, 44)],
        "mandel-paper-reconcile": [(16, 20)], "mandel-paper-journal": [(17, 0)]}
    assert hm(capture["mandel-wide-close"]) == [(12, 46), (15, 46)] and hm(capture["mandel-wide-options"]) == [(12, 27), (15, 27)]
    assert hm(capture["mandel-capture-push"]) == [(19, 30)] and hm(capture["mandel-shadow"]) == [(16, 35)]
    weekdays = {**live, **paper, **{k: v for k, v in capture.items() if k != "mandel-capture-weekly"}}
    assert all(day == "Mon..Fri" for slots in weekdays.values() for day, _, _ in slots)

    normal, early = (16, 0), (13, 0)
    for timer, phase, is_live, want_normal, want_early in (
            ("mandel-live-close", "close", True, [(15, 40), (15, 45)], [(12, 40), (12, 45)]),   # a retry on either kind of day
            ("mandel-paper-close", "close", False, [(15, 44)], [(12, 44)]),
            ("mandel-paper-options", "options", False, [(15, 25)], [(12, 25)])):
        slots = hm({**live, **paper}[timer])
        assert [s for s in slots if _in_window(phase, is_live, s, normal)] == want_normal, timer
        assert [s for s in slots if _in_window(phase, is_live, s, early)] == want_early, timer
    assert all(_in_window("open", True, s, normal) for s in hm(live["mandel-live-open"]))
    for timer, window in (("mandel-wide-close", W.CLOSE_WINDOW_MIN), ("mandel-wide-options", W.OPTIONS_WINDOW_MIN)):
        for h, m in hm(capture[timer]):                            # each slot inside its own day's window, outside the other's
            mine, other = (normal, early) if h > 13 else (early, normal)
            now = datetime(2026, 12, 10, h, m, 5, tzinfo=ET)
            assert W.in_close_window(now, dtime(*mine), window) and not W.in_close_window(now, dtime(*other), window), (timer, h, m)

    if shutil.which("systemd-analyze") and subprocess.run(["systemd-analyze", "calendar", "daily"], capture_output=True).returncode == 0:
        for slots in {**live, **paper, **capture}.values():
            for day, h, m in slots:
                spec = f"{day} {h:02d}:{m:02d}:00 America/New_York"
                assert subprocess.run(["systemd-analyze", "calendar", spec], capture_output=True).returncode == 0, spec


def test_installers_seed_state_before_any_timer_is_enabled_and_refuse_a_commit_without_the_windows():
    for script, kind in (("paper/install.sh", "paper"), ("live/install.sh", "live"), ("capture/install.sh", "capture")):
        text = (DEPLOY / script).read_text()
        seed = text.index(f'deploy/seed_state.sh" {kind} ')
        assert seed < text.index("systemctl enable"), script
        assert text.count("systemctl enable") == 1 and text.count("systemctl restart") <= 1, script
    for script in ("paper/install.sh", "live/install.sh"):
        text = (DEPLOY / script).read_text()
        assert "hasattr(r, 'phase_window')" in text and "tests/test_mandel_live_calendar.py" in text
        # the loss halt reads the tracker's accounting: its tests gate the install too
        assert "tests/test_mandel_live.py tests/test_mandel_live_calendar.py tests/test_mandel_tracker_outage.py" in text
        assert text.index("hasattr(r, 'phase_window')") < text.index("systemctl enable")
        assert text.index("systemctl enable") < text.index("systemctl restart")     # new slots replace running ones at once
    # the status read and the account check come before any unit is written, in all three
    for script, status, verify, unit in (("live/install.sh", "mandel.live.runner status --live", "mandel.live.runner verify --live", "mandel-live@.service"),
                                         ("paper/install.sh", "mandel.live.runner status", "mandel.live.runner verify", "mandel-paper@.service"),
                                         ("capture/install.sh", "mandel.live.wide status", "mandel.live.wide verify", '"/etc/systemd/system/$1.service"')):
        text = (DEPLOY / script).read_text()
        assert text.index(status) < text.index(verify) < text.index(unit if unit.startswith('"') else f"/etc/systemd/system/{unit}") \
            < text.index("systemctl enable"), script


# --------------------------------------------------------------------- stubs for whatever touches the system --

REAL_TOOLS = ("bash", "sh", "git", "cat", "sed", "grep", "mkdir", "chmod", "date", "id", "sleep", "mktemp", "rm", "tr", "wc",
              "cmp", "cp", "mv", "basename", "dirname", "ls", "env", "uname", "head", "tail", "tee", "touch", "true", "install")
PRIVATE = "FAKE-PRIVATE-HALF-NEVER-PRINT"


def _tool_dir(bin_dir):
    """A PATH directory holding ONLY the real tools a deploy script may use: whatever would touch the system (apt-get,
    systemctl, sudo, ...) has to be put there as a stub by the test, or the script fails with 'command not found'."""
    bin_dir.mkdir()
    for t in REAL_TOOLS:                                           # the system's own binary, not a wrapper earlier on PATH
        real = next((p for p in (Path(d) / t for d in ("/usr/bin", "/bin", "/usr/local/bin")) if p.exists()), None) or shutil.which(t)
        assert real, t
        (bin_dir / t).symlink_to(real)


def _stub(bin_dir, name, body):
    (bin_dir / name).write_text("#!/bin/sh\n" + body + "\n")
    (bin_dir / name).chmod(0o755)


def _at_terminal(argv, env, typed, script=None):
    """Run ``argv`` with a pseudo-terminal as its controlling terminal (what /dev/tty opens) and ``typed`` already typed
    on it; ``script`` goes to stdin, as under 'curl ... | bash'. typed=None means no terminal at all. (returncode, output)."""
    kw = dict(env=env, stdin=subprocess.PIPE if script is not None else subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if typed is None:
        p = subprocess.Popen(argv, start_new_session=True, **kw)   # a new session has no controlling terminal
        out, _ = p.communicate(script, timeout=180)
        return p.returncode, out.decode()
    try:
        master, slave = pty.openpty()
    except OSError as e:                                           # pragma: no cover - a sandbox without pseudo-terminals
        pytest.skip(f"no pseudo-terminal here: {e}")

    def controlling_tty():
        os.setsid()
        fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
    os.write(master, typed)
    p = subprocess.Popen(argv, preexec_fn=controlling_tty, pass_fds=(slave,), **kw)
    try:
        out, _ = p.communicate(script, timeout=180)
    finally:
        os.close(master)
        os.close(slave)
    return p.returncode, out.decode()



# ------------------------------------------------------------------------------ the installers, end to end --

OK_STATUS = '{"paper": false, "equity": "1000", "live": true, "armed": false}'
REFUSED = 'Traceback (most recent call last):\nRuntimeError: GET https://api.alpaca.markets/v2/account -> 401: {"code":40110000,"message":"request is not authorized"}'
BLIP = "Traceback (most recent call last):\nhttpx.ConnectTimeout: timed out"
LIVE_KEYS = b"AKLIVEKEYID00000000000000AA\nlive-secret/abc+123=\n"
ARMED_ENV = ("ALPACA_API_KEY_ID=AKLIVEKEYID00000000000000AA\nALPACA_API_SECRET_KEY=live-secret/abc+123=\nMANDEL_LIVE_STATE=/x\n"
             "MANDEL_PAPER_LEDGER=0\nMANDEL_LIVE_SHARES=1\nMANDEL_LIVE_MAX_LOSS_USD=40\nMANDEL_ALPACA_LIVE=I-UNDERSTAND\n")


class Machine:
    """A box for the three installers. They run as written, except that every '/etc/' in the installer's own text points
    into tmp_path. apt-get, systemctl and sudo are stubs; 'python3 -m venv' makes a venv whose python is a stub that
    answers the installer's checks (the import, the tests, the runner's status and dry runs) the way the test says; git
    is real and can reach local paths only. What is tested is the installer's own order of work: what it writes, what
    it restores, when it stops, and what it leaves alone."""

    def __init__(self, tmp_path):
        self.tmp, self.home, self.bin, self.etc = tmp_path, tmp_path / "home", tmp_path / "bin", tmp_path / "etc"
        self.home.mkdir()
        (self.etc / "systemd" / "system").mkdir(parents=True)
        _tool_dir(self.bin)
        self.log = tmp_path / "calls.log"
        _stub(self.bin, "apt-get", 'echo "apt-get $*" >> "$CALLS"')
        _stub(self.bin, "sudo", 'exec "$@"')
        _stub(self.bin, "systemctl", 'j=no; for f in $JOURNALS; do [ -s "$f" ] && j=yes; done\n'       # is the state there when a timer is enabled?
                                     'echo "systemctl $* journal=$j" >> "$CALLS"\necho "NEXT LEFT LAST PASSED UNIT ACTIVATES"')
        _stub(self.bin, "python3", f'if [ "$1" = -m ] && [ "$2" = venv ]; then mkdir -p "$3/bin"; cp "{self.bin}/venv-python" "$3/bin/python"; '
                                   f'cp "{self.bin}/venv-pip" "$3/bin/pip"; exit 0; fi\nexec "{sys.executable}" "$@"')
        _stub(self.bin, "venv-pip", 'echo "pip $*" >> "$CALLS"')
        _stub(self.bin, "venv-python", r'''echo "python $*" >> "$CALLS"
case "$*" in
  "-c "*) exit "${IMPORT_RC:-0}" ;;
  "-m pytest "*) echo "tests in $(pwd) with the running checkout at $(git -C "$HOME/mandel-live" rev-parse HEAD 2>/dev/null)" >> "$CALLS"
                 echo "62 passed in 3.02s"; exit "${TEST_RC:-0}" ;;
  "-m mandel.live.runner status --live") printf '%s\n' "$STATUS_TEXT"; exit "${STATUS_RC:-0}" ;;
  "-m mandel.live.runner status") exit "${PAPER_STATUS_RC:-0}" ;;
  "-m mandel.live.wide status") exit "${WIDE_STATUS_RC:-0}" ;;
  *" verify"*) echo "verify: ${ACCOUNT_CHECK_TEXT:-the account holds what the journal and the state say}"; exit "${ACCOUNT_CHECK_RC:-0}" ;;   # not VERIFY_RC: the installers use that name
  *--dry-run*) echo "DRY RUN note: the box's clock is within 0.2 s of Alpaca's (limit 30 s)" ;;
  *) echo "ran $*" ;;
esac''')
        self.github = tmp_path / "github.git"
        src = tmp_path / "source"
        self._git("init", "-q", "-b", "main", str(src))
        shutil.copytree(DEPLOY, src / "deploy")
        for f in ("tests/test_mandel_live.py", "tests/test_mandel_live_calendar.py", "tests/test_mandel_tracker_outage.py", "mandel/archive/INDEX.json"):
            (src / f).parent.mkdir(parents=True, exist_ok=True)
            (src / f).write_text("{}\n")
        self.older = self._commit(src, "the commit before")
        (src / "NEWER").write_text("x\n")
        self.tip = self._commit(src, "the branch tip")
        self._git("clone", "-q", "--bare", str(src), str(self.github))
        self.src = src
        self.env = {"PATH": str(self.bin), "HOME": str(self.home), "LC_ALL": "C", "CALLS": str(self.log), "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_CONFIG_SYSTEM": os.devnull, "GIT_ALLOW_PROTOCOL": "file", "REPO": str(self.github), "SSH_REPO": str(self.github),
                    "BRANCH": "main", "PIN": self.tip, "STATUS_TEXT": OK_STATUS, "STATUS_RC": "0",
                    "JOURNALS": " ".join(str(self.home / d) for d in ("mandel-paper-state/journal.jsonl", "mandel-live-state/journal.jsonl",
                                                                      "mandel-capture-data/wide/journal.jsonl"))}

    def _git(self, *args, cwd=None):
        env = {"PATH": os.environ["PATH"], "HOME": str(self.home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost", *args], cwd=cwd, env=env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def _commit(self, src, message):
        self._git("add", "-A", cwd=src)
        self._git("commit", "-q", "-m", message, cwd=src)
        return self._git("rev-parse", "HEAD", cwd=src)

    def branch(self, name, files):
        """Put a journal branch on 'GitHub', as the dead box's last push left it."""
        work = self.tmp / ("work-" + name.replace("/", "-"))
        self._git("init", "-q", str(work))
        self._git("checkout", "-q", "--orphan", "b", cwd=work)
        for f, text in files.items():
            (work / f).write_text(text)
        self._commit(work, "box push")
        self._git("push", "-q", str(self.github), f"HEAD:refs/heads/{name}", cwd=work)

    def install(self, which, typed=None, **env):
        copy = self.tmp / f"install-{which}.sh"
        copy.write_text((DEPLOY / which / "install.sh").read_text().replace("/etc/", f"{self.etc}/"))
        return _at_terminal([BASH, str(copy)], {**self.env, **env}, typed)

    def calls(self, prefix=""):
        return [c for c in (self.log.read_text().splitlines() if self.log.exists() else []) if c.startswith(prefix)]

    def unit(self, name):
        return (self.etc / "systemd" / "system" / name).read_text().splitlines()

    def units(self):
        return sorted(p.name for p in (self.etc / "systemd" / "system").iterdir())

    def head(self, checkout):
        return self._git("-C", str(self.home / checkout), "rev-parse", "HEAD")


def test_paper_installer_on_a_rebuilt_box_restores_the_journal_before_it_enables_a_timer(tmp_path):
    m = Machine(tmp_path)
    m.branch("paper/journal", {"journal.jsonl": rows(5), "spread.json": json.dumps(SPREAD)})
    rc, out = m.install("paper", typed=b"PKPAPERKEYID0000000000000A\npaper-secret/abc+123=\n")
    assert rc == 0, out
    env = m.etc / "mandel-paper.env"
    state = m.home / "mandel-paper-state"
    assert env.read_text() == f"ALPACA_API_KEY_ID=PKPAPERKEYID0000000000000A\nALPACA_API_SECRET_KEY=paper-secret/abc+123=\nMANDEL_PAPER_STATE={state}\nMANDEL_PAPER_LEDGER=0\n"
    assert oct(env.stat().st_mode & 0o777) == "0o600" and "paper-secret" not in out and "PKPAPERKEYID" not in out
    assert "key id of 26 characters and a secret of 21 characters" in out
    assert (state / "journal.jsonl").read_text() == rows(5) and json.loads((state / "spread.json").read_text()) == SPREAD
    assert out.index("restored journal.jsonl (5 lines)") < out.index("== 5. status and account check") < out.index("== 6. systemd units")
    runs = m.calls("python -m mandel.live.runner")                # the keys and the account are exercised before any timer exists
    assert runs[:2] == ["python -m mandel.live.runner status", "python -m mandel.live.runner verify"]
    first_enable = m.log.read_text().splitlines().index("systemctl enable mandel-paper-open.timer journal=yes")
    assert m.log.read_text().splitlines().index("python -m mandel.live.runner verify") < first_enable
    timers = ("open", "options", "close", "reconcile", "journal")
    assert m.calls("systemctl enable") == [f"systemctl enable mandel-paper-{t}.timer journal=yes" for t in timers]
    assert m.calls("systemctl restart") == [f"systemctl restart mandel-paper-{t}.timer journal=yes" for t in timers]
    assert m.head("mandel-paper") == m.tip
    on = lambda name: [ln for ln in m.unit(name) if ln.startswith(("OnCalendar=", "Unit="))]  # noqa: E731
    assert on("mandel-paper-close.timer") == ["OnCalendar=Mon..Fri 12:44:00 America/New_York", "OnCalendar=Mon..Fri 15:44:00 America/New_York", "Unit=mandel-paper@close.service"]
    assert on("mandel-paper-options.timer") == ["OnCalendar=Mon..Fri 12:25:00 America/New_York", "OnCalendar=Mon..Fri 15:25:00 America/New_York", "Unit=mandel-paper@options.service"]
    assert on("mandel-paper-open.timer") == ["OnCalendar=Mon..Fri 08:30:00 America/New_York", "Unit=mandel-paper@open.service"]
    assert on("mandel-paper-journal.timer") == ["OnCalendar=Mon..Fri 17:00:00 America/New_York", "Unit=mandel-paper-journal.service"]
    assert f"ExecStart={m.home}/mandel-paper/.venv/bin/python -m mandel.live.runner %i" in m.unit("mandel-paper@.service")      # no --live
    push = next(ln for ln in m.unit("mandel-paper-journal.service") if ln.startswith("ExecStart="))[len("ExecStart="):]
    assert push == f"/bin/bash {m.home}/mandel-paper/deploy/paper/push_journal.sh {state} {m.github} {m.github}"
    assert any(c.startswith("python -m mandel.live.runner close --dry-run") for c in m.calls("python"))

    (state / "journal.jsonl").write_text(rows(6))                  # the next session, then the installed 17:00 command itself
    r = subprocess.run(push.split(), env={**m.env, "PATH": f"{m.bin}:{os.environ['PATH']}"}, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert m._git("-C", str(m.github), "show", "paper/journal:journal.jsonl") + "\n" == rows(6)

    rc, out = m.install("paper")                                   # a re-run needs no terminal and restores nothing
    assert rc == 0 and "nothing restored" in out and (state / "journal.jsonl").read_text() == rows(6)


def test_paper_installer_with_keys_alpaca_rejects_says_how_to_be_asked_again_and_keeps_the_restored_state(tmp_path):
    """The rebuild's likeliest stumble: the new key pair is pasted wrong. The installer asks for keys once, so it must say
    how to be asked again; it deletes nothing itself, and the journal it restored stays."""
    m = Machine(tmp_path)
    m.branch("paper/journal", {"journal.jsonl": rows(5)})
    rc, out = m.install("paper", typed=b"PKPAPERKEYID0000000000000A\nwrong-secret\n", PAPER_STATUS_RC="1")
    assert rc == 1 and f"sudo rm {m.etc}/mandel-paper.env and re-run" in out and "wrong-secret" not in out
    assert (m.etc / "mandel-paper.env").exists() and (m.home / "mandel-paper-state" / "journal.jsonl").read_text() == rows(5)
    assert m.units() == [] and m.calls("systemctl") == []          # no timer is left firing with keys that do not work


def test_paper_installer_refuses_a_commit_without_the_calendar_windows_and_puts_the_checkout_back(tmp_path):
    """The 12:25 and 12:44 slots on a runner without close-derived windows would trade at midday on every ordinary session."""
    m = Machine(tmp_path)
    rc, out = m.install("paper", typed=b"PKPAPERKEYID0000000000000A\npaper-secret/abc+123=\n", PIN=m.older)     # the box as it runs today
    assert rc == 0 and m.head("mandel-paper") == m.older, out
    before = (m.calls("systemctl"), m.units())
    rc, out = m.install("paper", IMPORT_RC="1")
    assert rc == 1 and "restoring the previous checkout" in out
    assert m.head("mandel-paper") == m.older and (m.calls("systemctl"), m.units()) == before


@pytest.mark.parametrize("which, failure", [("paper", {"IMPORT_RC": "1"}), ("paper", {"TEST_RC": "1"}), ("capture", {"TEST_RC": "1"})])
def test_an_installer_that_fails_on_a_checkout_it_made_itself_claims_no_restore_and_leaves_none_behind(tmp_path, which, failure):
    """On a box with no earlier checkout the failure message said 'restoring the previous checkout <branch tip>' and
    detached there: a commit that never ran on the box, and with PIN at the tip the very commit whose tests had failed.
    The checkout is moved aside instead, so nothing (a unit a person writes later, a re-run with no PIN) starts from it."""
    m = Machine(tmp_path)
    rc, out = m.install(which, PIN=m.older, **failure)
    assert rc == 1 and "restoring the previous checkout" not in out and "no earlier one to restore" in out
    assert not (m.home / f"mandel-{which}").exists() and len(list(m.home.glob(f"mandel-{which}.failed.*"))) == 1
    assert not (m.etc / f"mandel-{'paper' if which == 'paper' else 'wide'}.env").exists()
    assert m.units() == [] and m.calls("systemctl") == []


@pytest.mark.parametrize("which", ["paper", "capture"])
def test_a_checkout_path_given_with_a_trailing_slash_is_still_moved_aside(tmp_path, which):
    """DIR=~/mandel-paper/ made the set-aside name '~/mandel-paper/.failed.<time>', a path inside the checkout: the move
    failed and the checkout whose tests had just failed stayed in place."""
    m = Machine(tmp_path)
    rc, out = m.install(which, PIN=m.older, TEST_RC="1", DIR=f"{m.home}/mandel-{which}//")
    assert rc == 1 and "no earlier one to restore" in out, out
    assert not (m.home / f"mandel-{which}").exists() and len(list(m.home.glob(f"mandel-{which}.failed.*"))) == 1
    assert m.units() == [] and m.calls("systemctl") == []


def test_an_installer_whose_packages_or_tests_fail_puts_the_previous_checkout_back(tmp_path):
    """Until 2026-12-15 the capture installer had no way back: a failed test run on the box left the timers of the
    earlier install (the 15:27 options run included) on a commit whose own tests had just failed there. The paper
    installer restored only after the tests, so a failed package install left the new commit in place untested."""
    m = Machine(tmp_path)
    (m.etc / "mandel-paper.env").write_text("ALPACA_API_KEY_ID=PKPAPERKEYID0000000000000A\nALPACA_API_SECRET_KEY=paper-secret\n")
    rc, out = m.install("capture", typed=b"\n", PIN=m.older)       # the box as it runs today
    assert rc == 0 and m.head("mandel-capture") == m.older, out
    before = (m.calls("systemctl"), m.units())
    rc, out = m.install("capture", TEST_RC="1")                    # the new pin fails its tests on this box
    assert rc == 1 and "restoring the previous checkout" in out and "== 2." not in out
    assert m.head("mandel-capture") == m.older and (m.calls("systemctl"), m.units()) == before
    rc, out = m.install("capture")                                 # and passes: the box moves
    assert rc == 0 and m.head("mandel-capture") == m.tip, out
    restarted = [c for c in m.calls("systemctl restart")]
    assert len(restarted) == 14 and "mandel-wide-options.timer" in " ".join(restarted)   # both good installs restart all seven timers

    p = Machine(tmp_path / "p" if (tmp_path / "p").mkdir() is None else tmp_path)
    _stub(p.bin, "venv-pip", 'echo "pip $*" >> "$CALLS"; exit 1')  # PyPI cannot be reached
    rc, out = p.install("paper", PIN=p.older)                      # a box with no checkout yet: nothing to restore, none left behind
    assert rc == 1 and "no earlier one to restore" in out and not (p.home / "mandel-paper").exists()
    assert not (p.etc / "mandel-paper.env").exists() and p.calls("systemctl") == []


def test_the_capture_installer_runs_its_tests_from_the_checkout(tmp_path):
    """It ran them by absolute path from wherever the user stood. Standing in an older checkout (the paper runner's,
    before it was re-pinned) python put that copy of the package first: the new commit's tests ran against the old code,
    failed, and the installer rolled back a commit that was fine."""
    m = Machine(tmp_path)
    (m.etc / "mandel-paper.env").write_text("ALPACA_API_KEY_ID=PKPAPERKEYID0000000000000A\nALPACA_API_SECRET_KEY=paper-secret\n")
    rc, out = m.install("capture", typed=b"\n")
    assert rc == 0, out
    assert m.calls("tests in ") == [f"tests in {m.home}/mandel-capture with the running checkout at "]
    tests = [c for c in m.calls("python -m pytest")]
    assert len(tests) == 1 and str(m.home) not in tests[0]         # relative paths, from the checkout
    text = (DEPLOY / "capture" / "install.sh").read_text()
    assert text.index('&& cd "$DIR"') < text.index("-m pytest") < text.index("-m mandel --help")


def test_live_installer_installs_unarmed_with_the_retry_and_early_close_slots(tmp_path):
    m = Machine(tmp_path)
    rc, out = m.install("live", typed=LIVE_KEYS)
    assert rc == 0, out
    env = (m.etc / "mandel-live.env").read_text()
    assert env.startswith("ALPACA_API_KEY_ID=AKLIVEKEYID00000000000000AA\nALPACA_API_SECRET_KEY=live-secret/abc+123=\n")
    assert "MANDEL_ALPACA_LIVE" not in env and "MANDEL_LIVE_SHARES=1\n" in env and "MANDEL_LIVE_MAX_LOSS_USD=40\n" in env
    assert "live-secret" not in out and "AKLIVEKEYID" not in out
    assert "NOT ARMED" in out and f"echo MANDEL_ALPACA_LIVE=I-UNDERSTAND | sudo tee -a {m.etc}/mandel-live.env" in out
    assert "sudo bash -c 'f=" in out and "-H @-" in out and "starting empty" in out       # the key check; no live/journal yet
    on = lambda name: [ln for ln in m.unit(name) if ln.startswith(("OnCalendar=", "Unit="))]  # noqa: E731
    assert on("mandel-live-open.timer") == [f"OnCalendar=Mon..Fri {t}:00 America/New_York" for t in ("08:30", "08:50", "09:10")] + ["Unit=mandel-live@open.service"]
    assert on("mandel-live-close.timer") == [f"OnCalendar=Mon..Fri {t}:00 America/New_York" for t in ("12:40", "12:45", "15:40", "15:45")] + ["Unit=mandel-live@close.service"]
    assert on("mandel-live-reconcile.timer") == ["OnCalendar=Mon..Fri 16:20:00 America/New_York", "Unit=mandel-live@reconcile.service"]
    assert on("mandel-live-journal.timer") == ["OnCalendar=Mon..Fri 17:00:00 America/New_York", "Unit=mandel-live-journal.service"]
    assert f"ExecStart={m.home}/mandel-live/.venv/bin/python -m mandel.live.runner %i --live" in m.unit("mandel-live@.service")
    assert f"EnvironmentFile={m.etc}/mandel-live.env" in m.unit("mandel-live@.service")
    for verb in ("enable", "restart"):
        assert [c.split(" journal=")[0] for c in m.calls(f"systemctl {verb}")] == [f"systemctl {verb} mandel-live-{t}.timer" for t in ("open", "close", "reconcile", "journal")]
    runs = [c for c in m.calls("python -m mandel.live.runner")]
    assert runs == ["python -m mandel.live.runner status --live", "python -m mandel.live.runner verify --live",
                    "python -m mandel.live.runner open --live --dry-run",
                    "python -m mandel.live.runner close --live --dry-run"]         # nothing but reads and dry runs


@pytest.mark.parametrize("status, kept", [(REFUSED, False), (BLIP, True)])
def test_live_installer_on_a_failed_status_read_writes_no_unit_and_deletes_only_refused_keys(tmp_path, status, kept):
    m = Machine(tmp_path)
    rc, out = m.install("live", typed=LIVE_KEYS, STATUS_TEXT=status, STATUS_RC="1")
    assert rc == 1 and status.splitlines()[-1] in out              # the real error is shown, whichever it is
    assert (m.etc / "mandel-live.env").exists() is kept
    assert ("KEPT" in out) is kept and ("refused these keys" in out) is not kept
    assert m.units() == [] and m.calls("systemctl") == [] and "live-secret" not in out


def test_live_installer_never_deletes_or_rewrites_an_armed_key_file(tmp_path):
    """The armed box being moved to a new commit. Before 2026-12-10 a failed status read here deleted the keys and the
    switch, and left the timers enabled with nothing to run."""
    m = Machine(tmp_path)
    env = m.etc / "mandel-live.env"
    env.write_text(ARMED_ENV)
    rc, out = m.install("live", PIN="")                            # no PIN named: an armed install does not follow the branch
    assert rc == 1 and "this install is ARMED" in out and not (m.home / "mandel-live").exists()
    for status in (BLIP, REFUSED):                                 # even a 401: the file is not this run's to delete
        rc, out = m.install("live", STATUS_TEXT=status, STATUS_RC="1")
        assert rc == 1 and "KEPT" in out and env.read_text() == ARMED_ENV and m.units() == []
    rc, out = m.install("live")
    assert rc == 0, out
    assert env.read_text() == ARMED_ENV and "and ARMED: the switch is already in" in out and "NOT ARMED" not in out
    assert m.head("mandel-live") == m.tip and len(m.calls("systemctl enable")) == 4

    env.write_text("ALPACA_API_KEY_ID=\nMANDEL_ALPACA_LIVE=I-UNDERSTAND\n")     # a damaged file that still holds the switch
    rc, out = m.install("live")
    assert rc == 1 and "never deleted by this installer" in out and env.read_text().endswith("MANDEL_ALPACA_LIVE=I-UNDERSTAND\n")


def test_live_installer_refuses_paper_keys_and_a_commit_without_the_calendar_windows(tmp_path):
    m = Machine(tmp_path)
    rc, out = m.install("live", typed=b"PKPAPERKEYID0000000000000A\nsome-secret\n")
    assert rc == 1 and "PK... is a PAPER key id" in out and not (m.etc / "mandel-live.env").exists() and m.units() == []
    rc, out = m.install("live", PIN=m.older, IMPORT_RC="1")
    assert rc == 1 and "the running checkout stays at" in out and m.head("mandel-live") == m.tip
    assert not (m.etc / "mandel-live.env").exists() and m.units() == [] and m.calls("systemctl") == []
    assert not (m.home / "mandel-live.next").exists()              # the side checkout it was tested in is gone


def test_capture_installer_on_a_rebuilt_box_restores_its_records_and_the_held_spreads_before_any_timer(tmp_path):
    m = Machine(tmp_path)
    gld, wide = _wide_rows()
    m.branch("capture/status", {"shadow.jsonl": rows(4), "daily.jsonl": rows(2), "status.json": "{}", "wide-journal.jsonl": wide})
    (m.etc / "mandel-paper.env").write_text("ALPACA_API_KEY_ID=PKPAPERKEYID0000000000000A\nALPACA_API_SECRET_KEY=paper-secret\n")
    rc, out = m.install("capture", typed=b"\n")                    # Enter: reuse the paper runner's keys
    assert rc == 0, out
    data = m.home / "mandel-capture-data"
    assert (m.etc / "mandel-wide.env").read_text() == "REUSE_PAPER_KEYS=1\n" and "paper-secret" not in out
    assert (data / "capture" / "shadow.jsonl").read_text() == rows(4) and (data / "wide" / "journal.jsonl").read_text() == wide
    assert json.loads((data / "wide" / "spread-GLD.json").read_text()) == gld and (data / "archive" / "INDEX.json").exists()
    assert out.index("rebuilt spread-GLD.json") < out.index("== 4. status and account check") < out.index("== 5. systemd units")
    log = m.log.read_text().splitlines()
    assert log.index("python -m mandel.live.wide status") < log.index("python -m mandel.live.wide verify") < min(
        i for i, c in enumerate(log) if c.startswith("systemctl enable"))
    enabled = m.calls("systemctl enable")
    assert len(enabled) == 7 and all(c.endswith("journal=yes") for c in enabled)
    on = lambda name: [ln for ln in m.unit(name) if ln.startswith("OnCalendar=")]  # noqa: E731
    assert on("mandel-wide-close.timer") == ["OnCalendar=Mon..Fri 12:46:00 America/New_York", "OnCalendar=Mon..Fri 15:46:00 America/New_York"]
    assert on("mandel-wide-options.timer") == ["OnCalendar=Mon..Fri 12:27:00 America/New_York", "OnCalendar=Mon..Fri 15:27:00 America/New_York"]
    assert not any("--live" in ln for name in m.units() for ln in m.unit(name))
    assert f"ExecStart=/bin/bash {m.home}/mandel-capture/deploy/capture/push_status.sh {data} {m.github} {m.github}" in m.unit("mandel-capture-push.service")


# ---------------------------------------------------------------------------------------------- bootstrap --

class Fresh:
    """A fresh box for deploy/bootstrap.sh: PATH holds ONLY the tools the script may use plus stubs for everything that
    would touch the system (apt-get, timedatectl, ssh-keygen, ssh, systemctl, sudo), each of which logs its call. The
    repository is a local one whose installers are stubs that record that they ran, and with which PIN."""

    def __init__(self, tmp_path, synced="yes"):
        self.tmp, self.home, self.bin = tmp_path, tmp_path / "home", tmp_path / "bin"
        self.home.mkdir()
        _tool_dir(self.bin)
        self.log = tmp_path / "calls.log"
        self.stub("apt-get", 'echo "apt-get $*" >> "$CALLS"')
        self.stub("sudo", 'echo "sudo $*" >> "$CALLS"\nexec "$@"')
        self.stub("systemctl", 'echo "systemctl $*" >> "$CALLS"\necho "NEXT LEFT LAST PASSED UNIT ACTIVATES"')
        self.stub("ssh", 'echo "ssh $*" >> "$CALLS"\nexit 255')
        self.stub("python3", f'exec "{sys.executable}" "$@"')        # the box's python3: this one, 3.12 or later
        self.stub("timedatectl", 'echo "timedatectl $*" >> "$CALLS"\ncase "$1" in show) echo "%s";; esac' % synced)
        self.stub("ssh-keygen", r'''echo "ssh-keygen $*" >> "$CALLS"
f=""; mode=make; host=""
while [ $# -gt 0 ]; do case "$1" in -f) f=$2; shift;; -F) mode=find; host=$2; shift;; -y) mode=pub;; -t|-N|-C) shift;; esac; shift; done
case $mode in
  find) grep -q "^$host " "$f" 2>/dev/null ;;
  pub) echo "ssh-ed25519 AAAAFAKEPUBLICHALF mandel box" ;;
  make) echo "%s" > "$f"; echo "ssh-ed25519 AAAAFAKEPUBLICHALF mandel box" > "$f.pub" ;;
esac''' % PRIVATE)
        self.env = {"PATH": str(self.bin), "HOME": str(self.home), "LC_ALL": "C", "CALLS": str(self.log), "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_CONFIG_SYSTEM": os.devnull, "CLOCK_WAIT_S": "0", "BRANCH": "main",
                    "GIT_ALLOW_PROTOCOL": "file"}          # git itself refuses anything but a local path: no network, whatever the script does
        src = tmp_path / "source"
        self._git("init", "-q", "-b", "main", str(src))
        for name in ("paper", "capture", "live"):
            (src / "deploy" / name).mkdir(parents=True)
            (src / "deploy" / name / "install.sh").write_text(f'echo "{name} PIN=$PIN BRANCH=$BRANCH stdin=$(cat | wc -c)" >> "$HOME/installers.log"\n')
        (src / "deploy" / "seed_state.sh").write_text("exit 0\n")
        (src / "deploy" / "journal_lib.sh").write_text("\n")
        self._git("add", "-A", cwd=src)
        self._git("commit", "-q", "-m", "the commit to pin", cwd=src)
        self.pin = self._git("rev-parse", "HEAD", cwd=src)
        self.github = tmp_path / "github.git"                      # what SSH_REPO points at: the push side
        self._git("init", "-q", "--bare", str(self.github))
        self.env.update(REPO=str(src), SSH_REPO=str(self.github), PIN=self.pin[:12])

    def stub(self, name, body):
        _stub(self.bin, name, body)

    def _git(self, *args, cwd=None):
        env = {"PATH": os.environ["PATH"], "HOME": str(self.home), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost", *args], cwd=cwd, env=env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def run(self, typed=None, **env):
        """Run the script the way the user does, 'curl ... | bash': the script arrives on stdin. ``typed`` is what the
        user types at the terminal (/dev/tty); None means there is no terminal at all."""
        env = {k: v for k, v in {**self.env, **env}.items() if v is not None}
        return _at_terminal([BASH], env, typed, script=(DEPLOY / "bootstrap.sh").read_bytes())

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def installers(self):
        f = self.home / "installers.log"
        return f.read_text().splitlines() if f.exists() else []


def test_bootstrap_refuses_without_a_pin_and_touches_nothing(tmp_path):
    f = Fresh(tmp_path)
    for pin in (None, "", "claude/mandel-genesis", "HEAD"):
        rc, out = f.run(PIN=pin)
        assert rc == 2 and "PIN=<commit> is required" in out
    assert f.calls() == [] and list(f.home.iterdir()) == []


def test_bootstrap_stops_when_the_clock_is_not_synchronised(tmp_path):
    f = Fresh(tmp_path, synced="no")
    rc, out = f.run()
    assert rc == 1 and "clock is not synchronised" in out
    assert any(c.startswith("timedatectl set-ntp true") for c in f.calls())    # it tried to turn NTP on first
    assert not (f.home / ".ssh").exists() and f.installers() == []


def test_bootstrap_refuses_a_commit_that_is_not_in_the_repository(tmp_path):
    f = Fresh(tmp_path)
    rc, out = f.run(PIN="0123456789abcdef")
    assert rc == 1 and "is not on branch main" in out and f.installers() == [] and not (f.home / ".ssh" / "mandel_journal").exists()


def test_bootstrap_under_curl_pipe_bash_makes_the_key_waits_for_enter_and_runs_the_two_installers_at_pin(tmp_path):
    f = Fresh(tmp_path)
    rc, out = f.run(typed=b"\n")
    assert rc == 0, out
    key = f.home / ".ssh" / "mandel_journal"
    assert key.read_text().strip() == PRIVATE and oct(key.stat().st_mode & 0o777) == "0o600"
    assert PRIVATE not in out                                      # the private half is never printed
    assert "ssh-ed25519 AAAAFAKEPUBLICHALF" in out                 # the public half is, with the page it goes on
    assert "https://github.com/pointlessbassmusic-byte/polymarket-arbitrage/settings/keys" in out and "Allow write access" in out
    assert out.index("Press Enter when the key is added") < out.index("proved: this key can push")
    assert f.installers() == [f"paper PIN={f.pin} BRANCH=main stdin=0", f"capture PIN={f.pin} BRANCH=main stdin=0"]   # never the live one
    assert "github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl" in (f.home / ".ssh" / "known_hosts").read_text()
    calls = f.calls()
    assert any(c.startswith("apt-get install") and all(p in c for p in ("git", "curl", "python3-venv", "tzdata")) for c in calls)
    assert any(c.startswith("ssh-keygen") and "-t ed25519" in c and "-N " in c for c in calls)
    assert any(c.startswith("systemctl list-timers") for c in calls) and not any(c.startswith("ssh ") for c in calls)
    assert "deploy/live/install.sh" in out and "on purpose" in out   # named as the next, separate, step
    assert subprocess.run(["git", "-C", str(f.github), "for-each-ref"], capture_output=True, text=True).stdout == ""   # the proof wrote nothing

    rc, out = f.run()                                              # a re-run, with no terminal: the key exists and works
    assert rc == 0, out
    assert "exists: kept" in out and "Press Enter" not in out and key.read_text().strip() == PRIVATE
    assert len([c for c in f.calls() if c.startswith("ssh-keygen") and "-t ed25519" in c]) == 1
    assert len(f.installers()) == 4
    assert (f.home / ".ssh" / "known_hosts").read_text().count("github.com ssh-ed25519") == 1


def test_bootstrap_waits_for_apt_and_gives_the_account_override_to_one_installer_only(tmp_path):
    """A new box runs its own apt job in its first minutes, and 'apt-get update' stopped the rebuild at a lock error.
    And one ACCEPT_ACCOUNT_MISMATCH=1 typed for the paper installer's check reached the capture installer too."""
    f = Fresh(tmp_path)
    src = tmp_path / "source"
    for name in ("paper", "capture"):
        (src / "deploy" / name / "install.sh").write_text(f'echo "{name} accept=[${{ACCEPT_ACCOUNT_MISMATCH:-}}]" >> "$HOME/installers.log"\n'
                                                          f'echo "{name} hint=[${{ACCEPT_HINT:-}}]" >> "$HOME/hints.log"\n')
    f._git("add", "-A", cwd=src)
    f._git("commit", "-q", "-m", "installers that say what they were given", cwd=src)
    pin = f._git("rev-parse", "HEAD", cwd=src)[:12]
    f.stub("apt-get", 'echo "apt-get $*" >> "$CALLS"\nif [ "$1" = update ] && [ "$(grep -c "^apt-get update" "$CALLS")" -lt 3 ]; then '
                      'echo "E: Could not get lock /var/lib/apt/lists/lock" >&2; exit 100; fi')
    (f.bin / "sleep").unlink()                                     # a link to the real tool: replaced, never written through
    f.stub("sleep", 'echo "sleep $*" >> "$CALLS"')
    rc, out = f.run(typed=b"\n", PIN=pin, ACCEPT_ACCOUNT_MISMATCH="1")
    assert rc == 0, out
    assert out.count("apt-get update did not finish") == 2 and f.calls().count("sleep 20") == 2
    assert f.installers() == ["paper accept=[]", "capture accept=[]"] and "is not passed on by the bootstrap" in out
    # each installer is told the name of ITS switch, so its stop message names the one the bootstrap passes on
    assert (f.home / "hints.log").read_text().splitlines() == ["paper hint=[ACCEPT_PAPER_ACCOUNT_MISMATCH]", "capture hint=[ACCEPT_WIDE_ACCOUNT_MISMATCH]"]
    rc, out = f.run(PIN=pin, ACCEPT_WIDE_ACCOUNT_MISMATCH="1")
    assert rc == 0 and f.installers()[2:] == ["paper accept=[]", "capture accept=[1]"] and "is not passed on" not in out
    rc, out = f.run(PIN=pin, ACCEPT_PAPER_ACCOUNT_MISMATCH="1")
    assert rc == 0 and f.installers()[4:] == ["paper accept=[1]", "capture accept=[]"]
    f.stub("apt-get", 'echo "apt-get $*" >> "$CALLS"\n[ "$1" != update ] || exit 100')
    rc, out = f.run(PIN=pin)                                       # apt never frees up: it stops, having installed nothing
    assert rc == 1 and "failed six times" in out and len(f.installers()) == 6


def test_bootstrap_does_not_go_on_while_the_key_cannot_push(tmp_path):
    f = Fresh(tmp_path)
    rc, out = f.run(typed=b"\n\x04", SSH_REPO=str(tmp_path / "no-such-repository.git"))   # Enter, then the terminal goes away
    assert rc == 1, out
    assert "the key cannot push" in out and "What git said" in out and "no-such-repository.git" in out
    assert out.count("Press Enter when the key is added") == 2 and "stopping: no terminal to wait on" in out
    assert f.installers() == [] and PRIVATE not in out
    rc, out = f.run(SSH_REPO=str(tmp_path / "no-such-repository.git"))         # and with no terminal at all it stops, it does not spin
    assert rc == 1 and "stopping: no terminal to wait on" in out and f.installers() == []


# ================================================================== the review of 2026-12-10, second pass ==

# ----------------------------------------------------------------------------- seeding: HALT, order, rebuild --

def test_seed_restores_a_halt_onto_a_live_box_whose_journal_is_not_ahead_of_the_branch(box):
    """A live box restored from a disk image older than a HALT: the journal exists but is short, there is no HALT file,
    and the branch holds both. The seed stopped at 'nothing restored' before it had read the branch."""
    box.commit("live/journal", {"journal.jsonl": rows(5), "HALT": "marked -41.20 < -40.00 at 2026-12-15\n"})
    old_image = box.home / "old-image"
    old_image.mkdir()
    (old_image / "journal.jsonl").write_text(rows(3))
    r = _seed(box, "live", old_image)
    assert r.returncode == 0, r.stderr
    assert (old_image / "HALT").read_text().startswith("marked -41.20") and "HALT restored from the branch" in r.stdout
    assert (old_image / "journal.jsonl").read_text() == rows(3) and "nothing restored" in r.stdout      # the journal is never overwritten
    assert "WARNING: kept local" in r.stdout and "the branch's copy has 5" in r.stdout
    same = box.home / "same"                                       # as long as the branch: no run since the last push
    same.mkdir()
    (same / "journal.jsonl").write_text(rows(5))
    r = _seed(box, "live", same)
    assert r.returncode == 0 and (same / "HALT").exists() and "WARNING" not in r.stdout
    ahead = box.home / "ahead"                                     # the box has run since its last push: a HALT missing here was lifted
    ahead.mkdir()
    (ahead / "journal.jsonl").write_text(rows(6))
    r = _seed(box, "live", ahead)
    assert r.returncode == 0 and not (ahead / "HALT").exists() and "HALT restored" not in r.stdout
    own = box.home / "own"                                         # a HALT that is there is the box's own: never replaced
    own.mkdir()
    (own / "journal.jsonl").write_text(rows(3))
    (own / "HALT").write_text("the box's own halt\n")
    assert _seed(box, "live", own).returncode == 0 and (own / "HALT").read_text() == "the box's own halt\n"
    # a branch that cannot be read is not a branch without a HALT: real money stops, the paper kind has nothing to compare
    r = box.run("seed_state.sh", "live", old_image, box.tmp / "unreachable.git", box.tmp / "unreachable.git")
    assert r.returncode == 1 and "could be missing a HALT" in r.stderr
    paper = box.home / "paper"
    paper.mkdir()
    (paper / "journal.jsonl").write_text(rows(3))
    assert box.run("seed_state.sh", "paper", paper, box.tmp / "unreachable.git", box.tmp / "unreachable.git").returncode == 0


def test_a_live_box_with_a_journal_and_no_branch_yet_is_left_alone(box):
    root = box.home / "state"
    root.mkdir()
    (root / "journal.jsonl").write_text(rows(2))
    r = _seed(box, "live", root)
    assert r.returncode == 0 and "nothing to compare with" in r.stdout and sorted(p.name for p in root.iterdir()) == ["journal.jsonl"]


def test_seed_restores_the_journal_last_so_an_interrupted_seed_is_done_again(box, tmp_path):
    """The journal's presence is what says 'already seeded'. It used to be copied first: a seed that stopped after it
    left a box with the journal and without the spread state or the HALT, and the re-run said 'nothing restored'."""
    gld, wide = _wide_rows()
    box.commit("capture/status", {"shadow.jsonl": rows(4), "daily.jsonl": rows(2), "weekly.jsonl": rows(1), "calibration.jsonl": rows(3),
                                  "scores.json": "{}", "wide-journal.jsonl": wide})
    root = box.home / "data"
    broken = tmp_path / "broken-bin"                               # the rebuild step dies (here: no working python3)
    broken.mkdir()
    _stub(broken, "python3", "exit 1")
    r = box.run("seed_state.sh", "capture", root, box.origin, box.origin, PATH=f"{broken}:{os.environ['PATH']}")
    assert r.returncode != 0
    assert not (root / "wide" / "journal.jsonl").exists() and not list((root / "wide").glob("spread*.json"))
    r = _seed(box, "capture", root)                                # the re-run does the whole widened set
    assert r.returncode == 0, r.stderr
    assert (root / "wide" / "journal.jsonl").read_text() == wide and json.loads((root / "wide" / "spread-GLD.json").read_text()) == gld
    assert not [p.name for p in root.rglob(".seeding*")] and not list(root.rglob("*.tmp"))
    # the paper and live sets: what the journal vouches for is in place before the journal is
    box.commit("paper/journal", {"journal.jsonl": rows(5), "spread.json": json.dumps(SPREAD)})
    half = box.home / "half"                                       # an interrupted seed: the spread state landed, the journal did not
    half.mkdir()
    (half / "spread.json").write_text(json.dumps(SPREAD))
    r = _seed(box, "paper", half)
    assert r.returncode == 0 and (half / "journal.jsonl").read_text() == rows(5) and "kept local spread.json" in r.stdout
    text = (DEPLOY / "seed_state.sh").read_text()
    paper_live = text[text.index("  paper|live)"):text.index("  capture)")]
    assert paper_live.index('restore "$J/HALT" "$ROOT/HALT"') < paper_live.index('restore "$J/journal.jsonl" "$ROOT/journal.jsonl"')
    assert paper_live.index('for f in "$J"/spread*.json') < paper_live.index('restore "$J/journal.jsonl" "$ROOT/journal.jsonl"')


def _real_wide_rows():
    """The widened journal's spread history as the box left it on 2026-11-16 (mandel/state/linode/capture_status), reduced
    to the rows that decide what is open: three spreads were in the account, and the old rebuild named one of them."""
    def st(short, long_, credit, opened, expiry="2026-12-18"):
        return {"expiry": expiry, "short": short, "long": long_, "credit": credit, "opened": opened}
    uso = st("USO261120P00152000", "USO261120P00150000", 0.54, "2026-10-20", "2026-11-20")
    gld340, gld335 = st("GLD261218P00340000", "GLD261218P00335000", 0.84, "2026-11-03"), st("GLD261218P00335000", "GLD261218P00330000", 0.8, "2026-11-12")
    tlt = st("TLT261218P00077000", "TLT261218P00075000", 0.07, "2026-11-04")
    reject = {"kind": "order.rejected", "dry_run": False, "error": 'POST https://paper-api.alpaca.markets/v2/orders -> 422: {"message":"position intent mismatch"}'}

    def check(u, day, state, exit_=None):
        return {"kind": "spread.check", "dry_run": False, "underlying": u, "day": day, "state": state, "exit": exit_}

    def closing(u, day, status):
        return [{"kind": "order.sent", "dry_run": False, "order": {"client_order_id": f"w-{u}-close-{day}"}, "status": "pending_new"},
                {"kind": "order.fill", "dry_run": False, "client_order_id": f"w-{u}-close-{day}", "status": status, "filled_qty": "0"}]
    out = (_open_rows("USO", "2026-10-20", uso, "filled") + [check("USO", "2026-10-29", uso), check("USO", "2026-10-30", uso, "21 days to expiry <= 21")]
           + closing("USO", "2026-10-30", "expired")                               # the state was set aside as closed; the spread stayed
           + _open_rows("GLD", "2026-11-03", gld340, "filled") + _open_rows("TLT", "2026-11-03", {**tlt, "opened": "2026-11-03"}, "expired")
           + _open_rows("USO", "2026-11-03", st("USO261218P00150000", "USO261218P00148000", 0.5, "2026-11-03"), "expired")
           + [check("GLD", "2026-11-04", gld340), {"kind": "spread.unfilled", "dry_run": False, "underlying": "TLT", "day": "2026-11-04", "state": {**tlt, "opened": "2026-11-03"}}]
           + _open_rows("TLT", "2026-11-04", tlt, "filled")
           + [check("GLD", "2026-11-05", gld340, "buy-back mid 0.41 <= 50% of the credit 0.84")] + closing("GLD", "2026-11-05", "expired")
           + [{"kind": "spread.plan", "dry_run": False, "underlying": "GLD", "day": "2026-11-12", "reason": "open", "plan": {"expiry": "2026-12-18", "credit_mid": 0.8}},
              {**reject, "order": {"client_order_id": "w-GLD-open-2026-11-12", "legs": [{"symbol": gld335["short"]}, {"symbol": gld335["long"]}]}},
              check("GLD", "2026-11-13", gld335), check("TLT", "2026-11-13", tlt),             # written because the account was LONG the 335 put
              check("GLD", "2026-11-16", gld335), check("TLT", "2026-11-16", tlt)]
           + _open_rows("USO", "2026-11-16", st("USO261218P00138000", "USO261218P00136000", 0.3, "2026-11-16"), "expired"))
    return {"GLD": gld340, "TLT": tlt, "USO": uso}, "".join(json.dumps(r) + "\n" for r in out)


def test_seed_rebuilds_the_spreads_the_account_holds_not_the_one_the_last_check_row_names(box):
    """On the real journal the rebuild wrote GLD 335/330, opened 2026-11-12: a spread whose opening order was REJECTED.
    After the 12-18 expiry the runner would have journaled it 'spread.gone' in T-568's forward record. The spreads really
    in the account (GLD 340/335, and USO 152/150 until it expired on 11-20) were in no state file at all."""
    held, wide = _real_wide_rows()
    box.commit("capture/status", {"shadow.jsonl": rows(4), "wide-journal.jsonl": wide})
    root = box.home / "data"
    r = _seed(box, "capture", root)
    assert r.returncode == 0, r.stderr
    got = {u: json.loads((root / "wide" / f"spread-{u}.json").read_text()) for u in ("GLD", "TLT", "USO")}
    assert got["GLD"] == {**held["GLD"], "closing": ["w-GLD-close-2026-11-05"]}      # the 340/335 spread, never the rejected 335/330
    assert got["TLT"] == held["TLT"]
    assert got["USO"] == {**held["USO"], "closing": ["w-USO-close-2026-10-30"]}      # expired 11-20: the first run journals what the broker recorded
    assert "GLD261218P00330000" not in r.stdout and "opened 2026-11-03" in r.stdout and "expiry 2026-11-20" in r.stdout
    # and the runner, on those states, with the legs gone after the expiry: 'gone' by the journal's own fill, with the closing order asked about
    for u in ("GLD", "USO"):
        assert A.spread_opening([json.loads(x) for x in wide.splitlines()], got[u], f"w-{u}-open-{got[u]['opened']}") == ("held", "order.fill")
        assert A.spread_closing([json.loads(x) for x in wide.splitlines()], got[u]) is None


def test_seed_rebuilds_nothing_for_an_underlying_with_no_filled_and_unclosed_opening_order(box):
    gld = {"expiry": "2026-12-18", "short": "GLD261218P00340000", "long": "GLD261218P00335000", "credit": 0.84, "opened": "2026-11-03"}
    closed = _open_rows("GLD", "2026-11-03", gld, "filled") + [
        {"kind": "order.sent", "dry_run": False, "order": {"client_order_id": "w-GLD-close-2026-11-05"}, "status": "pending_new"},
        {"kind": "order.fill", "dry_run": False, "client_order_id": "w-GLD-close-2026-11-05", "status": "filled", "filled_qty": "1"}]
    gone = _open_rows("TLT", "2026-11-04", {**gld, "short": "TLT261218P00077000", "long": "TLT261218P00075000", "opened": "2026-11-04"}, "filled") + [
        {"kind": "spread.gone", "dry_run": False, "underlying": "TLT", "day": "2026-12-21", "state": {"short": "TLT261218P00077000", "opened": "2026-11-04"}}]
    never = [{"kind": "spread.plan", "dry_run": False, "underlying": "USO", "day": "2026-11-16", "reason": "no monthly expiry 30-45 days out", "plan": None}]
    box.commit("capture/status", {"shadow.jsonl": rows(1), "wide-journal.jsonl": "".join(json.dumps(r) + "\n" for r in closed + gone + never)})
    root = box.home / "data"
    r = _seed(box, "capture", root)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in (root / "wide").iterdir()) == ["journal.jsonl"]
    for u in ("GLD", "TLT", "USO"):
        assert f"{u}: no spread state rebuilt" in r.stdout and f"check the account for an open {u} spread" in r.stdout


# -------------------------------------------------------------- the live installer: armed, and moving its code --

ODD_SWITCH_LINES = {"a trailing space": "MANDEL_ALPACA_LIVE=I-UNDERSTAND \n", "quotes": 'MANDEL_ALPACA_LIVE="I-UNDERSTAND"\n',
                    "CRLF": "MANDEL_ALPACA_LIVE=I-UNDERSTAND\r\n", "a comment": "# MANDEL_ALPACA_LIVE=I-UNDERSTAND\n"}


@pytest.mark.parametrize("how", list(ODD_SWITCH_LINES))
def test_live_installer_treats_any_mention_of_the_switch_as_armed(tmp_path, how):
    """systemd's EnvironmentFile strips a trailing space, quotes and a CR, so a switch line typed that way arms the units.
    The installer matched one exact line: it moved the armed box to the branch tip without a PIN and printed NOT ARMED."""
    m = Machine(tmp_path)
    rc, out = m.install("live", typed=LIVE_KEYS, PIN=m.older)
    assert rc == 0 and m.head("mandel-live") == m.older, out
    env = m.etc / "mandel-live.env"
    env.write_bytes(env.read_bytes() + ODD_SWITCH_LINES[how].encode())
    rc, out = m.install("live", PIN="")
    assert rc == 1 and "this install is ARMED" in out and m.head("mandel-live") == m.older       # no PIN: the code does not move
    rc, out = m.install("live")                                    # with a PIN it moves, and the closing message does not say NOT ARMED
    assert rc == 0 and m.head("mandel-live") == m.tip, out
    assert "NOT ARMED" not in out and "TREAT IT AS ARMED" in out and f"sudo grep -n MANDEL_ALPACA_LIVE {env}" in out


def test_live_installer_without_a_pin_does_not_move_an_armed_box_when_sudo_fails(tmp_path):
    """The armed check ran 'sudo grep': a sudo that failed (a mistyped password) read as 'not armed', the checkout moved
    to the branch tip with plain git, and the script then died at its next sudo and left it there."""
    m = Machine(tmp_path)
    rc, out = m.install("live", typed=LIVE_KEYS, PIN=m.older)
    assert rc == 0, out
    (m.etc / "mandel-live.env").write_text(ARMED_ENV)
    _stub(m.bin, "sudo", 'echo "sudo: 3 incorrect password attempts" >&2\nexit 1')
    rc, out = m.install("live", PIN="")
    assert rc == 1 and "this install is ARMED" in out and m.head("mandel-live") == m.older


def test_live_installer_tests_a_new_commit_beside_the_running_checkout_and_moves_only_when_it_passes(tmp_path):
    """On an armed box the timers keep firing during a re-run. The checkout they run from used to move to the new commit
    before pip and pytest ran, so a slot in those minutes placed a real order with untested code; the rollback came after."""
    m = Machine(tmp_path)
    rc, out = m.install("live", typed=LIVE_KEYS, PIN=m.older)
    assert rc == 0, out
    (m.etc / "mandel-live.env").write_text(ARMED_ENV)
    m.log.unlink()
    rc, out = m.install("live", TEST_RC="1")                       # PIN = the tip, and its tests fail
    assert rc == 1 and "the running checkout stays at" in out and m.head("mandel-live") == m.older
    assert m.calls("tests in ") == [f"tests in {m.home}/mandel-live.next with the running checkout at {m.older}"]
    assert not (m.home / "mandel-live.next").exists() and m.calls("systemctl") == []
    assert (m.etc / "mandel-live.env").read_text() == ARMED_ENV
    m.log.unlink()
    rc, out = m.install("live")                                    # the tests pass: only now does the running checkout move
    assert rc == 0 and m.head("mandel-live") == m.tip, out
    assert m.calls("tests in ") == [f"tests in {m.home}/mandel-live.next with the running checkout at {m.older}"]
    assert not (m.home / "mandel-live.next").exists() and "tested beside the running checkout before it moved" in out
    rc, out = m.install("live", PIN="0123456789abcdef0123")        # a commit that is not there changes nothing
    assert rc == 1 and "is not a commit" in out and m.head("mandel-live") == m.tip


# ------------------------------------------------------------ the account against the restored state, at install --

PAPER_KEYS = b"PKPAPERKEYID0000000000000A\npaper-secret/abc+123=\n"


@pytest.mark.parametrize("which, typed", [("paper", PAPER_KEYS), ("live", LIVE_KEYS), ("capture", b"\n")])
def test_installers_stop_before_any_timer_when_the_account_does_not_hold_the_restored_state(tmp_path, which, typed):
    """A rebuild: the state is restored, then new key pairs are typed at two prompts minutes apart. Keys of the other
    paper account pass a status read; with the timers already enabled the runner then journaled the restored spread as
    gone and planned a new one in the wrong account, for good."""
    m = Machine(tmp_path)
    if which == "capture":
        (m.etc / "mandel-paper.env").write_text("ALPACA_API_KEY_ID=PKPAPERKEYID0000000000000A\nALPACA_API_SECRET_KEY=paper-secret\n")
    said = "the account these keys open does NOT hold what the state says"
    rc, out = m.install(which, typed=typed, ACCOUNT_CHECK_RC="3", ACCOUNT_CHECK_TEXT=said)
    assert rc == 1 and said in out and "stopping before any unit or timer is written" in out and "ACCEPT_ACCOUNT_MISMATCH=1" in out
    assert m.units() == [] and m.calls("systemctl") == []
    rc, out = m.install(which, ACCOUNT_CHECK_RC="1", ACCEPT_ACCOUNT_MISMATCH="1")     # the check could not ask: nothing to accept
    assert rc == 1 and m.units() == [] and m.calls("systemctl") == []
    if which != "live":
        # exit 1 is not a mismatch: the switch cannot pass a check that was never made, so it is not offered
        assert "could not be made" in out and "No switch skips this check" in out and "ACCEPT_ACCOUNT_MISMATCH=1" not in out
        rc, out = m.install(which, ACCOUNT_CHECK_RC="3", ACCEPT_HINT="ACCEPT_WIDE_ACCOUNT_MISMATCH")   # under the bootstrap
        assert rc == 1 and "ACCEPT_WIDE_ACCOUNT_MISMATCH=1" in out and " ACCEPT_ACCOUNT_MISMATCH=1" not in out
    rc, out = m.install(which, ACCOUNT_CHECK_RC="3", ACCEPT_ACCOUNT_MISMATCH="1")     # the user says the positions really are gone
    assert rc == 0 and "ACCEPT_ACCOUNT_MISMATCH=1: going on" in out and m.calls("systemctl enable"), out


def test_capture_installer_enables_no_timer_when_its_keys_do_not_work(tmp_path):
    m = Machine(tmp_path)
    (m.etc / "mandel-paper.env").write_text("ALPACA_API_KEY_ID=PKPAPERKEYID0000000000000A\nALPACA_API_SECRET_KEY=paper-secret\n")
    rc, out = m.install("capture", typed=b"\n", WIDE_STATUS_RC="1")
    assert rc == 1 and "stopping before any unit or timer is written" in out and f"sudo rm {m.etc}/mandel-wide.env" in out
    assert m.units() == [] and m.calls("systemctl") == [] and not any("verify" in c for c in m.calls("python"))


# ---------------------------------------------------------------------------------- bootstrap: the python --

def test_bootstrap_refuses_a_python_older_than_3_12_before_it_installs_anything(tmp_path):
    """Ubuntu 22.04's python is 3.10. The paper installer passed there and enabled its timers; the capture installer then
    died at its own tests (three modules on the CLI's import path need 3.12), half way through the rebuild."""
    f = Fresh(tmp_path)
    f.stub("python3", 'case "$1" in -V) echo "Python 3.10.12";; *) exit 1;; esac')
    rc, out = f.run(typed=b"\n")
    assert rc == 1 and "Python 3.10.12" in out and "Ubuntu 24.04" in out and "Nothing was installed or changed" in out
    assert not [c for c in f.calls() if not c.startswith("sudo ")] and list(f.home.iterdir()) == [] and f.installers() == []
    (f.bin / "python3").unlink()                                   # no python3 at all, and the package step does not bring a new enough one
    rc, out = f.run(typed=b"\n")
    assert rc == 1 and "Only the packages of step 1 were installed" in out
    assert not (f.home / ".ssh").exists() and not (f.home / "mandel-bootstrap").exists() and f.installers() == []
    for doc in (DEPLOY / "bootstrap.sh", ROOT / "mandel" / "OPERATIONS.md"):
        assert "22.04 or 24.04" not in doc.read_text() and "22.04 and 24.04" not in doc.read_text(), doc
