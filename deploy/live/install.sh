#!/usr/bin/env bash
# Install the Mandel LIVE execution test of the calendar sleeve (T-744) on the Linode: REAL MONEY, MINIMUM SIZE.
#
#   curl -fsSL "https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/claude/mandel-genesis/deploy/live/install.sh?v=2" | bash
#   (or: bash deploy/live/install.sh from a checkout; PIN=<commit> pins the code)
#
# What it does, as the current user with sudo, touching nothing of the paper runner (~/mandel-paper):
#   1. a separate checkout ~/mandel-live pinned to one commit, and a venv. The commit is checked out BESIDE the running
#      checkout first (~/mandel-live.next): the runner must import there, pass its tests and carry the calendar
#      windows, and only then does the checkout the timers run from move to it. A commit that fails is never run.
#   2. /etc/mandel-live.env (mode 600): the Alpaca LIVE keys (key id starts with AK, never the paper PK keys), the live
#      state directory, MANDEL_LIVE_SHARES=1 and MANDEL_LIVE_MAX_LOSS_USD=40. It does NOT write MANDEL_ALPACA_LIVE.
#   3. state: on a box with no live journal, the journal and a HALT are restored from branch 'live/journal'
#      (deploy/seed_state.sh). Nothing local is ever overwritten.
#   4. a read-only status, an account check and a dry run of both order phases against the live account (no order
#      can be placed: the client is read-only until the switch exists). If the status read fails the install stops
#      before any timer is written. The key file is deleted only when THIS run wrote it and Alpaca answered 401 or
#      403; a file that holds the switch, or that an earlier run wrote, is never deleted, whatever failed. The account
#      check ('runner verify') stops the install when the account does not hold the shares the restored journal says
#      the sleeve holds; ACCEPT_ACCOUNT_MISMATCH=1 goes on (they were sold by hand).
#   5. systemd timers, New York time, weekdays: open 08:30, 08:50 and 09:10 (opening-auction sale; the later slots
#      retry a failed 08:30 run, which would otherwise carry the share a day); close 12:40 and 12:45, 15:40 and 15:45
#      (closing-auction orders: the runner acts from 30 to 10 minutes before that session's close, so the 12:xx pair
#      serves an early close and the 15:xx pair a normal day; the second of each pair is the retry); reconcile 16:20;
#      journal push 17:00 to branch live/journal. No options phase. A second run in a day is safe: the runner places
#      nothing while a sleeve order is open, and once that day's decision is in the journal it does one thing only:
#      a sale the journal does not show reaching the broker is looked up there and, if absent, sent again.
#   6. prints the ONE line the user types to arm it. Until then every timer runs and places nothing.
# Stop: touch ~/mandel-live-state/KILL (no orders) or remove the switch line from /etc/mandel-live.env.
set -euo pipefail

REPO=${REPO:-https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git}
SSH_REPO=${SSH_REPO:-git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git}
BRANCH=${BRANCH:-claude/mandel-genesis}
PIN=${PIN:-}
DIR=${DIR:-$HOME/mandel-live}
STATE=${STATE:-$HOME/mandel-live-state}
SHARES=${SHARES:-1}
MAX_LOSS=${MAX_LOSS:-40}
USER_NAME=$(id -un)
ENV_FILE=/etc/mandel-live.env
ACCEPT_ACCOUNT_MISMATCH=${ACCEPT_ACCOUNT_MISMATCH:-}

