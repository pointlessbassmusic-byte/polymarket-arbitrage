"""The Kalshi reader's installer, nightly runner and status push, run as written against stubs.

No key, no venue, no network and no systemd: apt-get, sudo, systemctl and timedatectl are stubs, the venv's python is a
stub that answers the way the test says, and git is real but can reach local paths only. One test runs the real reader
under the real nightly runner, on a jobs directory it refuses before any key is read.
"""
import fcntl
import hashlib
import json
import os
import pty
import shutil
import subprocess
import sys
import termios
from pathlib import Path

import pytest

from mandel.live import kalshi_read as K

ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / "deploy"
BASH = shutil.which("bash")
BRANCH = "kalshi/status"
KID = "test-key-0000-1111-2222"                                    # made up: no venue ever issued it
SECRET = "FAKE-PRIVATE-HALF-NEVER-PRINT"
PEM = f"-----BEGIN PRIVATE KEY-----\n{SECRET}\n-----END PRIVATE KEY-----\n"
OLD_PEM = "-----BEGIN PRIVATE KEY-----\nTHE-KEY-THAT-WAS-HERE-BEFORE\n-----END PRIVATE KEY-----\n"
STAMP = "refused.api.elections.kalshi.com.stamp"
REAL_TOOLS = ("bash", "sh", "git", "cat", "sed", "grep", "mkdir", "chmod", "date", "id", "sleep", "mktemp", "rm", "tr", "wc", "cmp",
              "cp", "mv", "basename", "dirname", "ls", "env", "uname", "head", "tail", "tee", "touch", "true", "install", "stat",
              "stty", "sort", "cut")


def _git(*args, cwd=None, home=None):
    env = {"PATH": os.environ["PATH"], "HOME": str(home or cwd or "/"), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
           "GIT_ALLOW_PROTOCOL": "file"}
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost", *args], cwd=cwd, env=env, check=True,
                          capture_output=True, text=True).stdout.strip()


class Home:
    """A home directory, a bare 'GitHub', a data directory and the env file. There is no deploy key in the home, so the
    push takes its HTTPS argument, which here is the bare repository's path."""

    def __init__(self, tmp_path):
        self.tmp, self.home, self.origin = tmp_path, tmp_path / "home", tmp_path / "origin.git"
        self.clone, self.data, self.envf = tmp_path / "push-clone", tmp_path / "data", tmp_path / "mandel-kalshi.env"
        self.summary = self.data / "summary"
        for d in (self.home, self.summary, self.data / "raw", tmp_path / "tmp"):
            d.mkdir(parents=True)
        self.envf.write_text(f"KALSHI_KEY_ID={KID}\nKALSHI_KEY_FILE=/somewhere/key.pem\nMANDEL_KALSHI_DATA={self.data}\n")
        self.env = {"PATH": os.environ["PATH"], "HOME": str(self.home), "LC_ALL": "C", "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_CONFIG_SYSTEM": os.devnull, "GIT_ALLOW_PROTOCOL": "file", "MANDEL_PUSH_CLONE": str(self.clone),
                    "MANDEL_KALSHI_ENV": str(self.envf), "TMPDIR": str(tmp_path / "tmp")}
        _git("init", "-q", "--bare", str(self.origin), home=self.home)

    def push(self, **env):
        return subprocess.run([BASH, str(DEPLOY / "kalshi" / "push_status.sh"), str(self.data), str(self.origin), str(self.origin)],
                              env={**self.env, **env}, capture_output=True, text=True, timeout=120)

    def names(self):
        r = subprocess.run(["git", "-C", str(self.origin), "ls-tree", "-r", "--name-only", f"refs/heads/{BRANCH}"], capture_output=True, text=True)
        return sorted(r.stdout.split())

    def show(self, name):
        return _git("-C", str(self.origin), "show", f"refs/heads/{BRANCH}:{name}", home=self.home)

    def commits(self):
        r = subprocess.run(["git", "-C", str(self.origin), "rev-list", "--count", f"refs/heads/{BRANCH}"], capture_output=True, text=True)
        return int(r.stdout.strip() or 0)


@pytest.fixture
def home(tmp_path):
    return Home(tmp_path)


