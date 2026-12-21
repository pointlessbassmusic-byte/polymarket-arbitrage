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
