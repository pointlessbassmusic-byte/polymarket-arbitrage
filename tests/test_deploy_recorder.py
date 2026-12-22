"""deploy/recorder: a hosted recorder gets no keys and no write access outside its own state directory."""
import os
import subprocess
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "deploy" / "recorder"


def test_unit_is_sandboxed_and_keyless():
    text = (D / "install.sh").read_text()
    unit = text.split("<<UNITFILE")[1].split("UNITFILE")[0]
    for line in ("DynamicUser=yes", "ProtectSystem=strict", "ProtectHome=yes", "NoNewPrivileges=yes", "MemoryMax=", "CPUQuota="):
        assert line in unit
    assert "EnvironmentFile=" not in text and "ALPACA" not in text and "User=root" not in text
    for env in ("mandel-paper.env", "mandel-live.env", "mandel-pairs.env"):
        assert env in unit.split("InaccessiblePaths=")[1].splitlines()[0]
    assert "PIN=${PIN:?" in text                                     # never the moving branch head


def _run(args, env):
    return subprocess.run(["bash", str(D / "install.sh")], env={**os.environ, **env}, capture_output=True, text=True, check=False)


def test_bad_names_modules_and_pins_are_refused_before_anything_runs():
    ok = {"NAME": "tennis", "BRANCH": "b", "PIN": "abc1234", "MODULE": "a.b", "LIB_PIN": "abc1234"}
    for bad in ({"NAME": "x; rm -rf /"}, {"MODULE": "a b; curl evil"}, {"PIN": "main"}, {"NAME": "../etc"}, {"LIB_PIN": "claude/mandel-genesis"}):
        r = _run([], {**ok, **bad, "PATH": "/usr/bin:/bin"})
        assert r.returncode == 1 and "== 1." not in r.stdout


def _stubbed(tmp_path, module_exists):
    """Run the installer with every outside command replaced by a stub that only logs its arguments."""
    bin_dir, log = tmp_path / "bin", tmp_path / "log"
    bin_dir.mkdir()
    log.write_text("")
    found = "0" if module_exists else "1"
    stubs = {
        "sudo": f'echo "sudo $*" >> "{log}"\ncase "$1" in tee) cat >/dev/null;; test) exit {found};; esac\nexit 0\n',
        "systemctl": f'echo "systemctl $*" >> "{log}"\nexit 0\n',
        "curl": "echo true\n",
        "sleep": "exit 0\n",
    }
    for name, body in stubs.items():
        f = bin_dir / name
        f.write_text("#!/bin/bash\n" + body)
        f.chmod(0o755)
    env = {"NAME": "pools", "BRANCH": "b", "PIN": "abc1234", "MODULE": "pkg.rec.mod", "LIB_PIN": "abc1234", "PATH": f"{bin_dir}:/usr/bin:/bin"}
    r = _run([], env)
    return r, log.read_text().splitlines()


def test_a_rerun_restarts_the_running_unit_after_the_new_checkout(tmp_path):
    r, log = _stubbed(tmp_path, module_exists=True)
    assert r.returncode == 0, r.stderr
    at = lambda text: next(i for i, line in enumerate(log) if text in line)
    assert at("checkout -q --detach abc1234") < at("systemctl daemon-reload") < at("systemctl restart mandel-rec-pools.service")
    assert not any("enable --now" in line for line in log)         # enable --now leaves a running unit on its old code
    assert any(line.startswith("sudo systemctl enable mandel-rec-pools.service mandel-rec-pools-push.timer") for line in log)
    assert any(line == "sudo systemctl start mandel-rec-pools-push.timer" for line in log)
    assert "(re)started at 20" in r.stdout and "on abc1234" in r.stdout


def test_the_module_check_is_a_file_test_and_nothing_from_the_checkout_runs_as_root(tmp_path):
    r, log = _stubbed(tmp_path, module_exists=True)
    tests = [line for line in log if line.startswith("sudo test ")]
    assert tests == ["sudo test -f /opt/mandel-rec/pools/pkg/rec/mod.py"]
    assert not any("python -c" in line or "import" in line for line in log)
    text = (D / "install.sh").read_text()
    assert "importlib" not in text and "find_spec" not in text and "python\" -c" not in text
    code = [line for line in text.splitlines() if not line.lstrip().startswith("#") and "ExecStart" not in line]
    assert not any("-m $MODULE" in line or "-m \"$MODULE\"" in line for line in code)   # only the sandboxed unit runs the module


def test_a_missing_module_stops_the_install_before_any_unit_is_written(tmp_path):
    r, log = _stubbed(tmp_path, module_exists=False)
    assert r.returncode == 1 and "module pkg.rec.mod not found at this commit" in r.stdout
    assert [line for line in log if line.startswith("sudo test ")] == [
        "sudo test -f /opt/mandel-rec/pools/pkg/rec/mod.py", "sudo test -f /opt/mandel-rec/pools/pkg/rec/mod/__main__.py"]
    assert not any("systemctl" in line or "/etc/systemd" in line for line in log)


def test_the_readme_states_the_restart_the_file_test_and_the_pools_read_budget():
    text = (D / "README.md").read_text()
    for phrase in ("restarts the service", "file test", "at most 12 tracked markets", "at most 24 book reads a", "at most 90",
                   "backs off that market alone", "every book read of a block fails", "up to ten minutes late"):
        assert phrase in " ".join(text.split()), phrase
    assert "\u2014" not in text and "/home/" not in text