def _stub(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\n" + body + "\n")
    path.chmod(0o755)


def _calls(log, prefix=""):
    return [c for c in (log.read_text().splitlines() if log.exists() else []) if c.startswith(prefix)]


# ------------------------------------------------------------------------------------------------ syntax --

def test_the_kalshi_scripts_and_the_shared_library_parse():
    for name in ("kalshi/install.sh", "kalshi/nightly.sh", "kalshi/push_status.sh", "journal_lib.sh"):
        r = subprocess.run([BASH, "-n", str(DEPLOY / name)], capture_output=True, text=True)
        assert r.returncode == 0, f"{name}: {r.stderr}"


# -------------------------------------------------------------------------------------- the approved list --

APPROVED = {
    "ps001_job.py": {"7fd907229cfa8ff30d2037798d175157cfa2d0a887cd7dcf710dc29e746ef49c",
                     "1ef15233ee644be1dd1e70e011538fd97998ea97a6743489df80f09919b8b4e3"},
    "draws/ps001_hourly_events.json": {"07eed856a31b753340790abac8962ea3410768bfdb96ef96e68691b7a3cebff1"},
    "ps004b_job.py": {"0b9cb4eb6cd0852ed2dd118acce1e1e43e4102b1f726823d663fecae663525ff",
                      "56454332b515c383b95f622cf156801c0c4e3bcd9d1d98a9b76dde51b97cf5a2"},
    "ps022_job.py": {"70b7f519e3c46f0bf995786150cee200d548346393a7aa9c791ce765128092f0",
                     "15aabb03b0f8bf037348b9f55317b99a1982e7f0e0adf8ba13a4d43023ab38fa",
                     "86463755070c7bc22e58c7e6ce427fade5f6f88c4386a14784209135e20dcb5c"},
    "ps031_job.py": {"e70fd331104c974de173415bcc682991e012813a6d545f222b27f71ed4ae4bde",
                     "4173646576bec2d50b7c19cce6f437803648ac1ed8158c4a5825885ccbdf2842",
                     "7f91570fc53c6e281e2488b81b731305497e726bf18c36377afa01d2db987cc8"},
    "ps035_job.py": {"3e636e9e1c895e59177a00cb3fb319460a0dfcd579208fc00c0765f8715ba26d"},
    "ps038_job.py": {"bc86a7a84fd28745ce50a45b88e748fa2697c613136c69fd2d3a39169a732bd4"},
    "ps032_job.py": {"25db5651c50c55299bac2c8a771505aae1d6987c719dacbce82d942250d842b5"},
    "ps001_nonblock.py": {"d381c79fb2b016d0ae2a522ab25536b8183e027d92bc636199d421389e64966f"},
    "ps023_job.py": {"bb2660dea1adf384e70f63f40fac65abbd00f9222d2f5c1ff041d26b6b387367"},
    "ps024_job.py": {"d353355b8d6006103936df1d65259f03f82bf21907227c6bf2744323c6bcfa52"},
    "ps024_nightly.py": {"804c6ec8127ed34d8bbfa05fee617e084f8d145f0c93ea58d54ad7a85cf7244a"},
    "ps025_job.py": {"d1233beb2a5ae04a0ce0dfcb1bb0004c13f512e61600dcfddd1f77f32f8f0b46"},
    "ps029_job.py": {"3ee9fb26c224f5462ad0b9da7f2b282a8444c1fbc3d6268c8c3323f794d3ec9c"},
    "ps027_job.py": {"e8fcbfefa356bc38da45fad39a8415818ec8a47c7b0810251ebffbfca71b9bfd"},
    "kalshi_job_cs012.py": {"805f1ce7594ede73f3f41773b81713b2be5c87b0226f0f06e8b5307c9b5ecbf4"},
    "kalshi_job_cs019.py": {"bfe94b66c96bfe6c76efe10c90ff9b723ec1ffb2969faa1de298a9e4c6cbbada"},
    "cs012.py": {"805f1ce7594ede73f3f41773b81713b2be5c87b0226f0f06e8b5307c9b5ecbf4"},
    "t981_candle_clock.py": {"35a733b8e63eb31d8fd533f3d2b2041fcea7884b91b77f0d17336ccdf07dd148"},
    "t990_exit_flip.py": {"3f23dd15fbf2b9567b72448ffbe2dfae38d5c030a704a045626e1e23d537542c"},
    "t1036_streak_risk.py": {"1be781c4d7703a09084ad4aa9fef4b34bb0960089310f481a0ed1d10fd8741a0",
                             "bfb3a14b441c4687972a4e2b949185f5bd0561b7027f9b966c5dc772c2472a29"},
    "ps039_job.py": {"0efa7a2c7686967960e166465923b494bd8d569979aae8cca6c50c40b5e4cc94"},
    "ps039_sizes.json": {"a52cec833e96ce80a5def85a18813238866b7b0bfa9164c781929bf8ab27e222"},
    "t1139_gap_rule.py": {"388efb05da5c794c6ba957f010e27c4e8a15a7fa4b98b823b99168cac87095e4"},
    "t1140_own_move.py": {"3a55f588f4372513ae4b94858a53e9d481b93ca1640597feac0326e199b32752"},
    "t1140_moves.json": {"acbc7327bef726ca24b7d0db59838eb69abc9cb66185a047cc642d9bb01cef34"},
    "ps041_job.py": {"f64468d90b8a1d20957bae880901e7698d268dae04275b060cf52761f94601aa"},
    "t1166_turn_price.py": {"cb9cc81da3b7fa2b79d4ace3e41dbef8654df8d374a3194637a4bc84211fccec"},
    "t1166_scores.json": {"76fb6fddef950e232825b122413fcb623fa1759bfff3594a2850148a10f160c3"},
    "t1169_own_price.py": {"e47ec920f090a9e59cef464d08951d83d2423b0ebb442654287745cfec3bb943"},
    "t1169_moves.json": {"a12fef72d534e7659fe952d1146fdc38b1c2bf73f38181714fd162e54a4f7752"},
    "speed_prints.py": {"42e7c6300f1fcdcfe558b517621e07a14f553e7d86a795fb09c6f527f6a87fea"},
    "speed_fair.json": {"fe084f2e497aec47e2ddf9d7520bc317985d0d48970066c0f156b4fe2052f27f"},
    "t1163_fx_yields.py": {"4fef1bf259a37541e08aa56b2fa80c830a6d4cb1184cdd76c00195b706008ae6"},
}


def test_the_approved_list_holds_the_reviewed_files_and_nothing_else():
    """A hash enters this list with a ledger row that records the review, and this test changes in the same commit."""
    f = DEPLOY / "kalshi" / "approved_jobs.sha256"
    assert K.approved(f) == APPROVED and K.APPROVED_JOBS == f
    lines = f.read_text().splitlines()
    entries = [ln for ln in lines if ln.strip() and not ln.startswith("#")]
    assert len(entries) == sum(len(v) for v in APPROVED.values())
    for ln in entries:                                             # what `sha256sum -c` reads: the hash, two spaces, the name
        h, sep, name = ln.partition("  ")
        assert len(h) == 64 and sep and name in APPROVED and h in APPROVED[name]
    old = next(i for i, ln in enumerate(lines) if ln.startswith("56454332"))
    assert "superseded" in " ".join(ln for ln in lines[max(0, old - 4):old] if ln.startswith("#")).lower()


# ------------------------------------------------------------------------------------------- status push --

def test_kalshi_push_carries_only_small_regular_json_summaries(home):
    s = home.summary
    (s / "ps023.json").write_text('{"test": "PS-023", "rows": {}}')
    assert home.push().returncode == 0 and home.names() == ["ps023.json"]
    (s / "rows.jsonl").write_text('{"n": 1}\n{"n": 2}\n')
    outside = home.tmp / "outside.json"
    outside.write_text('{"not": "a summary"}')
    (s / "link.json").symlink_to(outside)
    (s / "big.json").write_text("[" + "1," * 300_000 + "1]")       # 600 kB
    (s / "notes.json.swp").write_text("an editor's swap file")
    (s / "leaky.json").write_text('{"api_key_id": "x"}')
    (s / "mine.json").write_text('{"portfolio_value": 1}')
    (s / "kid.json").write_text(json.dumps({"seen": KID.upper()}))
    (s / "path.json").write_text('{"error": "FileNotFoundError: /home/someone/x"}')
    (s / "pem.json").write_text('{"k": "-----BEGIN PRIVATE KEY-----"}')
    (s / "sub").mkdir()
    (s / "half.json.tmp").write_text('{"a": ')                     # a write in progress: neither pushed nor reported
    (s / ".hidden.json").write_text("{}")
    (home.clone / "stray_file_in_clone.txt").write_text("left here by hand")
    r = home.push()
    assert r.returncode == 3, r.stderr
    assert home.names() == ["ps023.json", "rows.jsonl"]
    said = [ln for ln in r.stderr.splitlines() if ln.startswith("not pushed: ")]
    assert sorted(ln.split(": ")[1] for ln in said) == ["big.json", "kid.json", "leaky.json", "link.json", "mine.json", "notes.json.swp",
                                                        "path.json", "pem.json", "sub"]
    assert "half.json.tmp" not in r.stderr and ".hidden.json" not in r.stderr and KID not in r.stdout + r.stderr
    assert home.show("ps023.json") == '{"test": "PS-023", "rows": {}}'
    assert not list((home.tmp / "tmp").iterdir())                  # the staging copies are gone


def test_kalshi_push_skips_an_oversized_summary_and_still_lands_the_rest_night_after_night(home):
    (home.summary / "big.json").write_text("x" * 600_000)
    (home.summary / "a.json").write_text('{"night": 1}')
    assert home.push().returncode == 3 and home.names() == ["a.json"]
    (home.summary / "a.json").write_text('{"night": 2}')
    (home.summary / "b.json").write_text('{"new": true}')
    r = home.push()
    assert r.returncode == 3 and "big.json" in r.stderr
    assert home.names() == ["a.json", "b.json"] and home.show("a.json") == '{"night": 2}'
    (home.summary / "big.json").unlink()
    r = home.push()
    assert r.returncode == 0 and r.stderr == "" and home.commits() == 2      # nothing changed: no commit, no error


def test_kalshi_push_stops_adding_files_at_the_total_cap(home):
    for i in range(11):
        (home.summary / f"s{i:02d}.json").write_text("7" * 500_000)
    r = home.push()
    assert r.returncode == 3 and home.names() == [f"s{i:02d}.json" for i in range(10)]
    assert [ln.split(": ")[1] for ln in r.stderr.splitlines() if ln.startswith("not pushed: ")] == ["s10.json"]


def test_kalshi_push_lets_a_json_lines_summary_be_rewritten(home):
    (home.summary / "rows.jsonl").write_text('{"n": 1}\n{"n": 2}\n{"n": 3}\n')
    (home.summary / "a.json").write_text('{"night": 1}')
    assert home.push().returncode == 0
    (home.summary / "rows.jsonl").write_text('{"n": 1, "fixed": true}\n')       # shorter, and a different first line
    (home.summary / "a.json").write_text('{"night": 2}')
    r = home.push()
    assert r.returncode == 0, r.stderr
    assert home.show("rows.jsonl") == '{"n": 1, "fixed": true}' and home.show("a.json") == '{"night": 2}'
    (home.summary / "rows.jsonl").unlink()                         # gone locally: the branch keeps its copy, the rest still lands
    (home.summary / "a.json").write_text('{"night": 3}')
    assert home.push().returncode == 0 and home.show("a.json") == '{"night": 3}' and "rows.jsonl" in home.names()


def test_kalshi_push_commits_only_the_names_it_copied(home):
    (home.summary / "a.json").write_text('{"night": 1}')
    assert home.push().returncode == 0
    (home.clone / "stray.json").write_text('{"left": "by hand"}')
    (home.clone / "note.txt").write_text("x")
    target = home.tmp / "elsewhere.txt"
    target.write_text("untouched")
    (home.clone / "b.json").symlink_to(target)                      # a link lying in wait under a summary's name
    (home.summary / "a.json").write_text('{"night": 2}')
    (home.summary / "b.json").write_text('{"b": 1}')
    r = home.push()
    assert r.returncode == 0, r.stderr
    assert home.names() == ["a.json", "b.json"] and home.show("b.json") == '{"b": 1}'
    assert target.read_text() == "untouched" and not (home.clone / "b.json").is_symlink()
    log = _git("-C", str(home.origin), "log", "-1", "--format=%an <%ae>", f"refs/heads/{BRANCH}", home=home.home)
    assert log == "MandelKalshi <mandel@localhost>"


def test_kalshi_push_with_nothing_to_push_is_quiet_and_an_unreadable_origin_stops_it(home):
    r = home.push()
    assert r.returncode == 0 and home.names() == [] and r.stderr == ""
    (home.summary / "a.json").write_text("{}")
    r = subprocess.run([BASH, str(DEPLOY / "kalshi" / "push_status.sh"), str(home.data), str(home.tmp / "absent.git"), "x"],
                       env=home.env, capture_output=True, text=True)
    assert r.returncode != 0 and not list(home.clone.glob("*.json"))          # nothing was copied


def test_kalshi_push_says_when_it_has_no_key_id_to_look_for(home):
    (home.summary / "a.json").write_text('{"night": 1}')
    home.envf.write_text("KALSHI_KEY_ID=\nKALSHI_KEY_FILE=/somewhere/key.pem\n")
    r = home.push()
    assert r.returncode == 0 and "no Key ID could be read" in r.stderr and home.names() == ["a.json"]
    home.envf.unlink()                                             # no reader installed for this user: nothing to say
    (home.summary / "a.json").write_text('{"night": 2}')
    r = home.push()
    assert r.returncode == 0 and r.stderr == "" and home.show("a.json") == '{"night": 2}'


def test_kalshi_push_gives_ssh_a_time_limit_when_the_deploy_key_exists(home):
    (home.summary / "a.json").write_text("{}")
    log, path = home.tmp / "git.log", f"{home.tmp / 'bin'}:{os.environ['PATH']}"
    _stub(home.tmp / "bin" / "git", f'echo "GIT_SSH_COMMAND=${{GIT_SSH_COMMAND-unset}}" >> "{log}"; exec {shutil.which("git")} "$@"')
    assert home.push(PATH=path).returncode == 0 and set(log.read_text().splitlines()) == {"GIT_SSH_COMMAND=unset"}     # no key file: HTTPS
    (home.home / ".ssh").mkdir()
    (home.home / ".ssh" / "mandel_journal").write_text("a deploy key")
    log.unlink()
    (home.summary / "a.json").write_text('{"night": 2}')
    r = home.push(PATH=path)                                       # the SSH argument is a local path here, so git needs no ssh
    assert r.returncode == 0 and home.show("a.json") == '{"night": 2}'
    cmd = log.read_text().splitlines()[0]
    for opt in ("-i '" + str(home.home / ".ssh" / "mandel_journal") + "'", "IdentitiesOnly=yes", "BatchMode=yes", "ConnectTimeout=20",
                "ServerAliveInterval=15", "ServerAliveCountMax=4"):
        assert opt in cmd
    log.unlink()
    home.push(PATH=path, GIT_SSH_COMMAND="ssh -o Chosen=elsewhere")
    assert set(log.read_text().splitlines()) == {"GIT_SSH_COMMAND=ssh -o Chosen=elsewhere"}       # a value the caller set is left alone


@pytest.mark.skipif(shutil.which("flock") is None, reason="no flock here")
def test_kalshi_push_waits_for_another_push_in_the_same_clone_and_gives_up_cleanly(home):
    (home.summary / "a.json").write_text('{"night": 1}')
    home.clone.mkdir()
    held = os.open(home.clone, os.O_RDONLY)                        # another push is at work in this clone
    try:
        fcntl.flock(held, fcntl.LOCK_EX)
        r = home.push(MANDEL_PUSH_LOCK_WAIT_S="1")
        assert r.returncode == 1 and "another push" in r.stderr and "nothing was copied" in r.stderr
        assert list(home.clone.iterdir()) == [] and home.names() == []          # not even a git directory was made
    finally:
        os.close(held)
    r = home.push(MANDEL_PUSH_LOCK_WAIT_S="1")
    assert r.returncode == 0 and home.names() == ["a.json"]
    (home.summary / "a.json").write_text('{"night": 2}')
    both = [subprocess.Popen([BASH, str(DEPLOY / "kalshi" / "push_status.sh"), str(home.data), str(home.origin), str(home.origin)],
                             env=home.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
    assert [(p.wait(timeout=120), p.stderr.read()) for p in both] == [(0, ""), (0, "")]     # two at once: one waits, both end clean
    assert home.show("a.json") == '{"night": 2}' and home.commits() == 2


def test_the_shared_library_gains_a_push_of_named_files_and_keeps_the_one_the_journal_pushes_use(home):
    lib = (DEPLOY / "journal_lib.sh").read_text()
    for fn in ("mj_remote()", "mj_branch_on_remote()", "mj_sync()", "mj_lines()", "mj_guard_append_only()", "mj_commit_push()",
               "mj_commit_push_names()"):
        assert lib.count("\n" + fn + " {") == 1
    body = lib.split("\nmj_commit_push() {")[1].split("\n}\n")[0]
    assert 'git -C "$dir" add -A' in body                           # the journal pushes still take everything in their clone
    # The append-only rule stays in the library for the journal pushes. The Kalshi push is the caller that does not use it.
    code = [ln for ln in (DEPLOY / "kalshi" / "push_status.sh").read_text().splitlines() if not ln.lstrip().startswith("#")]
    assert not any("mj_guard_append_only" in ln or "mj_commit_push " in ln for ln in code)
    assert any(ln.startswith("mj_commit_push_names ") for ln in code)
    work = home.tmp / "c"
    script = (f'. "{DEPLOY}/journal_lib.sh"; mj_remote "{home.origin}" x; mj_sync "{work}" "$MJ_REMOTE" b; '
              f'echo 1 > "{work}/named.json"; echo 2 > "{work}/stray.json"; mj_commit_push_names "{work}" b Someone "one file" named.json')
    r = subprocess.run([BASH, "-euc", script], env=home.env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert _git("-C", str(home.origin), "ls-tree", "--name-only", "refs/heads/b", home=home.home).split() == ["named.json"]


# ---------------------------------------------------------------------------------------- nightly runner --

PY_STUB = r'''echo "python $* | data=${MANDEL_KALSHI_DATA-unset} jobs=${MANDEL_KALSHI_JOBS-unset} pythonpath=${PYTHONPATH-unset} cwd=$(pwd)" >> "$CALLS"
case "$*" in
  *" check-jobs") echo "check-jobs: ${CHECK_TEXT:-every file matches}"; exit "${CHECK_RC:-0}" ;;
  *" job "*) eval "rc=\${RC_$5:-0}"; exit "$rc" ;;
esac'''
PUSH_STUB = r'''echo "push $* | $(tr -d ' \n' < "$1/summary/nightly_run.json")" >> "$CALLS"; exit "${PUSH_RC:-0}"'''


class Night:
    """The nightly runner as written. The venv's python and the push are stubs that say how they were called."""

    def __init__(self, tmp_path, nightly_txt=None):
        self.h = Home(tmp_path)
        self.dir, self.log = tmp_path / "checkout", tmp_path / "calls.log"
        self.jobs = self.h.home / "mandel-kalshi-jobs"
        self.jobs.mkdir()
        _stub(self.dir / ".venv" / "bin" / "python", PY_STUB)
        _stub(self.dir / "deploy" / "kalshi" / "push_status.sh", PUSH_STUB)
        if nightly_txt is not None:
            (self.jobs / "nightly.txt").write_bytes(nightly_txt.encode())

    def run(self, **env):
        return subprocess.run([BASH, str(DEPLOY / "kalshi" / "nightly.sh"), str(self.dir), str(self.h.data), str(self.h.origin), str(self.h.origin)],
                              env={**self.h.env, "CALLS": str(self.log), **env}, capture_output=True, text=True, timeout=120)

    def started(self):
        return [c.split(" | ")[0].split(" job ")[1] for c in _calls(self.log, "python ") if " job " in c]

    def record(self):
        return json.loads((self.h.summary / "nightly_run.json").read_text())


@pytest.mark.parametrize("rc", [3, 4])
def test_nightly_stops_at_the_first_refused_module_and_still_pushes(tmp_path, rc):
    n = Night(tmp_path, "mod_a\nmod_b\nmod_c\n")
    r = n.run(RC_mod_b=str(rc))
    assert n.started() == ["mod_a", "mod_b"]                        # mod_c would have signed one more request
    assert r.returncode != 0 and len(_calls(n.log, "push ")) == 1
    assert n.record()["modules"] == [{"module": "mod_a", "exit": 0}, {"module": "mod_b", "exit": rc}]
    assert "the modules after mod_b are not started tonight" in r.stdout


def test_nightly_records_each_module_s_exit_code_and_fails_when_one_failed(tmp_path):
    n = Night(tmp_path, "# the nightly re-score\nmod_a\n\nmod_b\nmod_c\n")
    r = n.run(RC_mod_b="1", RC_mod_c="5")
    assert n.started() == ["mod_a", "mod_b", "mod_c"] and r.returncode != 0
    rec = n.record()
    assert rec["modules"] == [{"module": "mod_a", "exit": 0}, {"module": "mod_b", "exit": 1}, {"module": "mod_c", "exit": 5}]
    assert rec["at"].endswith("Z") and len(rec["at"]) == 20 and sorted(rec) == ["at", "modules", "note", "unusable_lines"]
    push = _calls(n.log, "push ")
    assert len(push) == 1 and '"exit":5' in push[0]                 # the record was written before the push took it
    assert push[0].startswith(f"push {n.h.data} {n.h.origin} {n.h.origin} ")
    assert [p.name for p in n.h.summary.iterdir()] == ["nightly_run.json"]    # no temporary file left behind
    n2 = Night(tmp_path / "second", "mod_a\nmod_b\n")
    r = n2.run()
    assert r.returncode == 0 and n2.record()["modules"] == [{"module": "mod_a", "exit": 0}, {"module": "mod_b", "exit": 0}]
    assert n2.run(PUSH_RC="1").returncode != 0                      # a push that failed still fails the unit


@pytest.mark.parametrize("text", ["mod_a\nmod_b", "mod_a\r\nmod_b\r\n", "mod_a \n\tmod_b\n", "\n# first\nmod_a\n\n  # second\nmod_b"])
def test_nightly_runs_an_unterminated_last_line_and_crlf_names(tmp_path, text):
    n = Night(tmp_path, text)
    r = n.run()
    assert n.started() == ["mod_a", "mod_b"] and r.returncode == 0, r.stdout + r.stderr


def test_nightly_says_which_lines_it_could_not_use_and_fails(tmp_path):
    n = Night(tmp_path, "mod_a # the base run\nmod b\nmod_c\nos.path\n$(touch x)\n")
    r = n.run()
    assert n.started() == ["mod_c"] and r.returncode != 0 and n.record()["unusable_lines"] == 4
    for shown in ("mod_a\\ #\\ the\\ base\\ run", "mod\\ b", "os.path", "\\$\\(touch\\ x\\)"):
        assert f"skipped (not a module name): {shown}" in r.stdout
    n2 = Night(tmp_path / "second", "mod_a\rmod_b\n")              # a bare carriage return inside a line is not a line end
    r = n2.run()
    assert n2.started() == [] and r.returncode != 0 and "$'mod_a\\rmod_b'" in r.stdout


@pytest.mark.parametrize("text", [None, "", "# nothing yet\n\n"])
def test_nightly_with_no_module_to_run_still_pushes_and_then_fails(tmp_path, text):
    n = Night(tmp_path, text)
    r = n.run()
    assert n.started() == [] and r.returncode != 0 and len(_calls(n.log, "push ")) == 1
    rec = n.record()
    assert rec["modules"] == [] and "no module" in rec["note"]


def test_nightly_refuses_the_whole_run_when_the_jobs_directory_is_not_the_approved_one(tmp_path):
    n = Night(tmp_path, "mod_a\nmod_b\n")
    r = n.run(CHECK_RC="7", CHECK_TEXT="not approved: mod_a.py: differs")
    assert n.started() == [] and r.returncode != 0 and len(_calls(n.log, "push ")) == 1
    assert "not approved: mod_a.py" in r.stdout                    # the reader's own lines reach the journal
    rec = n.record()
    assert rec["modules"] == [] and "approved list" in rec["note"] and "mod_a.py" not in json.dumps(rec)
    assert len(_calls(n.log, "python ")) == 1                       # the check, and nothing after it
    n2 = Night(tmp_path / "second", "mod_a\n")
    r = n2.run(CHECK_RC="1", CHECK_TEXT="Traceback")                # the check itself broke: still nothing is started
    assert n2.started() == [] and r.returncode != 0 and "could not be run" in n2.record()["note"] and len(_calls(n2.log, "push ")) == 1


def test_nightly_hands_jobs_and_push_the_same_data_directory(tmp_path):
    n = Night(tmp_path, "mod_a\n")
    n.h.envf.write_text(f"KALSHI_KEY_ID={KID}; touch {tmp_path}/ran-from-env-file\nMANDEL_KALSHI_DATA={tmp_path}/another-directory\n")
    r = n.run(MANDEL_KALSHI_DATA=str(tmp_path / "from-the-environment"), PYTHONPATH=str(n.jobs))
    assert r.returncode == 0, r.stdout + r.stderr
    job = next(c for c in _calls(n.log, "python ") if " job " in c)
    assert f"data={n.h.data} " in job and f"jobs={n.jobs} " in job and f"cwd={n.dir}" in job
    assert "pythonpath=unset" in job                                # the reader adds the jobs directory itself, behind every library
    assert job.startswith("python -B -m mandel.live.kalshi_read job mod_a ")
    assert _calls(n.log, "push ")[0].startswith(f"push {n.h.data} ")
    assert not (tmp_path / "ran-from-env-file").exists()            # the env file is not run as a script any more
    assert not (tmp_path / "another-directory").exists() and not (tmp_path / "from-the-environment").exists()


def test_nightly_with_the_real_reader_refuses_an_unapproved_jobs_directory_before_any_key(tmp_path):
    n = Night(tmp_path, "mk_draft_job\n")
    shutil.rmtree(n.dir)
    _stub(n.dir / ".venv" / "bin" / "python", f'exec "{sys.executable}" "$@"')
    (n.dir / "mandel").symlink_to(ROOT / "mandel")
    (n.dir / "deploy").symlink_to(DEPLOY)
    draft = "def job(reader, out):\n    (out / 'summary' / 'ran.json').write_text('{}')\n"
    (n.jobs / "mk_draft_job.py").write_text(draft)
    n.h.envf.unlink()                                               # no key is configured anywhere: none is needed to refuse
    r = n.run()
    assert r.returncode != 0, r.stdout + r.stderr
    assert "mk_draft_job.py: not on the approved list" in r.stdout and hashlib.sha256(draft.encode()).hexdigest() in r.stdout
    assert n.h.names() == ["nightly_run.json"] and not (n.h.summary / "ran.json").exists()
    rec = json.loads(n.h.show("nightly_run.json"))
    assert rec["modules"] == [] and "approved list" in rec["note"]
    (n.jobs / "mk_draft_job.py").unlink()                           # an empty directory matches; the module it names is not there
    r = n.run()
    assert r.returncode != 0 and json.loads(n.h.show("nightly_run.json"))["modules"] == [{"module": "mk_draft_job", "exit": 7}]
    assert not list(n.jobs.rglob("*.pyc")) and not list(n.h.data.glob("pace.*"))      # nothing was signed, nothing was sent


# ------------------------------------------------------------------------------------------- the installer --

def _tool_dir(bin_dir):
    """A PATH directory holding ONLY the real tools the installer may use: whatever would touch the system (apt-get,
    systemctl, sudo, timedatectl) has to be a stub put there by the test, or the script fails with 'command not found'."""
    bin_dir.mkdir()
    for t in REAL_TOOLS:
        real = next((p for p in (Path(d) / t for d in ("/usr/bin", "/bin", "/usr/local/bin")) if p.exists()), None) or shutil.which(t)
        assert real, t
        (bin_dir / t).symlink_to(real)


def _at_terminal(argv, env, typed):
    """Run ``argv`` with a pseudo-terminal as its controlling terminal (what /dev/tty opens) and ``typed`` already typed
    on it. typed=None means no terminal at all. Returns (returncode, output)."""
    kw = dict(env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if typed is None:
        p = subprocess.Popen(argv, start_new_session=True, **kw)
        out, _ = p.communicate(timeout=180)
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
        out, _ = p.communicate(timeout=180)
    finally:
        os.close(master)
        os.close(slave)
    return p.returncode, out.decode()


VENV_PYTHON = r'''echo "python $* | cwd=$(pwd) kid=${KALSHI_KEY_ID-unset} data=${MANDEL_KALSHI_DATA-unset} running=$(git -C "$HOME/mandel-kalshi" rev-parse HEAD 2>/dev/null)" >> "$CALLS"
case "$*" in
  *"-m pytest "*) echo "128 passed in 2.1s"; exit "${TEST_RC:-0}" ;;
  *" verify") cat "$KALSHI_KEY_FILE" > "$SEEN_KEY"; stat -c "keyfile mode=%a" "$KALSHI_KEY_FILE" >> "$CALLS"
              if [ -n "${VERIFY_STAMP:-}" ]; then printf '{"host": "api.elections.kalshi.com", "status": 401, "at": "%s"}\n' "$(date -u +%FT%TZ)" > "$MANDEL_KALSHI_DATA/refused.api.elections.kalshi.com.stamp"; fi
              printf '%s\n' "${VERIFY_TEXT:-verify: ok. The key signs and is read-only (scopes: read)}"; exit "${VERIFY_RC:-0}" ;;
  *" probe") mkdir -p "$MANDEL_KALSHI_DATA/summary"; echo '{"calls": 7}' > "$MANDEL_KALSHI_DATA/summary/probe.json"; exit "${PROBE_RC:-0}" ;;
  *" check-jobs") echo "check-jobs: ${CHECK_TEXT:-every file matches}"; exit "${CHECK_RC:-0}" ;;
esac'''


class Server:
    """A machine for the installer. It runs as written, except that every '/etc/' in its own text points into tmp_path."""

    def __init__(self, tmp_path):
        self.tmp, self.home, self.bin, self.etc = tmp_path, tmp_path / "home", tmp_path / "bin", tmp_path / "etc"
        self.units_dir = self.etc / "systemd" / "system"
        for d in (self.home, self.units_dir, tmp_path / "tmp"):
            d.mkdir(parents=True)
        _tool_dir(self.bin)
        self.log, self.seen_key = tmp_path / "calls.log", tmp_path / "seen-key"
        self.envf, self.pem = self.etc / "mandel-kalshi.env", self.etc / "mandel-kalshi.pem"
        self.data, self.dir = self.home / "mandel-kalshi-data", self.home / "mandel-kalshi"
        tee = shutil.which("tee")
        (self.bin / "tee").unlink()
        _stub(self.bin / "tee", 'for a in "$@"; do case "$a" in *mandel-kalshi.env) if [ -e "$a" ]; then stat -c "env file before the write: mode=%a" "$a" >> "$CALLS"; '
                                f'else echo "env file before the write: absent" >> "$CALLS"; fi ;; esac; done\nexec {tee} "$@"')
        _stub(self.bin / "apt-get", 'echo "apt-get $*" >> "$CALLS"')
        _stub(self.bin / "sudo", 'exec "$@"')
        _stub(self.bin / "systemctl", 'echo "systemctl $*" >> "$CALLS"')
        _stub(self.bin / "timedatectl", 'case "$*" in *NTPSynchronized*) echo "${CLOCK:-yes}" ;; *) echo "timedatectl $*" >> "$CALLS" ;; esac')
        _stub(self.bin / "python3", f'if [ "$1" = -m ] && [ "$2" = venv ]; then mkdir -p "$3/bin"; cp "{self.bin}/venv-python" "$3/bin/python"; '
                                    f'cp "{self.bin}/venv-pip" "$3/bin/pip"; exit 0; fi\nexec "{sys.executable}" "$@"')
        _stub(self.bin / "venv-pip", 'echo "pip $*" >> "$CALLS"')
        _stub(self.bin / "venv-python", VENV_PYTHON)
        self.github, src = tmp_path / "github.git", tmp_path / "source"
        _git("init", "-q", "-b", "main", str(src), home=self.home)
        shutil.copytree(DEPLOY, src / "deploy")
        (src / "tests").mkdir()
        (src / "tests" / "test_mandel_kalshi_read.py").write_text("def test_placeholder():\n    pass\n")
        _git("add", "-A", cwd=src, home=self.home)
        _git("commit", "-q", "-m", "the commit before", cwd=src, home=self.home)
        self.older = _git("rev-parse", "HEAD", cwd=src, home=self.home)
        (src / "NEWER").write_text("x\n")
        _git("add", "-A", cwd=src, home=self.home)
        _git("commit", "-q", "-m", "the branch tip", cwd=src, home=self.home)
        self.tip = _git("rev-parse", "HEAD", cwd=src, home=self.home)
        _git("clone", "-q", "--bare", str(src), str(self.github), home=self.home)
        self.env = {"PATH": str(self.bin), "HOME": str(self.home), "LC_ALL": "C", "CALLS": str(self.log), "SEEN_KEY": str(self.seen_key),
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "GIT_ALLOW_PROTOCOL": "file", "REPO": str(self.github),
                    "SSH_REPO": str(self.github), "BRANCH": "main", "PIN": self.tip, "TMPDIR": str(tmp_path / "tmp"), "CLOCK_WAIT_S": "0",
                    "MANDEL_KALSHI_ENV": str(self.envf)}

    def install(self, typed=None, **env):
        copy = self.tmp / "install-kalshi.sh"
        copy.write_text((DEPLOY / "kalshi" / "install.sh").read_text().replace("/etc/", f"{self.etc}/"))
        return _at_terminal([BASH, str(copy)], {**self.env, **env}, typed)

    def calls(self, prefix=""):
        return _calls(self.log, prefix)

    def reader_commands(self):
        """The reader commands the installer ran, in order."""
        ran = [c.split(" | ")[0] for c in self.calls("python ")]
        return [c.split(" mandel.live.kalshi_read ")[1] for c in ran if " -m mandel.live.kalshi_read " in c]

    def units(self):
        return sorted(p.name for p in self.units_dir.iterdir())

    def unit(self, name):
        return (self.units_dir / name).read_text().splitlines()

    def head(self):
        return _git("-C", str(self.dir), "rev-parse", "HEAD", home=self.home)

    def key_here(self, pem=OLD_PEM, data=None, kid=KID):
        """Key files as an earlier, verified install left them."""
        self.pem.write_text(pem)
        self.envf.write_text(f"KALSHI_KEY_ID={kid}\nKALSHI_KEY_FILE={self.pem}\nMANDEL_KALSHI_DATA={data or self.data}\n")
        for f in (self.pem, self.envf):
            f.chmod(0o600)

    def nothing_of_the_pasted_key_is_left(self, out):
        left = [p for p in self.tmp.rglob("*") if p.is_file() and p != self.seen_key and p.stat().st_size < 100_000 and SECRET in p.read_text(errors="replace")]
        return left == [] and SECRET not in out


TYPED = (KID + "\n" + PEM).encode()
UNITS = ["mandel-kalshi-nightly.service", "mandel-kalshi-nightly.timer", "mandel-kalshi-push.service", "mandel-kalshi-push.timer"]


def test_kalshi_installer_first_install_stores_a_verified_key_and_writes_sandboxed_units(tmp_path):
    m = Server(tmp_path)
    rc, out = m.install(TYPED)
    assert rc == 0, out
    assert m.head() == m.tip and m.seen_key.read_text() == PEM      # the check ran on the pasted key before it was stored
    assert m.pem.read_text() == PEM and m.envf.read_text() == f"KALSHI_KEY_ID={KID}\nKALSHI_KEY_FILE={m.pem}\nMANDEL_KALSHI_DATA={m.data}\n"
    assert all(oct(f.stat().st_mode & 0o777) == "0o600" for f in (m.pem, m.envf))
    assert m.calls("env file before the write") == ["env file before the write: mode=600"] and "keyfile mode=600" in m.calls()
    assert SECRET not in out and SECRET not in m.log.read_text() and not [p for p in (tmp_path / "tmp").iterdir()]
    assert m.units() == UNITS
    push, night = m.unit("mandel-kalshi-push.service"), m.unit("mandel-kalshi-nightly.service")
    clone, known = m.home / "mandel-kalshi-push", m.home / ".ssh" / "known_hosts"
    for unit in (push, night):
        for line in ("After=network-online.target time-sync.target", "Wants=network-online.target", "Type=oneshot", "NoNewPrivileges=yes",
                     "PrivateTmp=yes", "PrivateDevices=yes", "ProtectSystem=strict", "Environment=PYTHONDONTWRITEBYTECODE=1"):
            assert line in unit, line
        assert sum(ln.startswith("TimeoutStartSec=") for ln in unit) == 1 and sum(ln.startswith("User=") for ln in unit) == 1
        assert any(ln.startswith("InaccessiblePaths=") and "mandel-live.env" in ln and "mandel-paper.env" in ln for ln in unit)
    assert "TimeoutStartSec=10min" in push and "TimeoutStartSec=22h" in night
    assert f"ReadWritePaths=-{clone} -{known}" in push and f"ReadWritePaths=-{m.data} -{clone} -{known}" in night
    assert f"InaccessiblePaths=-{m.pem}" in push                    # the push has no use for the private key
    assert f"ExecStart=/bin/bash {m.dir}/deploy/kalshi/push_status.sh {m.data} {m.github} {m.github}" in push
    assert f"ExecStart=/bin/bash {m.dir}/deploy/kalshi/nightly.sh {m.dir} {m.data} {m.github} {m.github}" in night
    assert "OnCalendar=*-*-* 19:40 America/New_York" in m.unit("mandel-kalshi-push.timer")
    assert "OnCalendar=*-*-* 00:20 UTC" in m.unit("mandel-kalshi-nightly.timer")
    assert clone.is_dir() and (m.data / "raw").is_dir()             # what the units may write to exists before they run
    sysctl = m.calls("systemctl ")
    assert sysctl == ["systemctl daemon-reload", "systemctl enable -q --now mandel-kalshi-push.timer mandel-kalshi-nightly.timer"]
    assert m.reader_commands() == ["verify", "probe"]               # no jobs directory yet: nothing to check
    r = subprocess.run(["git", "-C", str(m.github), "ls-tree", "--name-only", f"refs/heads/{BRANCH}"], capture_output=True, text=True)
    assert r.stdout.split() == ["probe.json"]                       # the first push went through


@pytest.mark.parametrize("pin", ["0123abc", "main", "HEAD", "0123ABCDEF0123ABCDEF0123ABCDEF0123ABCDEF", ""])
def test_kalshi_installer_takes_only_a_full_commit_id(tmp_path, pin):
    m = Server(tmp_path)
    rc, out = m.install(TYPED, PIN=pin)
    assert rc != 0 and not m.dir.exists() and m.calls() == [] and m.units() == [] and not m.envf.exists()
    m2 = Server(tmp_path / "second")
    rc, out = m2.install(TYPED, PIN="0" * 40)                       # well formed, and not a commit of this repository
    assert rc != 0 and "not a commit" in out and m2.units() == [] and not m2.envf.exists() and m2.calls("python ") == []


@pytest.mark.parametrize("name, value", [("DATA", "/mnt/my disk/kalshi"), ("DATA", "/mnt/$(touch x)"), ("DATA", "relative/dir"), ("DATA", "/a/../b"),
                                         ("DIR", "/opt/it's here"), ("DIR", "/opt/a;b"), ("REPO", "https://example.com/x.git; touch x"),
                                         ("SSH_REPO", "git@example.com:a b.git"), ("REPO", "-oProxyCommand"), ("BRANCH", "-d")])
def test_kalshi_installer_refuses_a_path_or_an_address_a_unit_line_could_not_carry(tmp_path, name, value):
    m = Server(tmp_path)
    rc, out = m.install(TYPED, **{name: value})
    assert rc != 0 and name in out and "Nothing was changed" in out
    assert not m.dir.exists() and m.calls() == [] and m.units() == [] and not m.envf.exists() and not m.pem.exists()


@pytest.mark.parametrize("kid", ["abc; touch X", "abc$(touch X)", "abc def-0000-1111", "short", "", "`touch X`-0000-1111"])
def test_kalshi_installer_refuses_a_key_id_with_shell_characters(tmp_path, kid):
    m = Server(tmp_path)
    rc, out = m.install((kid + "\n" + PEM).encode())
    assert rc != 0 and "not a Key ID" in out
    assert not m.envf.exists() and not m.pem.exists() and m.units() == [] and not list(tmp_path.rglob("X"))
    assert m.calls("python ") == [c for c in m.calls("python ") if "pytest" in c]          # the reader was never run with it
    assert m.nothing_of_the_pasted_key_is_left(out)


def test_kalshi_installer_stores_nothing_when_what_was_pasted_is_not_a_key(tmp_path):
    m = Server(tmp_path)
    rc, out = m.install((KID + "\n" + SECRET + "\n-----END PRIVATE KEY-----\n").encode())
    assert rc != 0 and "not a key file" in out and not m.envf.exists() and not m.pem.exists() and m.units() == []
    assert m.reader_commands() == [] and m.nothing_of_the_pasted_key_is_left(out)


def test_kalshi_installer_leaves_a_stored_key_id_it_cannot_use(tmp_path):
    m = Server(tmp_path)
    m.key_here(kid='"quoted-by-hand-0000"')
    before = (m.pem.read_text(), m.envf.read_text())
    rc, out = m.install(None)
    assert rc != 0 and "REKEY=1" in out and (m.pem.read_text(), m.envf.read_text()) == before
    assert m.reader_commands() == [] and m.units() == []


@pytest.mark.parametrize("rc_verify", [1, 3, 4, 5])
def test_kalshi_installer_removes_a_pasted_key_it_could_not_verify(tmp_path, rc_verify):
    m = Server(tmp_path)
    said = "REFUSED: this key can write (scopes seen: read, write::trade)" if rc_verify == 3 else "stopped: 401 on GET /api_keys: stopped, not retried"
    rc, out = m.install(TYPED, VERIFY_RC=str(rc_verify), VERIFY_TEXT=said, VERIFY_STAMP="1" if rc_verify == 4 else "")
    assert rc == rc_verify and m.seen_key.read_text() == PEM       # it was checked, and that is all that was done with it
    assert not m.envf.exists() and not m.pem.exists() and m.units() == [] and m.calls("systemctl ") == []
    assert m.nothing_of_the_pasted_key_is_left(out) and "NOT stored" in out
    if rc_verify == 3:
        assert "scopes seen: read, write::trade" in out and "read scope only" in out
    else:
        for cause in ("Key ID", "clock", "venue"):
            assert cause in out
    assert (STAMP in out) == (rc_verify == 4)                       # the refusal's stamp is named, so the next try is not a puzzle


def test_kalshi_installer_keeps_the_old_pair_on_a_failed_rekey_and_replaces_it_on_a_good_one(tmp_path):
    m = Server(tmp_path)
    m.key_here()
    before = (m.pem.read_text(), m.envf.read_text())
    rc, out = m.install(("another-key-9999-8888\n" + PEM).encode(), REKEY="1", VERIFY_RC="4")
    assert rc == 4 and (m.pem.read_text(), m.envf.read_text()) == before and m.units() == []
    assert m.seen_key.read_text() == PEM and "unchanged" in out and m.nothing_of_the_pasted_key_is_left(out)
    assert " kid=another-key-9999-8888 " in next(c for c in m.calls("python ") if c.split(" | ")[0].endswith(" verify"))
    rc, out = m.install(("another-key-9999-8888\n" + PEM).encode(), REKEY="1")
    assert rc == 0, out
    assert m.pem.read_text() == PEM and "KALSHI_KEY_ID=another-key-9999-8888\n" in m.envf.read_text() and m.units() == UNITS


@pytest.mark.parametrize("rc_verify, said", [(3, "REFUSED: this key has a scope this reader does not know (scopes seen: read, trade)"),
                                             (4, "stopped: 403 on GET /api_keys: stopped, not retried"), (1, "stopped: OSError")])
def test_kalshi_installer_on_an_upgrade_leaves_key_files_that_fail_the_check_and_stops_before_the_units(tmp_path, rc_verify, said):
    m = Server(tmp_path)
    m.key_here()
    before = (m.pem.read_text(), m.envf.read_text())
    rc, out = m.install(None, VERIFY_RC=str(rc_verify), VERIFY_TEXT=said)       # no terminal: nothing is asked on an upgrade
    assert rc == rc_verify and (m.pem.read_text(), m.envf.read_text()) == before
    assert m.units() == [] and m.calls("systemctl ") == [] and "left in place" in out and said in out
    assert m.seen_key.read_text() == OLD_PEM and f" kid={KID} " in next(c for c in m.calls("python ") if c.split(" | ")[0].endswith(" verify"))
    assert m.head() == m.tip                                        # the code that refuses such a key is in place


def test_kalshi_installer_on_an_upgrade_keeps_the_key_and_rewrites_the_units(tmp_path):
    m = Server(tmp_path)
    m.key_here()
    (m.home / "mandel-kalshi-jobs").mkdir()
    before = (m.pem.read_text(), m.envf.read_text())
    (m.data / "summary").mkdir(parents=True)
    (m.data / "summary" / "notes.json.swp").write_text("an editor's swap file")
    rc, out = m.install(None, CHECK_RC="7", CHECK_TEXT="not approved: draft.py: not on the approved list", PROBE_RC="4")
    assert rc == 0, out
    assert "probe stopped early" in out and "not pushed: notes.json.swp" in out and "the first push did not go through" in out
    assert (m.pem.read_text(), m.envf.read_text()) == before and m.units() == UNITS and "kept" in out
    assert m.reader_commands() == ["verify", "probe", "check-jobs"]
    assert "not approved: draft.py" in out and "starts no module" in out       # said at install time, not first at 00:20 UTC


def test_kalshi_installer_rerun_with_another_data_directory_or_user_stops_before_anything_changes(tmp_path):
    m = Server(tmp_path)
    rc, out = m.install(TYPED, PIN=m.older)
    assert rc == 0 and m.head() == m.older
    units = {u: (m.units_dir / u).read_text() for u in m.units()}
    n = len(m.calls())
    for env in ({"DATA": str(m.home / "bigger-disk")}, {"DATA": str(m.home / "bigger-disk"), "REKEY": "1"}):
        rc, out = m.install(TYPED, **env)
        assert rc != 0 and "same" in out and str(m.data) in out and "Nothing was changed" in out
        assert m.head() == m.older and len(m.calls()) == n and {u: (m.units_dir / u).read_text() for u in m.units()} == units
        assert not (m.home / "bigger-disk").exists() and m.envf.read_text().endswith(f"MANDEL_KALSHI_DATA={m.data}\n")
    real_id = shutil.which("id")
    (m.bin / "id").unlink()
    _stub(m.bin / "id", f'if [ "$1" = -un ]; then echo someoneelse; else exec {real_id} "$@"; fi')
    rc, out = m.install(TYPED)
    assert rc != 0 and "someoneelse" in out and "Nothing was changed" in out
    assert m.head() == m.older and len(m.calls()) == n and {u: (m.units_dir / u).read_text() for u in m.units()} == units


def test_kalshi_installer_tests_a_new_commit_beside_the_running_checkout_and_moves_only_when_it_passes(tmp_path):
    m = Server(tmp_path)
    rc, out = m.install(TYPED, PIN=m.older)
    assert rc == 0 and m.head() == m.older
    units = {u: (m.units_dir / u).read_text() for u in m.units()}
    n = len(m.calls("systemctl "))
    rc, out = m.install(None, TEST_RC="1")
    assert rc != 0 and m.head() == m.older and "stays at" in out    # the timers went on running the tested commit throughout
    assert not Path(str(m.dir) + ".next").exists() and len(m.calls("systemctl ")) == n
    assert {u: (m.units_dir / u).read_text() for u in m.units()} == units
    tests = [c for c in m.calls("python ") if "-m pytest" in c]
    assert f"cwd={m.dir}.next " in tests[-1] and f"running={m.older}" in tests[-1]
    assert "tests/test_mandel_kalshi_read.py" in tests[-1]
    work = tmp_path / "work"
    _git("clone", "-q", str(m.github), str(work), home=m.home)
    _git("rm", "-q", "deploy/kalshi/approved_jobs.sha256", cwd=work, home=m.home)
    _git("commit", "-q", "-m", "a commit that lost the approved list", cwd=work, home=m.home)
    _git("push", "-q", "origin", "HEAD:main", cwd=work, home=m.home)
    n_tests = len([c for c in m.calls("python ") if "-m pytest" in c])
    rc, out = m.install(None, PIN=_git("rev-parse", "HEAD", cwd=work, home=m.home))
    assert rc != 0 and m.head() == m.older and "stays at" in out
    assert len([c for c in m.calls("python ") if "-m pytest" in c]) == n_tests              # refused before the tests were even run
    rc, out = m.install(None)
    assert rc == 0 and m.head() == m.tip and not Path(str(m.dir) + ".next").exists()
    tests = [c for c in m.calls("python ") if "-m pytest" in c]
    assert f"cwd={m.dir}.next " in tests[-1] and f"running={m.older}" in tests[-1]         # still the old commit while the new one was tested


def test_kalshi_installer_stops_when_the_clock_is_not_synchronised(tmp_path):
    m = Server(tmp_path)
    rc, out = m.install(TYPED, CLOCK="no")
    assert rc != 0 and "clock" in out and "Nothing was changed" in out
    assert not m.dir.exists() and not m.envf.exists() and m.units() == [] and m.calls("python ") == []
    assert m.calls("timedatectl ") == ["timedatectl set-ntp true"]  # it tried to turn time sync on before giving up


def test_kalshi_installer_waits_for_a_clock_that_is_about_to_be_synchronised(tmp_path):
    m = Server(tmp_path)
    (m.bin / "sleep").unlink()
    _stub(m.bin / "sleep", 'echo "sleep $*" >> "$CALLS"')
    _stub(m.bin / "timedatectl", 'case "$*" in *NTPSynchronized*) if [ -e "$HOME/ntp-on" ] && [ "$(grep -c "^sleep" "$CALLS")" -ge 2 ]; '
                                 'then echo yes; else echo no; fi ;; *) echo "timedatectl $*" >> "$CALLS"; : > "$HOME/ntp-on" ;; esac')
    rc, out = m.install(TYPED, CLOCK_WAIT_S="30")
    assert rc == 0, out
    assert m.calls("timedatectl ") == ["timedatectl set-ntp true"] and m.calls("sleep ") == ["sleep 5", "sleep 5"]
    assert m.calls().index("timedatectl set-ntp true") < m.calls().index("sleep 5") and m.units() == UNITS


def test_kalshi_installer_asks_for_no_key_while_a_refusal_of_today_is_on_record(tmp_path):
    m = Server(tmp_path)
    m.data.mkdir()
    today = subprocess.run(["date", "-u", "+%FT%TZ"], capture_output=True, text=True).stdout.strip()
    (m.data / STAMP).write_text(json.dumps({"host": "api.elections.kalshi.com", "status": 401, "at": today}) + "\n")
    rc, out = m.install(TYPED)
    assert rc != 0 and STAMP in out and "No key was asked for" in out and "Kalshi Key ID" not in out
    assert not m.envf.exists() and m.units() == [] and not m.seen_key.exists()
    (m.data / STAMP).write_text("not a stamp anyone can read\n")     # it counts for the day it was written, as the reader has it
    rc, out = m.install(TYPED)
    assert rc != 0 and "No key was asked for" in out and not m.envf.exists()
    (m.data / STAMP).write_text(json.dumps({"host": "api.elections.kalshi.com", "status": 401, "at": "2020-01-01T00:00:00Z"}) + "\n")
    rc, out = m.install(TYPED)
    assert rc == 0, out


def test_the_installer_header_says_how_to_remove_the_reader_and_what_ends_the_key(tmp_path):
    text = (DEPLOY / "kalshi" / "install.sh").read_text()
    head = text.split("set -euo pipefail")[0]
    removal = head.split("Remove it")[1]
    for needed in ("systemctl disable --now mandel-kalshi-push.timer mandel-kalshi-nightly.timer",
                   "systemctl stop mandel-kalshi-nightly.service mandel-kalshi-push.service", "/etc/mandel-kalshi.env", "/etc/mandel-kalshi.pem",
                   "mandel-kalshi-push.service", "mandel-kalshi-nightly.service", "mandel-kalshi-push.timer", "mandel-kalshi-nightly.timer",
                   "daemon-reload", "kalshi.com"):
        assert needed in removal, needed
    assert "ends" in removal and "40-character" in head
    assert ". \"$ENVF\"" not in text and "source " not in text      # the env file is data: it is never run
    assert "\u2014" not in text + (DEPLOY / "kalshi" / "nightly.sh").read_text() + (DEPLOY / "kalshi" / "push_status.sh").read_text()
