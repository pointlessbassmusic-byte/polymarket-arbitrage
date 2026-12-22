#!/usr/bin/env bash
# Install Mandel's READ-ONLY Kalshi reader on the server.
#
#   curl -fsSL https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/<commit>/deploy/kalshi/install.sh | PIN=<commit> bash
#
# PIN is the full 40-character commit id, the same one as in the address above.
# What it does, as the current user with sudo:
#   1. checks this server's clock: the venue refuses a request signed with a time that is off
#   2. tests the pinned commit in a second checkout BESIDE the running one (~/mandel-kalshi.next) with the venv
#      (httpx, cryptography, pytest). ~/mandel-kalshi, which the timers run from, moves to the commit only when the
#      reader's tests pass there
#   3. asks ONCE, on this terminal, for the Key ID and the private key (pasted, never shown)
#   4. 'verify': the key must sign, and it must be READ-ONLY (every scope is read or read::name). A key pasted in this
#      run is stored as /etc/mandel-kalshi.env and /etc/mandel-kalshi.pem (mode 600, owned by this user) only after it
#      passed. If the check does not pass, for any reason, the pasted key is dropped and nothing of it stays here.
#      Key files that were already here are checked the same way; if they fail they are left in place and this stops
#   5. 'probe': six public reads, summary written to ~/mandel-kalshi-data/summary
#   6. says whether the files in ~/mandel-kalshi-jobs match the approved list (deploy/kalshi/approved_jobs.sha256)
#   7. a nightly push (19:40 New York) of the summary directory only to branch kalshi/status. Raw data stays here.
#      And a nightly run (00:20 UTC) of the reviewed job modules listed in ~/mandel-kalshi-jobs/nightly.txt, then a push
# It installs no trading code, no order timer, and nothing that sends anything but GET.
# A second run must be by the same user with the same data directory. REKEY=1 asks for a new key.
#
# Remove it:
#   sudo systemctl disable --now mandel-kalshi-push.timer mandel-kalshi-nightly.timer
#   sudo systemctl stop mandel-kalshi-nightly.service mandel-kalshi-push.service
#   sudo rm -f /etc/mandel-kalshi.env /etc/mandel-kalshi.pem /etc/systemd/system/mandel-kalshi-push.service /etc/systemd/system/mandel-kalshi-push.timer /etc/systemd/system/mandel-kalshi-nightly.service /etc/systemd/system/mandel-kalshi-nightly.timer
#   sudo systemctl daemon-reload
# The second line stops a run that is under way: it loaded the key when it started, so removing the files alone would
# not end it. Deleting the key at kalshi.com is what ends its access. Removing it here only stops this server using it.
set -euo pipefail

REPO=${REPO:-https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git}
SSH_REPO=${SSH_REPO:-git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git}
BRANCH=${BRANCH:-claude/mandel-genesis}
PIN=${PIN:?set PIN=<commit>}
DIR=${DIR:-$HOME/mandel-kalshi}
DATA=${DATA:-$HOME/mandel-kalshi-data}
CLOCK_WAIT_S=${CLOCK_WAIT_S:-60}
USER_NAME=$(id -un)
SUDO=$([ "$(id -u)" = 0 ] && echo "" || echo sudo)
ENVF=/etc/mandel-kalshi.env
PEM=/etc/mandel-kalshi.pem
UNITS=/etc/systemd/system
J=$HOME/mandel-kalshi-push
JOBS=$HOME/mandel-kalshi-jobs
KNOWN=$HOME/.ssh/known_hosts
STAMP=$DATA/refused.api.elections.kalshi.com.stamp
KID_OK='^[A-Za-z0-9-]{8,64}$'
PATH_OK='^/[A-Za-z0-9_./-]+$'
ADDRESS_OK='^[A-Za-z0-9_./:@+~-]+$'

# ---- 0. what this run was given. Everything below is written into unit files and handed to commands, so a value
# with a blank, a quote or a shell character is refused here, before anything is changed.
if ! [[ "$PIN" =~ ^[0-9a-f]{40}$ ]]; then
  echo "refusing: PIN must be the full 40-character commit id (a short id or a branch name can come to mean another commit). Nothing was changed."
  exit 1
fi
for v in HOME DIR DATA; do
  if ! [[ "${!v}" =~ $PATH_OK ]] || [[ "${!v}" == *..* ]]; then
    echo "refusing: $v must be an absolute path made of letters, digits, _ . / and - only. Nothing was changed."
    exit 1
  fi
