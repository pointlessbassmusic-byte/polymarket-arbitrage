#!/usr/bin/env bash
# Rebuild Mandel's box in one command: a fresh Ubuntu 24.04 Linode (python3 must be 3.12 or later: Ubuntu 22.04's 3.10
# is refused before anything is installed), as root or as a user with sudo (do not put sudo in front: the script calls
# it where it is needed). Safe to re-run; a second run changes nothing it finds done.
#
#   curl -fsSL https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/claude/mandel-genesis/deploy/bootstrap.sh | PIN=<commit> bash
#
# PIN is required: the commit every checkout is pinned to (the forward tests' code must not move by accident).
#
# What it does:
#   1. apt: git, curl, python3-venv, tzdata, the ssh client; then python3 >= 3.12 is checked again
#   2. the clock: stops unless timedatectl says it is synchronised (a live order phase refuses on a clock more than
#      30 seconds from Alpaca's, and every timer here is a wall-clock time)
#   3. a bootstrap checkout ~/mandel-bootstrap at PIN, so the installers that run are the ones that commit carries
#   4. the deploy key ~/.ssh/mandel_journal (ed25519, no passphrase), created if absent. It prints the PUBLIC key and
#      the repository page where you add it with write access, waits for Enter, and proves the key can push (a dry
#      run: nothing is written) before going on. The nightly pushes are the only copy of the journals off the box.
#   5. deploy/paper/install.sh, then deploy/capture/install.sh, at PIN. Each asks for its Alpaca PAPER keys at a
#      hidden prompt, restores its state from the journal branches (deploy/seed_state.sh), checks that the account
#      those keys open holds what the restored state names, and only then enables timers.
#   6. the timers, and what to do next
# The LIVE installer (deploy/live/install.sh, real money) is not run from here, on purpose: it is its own decision.
# Nothing secret is printed or logged: the private key is never read back, and the Alpaca keys never pass through here.
set -euo pipefail

