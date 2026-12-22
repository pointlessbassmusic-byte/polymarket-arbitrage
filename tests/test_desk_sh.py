"""desk.sh: the phone-friendly control script, exercised without Docker."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def repo(tmp_path):
    for f in ("desk.sh", ".env.example", "cryptobot_config.yaml"):
        shutil.copy(ROOT / f, tmp_path / f)
    (tmp_path / "desk.sh").chmod(0o755)
    return tmp_path


def run(repo, *args, stdin=""):
    env = {**os.environ, "PATH": "/usr/bin:/bin", "USER": "me"}      # no docker on PATH
    return subprocess.run(["bash", "./desk.sh", *args], cwd=repo, input=stdin, text=True,
                          capture_output=True, env=env, timeout=60)


def env_of(repo):
    return dict(line.split("=", 1) for line in (repo / ".env").read_text().splitlines()
                if "=" in line and not line.startswith("#"))


def test_keys_writes_env_with_mode_600_and_keeps_blank_answers(repo):
    pem = "-----BEGIN PRIVATE KEY-----\nabc\ndef\n-----END PRIVATE KEY-----\n"
    answers = "kid-123\n" + pem + "AKPAPER\nsecret1\n\n\n\n\n\n"
    r = run(repo, "keys", stdin=answers)
    assert r.returncode == 0, r.stderr
    e = env_of(repo)
    assert e["CRYPTOBOT_KALSHI_KEY_ID"] == "kid-123"
    assert e["CRYPTOBOT_KALSHI_KEY_PEM"] == "-----BEGIN PRIVATE KEY-----\\nabc\\ndef\\n-----END PRIVATE KEY-----"
    assert e["CRYPTOBOT_ALPACA_KEY_ID"] == "AKPAPER" and e["CRYPTOBOT_ALPACA_SECRET_KEY"] == "secret1"
    assert e["CRYPTOBOT_ALERT_WEBHOOK"] == "" and e["CRYPTOBOT_DASH_TOKEN"] not in ("", "change-me-to-a-long-random-string")
    assert oct((repo / ".env").stat().st_mode & 0o777) == "0o600"
    # a second run with blank answers changes nothing
    before = (repo / ".env").read_text()
    assert run(repo, "keys", stdin="\n" * 12).returncode == 0
    assert (repo / ".env").read_text() == before


def test_pem_from_a_file_and_one_line_form(repo):
    pem_file = repo / "k.pem"
    pem_file.write_text("-----BEGIN PRIVATE KEY-----\nxyz\n-----END PRIVATE KEY-----\n")
    assert run(repo, "keys", stdin=f"kid\n{pem_file}\n" + "\n" * 10).returncode == 0
    assert env_of(repo)["CRYPTOBOT_KALSHI_KEY_PEM"] == "-----BEGIN PRIVATE KEY-----\\nxyz\\n-----END PRIVATE KEY-----\\n"
    assert run(repo, "keys", stdin="kid\n-----BEGIN PRIVATE KEY-----\\nq\\n-----END PRIVATE KEY-----\n" + "\n" * 10).returncode == 0
    assert env_of(repo)["CRYPTOBOT_KALSHI_KEY_PEM"] == "-----BEGIN PRIVATE KEY-----\\nq\\n-----END PRIVATE KEY-----"


def test_arm_needs_a_key_then_flips_config_and_env_and_disarm_reverts(repo):
    r = run(repo, "arm")
    assert r.returncode == 1 and "run ./desk.sh keys" in r.stdout
    run(repo, "keys", stdin="kid\n-----BEGIN PRIVATE KEY-----\\na\\n-----END PRIVATE KEY-----\n" + "\n" * 10)
    r = run(repo, "arm")
    assert r.returncode == 0, r.stderr
    cfg = (repo / "cryptobot_config.yaml").read_text()
    perp_block = cfg[cfg.index("\nperp:"):]
    assert "  live: true" in perp_block.split("\ncarry:")[0]
    assert "execution:\n  live: false" in cfg                       # the on-chain block is untouched
    assert env_of(repo)["CRYPTOBOT_ARM_LIVE"] == "yes"
    r = run(repo, "disarm")
    assert r.returncode == 0
    cfg = (repo / "cryptobot_config.yaml").read_text()
    assert "  live: false" in cfg[cfg.index("\nperp:"):].split("\ncarry:")[0]
    assert env_of(repo)["CRYPTOBOT_ARM_LIVE"] == ""


def test_status_and_tunnel_print_the_url_without_docker(repo):
    r = run(repo, "status")
    assert r.returncode == 0 and "http://localhost:8080/?t=" in r.stdout and "docker is not installed" in r.stdout
    assert "armed: perp.live=false" in r.stdout
    t = run(repo, "tunnel")
    assert "Port Forwarding" in t.stdout and "?t=" in t.stdout
    assert "status" in run(repo).stdout                              # usage


def test_config_yaml_still_parses_after_arm(repo):
    import yaml
    run(repo, "keys", stdin="kid\n-----BEGIN PRIVATE KEY-----\\na\\n-----END PRIVATE KEY-----\n" + "\n" * 10)
    run(repo, "arm")
    cfg = yaml.safe_load((repo / "cryptobot_config.yaml").read_text())
    assert cfg["perp"]["live"] is True and cfg["execution"]["live"] is False and cfg["carry"]["live"] is False


def test_favarm_flips_only_the_favourite_block(repo):
    r = run(repo, "favarm")
    assert r.returncode == 0, r.stderr
    import yaml
    cfg = yaml.safe_load((repo / "cryptobot_config.yaml").read_text())
    assert cfg["favourite"]["live"] is True and cfg["perp"]["live"] is False
    assert run(repo, "favdisarm").returncode == 0
    assert yaml.safe_load((repo / "cryptobot_config.yaml").read_text())["favourite"]["live"] is False
    r = run(repo, "arm")         # perp arming still edits the perp block only (fails here: no keys)
    assert "run ./desk.sh keys" in r.stdout


def test_disarm_resets_the_saved_real_mode_and_status_shows_it(repo):
    (repo / "state").mkdir()
    (repo / "state" / "perp_mode.json").write_text('{"mode": "real", "ts": 1}')
    assert "bounce-short trades: real" in run(repo, "status").stdout
    assert run(repo, "disarm").returncode == 0
    assert '"mode": "sim"' in (repo / "state" / "perp_mode.json").read_text()
    assert "bounce-short trades: sim" in run(repo, "status").stdout


def test_real_asks_for_REAL_and_does_nothing_otherwise(repo):
    run(repo, "keys", stdin="\n" * 12)
    r = run(repo, "real", stdin="yes\n")
    assert r.returncode == 0 and "nothing changed" in r.stdout


def test_strategy_real_stage_asks_for_REAL(repo):
    r = run(repo, "strategy", "majors-breakout", "micro", stdin="yes\n")
    assert r.returncode == 1 and "nothing changed" in r.stdout
    r = run(repo, "strategy", "majors-breakout", "sideways")
    assert r.returncode == 1 and "usage" in r.stdout


def test_hourlyfav_usage_and_help(repo):
    r = run(repo, "hourlyfav", "bogus")
    assert r.returncode == 1 and "start|status|read|maker" in r.stdout
    assert "hourlyfav start|status|read|maker" in run(repo, "help").stdout


def test_filltest_is_listed_and_sends_nothing_without_docker(repo):
    assert "filltest" in run(repo, "help").stdout
    r = run(repo, "filltest", stdin="REAL\n")
    assert r.returncode != 0 and "REAL orders" not in r.stdout       # the plan step failed, so the prompt was never reached


def test_a_failed_pull_puts_the_local_settings_back(repo):
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=repo, check=True, capture_output=True)  # noqa: E731
    git("init", "-q", "-b", "main")
    git("config", "user.name", "t")
    git("config", "user.email", "t@t")
    git("add", "-A")
    git("commit", "-qm", "x")
    git("remote", "add", "origin", str(repo / "gone"))                 # unreachable, as a private repo is without a key
    git("config", "branch.main.remote", "origin")
    git("config", "branch.main.merge", "refs/heads/main")
    cfg = repo / "cryptobot_config.yaml"
    cfg.write_text(cfg.read_text() + "\n# local setting\n")
    r = run(repo, "update")
    assert r.returncode == 1 and "could not pull" in r.stdout and "rebuilt" not in r.stdout
    assert cfg.read_text().endswith("# local setting\n")
    assert subprocess.run(["git", "stash", "list"], cwd=repo, capture_output=True, text=True).stdout == ""