# ---- helpers. tests/test_deploy_scripts.py sources this file with MANDEL_INSTALL_LIB=1 and stops after them.
env_has_switch() {  # <env file>: false only when grep itself counted zero mentions of the switch, armed or not
  local n                                  # a file that cannot be read, or a sudo that fails, leaves n empty: assume it does
  if [ -r "$1" ]; then n=$(grep -c 'MANDEL_ALPACA_LIVE' "$1" 2>/dev/null) || true
  else n=$(sudo grep -c 'MANDEL_ALPACA_LIVE' "$1" 2>/dev/null) || true; fi
  [ "$n" != 0 ]
}
# What to do with the key file when the read-only status step fails: 'delete' or 'keep'. Before 2026-12-10 ANY failure
# there deleted the file and blamed the keys; on an armed install being moved with PIN, a network blip would have
# removed the keys and the switch while the timers stayed enabled, and the held share would have had no sale.
# 'delete' needs all three: this run wrote the file (so the user has just typed the keys and can type them again), the
# file does not hold the switch, and the failure is Alpaca refusing the keys: HTTP 401 or 403 from the live host, in the
# form mandel/live/alpaca.py raises ("GET https://api.alpaca.markets/v2/account -> 401: ..."). A timeout, DNS, a 5xx,
# a code error, or an error text this pattern does not know all answer 'keep'.
live_env_verdict() {  # <1 when this run wrote the file, else 0> <env file> <file holding the status step's output>
  if [ "$1" != 1 ] || env_has_switch "$2"; then echo keep; return 0; fi
  if grep -Eq 'https://api\.alpaca\.markets[^ ]* -> (401|403):' "$3"; then echo delete; else echo keep; fi
}
# The two-host key check, as one line the user can run at any time. It prints two HTTP codes and never the key: the
# file is read inside the root shell by sed, and the two headers go to curl on stdin ('-H @-': curl reads headers from
# a file, '-' being stdin, since 7.55.0; curl.se/docs/manpage.html#-H), so the secret is in no command line, no
# process list and no shell history. Header names: docs.alpaca.markets/docs/authentication (read 2026-12-10).
key_test_line() {  # <env file>
  cat <<LINE
sudo bash -c 'f=$1; k=\$(sed -n "s/^ALPACA_API_KEY_ID=//p" "\$f"); s=\$(sed -n "s/^ALPACA_API_SECRET_KEY=//p" "\$f"); for h in api.alpaca.markets paper-api.alpaca.markets; do printf "APCA-API-KEY-ID: %s\nAPCA-API-SECRET-KEY: %s\n" "\$k" "\$s" | curl -sS -m 20 -o /dev/null -w "\$h %{http_code}\n" -H @- "https://\$h/v2/account"; done'
LINE
}
if [ -n "${MANDEL_INSTALL_LIB:-}" ]; then return 0 2>/dev/null || exit 0; fi

echo "== 1. checkout ($BRANCH) into $DIR"
# An ARMED install never moves its code to the branch tip by accident: a re-run must name the commit (PIN=...) or be
# disarmed first. Decided before any git command, and fail-closed: ANY mention of the switch counts, and so does a file
# that cannot be read. The check used to be one exact-line grep under sudo, and it failed open twice over: a sudo that
# failed read as "not armed", and so did a switch line typed with a trailing space, in quotes or with CRLF, all of
# which systemd's EnvironmentFile strips (systemd.exec(5)), so the units were armed while this script moved the code
# to the tip and printed NOT ARMED.
if [ -z "$PIN" ] && { [ -e "$ENV_FILE" ] || [ -L "$ENV_FILE" ]; } && env_has_switch "$ENV_FILE"; then
  echo "refusing: $ENV_FILE mentions MANDEL_ALPACA_LIVE (or cannot be read to be sure it does not), so this install is ARMED"
  echo "as far as this script can tell. Re-run with PIN=<commit> to move its code, or remove the switch line first."; exit 1
fi
[ -n "$DIR" ] || { echo "refusing: DIR is empty"; exit 1; }
if [ ! -d "$DIR/.git" ]; then git clone --branch "$BRANCH" "$REPO" "$DIR"; fi
OLD=$(git -C "$DIR" rev-parse HEAD)
git -C "$DIR" fetch -q origin "$BRANCH"
TARGET=$(git -C "$DIR" rev-parse -q --verify "${PIN:-origin/$BRANCH}^{commit}") \
  || { echo "refusing: ${PIN:-origin/$BRANCH} is not a commit in $DIR; nothing was changed"; exit 1; }
