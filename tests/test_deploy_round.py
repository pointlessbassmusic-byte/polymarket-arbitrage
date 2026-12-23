"""The re-install round, with the installers, systemd and sudo replaced by stand-ins and files served from this checkout."""
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN = "a" * 40


def _box(tmp_path, bad_job=False):
    raw, home, bin_ = tmp_path / "raw", tmp_path / "home", tmp_path / "bin"
    for d in (home, bin_):
        d.mkdir()
    for name in ("control", "paper", "capture", "pairs", "kalshi", "recorder"):
        p = raw / PIN / "deploy" / name
        p.mkdir(parents=True)
        (p / "install.sh").write_text(f'echo "{name} $PIN ${{NAME:-}}" >> "$HOME/ran"\n' + ("exit 1\n" if name == "pairs" else ""))
    files = {}
    ps = raw / "5d80f4e3f6e38ca2ae02a71b60903091f685c45c/experimental/predictionspecialist"
    cs = raw / "ac2582370d6639d93bbf61d43948fe4795281187/experimental/combospecialist/harness"
    mj = raw / PIN / "mandel/live/kalshi_jobs"
    for base, names in ((ps, ["ps004b_job.py", "ps023_job.py", "ps024_job.py", "ps024_nightly.py", "ps025_job.py",
                              "ps027_job.py", "draws/ps001_hourly_events.json"]), (cs, ["kalshi_job_cs012.py"]), (mj, ["t981_candle_clock.py", "t990_exit_flip.py", "ps001_nonblock.py"]),
                        (raw / "916b0793c67d94cde2e33384f8ad62d9af13d85f/experimental/predictionspecialist", ["ps001_job.py", "ps022_job.py", "ps031_job.py"]),
                        (raw / "4efeebafaef46a8066c6361bae1b9848e9aff01c/experimental/predictionspecialist", ["ps029_job.py"])):
        for n in names:
            f = base / n
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(n)
            files[n] = subprocess.run(["sha256sum", str(f)], capture_output=True, text=True).stdout.split()[0]
    if bad_job:
        (ps / "ps025_job.py").write_text("changed")
    (raw / PIN / "deploy/kalshi/approved_jobs.sha256").write_text("".join(f"{h}  {n}\n" for n, h in files.items()))
    for d in ("mandel-paper", "mandel-pairs", "mandel-kalshi-jobs"):
        (home / d).mkdir()
    (home / "mandel-kalshi-jobs" / "old.py").write_text("keep me")
    for name, body in (("sudo", 'exec "$@"'), ("systemd-run", 'echo "backlog $*" >> "$HOME/ran"'), ("systemctl", "echo active")):
        (bin_ / name).write_text(f"#!/bin/bash\n{body}\n")
        (bin_ / name).chmod(0o755)
    env = {**os.environ, "HOME": str(home), "PATH": f"{bin_}:{os.environ['PATH']}", "RAW": f"file://{raw}", "PIN": PIN}
    r = subprocess.run([shutil.which("bash"), str(ROOT / "deploy" / "round_2026_12_22.sh")], env=env, capture_output=True, text=True)
    return home, r


def test_a_failing_step_is_named_and_the_rest_still_runs(tmp_path):
    home, r = _box(tmp_path)
    ran = (home / "ran").read_text()
    assert "FAILED  pairs" in r.stdout and "OK      kalshi-backlog" in r.stdout
    assert f"control {PIN}" in ran and f"paper {PIN}" in ran and "capture" not in ran          # not on this box: not installed
    assert "recorder f2d94bc4d437bb061045d1bd5ea7bb6acfcdbfe3 predspec" in ran and "backlog" in ran
    d = home / "mandel-kalshi-jobs"
    assert (d / "draws" / "ps001_hourly_events.json").exists() and (d / "nightly.txt").read_text() == "ps024_nightly\nps031_job\n"
    old = list(home.glob("mandel-kalshi-jobs.old-*"))
    assert len(old) == 1 and (old[0] / "old.py").read_text() == "keep me"                       # moved aside, never deleted


def test_a_changed_job_file_stops_the_kalshi_part_and_leaves_the_old_directory(tmp_path):
    home, r = _box(tmp_path, bad_job=True)
    assert "FAILED  kalshi-jobs" in r.stdout and "not approved: ps025_job.py" in r.stdout
    assert (home / "mandel-kalshi-jobs" / "old.py").exists() and "kalshi" not in (home / "ran").read_text().replace("mandel-kalshi", "")


def test_the_approved_list_names_every_file_the_round_saves():
    listed = (ROOT / "deploy/kalshi/approved_jobs.sha256").read_text()
    for n in ("ps001_job.py", "draws/ps001_hourly_events.json", "ps004b_job.py", "ps022_job.py", "ps023_job.py", "ps024_job.py", "ps024_nightly.py",
              "ps025_job.py", "ps027_job.py", "ps029_job.py", "kalshi_job_cs012.py", "t981_candle_clock.py", "t990_exit_flip.py", "ps031_job.py",
              "ps001_nonblock.py"):
        assert f"  {n}\n" in listed, n