done
for v in REPO SSH_REPO BRANCH; do
  if ! [[ "${!v}" =~ $ADDRESS_OK ]] || [[ "${!v}" == -* ]]; then
    echo "refusing: $v has a character a repository address does not need (a blank, a quote, ; or \$), or starts with a hyphen. Nothing was changed."
    exit 1
  fi
done
# A second run writes the units from this run's user and data directory, while the key files keep those of the first
# run. If the two differ, the jobs write to one directory and the push reads another, with every unit green.
HAVE_KEY=0
if [ -f "$ENVF" ] && [ -f "$PEM" ]; then
  HAVE_KEY=1
  WAS_USER=$($SUDO stat -c %U "$ENVF")
  WAS_DATA=$($SUDO sed -n 's/^MANDEL_KALSHI_DATA=//p' "$ENVF" | head -n 1)
  if [ "$WAS_USER" != "$USER_NAME" ] || [ "$WAS_DATA" != "$DATA" ]; then
    echo "refusing: the reader on this server was installed by user '$WAS_USER' with the data directory '$WAS_DATA',"
    echo "and this run is by user '$USER_NAME' with '$DATA'. A second run must use the same user and the same directory:"
    echo "run it again as $WAS_USER with DATA=$WAS_DATA. To move the reader, remove it first (the lines at the top of"
    echo "this script), move the directory, and install again. Nothing was changed."
    exit 1
  fi
fi

echo "== 1. clock"
clock_ok() { [ "$(timedatectl show -p NTPSynchronized --value 2>/dev/null)" = yes ]; }
if ! clock_ok; then
  echo "   not synchronised yet: turning NTP on and waiting up to $CLOCK_WAIT_S s"
  $SUDO timedatectl set-ntp true >/dev/null 2>&1 </dev/null || true
  tries=$((CLOCK_WAIT_S / 5))
  while [ "$tries" -gt 0 ] && ! clock_ok; do sleep 5; tries=$((tries - 1)); done
fi
if ! clock_ok; then
  echo "stopping: this server's clock is not synchronised (timedatectl: NTPSynchronized is not 'yes'), and the venue refuses"
  echo "a request signed with a time that is off. Nothing was changed. Fix time sync, then run this again."
  exit 1
fi
echo "   synchronised: $(date -u +%FT%TZ)"

echo "== 2. checkout into $DIR"
export GIT_TERMINAL_PROMPT=0
if [ ! -d "$DIR/.git" ]; then git clone -q --branch "$BRANCH" "$REPO" "$DIR" </dev/null; fi
OLD=$(git -C "$DIR" rev-parse HEAD)
git -C "$DIR" fetch -q origin "$BRANCH" </dev/null
TARGET=$(git -C "$DIR" rev-parse -q --verify "$PIN^{commit}") \
  || { echo "refusing: $PIN is not a commit in $DIR (is it pushed to $BRANCH?). No key, unit or timer was touched."; exit 1; }
# The commit is checked out BESIDE the running checkout and tested there. $DIR, which the timers run from, moves only
# after the tests pass, so the 00:20 UTC run can never start from a commit that has not been tested on this server.
# pip leaves a library alone when the installed one already meets the requirement, so a second run does not change the
# libraries under the running checkout either. The tests run with the venv the timers use.
NEXT=$DIR.next
drop_next() { git -C "$DIR" worktree remove --force "$NEXT" >/dev/null 2>&1 || rm -rf "$NEXT"; }
drop_next; git -C "$DIR" worktree prune
git -C "$DIR" worktree add -q --detach "$NEXT" "$TARGET"
if ! ($SUDO apt-get install -y -o DPkg::Lock::Timeout=600 python3-venv >/dev/null </dev/null \
      && python3 -m venv "$DIR/.venv" </dev/null \
      && "$DIR/.venv/bin/pip" install -q "httpx>=0.25" "cryptography>=41" pytest </dev/null \
      && cd "$NEXT" \
      && bash -n deploy/kalshi/nightly.sh && bash -n deploy/kalshi/push_status.sh && bash -n deploy/journal_lib.sh \
      && [ -f deploy/kalshi/approved_jobs.sha256 ] \
      && "$DIR/.venv/bin/python" -B -m pytest -q -p no:cacheprovider tests/test_mandel_kalshi_read.py </dev/null); then
  echo "   the reader's tests did not pass at $PIN: the running checkout stays at $(git -C "$DIR" rev-parse --short "$OLD"),"
  echo "   and no key, unit or timer was touched"
  drop_next; exit 1
fi
drop_next
git -C "$DIR" checkout -q --detach "$TARGET"
echo "   pinned at $(git -C "$DIR" rev-parse --short HEAD), tested beside the running checkout before it moved"
mkdir -p "$DATA/raw" "$DATA/summary" "$J"