COMMIT=$(git -C "$DIR" rev-parse --short "$TARGET")
# The target is checked out BESIDE the running checkout and tested there; $DIR, which the timers run from, moves only
# after the tests pass. Before 2026-12-10 $DIR moved first: on an armed box one of the day's order slots could fire
# during the pip and pytest minutes and place a real order with code that had not been tested yet, and a failing commit
# was rolled back only afterwards.
NEXT=$DIR.next
git -C "$DIR" worktree remove --force "$NEXT" >/dev/null 2>&1 || true
rm -rf "$NEXT"; git -C "$DIR" worktree prune
git -C "$DIR" worktree add -q --detach "$NEXT" "$TARGET"
sudo apt-get install -y -o DPkg::Lock::Timeout=600 python3-venv >/dev/null </dev/null
python3 -m venv "$DIR/.venv"
"$DIR/.venv/bin/pip" install -q "httpx>=0.25" tzdata pytest
# The timers below fire each order phase more than once a day, and the close at 12:xx as well as 15:xx. That is safe
# only on a runner that takes its window from the session's close and is idempotent by journal (phase_window,
# 2026-12-10). tests/test_mandel_tracker_outage.py is in the gate because the loss halt reads the tracker's accounting.
if ! (cd "$NEXT" && "$DIR/.venv/bin/python" -c "import mandel.live.runner as r; assert hasattr(r, 'phase_window'), 'this commit has no close-derived windows'" \
      && [ -f deploy/seed_state.sh ] \
      && "$DIR/.venv/bin/python" -m pytest -q tests/test_mandel_live.py tests/test_mandel_live_calendar.py tests/test_mandel_tracker_outage.py); then
  echo "   $COMMIT cannot run under these timers (import, tests, or it predates the calendar windows and deploy/seed_state.sh):"
  echo "   the running checkout stays at $(git -C "$DIR" rev-parse --short "$OLD"); no key, state, unit or timer was touched"
  git -C "$DIR" worktree remove --force "$NEXT" >/dev/null 2>&1 || rm -rf "$NEXT"; exit 1
fi
git -C "$DIR" worktree remove --force "$NEXT" >/dev/null 2>&1 || rm -rf "$NEXT"
git -C "$DIR" checkout -q --detach "$TARGET"
echo "   pinned at $COMMIT (tested beside the running checkout before it moved)"

echo "== 2. keys (Alpaca LIVE account: dashboard -> Live Trading -> API keys). Never the paper keys."
ENV_OK='^ALPACA_API_KEY_ID=[A-Za-z0-9]+$'
CREATED_ENV=0
if [ -f "$ENV_FILE" ] && ! sudo grep -Eq "$ENV_OK" "$ENV_FILE"; then
  if env_has_switch "$ENV_FILE"; then
    echo "refusing: $ENV_FILE has no valid ALPACA_API_KEY_ID line but holds the switch. A file with the switch is"
    echo "never deleted by this installer: correct its key lines by hand, or remove it yourself, then re-run."; exit 1
  fi
  echo "   $ENV_FILE is malformed: asking for the keys again"; sudo rm -f "$ENV_FILE"
fi
if [ ! -f "$ENV_FILE" ]; then
  read -r -p "   ALPACA_API_KEY_ID (LIVE): " KEY </dev/tty
  read -r -s -p "   ALPACA_API_SECRET_KEY (LIVE): " SECRET </dev/tty; echo
  KEY=$(printf '%s' "$KEY" | tr -d '[:space:]'); SECRET=$(printf '%s' "$SECRET" | tr -d '[:space:]')
  echo "   read a key id of ${#KEY} characters and a secret of ${#SECRET} characters (Alpaca today: key id about 26, secret about 44; older keys 20 and 40)"
  [[ "$KEY" =~ ^[A-Za-z0-9]+$ ]] || { echo "refusing: the key id is empty or has characters other than letters and digits"; exit 1; }
  # [:graph:] not a !-~ range: in a UTF-8 locale glibc orders ranges by collation and a secret with / or + failed it (2026-11-09)
  [ -n "$SECRET" ] || { echo "refusing: the secret is empty (nothing was pasted at the hidden prompt?)"; exit 1; }
  [[ "$SECRET" =~ [^[:graph:]] ]] && { echo "refusing: the secret has a character that is not printable ASCII"; exit 1; }
  [[ "$KEY" == PK* ]] && { echo "refusing: PK... is a PAPER key id; the live test needs the live account's keys (AK...)"; exit 1; }
  if [ -f /etc/mandel-paper.env ] && sudo grep -q "ALPACA_API_KEY_ID=$KEY\$" /etc/mandel-paper.env; then
    echo "refusing: these are the paper runner's keys"; exit 1
  fi
  sudo install -m 600 -o "$USER_NAME" /dev/null "$ENV_FILE"
  printf 'ALPACA_API_KEY_ID=%s\nALPACA_API_SECRET_KEY=%s\nMANDEL_LIVE_STATE=%s\nMANDEL_PAPER_LEDGER=0\nMANDEL_LIVE_SHARES=%s\nMANDEL_LIVE_MAX_LOSS_USD=%s\n' \
    "$KEY" "$SECRET" "$STATE" "$SHARES" "$MAX_LOSS" | sudo tee "$ENV_FILE" >/dev/null
  CREATED_ENV=1
  unset KEY SECRET
