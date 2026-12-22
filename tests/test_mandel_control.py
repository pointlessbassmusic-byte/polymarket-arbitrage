import json
import os
import subprocess
from pathlib import Path

import pytest

from mandel.live.control import EMPTY, apply

POLL = Path(__file__).resolve().parents[1] / "deploy" / "control" / "poll.sh"


def test_apply_sets_and_clears_one_flag():
    s = apply(EMPTY, "halt", "paper", "mismatch", "t1")
    assert s["halt_paper"] is True and s["halt_live"] is False and s["reason"] == "mismatch"
    s2 = apply(s, "clear", "paper", "", "t2")
    assert s2["halt_paper"] is False and s2["reason"] == "mismatch" and s2["at"] == "t2"
    with pytest.raises(ValueError):
        apply(EMPTY, "resume", "paper", "", "t")


def _run(tmp_path, body):
    f = tmp_path / "control.json"
    f.write_text(body)
    paper, live = tmp_path / "paper", tmp_path / "live"
    paper.mkdir(exist_ok=True); live.mkdir(exist_ok=True)
    env = {**os.environ, "MANDEL_CONTROL_URL": f"file://{f}", "HOME": str(tmp_path / "home")}   # defaults never reach a real home
    r = subprocess.run(["bash", str(POLL), str(paper), str(live)], env=env, capture_output=True, text=True, check=False)
    assert r.returncode == 0
    return paper, live


def test_poll_writes_kill_only_when_asked_and_never_removes(tmp_path):
    paper, live = _run(tmp_path, json.dumps({"halt_paper": False, "halt_live": False}))
    assert not (paper / "KILL").exists() and not (live / "KILL").exists()
    paper, live = _run(tmp_path, json.dumps({"halt_paper": True, "halt_live": False, "reason": "x; rm -rf $(y)"}))
    assert (paper / "KILL").exists() and not (live / "KILL").exists()
    assert "$" not in (paper / "KILL").read_text() and "(" not in (paper / "KILL").read_text()
    paper, live = _run(tmp_path, json.dumps({"halt_paper": False, "halt_live": False}))      # flag cleared: KILL stays
    assert (paper / "KILL").exists()


def test_poll_ignores_malformed_and_truthy_non_booleans(tmp_path):
    paper, live = _run(tmp_path, "not json")
    assert not (paper / "KILL").exists()
    paper, live = _run(tmp_path, json.dumps({"halt_paper": "yes", "halt_live": 1}))
    assert not (paper / "KILL").exists() and not (live / "KILL").exists()


def test_a_paper_halt_stops_every_paper_program_that_places_orders(tmp_path):
    # Until 2026-12-22 only the runner's directory got the KILL file; the wide sleeves and the pairs arm traded on.
    f = tmp_path / "control.json"
    f.write_text(json.dumps({"halt_paper": True, "halt_live": False, "reason": "drill"}))
    dirs = {n: tmp_path / n for n in ("paper", "live", "wide", "pairs")}
    for d in dirs.values():
        d.mkdir()
    env = {**os.environ, "MANDEL_CONTROL_URL": f"file://{f}", "HOME": str(tmp_path / "home")}
    r = subprocess.run(["bash", str(POLL), str(dirs["paper"]), str(dirs["live"]), str(dirs["wide"]), str(dirs["pairs"]),
                        str(tmp_path / "not-installed")], env=env, capture_output=True, text=True, check=False)
    assert r.returncode == 0
    assert all((dirs[n] / "KILL").exists() for n in ("paper", "wide", "pairs")) and not (dirs["live"] / "KILL").exists()
    assert not (tmp_path / "not-installed").exists()                      # a missing directory is skipped, never created
    # the defaults, used when the unit passes only two directories, name the same two extra places under HOME
    home = tmp_path / "home"
    (home / "mandel-capture-data" / "wide").mkdir(parents=True)
    (home / "mandel-pairs-state").mkdir()
    for n in ("paper", "wide", "pairs"):
        (dirs[n] / "KILL").unlink()
    subprocess.run(["bash", str(POLL), str(dirs["paper"]), str(dirs["live"])], env=env, capture_output=True, text=True, check=True)
    assert (home / "mandel-capture-data" / "wide" / "KILL").exists() and (home / "mandel-pairs-state" / "KILL").exists()
    assert not (dirs["live"] / "KILL").exists()


def test_every_module_with_a_kill_file_is_named_by_the_switch():
    """A new order-placing program with its own KILL file must be added to the switch, or a remote halt misses it."""
    root = Path(__file__).resolve().parents[1]
    owners = sorted(p.name for p in (root / "mandel" / "live").glob("*.py") if 'KILL = STATE / "KILL"' in p.read_text())
    assert owners == ["pairs.py", "runner.py", "wide.py"], owners
    unit = next(ln for ln in (root / "deploy" / "control" / "install.sh").read_text().splitlines() if ln.startswith("ExecStart="))
    for name in ("mandel-paper-state", "mandel-live-state", "mandel-capture-data/wide", "mandel-pairs-state"):
        assert name in unit, name
    assert "mandel-capture-data" in (root / "deploy" / "capture" / "install.sh").read_text()   # where the wide state lives
    assert "mandel-pairs-state" in (root / "deploy" / "pairs" / "install.sh").read_text()


def _origin(tmp_path, body):
    g = lambda *a, cwd: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost", *a], cwd=cwd, check=True, capture_output=True)
    w = tmp_path / "origin"
    w.mkdir()
    g("init", "-q", "-b", "control/desk", cwd=w)
    (w / "control.json").write_text(body)
    g("add", "-A", cwd=w)
    g("commit", "-q", "-m", "x", cwd=w)
    return w


def _private(tmp_path, repo, key=True):
    paper, home = tmp_path / "paper", tmp_path / "home"
    paper.mkdir(exist_ok=True)
    (home / "mandel-control").mkdir(parents=True, exist_ok=True)
    k = tmp_path / "key"
    if key:
        k.write_text("not a key")
    env = {**os.environ, "HOME": str(home), "MANDEL_CONTROL_URL": f"file://{tmp_path}/absent.json", "MANDEL_CONTROL_KEY": str(k),
           "MANDEL_CONTROL_SSH_REPO": str(repo)}
    return paper, subprocess.run(["bash", str(POLL), str(paper), str(tmp_path / "live")], env=env, capture_output=True, text=True, check=False)


def test_a_private_repository_is_read_with_the_deploy_key(tmp_path):
    repo = _origin(tmp_path, json.dumps({"halt_paper": True, "halt_live": False, "reason": "drill"}))
    paper, r = _private(tmp_path, repo)
    assert r.returncode == 0 and (paper / "KILL").exists()


def test_failing_both_routes_changes_nothing_and_shows(tmp_path):
    paper, r = _private(tmp_path, tmp_path / "absent-repo")
    assert r.returncode == 1 and "both routes" in r.stdout and not (paper / "KILL").exists()
    paper, r = _private(tmp_path, tmp_path / "absent-repo", key=False)
    assert r.returncode == 1 and not (paper / "KILL").exists()