main() {
  local KEY SUDO os full err created tries
  # Not 'local': a local of the same name would hide the caller's REPO, BRANCH, ... and the defaults would always win.
  REPO=${REPO:-https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git}
  SSH_REPO=${SSH_REPO:-git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git}
  BRANCH=${BRANCH:-claude/mandel-genesis}
  BOOT=${BOOT:-$HOME/mandel-bootstrap}
  KEY=$HOME/.ssh/mandel_journal
  KEYS_PAGE=${KEYS_PAGE:-https://github.com/pointlessbassmusic-byte/polymarket-arbitrage/settings/keys}
  CLOCK_WAIT_S=${CLOCK_WAIT_S:-60}
  PIN=${PIN:-}

  if ! [[ "$PIN" =~ ^[0-9a-f]{7,40}$ ]]; then
    echo "refusing: PIN=<commit> is required (7 to 40 hex digits), e.g.  curl -fsSL .../deploy/bootstrap.sh | PIN=0123abc bash" >&2
    echo "Nothing was installed or changed." >&2
    exit 2
  fi
  SUDO=""
  if [ "$(id -u)" != 0 ]; then
    command -v sudo >/dev/null || { echo "refusing: not root and no sudo on this box" >&2; exit 1; }
    SUDO=sudo
  fi
  os=$( . /etc/os-release 2>/dev/null; echo "${ID:-unknown} ${VERSION_ID:-}" )
  case $os in "ubuntu 24.04") ;; *) echo "   note: written for Ubuntu 24.04; this box says '$os'" ;; esac
  # Python 3.12 or later. The paper runner runs on 3.10, but the capture installer's own gate does not: three experiment
  # modules on the CLI's import path use f-string quoting that only parses from 3.12 (mandel/experiments/batch6c_macro.py,
  # batch7_crypto.py, batch13_intraday_a.py). On Ubuntu 22.04 (python 3.10) the paper installer went through and
  # enabled its timers, then the capture installer died at its tests: no captures, no shadow record, and the GLD and
  # TLT spreads unmanaged. Refused here, before step 1 changes anything; checked again after it for a box that had no
  # python3 yet.
  py_ok() { python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' >/dev/null 2>&1; }
  py_refuse() {
    echo "refusing: python3 on this box is '$(python3 -V 2>&1 || true)'; Mandel's capture installer needs 3.12 or later, which is" >&2
    echo "what Ubuntu 24.04 ships. Rebuild the Linode on Ubuntu 24.04 LTS and run this again. $1" >&2
    exit 1
  }
  if command -v python3 >/dev/null 2>&1 && ! py_ok; then py_refuse "Nothing was installed or changed."; fi

  echo "== 1. packages (git, curl, python3-venv, tzdata, ssh client)"
  # stdin from /dev/null throughout: under 'curl ... | bash' stdin is this script, and a child that reads it eats it.
  # A fresh box runs its own apt job in its first minutes (unattended upgrades hold the lists lock): wait for it, up to
  # two minutes, instead of stopping at "Could not get lock" with nothing installed.
  tries=0
  until $SUDO env DEBIAN_FRONTEND=noninteractive apt-get update -qq </dev/null >/dev/null; do
    tries=$((tries + 1))
    [ "$tries" -lt 6 ] || { echo "refusing: apt-get update failed six times (its error is above). Nothing was installed or changed." >&2; exit 1; }
    echo "   apt-get update did not finish (another apt run on a new box holds its lock?): attempt $tries of 6, waiting 20 s"
    sleep 20
  done
  $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq -o DPkg::Lock::Timeout=600 git curl python3-venv tzdata openssh-client ca-certificates sudo </dev/null >/dev/null
  py_ok || py_refuse "Only the packages of step 1 were installed: no checkout, key, unit or timer."

  echo "== 2. clock"
  clock_ok() { [ "$(timedatectl show -p NTPSynchronized --value 2>/dev/null)" = yes ]; }
  if ! clock_ok; then
    echo "   not synchronised yet: turning NTP on and waiting up to $CLOCK_WAIT_S s"
    $SUDO timedatectl set-ntp true >/dev/null 2>&1 </dev/null || true
    tries=$((CLOCK_WAIT_S / 5))
    while [ "$tries" -gt 0 ] && ! clock_ok; do sleep 5; tries=$((tries - 1)); done
  fi
  if ! clock_ok; then
    echo "stopping: this box's clock is not synchronised (timedatectl: NTPSynchronized is not 'yes'). Nothing was installed." >&2
    echo "Run 'timedatectl status', fix time sync (sudo timedatectl set-ntp true; sudo systemctl restart systemd-timesyncd), then re-run." >&2
    exit 1
  fi
  echo "   synchronised: $(date -u +%FT%TZ) UTC"

  echo "== 3. bootstrap checkout at $PIN in $BOOT"
  export GIT_TERMINAL_PROMPT=0
  if [ ! -d "$BOOT/.git" ]; then git clone -q --branch "$BRANCH" "$REPO" "$BOOT" </dev/null; fi
  git -C "$BOOT" fetch -q origin "$BRANCH" </dev/null
  if ! git -C "$BOOT" checkout -q --detach "$PIN" 2>/dev/null; then
    echo "refusing: commit $PIN is not on branch $BRANCH of $REPO. Nothing was installed." >&2; exit 1
  fi
  full=$(git -C "$BOOT" rev-parse HEAD)
  for f in deploy/paper/install.sh deploy/capture/install.sh deploy/seed_state.sh deploy/journal_lib.sh; do
    [ -f "$BOOT/$f" ] || { echo "refusing: commit $PIN has no $f (it predates the rebuild fixes of 2026-12-10); pin a later commit. Nothing was installed." >&2; exit 1; }
  done
  echo "   $full"

  echo "== 4. deploy key $KEY"
  mkdir -p "$HOME/.ssh"; chmod 700 "$HOME/.ssh"
  created=0
  if [ ! -f "$KEY" ]; then
    ssh-keygen -q -t ed25519 -N "" -C "mandel box $(uname -n) $(date -u +%F)" -f "$KEY" </dev/null
    created=1; echo "   created (ed25519, no passphrase)"
  else
    echo "   exists: kept"
  fi
  chmod 600 "$KEY"
  [ -f "$KEY.pub" ] || ssh-keygen -y -f "$KEY" > "$KEY.pub" </dev/null
  # GitHub's Ed25519 host key, pinned, so the first unattended push neither stops at a question nor trusts whatever
  # answers: docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints
  # (read 2026-12-10; fingerprint SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU).
  if ! ssh-keygen -F github.com -f "$HOME/.ssh/known_hosts" >/dev/null 2>&1 </dev/null; then
    echo "github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl" >> "$HOME/.ssh/known_hosts"
  fi
  # The same command the push scripts use (deploy/journal_lib.sh): this key and no other, and never a question.
  export GIT_SSH_COMMAND="ssh -i '$KEY' -o IdentitiesOnly=yes -o BatchMode=yes"
  err=$(mktemp)
  # A dry-run push opens the write side of the repository and sends nothing. GitHub refuses that connection for a key
  # that is unknown or read-only (deploy keys are read-only unless "Allow write access" is ticked:
  # docs.github.com/en/authentication/connecting-to-github-with-ssh/managing-deploy-keys), so success proves write access.
  key_can_push() { git -C "$BOOT" push -q --dry-run "$SSH_REPO" "HEAD:refs/heads/bootstrap-probe" </dev/null >/dev/null 2>"$err"; }
  ask_for_key() {
    cat <<MSG

   Add this box's deploy key to the repository:

     1. open   $KEYS_PAGE
     2. click "Add deploy key", give it a title (e.g. mandel box $(date -u +%F)), paste the ONE line below
        into "Key", and tick "Allow write access"
     3. if the dead box's key is still listed there, delete it: its private half is gone with the box

$(cat "$KEY.pub")

MSG
    # From the terminal, not stdin: under 'curl ... | bash' stdin is this script.
    read -r -p "   Press Enter when the key is added (Ctrl-C stops here; re-running is safe): " _ </dev/tty \
      || { echo; echo "stopping: no terminal to wait on. Add the key above, then re-run." >&2; rm -f "$err"; exit 1; }
  }
  if [ "$created" = 1 ]; then ask_for_key; fi
  until key_can_push; do
    echo "   the key cannot push to $SSH_REPO yet. What git said:"; sed 's/^/     /' "$err"
    ask_for_key
  done
  rm -f "$err"
  echo "   proved: this key can push to the repository (a dry run; nothing was written)"

  cat <<MSG

   Have ready, for the hidden prompts that follow (nothing you type is echoed or logged):
     - the Alpaca PAPER keys of the SAME paper account the paper runner used before. Generate a new pair on that
       account's dashboard (the old pair died with the box). The restored journal and its open XSP spread are
       positions in that account; each installer compares the account with the restored state and stops, before
       any timer, when the account does not hold them.
     - for the widened sleeves, the same choice as before. On 2026-11-16 they shared the paper runner's account (its
       journal shows the GLD, TLT and USO legs beside the XSP ones), so: Enter, to reuse the paper runner's keys.