fi
mkdir -p "$STATE"

echo "== 3. state in $STATE (restored from branch live/journal when this box has no journal)"
# Before any timer: the journal is what makes a phase idempotent and what the loss halt is computed from, and a HALT
# on the branch must survive a rebuild.
bash "$DIR/deploy/seed_state.sh" live "$STATE" "$REPO" "$SSH_REPO" </dev/null

echo "== 4. read-only status and dry runs against the LIVE account (nothing can be placed: the switch is unset here)"
set -a; . "$ENV_FILE"; set +a
unset MANDEL_ALPACA_LIVE
cd "$DIR"
STATUS_OUT=$(mktemp)
if ! .venv/bin/python -m mandel.live.runner status --live >"$STATUS_OUT" 2>&1; then   # a failure here stops the install before any timer is written
  cat "$STATUS_OUT"; echo
  if [ "$(live_env_verdict "$CREATED_ENV" "$ENV_FILE" "$STATUS_OUT")" = delete ]; then
    echo "   the LIVE endpoint (api.alpaca.markets) refused these keys (HTTP 401 or 403, above). Common causes: keys"
    echo "   generated on the paper dashboard (paper ids start with PK, live ids with AK), a live account not yet"
    echo "   approved/active, or a stray character in the paste. The key file this run wrote is removed so the next"
    echo "   run asks again; this run wrote no unit and enabled no timer."
    sudo rm -f "$ENV_FILE"
  else
    echo "   the read-only status step failed; the real error is above. $ENV_FILE is KEPT: it is deleted only when"
    echo "   this run wrote it, it does not hold the switch, and Alpaca answered 401 or 403. This run wrote no unit"
    echo "   and enabled no timer; timers from an earlier install keep running, on the code now at $COMMIT."
    echo "   If the error is a timeout or a 5xx, re-run. To see which host accepts the keys (codes only, never the key):"
    echo; echo "    $(key_test_line "$ENV_FILE")"; echo
  fi
  rm -f "$STATUS_OUT"; exit 1
fi
cat "$STATUS_OUT"; rm -f "$STATUS_OUT"
# Does this account hold what the restored journal says the sleeve holds? Read-only; exit 3 is a mismatch. Before any
# unit is written: with the timers running, the next phases would act on, and journal, whatever account these keys open.
VERIFY_RC=0
.venv/bin/python -m mandel.live.runner verify --live || VERIFY_RC=$?
if [ "$VERIFY_RC" = 3 ] && [ "$ACCEPT_ACCOUNT_MISMATCH" = 1 ]; then
  echo "   ACCEPT_ACCOUNT_MISMATCH=1: going on. The tracker retires the lots the account no longer holds at the next decision."
elif [ "$VERIFY_RC" != 0 ]; then
  echo "   stopping before any unit or timer is written (the account check exited $VERIFY_RC; its output is above)."
  echo "   If these are the right keys and the shares really are gone (sold by hand), re-run with ACCEPT_ACCOUNT_MISMATCH=1."
  echo "   $ENV_FILE is kept; timers from an earlier install keep running, on the code now at $COMMIT."
  exit 1
fi
for phase in open close; do .venv/bin/python -m mandel.live.runner $phase --live --dry-run || true; done