run() {  # the reader, with this run's Key ID and key file handed over as settings and nothing to read on stdin
  (cd "$DIR" && KALSHI_KEY_ID="$KID" KALSHI_KEY_FILE="$KEYFILE" MANDEL_KALSHI_DATA="$DATA" MANDEL_KALSHI_JOBS="$JOBS" \
     "$DIR/.venv/bin/python" -B -m mandel.live.kalshi_read "$@" </dev/null)
}
refused_on() {  # the UTC day of the refusal on record, read the way the reader reads it: its "at" time, else the file's own time
  local at
  at=$(sed -n 's/.*"at": *"\([0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\)T.*/\1/p' "$STAMP" 2>/dev/null | head -n 1)
  if [ -z "$at" ]; then at=$(date -u -r "$STAMP" +%F 2>/dev/null) || at=""; fi
  printf '%s' "$at"
}
causes() {
  echo "   Usual causes: a Key ID that is not this key's, a key deleted at kalshi.com, this server's clock, or an error"
  echo "   at the venue. The line above says which answer came back."
  if [ -e "$STAMP" ] && [ "$(refused_on)" = "$(date -u +%F)" ]; then
    echo "   A refusal by the venue is on record in $STAMP: the reader signs nothing again before 00:00 UTC unless that file is deleted."
  fi
}

echo "== 3. the key (asked once, never shown, never leaves this server)"
PASTED=0; TMP=""
if [ "$HAVE_KEY" = 1 ] && [ -z "${REKEY:-}" ]; then
  echo "   $ENVF and $PEM exist: kept (REKEY=1 asks for a new key)"
  KID=$($SUDO sed -n 's/^KALSHI_KEY_ID=//p' "$ENVF" | head -n 1)
  if ! [[ "$KID" =~ $KID_OK ]]; then
    echo "   the Key ID stored in $ENVF is not one. The files are left as they are, and no unit was changed. REKEY=1 asks for a new key."
    exit 1
  fi
  KEYFILE=$PEM
else
  if [ -e "$STAMP" ] && [ "$(refused_on)" = "$(date -u +%F)" ]; then
    echo "   the venue refused a request from this server earlier today ($STAMP), and the reader signs nothing again"
    echo "   before 00:00 UTC. No key was asked for. If that refusal came from a mistyped Key ID, delete that file and"
    echo "   run this again."
    exit 1
  fi
  read -r -p "   Kalshi Key ID: " KID </dev/tty
  KID=${KID#"${KID%%[![:space:]]*}"}; KID=${KID%"${KID##*[![:space:]]}"}
  if ! [[ "$KID" =~ $KID_OK ]]; then
    echo "   that is not a Key ID (8 to 64 letters, digits and hyphens). Nothing was stored and no key was asked for."
    exit 1
  fi
  echo "   Paste the private key now, from -----BEGIN to -----END. It is not shown."
  TMP=$(mktemp); chmod 600 "$TMP"
  trap 'stty echo </dev/tty 2>/dev/null || true; rm -f "$TMP"' EXIT     # an interrupted paste must not leave the terminal silent or the key in /tmp
  stty -echo </dev/tty
  while IFS= read -r line </dev/tty; do
    printf '%s\n' "$line" >> "$TMP"
    case "$line" in *-----END*KEY-----*) break ;; esac
  done
  stty echo </dev/tty; echo
  if ! grep -q -- "-----BEGIN" "$TMP"; then rm -f "$TMP"; echo "   that was not a key file: nothing stored"; exit 1; fi
  KEYFILE=$TMP; PASTED=1
fi

echo "== 4. verify: the key signs and is read-only"
rc=0; run verify || rc=$?
if [ "$rc" != 0 ] && [ "$PASTED" = 1 ]; then
  # The pasted key was only ever in a temporary file of this user, mode 600. It is removed whatever the reason: a key
  # that could not be shown to be read-only never stays on this server.
  rm -f "$TMP"
  echo "   verify did not pass (exit $rc), so the key pasted in this run was NOT stored: nothing of it is left on this server."
  if [ "$rc" = 3 ]; then
    echo "   The reader takes a key only when every scope is read or read::name. The line above says what it saw."
    echo "   Delete this key at kalshi.com and create one with the read scope only."
  else
    causes
  fi
  if [ "$HAVE_KEY" = 1 ]; then echo "   The key files that were here before this run are unchanged."; fi
  exit "$rc"