MSG
  # One ACCEPT_ACCOUNT_MISMATCH=1 in this shell would reach BOTH installers and wave through an account check nobody
  # looked at. It is not passed on: each installer has its own switch here, given only after reading that check's output.
  if [ -n "${ACCEPT_ACCOUNT_MISMATCH:-}" ]; then
    echo "   note: ACCEPT_ACCOUNT_MISMATCH is not passed on by the bootstrap. Use ACCEPT_PAPER_ACCOUNT_MISMATCH=1 or"
    echo "   ACCEPT_WIDE_ACCOUNT_MISMATCH=1, for the one account check whose output you have read."
  fi
  echo "== 5a. paper runner: deploy/paper/install.sh at $PIN"
  PIN=$full REPO=$REPO SSH_REPO=$SSH_REPO BRANCH=$BRANCH ACCEPT_ACCOUNT_MISMATCH=${ACCEPT_PAPER_ACCOUNT_MISMATCH:-} ACCEPT_HINT=ACCEPT_PAPER_ACCOUNT_MISMATCH bash "$BOOT/deploy/paper/install.sh" </dev/null
  echo "== 5b. captures, shadows, widened sleeves: deploy/capture/install.sh at $PIN"
  PIN=$full REPO=$REPO SSH_REPO=$SSH_REPO BRANCH=$BRANCH ACCEPT_ACCOUNT_MISMATCH=${ACCEPT_WIDE_ACCOUNT_MISMATCH:-} ACCEPT_HINT=ACCEPT_WIDE_ACCOUNT_MISMATCH bash "$BOOT/deploy/capture/install.sh" </dev/null

  echo "== 6. timers"
  systemctl list-timers 'mandel-*' --no-pager </dev/null || true
  cat <<MSG

Rebuilt at $full. Next:

  1. Read the 'restored' lines above: they say what came back from the journal branches, with line counts, and which
     spread each sleeve believes is open. Compare with the two Alpaca paper accounts (python -m mandel.live.runner
     status and python -m mandel.live.wide status printed them above).
  2. After 17:00 and 19:30 New York time on the next weekday, check the pushes landed:
       systemctl --failed; journalctl -u mandel-paper-journal -u mandel-capture-push -n 20 --no-pager
     A push that exits 2 found this box's record shorter than the branch's and pushed nothing: see
     mandel/OPERATIONS.md, "When the box goes silent, and rebuilding it".
  3. The live arm (T-744, real money) is a separate command, on purpose. When you decide to:
       curl -fsSL "https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/$full/deploy/live/install.sh" | PIN=$full bash
     It installs unarmed and prints the one line that arms it.
  4. So this does not happen again: autopay on the Linode account (that is what prevents a deletion), and Linode
     Backups for this box (they restore a living box's disk; they are deleted with the Linode). Cloud Manager, both.
MSG
}

main "$@"
