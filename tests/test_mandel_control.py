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
    env = {**os.environ, "MANDEL_CONTROL_URL": f"file://{f}"}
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