elif [ "$rc" != 0 ]; then
  echo "   verify did not pass (exit $rc). $ENVF and $PEM were here before this run and are left in place."
  echo "   The reader does not use a key that fails this check, and no unit was changed."
  if [ "$rc" = 3 ]; then
    echo "   The line above says what the venue reported for this key. If the key can write, delete it at kalshi.com,"
    echo "   create one with the read scope only, and run this again with REKEY=1."
  else
    causes
  fi
  exit "$rc"
fi
if [ "$PASTED" = 1 ]; then
  $SUDO install -m 600 -o "$USER_NAME" "$TMP" "$PEM"; rm -f "$TMP"
  trap - EXIT
  $SUDO install -m 600 -o "$USER_NAME" /dev/null "$ENVF"                # mode 600 from its first moment, then the three lines
  printf 'KALSHI_KEY_ID=%s\nKALSHI_KEY_FILE=%s\nMANDEL_KALSHI_DATA=%s\n' "$KID" "$PEM" "$DATA" | $SUDO tee "$ENVF" >/dev/null
  KEYFILE=$PEM
  echo "   stored: $ENVF and $PEM, mode 600"
fi

echo "== 5. probe"
run probe || echo "   probe stopped early; see above"

echo "== 6. the jobs directory"
if [ -d "$JOBS" ]; then
  run check-jobs || echo "   the nightly run starts no module until every file in $JOBS is on the approved list (deploy/kalshi/approved_jobs.sha256)"
else
  echo "   $JOBS does not exist yet: the nightly run has nothing to do until reviewed job files and a nightly.txt are there"
fi

echo "== 7. units: the push of the summary directory (no raw data, no key) and the nightly run of the reviewed jobs"
if [ -z "$SUDO" ]; then echo "   note: this install is by root, so the job files run as root. The sandbox lines of the units apply all the same."; fi
# What both units share. They wait for the network and the clock, they end after a set time instead of hanging, and
# they see the file system read-only except for the paths named in ReadWritePaths (a path that does not exist is
# skipped). The key files of the other desks are out of reach.
HARDEN="NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
InaccessiblePaths=-/etc/mandel-paper.env -/etc/mandel-wide.env -/etc/mandel-capture.env -/etc/mandel-live.env -/etc/mandel-pairs.env -/opt/sportsbot -/opt/pointless-repo"
$SUDO tee "$UNITS/mandel-kalshi-push.service" >/dev/null <<UNIT
[Unit]
Description=Mandel Kalshi reader: push summaries to kalshi/status
After=network-online.target time-sync.target
Wants=network-online.target
[Service]
Type=oneshot
User=$USER_NAME
TimeoutStartSec=10min
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=/bin/bash $DIR/deploy/kalshi/push_status.sh $DATA $REPO $SSH_REPO
$HARDEN
InaccessiblePaths=-$PEM
ReadWritePaths=-$J -$KNOWN
UNIT
$SUDO tee "$UNITS/mandel-kalshi-push.timer" >/dev/null <<UNIT
[Unit]
Description=Mandel Kalshi reader summaries, 19:40 New York
[Timer]
OnCalendar=*-*-* 19:40 America/New_York
Persistent=true
[Install]
WantedBy=timers.target
UNIT
# 22 hours: a little above the 21 hours after which the reader ends a single job by itself.
$SUDO tee "$UNITS/mandel-kalshi-nightly.service" >/dev/null <<UNIT
[Unit]
Description=Mandel Kalshi reader: reviewed nightly research jobs (read-only), then push summaries
After=network-online.target time-sync.target
Wants=network-online.target
[Service]
Type=oneshot
User=$USER_NAME
TimeoutStartSec=22h
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=/bin/bash $DIR/deploy/kalshi/nightly.sh $DIR $DATA $REPO $SSH_REPO
$HARDEN
ReadWritePaths=-$DATA -$J -$KNOWN
UNIT
$SUDO tee "$UNITS/mandel-kalshi-nightly.timer" >/dev/null <<UNIT
[Unit]
Description=Mandel Kalshi nightly research jobs, 00:20 UTC
[Timer]
OnCalendar=*-*-* 00:20 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
$SUDO systemctl daemon-reload
$SUDO systemctl enable -q --now mandel-kalshi-push.timer mandel-kalshi-nightly.timer
bash "$DIR/deploy/kalshi/push_status.sh" "$DATA" "$REPO" "$SSH_REPO" </dev/null \
  || echo "   the first push did not go through (no deploy key, or a summary file was held back: see above); the summary is in $DATA/summary"
echo "installed: the read-only Kalshi reader. Nothing here can place an order."