echo "== 5. systemd units and timers (written only now that the keys and the code have been exercised)"
sudo tee /etc/systemd/system/mandel-live@.service >/dev/null <<UNIT
[Unit]
Description=Mandel LIVE calendar sleeve (T-744) phase %i, minimum size
After=network-online.target
[Service]
Type=oneshot
User=$USER_NAME
WorkingDirectory=$DIR
EnvironmentFile=$ENV_FILE
ExecStart=$DIR/.venv/bin/python -m mandel.live.runner %i --live
UNIT
sudo tee /etc/systemd/system/mandel-live-journal.service >/dev/null <<UNIT
[Unit]
Description=Push the Mandel live journal to branch live/journal
[Service]
Type=oneshot
User=$USER_NAME
ExecStart=/bin/bash $DIR/deploy/live/push_journal.sh $STATE $REPO $SSH_REPO
UNIT
timer() {  # timer name, the unit it starts, description, OnCalendar (one or more, ';'-separated, New York time)
  { echo "[Unit]"; echo "Description=$3"; echo "[Timer]"
    IFS=';' read -ra CALS <<< "$4"; for c in "${CALS[@]}"; do echo "OnCalendar=$c America/New_York"; done
    echo "Unit=$2"; echo "AccuracySec=10s"; echo "[Install]"; echo "WantedBy=timers.target"
  } | sudo tee "/etc/systemd/system/$1.timer" >/dev/null
}
# The windows these slots must fall in (mandel/live/runner.py): open 07:00 to 09:28, close from 30 to 10 minutes before
# the session's close (16:00, or 13:00 on an early close). tests/test_deploy_scripts.py checks every slot against them.
timer mandel-live-open      mandel-live@open.service      "Mandel live sleeve: open"      "Mon..Fri 08:30:00;Mon..Fri 08:50:00;Mon..Fri 09:10:00"
timer mandel-live-close     mandel-live@close.service     "Mandel live sleeve: close"     "Mon..Fri 12:40:00;Mon..Fri 12:45:00;Mon..Fri 15:40:00;Mon..Fri 15:45:00"
timer mandel-live-reconcile mandel-live@reconcile.service "Mandel live sleeve: reconcile" "Mon..Fri 16:20:00"
timer mandel-live-journal   mandel-live-journal.service   "Nightly live journal push"     "Mon..Fri 17:00:00"
sudo systemctl daemon-reload
# 'restart', not only 'enable --now': on a box whose timers already run, the new slots must replace the old ones now.
for t in open close reconcile journal; do sudo systemctl enable mandel-live-$t.timer; sudo systemctl restart mandel-live-$t.timer; done
systemctl list-timers 'mandel-live-*' --no-pager

# NOT ARMED is said only when the file can be read and does not mention the switch at all (env_has_switch).
if sudo grep -q '^MANDEL_ALPACA_LIVE=I-UNDERSTAND$' "$ENV_FILE"; then
  ARMED_MSG="Installed at commit $COMMIT, and ARMED: the switch is already in $ENV_FILE, so the timers place real orders."
elif env_has_switch "$ENV_FILE"; then
  ARMED_MSG="Installed at commit $COMMIT. TREAT IT AS ARMED: $ENV_FILE mentions MANDEL_ALPACA_LIVE in a form this script does
not recognise (a trailing space, quotes, a comment, CRLF), or the file could not be read. systemd strips spaces and
quotes, so the timers may place real orders. Look, then leave exactly one line or none:

    sudo grep -n MANDEL_ALPACA_LIVE $ENV_FILE"
else
  ARMED_MSG="Installed at commit $COMMIT, NOT ARMED. Every timer runs; no order can be placed until you add the switch:

    echo MANDEL_ALPACA_LIVE=I-UNDERSTAND | sudo tee -a $ENV_FILE"
fi
cat <<MSG

$ARMED_MSG

The live account should hold about \$1,000 cash (the sleeve uses at most ~\$400: $SHARES share of QQQM
every night, $SHARES of SPYM when IBS or the turn of the month fires; the rest is a settlement buffer), as a margin
account so overnight round trips do not trip good-faith violations; nothing is ever borrowed. The loss halt is
\$$MAX_LOSS marked (realised plus unrealised): it stops new buys, held shares still sell by their rule.
Disarm: remove the switch line from $ENV_FILE, or touch $STATE/KILL. Logs: journalctl -u 'mandel-live@*'

Read the 'DRY RUN note' lines above before arming: they compare this box's clock with Alpaca's. A live order phase
places nothing when the two differ by more than 30 seconds or Alpaca's clock cannot be read.

Key check, at any time. It prints two HTTP codes and never the key (the secret goes to curl on stdin, so it is in no
command line and no shell history). Live keys answer 200 on api.alpaca.markets and 401 or 403 on paper-api:

    $(key_test_line "$ENV_FILE")
MSG
