#!/usr/bin/env bash
# Install the Mandel Alpaca PAPER runner (forward tests T-559 and T-560) on the Linode.
#
#   curl -fsSL https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/claude/mandel-genesis/deploy/paper/install.sh | bash
#   (or: bash deploy/paper/install.sh from a checkout; on a rebuilt box deploy/bootstrap.sh runs this for you)
#
# What it does, as the current user with sudo:
#   1. a separate checkout ~/mandel-paper pinned to one commit (the forward test's code must not change mid-test)
#   2. a venv with the runner's dependencies; the runner's tests must pass in it or the previous checkout is restored
#   3. /etc/mandel-paper.env (mode 600) holding the Alpaca PAPER keys, asked for once and never echoed
#   4. state: on a box with no journal, the journal and the open spread are restored from branch 'paper/journal'
#      (deploy/seed_state.sh), before any timer exists. Nothing local is ever overwritten.
#   5. a status read and an account check ('runner verify'), still before any timer: the keys must work, and the
#      account they open must hold the shares and the spread the restored state names. Keys of another paper account
#      pass a status read; with the timers running the runner would then journal the restored spread as gone, plan a
#      new one and trade in the wrong account, and those rows would stay in the forward record. A mismatch stops the
#      install; ACCEPT_ACCOUNT_MISMATCH=1 goes on (the positions really left the account).
#   6. systemd timers in New York time, weekdays: open 08:30; options 12:25 and 15:25; close 12:44 and 15:44;
#      reconcile 16:20. The 12:xx slots are for early closes (13:00 on 2026-12-24): the runner takes each session's
#      close from Alpaca's calendar and acts in one slot a day, so the other one prints a line and journals nothing.
#   7. a nightly push (17:00) of the paper journal to the branch 'paper/journal' (not the research branch: one ledger writer)
#   8. a dry run of every phase
# Real money is impossible from this install: no --live flag and no MANDEL_ALPACA_LIVE in the env file.
set -euo pipefail

REPO=${REPO:-https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git}
SSH_REPO=${SSH_REPO:-git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git}
BRANCH=${BRANCH:-claude/mandel-genesis}
PIN=${PIN:-}                       # a commit to pin; empty = the branch head at install time
DIR=${DIR:-$HOME/mandel-paper}
while [ "${DIR%/}" != "$DIR" ] && [ -n "${DIR%/}" ]; do DIR=${DIR%/}; done   # "x/" would make the set-aside name a path inside the checkout
STATE=${STATE:-$HOME/mandel-paper-state}
ACCEPT_ACCOUNT_MISMATCH=${ACCEPT_ACCOUNT_MISMATCH:-}
USER_NAME=$(id -un)

echo "== 1. checkout ($BRANCH) into $DIR"
FRESH=0                            # 1: this run made the checkout, so there is no earlier commit to go back to
if [ ! -d "$DIR/.git" ]; then git clone --branch "$BRANCH" "$REPO" "$DIR"; FRESH=1; fi
OLD=$(git -C "$DIR" rev-parse HEAD)
git -C "$DIR" fetch origin "$BRANCH"
if [ -n "$PIN" ]; then git -C "$DIR" checkout --detach "$PIN"; else git -C "$DIR" checkout --detach "origin/$BRANCH"; fi
COMMIT=$(git -C "$DIR" rev-parse --short HEAD); echo "   pinned at $COMMIT"

echo "== 2. venv"
# The runner must import in THIS venv, pass its tests, and take its windows from the session's close: the timers below
# fire the close-side phases at 12:xx as well as 15:xx, and a runner without phase_window would trade at midday.
# The package install is inside the guard too: until 2026-12-15 a failed apt or pip stopped the script here with the
# checkout already on the new commit, its tests never run, and the timers of an earlier install running from it.
if ! (sudo apt-get install -y -o DPkg::Lock::Timeout=600 python3-venv >/dev/null </dev/null \
      && python3 -m venv "$DIR/.venv" \
      && "$DIR/.venv/bin/pip" install -q "httpx>=0.25" tzdata pytest \
      && cd "$DIR" && "$DIR/.venv/bin/python" -c "import mandel.live.runner as r, mandel.live.wide; assert hasattr(r, 'phase_window'), 'this commit has no close-derived windows'" \
      && [ -f deploy/seed_state.sh ] \
      && "$DIR/.venv/bin/python" -m pytest -q tests/test_mandel_live.py tests/test_mandel_live_calendar.py tests/test_mandel_tracker_outage.py tests/test_mandel_orphan_spreads.py); then
  echo "   $COMMIT cannot run under these timers (packages, import, tests, or it predates the calendar windows and deploy/seed_state.sh):"
  if [ "$FRESH" = 1 ]; then
    # Nothing ran from this directory before: "restoring" would detach at the branch tip, a commit that never ran here.
    ASIDE="$DIR.failed.$(date +%s)"
    mv "$DIR" "$ASIDE"
    echo "   this run made the checkout, so there is no earlier one to restore: it was moved to $ASIDE for you to look at,"
    echo "   and $DIR does not exist again. Nothing was installed; no key, state, unit or timer was touched."
  else
    echo "   restoring the previous checkout $(git -C "$DIR" rev-parse --short "$OLD"); no key, state, unit or timer was touched"
    git -C "$DIR" checkout -q --detach "$OLD"
  fi
  exit 1
fi

echo "== 3. keys (Alpaca PAPER account: dashboard -> Paper Trading -> API keys)"
# A malformed env file (e.g. from an earlier run whose prompts read the piped script) is replaced, not trusted.
ENV_OK='^ALPACA_API_KEY_ID=[A-Za-z0-9]+$'
if [ -f /etc/mandel-paper.env ] && ! sudo grep -Eq "$ENV_OK" /etc/mandel-paper.env; then
  echo "   /etc/mandel-paper.env is malformed: asking for the keys again"; sudo rm -f /etc/mandel-paper.env
fi
if [ ! -f /etc/mandel-paper.env ]; then
  # Read from the terminal, not stdin: under 'curl ... | bash' stdin is the script itself.
  read -r -p "   ALPACA_API_KEY_ID (paper): " KEY </dev/tty
  read -r -s -p "   ALPACA_API_SECRET_KEY (paper): " SECRET </dev/tty; echo
  # Pasting can carry a carriage return or spaces: strip all whitespace. Report lengths only, never the values.
  KEY=$(printf '%s' "$KEY" | tr -d '[:space:]'); SECRET=$(printf '%s' "$SECRET" | tr -d '[:space:]')
  echo "   read a key id of ${#KEY} characters and a secret of ${#SECRET} characters (Alpaca today: key id about 26, secret about 44; older keys 20 and 40)"
  [[ "$KEY" =~ ^[A-Za-z0-9]+$ ]] || { echo "refusing: the key id is empty or has characters other than letters and digits"; exit 1; }
  # [:graph:] not a !-~ range: in a UTF-8 locale glibc orders ranges by collation and a secret with / or + failed it (2026-11-09)
  [ -n "$SECRET" ] || { echo "refusing: the secret is empty (nothing was pasted at the hidden prompt?)"; exit 1; }
  [[ "$SECRET" =~ [^[:graph:]] ]] && { echo "refusing: the secret has a character that is not printable ASCII"; exit 1; }
  [[ "$KEY" == PK* ]] || echo "   warning: Alpaca paper key ids usually start with PK; check you copied the PAPER key"
  sudo install -m 600 -o "$USER_NAME" /dev/null /etc/mandel-paper.env
  printf 'ALPACA_API_KEY_ID=%s\nALPACA_API_SECRET_KEY=%s\nMANDEL_PAPER_STATE=%s\nMANDEL_PAPER_LEDGER=0\n' "$KEY" "$SECRET" "$STATE" | sudo tee /etc/mandel-paper.env >/dev/null
  unset KEY SECRET
fi
grep -q MANDEL_ALPACA_LIVE /etc/mandel-paper.env && { echo "refusing: /etc/mandel-paper.env contains MANDEL_ALPACA_LIVE"; exit 1; }
mkdir -p "$STATE"

echo "== 4. state in $STATE (restored from branch paper/journal when this box has no journal)"
# Before any timer: a runner that starts on an empty directory writes a new journal and forgets the spread it holds.
bash "$DIR/deploy/seed_state.sh" paper "$STATE" "$REPO" "$SSH_REPO" </dev/null

echo "== 5. status and account check (before any timer)"
set -a; . /etc/mandel-paper.env; set +a
cd "$DIR"
if ! .venv/bin/python -m mandel.live.runner status; then
  echo "   the status read failed; the error is above. No unit was written and no timer enabled by this run."
  echo "   Wrong keys (401 or 403)? sudo rm /etc/mandel-paper.env and re-run: the installer asks for them again."
  echo "   Anything else (a timeout, a 5xx): re-run. The restored state in $STATE is not touched by a re-run."
  exit 1
fi
VERIFY_RC=0
.venv/bin/python -m mandel.live.runner verify || VERIFY_RC=$?
if [ "$VERIFY_RC" = 3 ] && [ "$ACCEPT_ACCOUNT_MISMATCH" = 1 ]; then
  echo "   ACCEPT_ACCOUNT_MISMATCH=1: going on. The runner will journal the missing spread by what the broker's records say,"
  echo "   and the tracker retires the share lots the account no longer holds at the next decision."
elif [ "$VERIFY_RC" = 3 ]; then
  echo "   stopping before any unit or timer is written (the account check found a mismatch; its lines are above)."
  echo "   Timers an earlier install left on this box are unchanged and now run this checkout ($COMMIT, which passed its tests)."
  echo "   Keys of ANOTHER paper account? sudo rm /etc/mandel-paper.env and re-run with the keys of the account the"
  echo "   restored journal belongs to. The right account, and you have read each line above? Re-run with"
  echo "   ${ACCEPT_HINT:-ACCEPT_ACCOUNT_MISMATCH}=1. The restored state in $STATE is not touched either way."
  exit 1
elif [ "$VERIFY_RC" != 0 ]; then
  # Not a mismatch: the check did not run to an answer (the broker unreachable, an answer nothing here reads). The
  # switch above cannot pass a check that was never made, so it is not offered.
  echo "   stopping before any unit or timer is written: the account check could not be made (exit $VERIFY_RC; the error is above)."
  echo "   Timers an earlier install left on this box are unchanged and now run this checkout ($COMMIT, which passed its tests)."
  echo "   The broker did not answer, or answered what nothing here reads? Re-run when it answers. The error names a file"
  echo "   in $STATE (a state file or journal that cannot be read)? Nothing repairs that by itself: a person"
  echo "   sets that file right or aside, then re-run. No switch skips this check. Nothing in $STATE was changed."
  exit 1
fi

echo "== 6. systemd units"
sudo tee /etc/systemd/system/mandel-paper@.service >/dev/null <<UNIT
[Unit]
Description=Mandel paper runner phase %i (Alpaca PAPER)
After=network-online.target
[Service]
Type=oneshot
User=$USER_NAME
WorkingDirectory=$DIR
EnvironmentFile=/etc/mandel-paper.env
ExecStart=$DIR/.venv/bin/python -m mandel.live.runner %i
UNIT
timer() {  # timer name, the unit it starts, description, OnCalendar (one or more, ';'-separated, New York time)
  { echo "[Unit]"; echo "Description=$3"; echo "[Timer]"
    IFS=';' read -ra CALS <<< "$4"; for c in "${CALS[@]}"; do echo "OnCalendar=$c America/New_York"; done
    echo "Unit=$2"; echo "AccuracySec=10s"; echo "[Install]"; echo "WantedBy=timers.target"
  } | sudo tee "/etc/systemd/system/$1.timer" >/dev/null
}
# The windows these slots must fall in (mandel/live/runner.py): options close-45min..close-15min, close
# close-30min..close-1min. Close is 16:00, or 13:00 on an early close; tests/test_deploy_scripts.py checks every slot.
timer mandel-paper-open      mandel-paper@open.service      "Mandel paper runner: open"      "Mon..Fri 08:30:00"
timer mandel-paper-options   mandel-paper@options.service   "Mandel paper runner: options"   "Mon..Fri 12:25:00;Mon..Fri 15:25:00"
timer mandel-paper-close     mandel-paper@close.service     "Mandel paper runner: close"     "Mon..Fri 12:44:00;Mon..Fri 15:44:00"
timer mandel-paper-reconcile mandel-paper@reconcile.service "Mandel paper runner: reconcile" "Mon..Fri 16:20:00"

echo "== 7. nightly journal push to branch paper/journal"
sudo tee /etc/systemd/system/mandel-paper-journal.service >/dev/null <<UNIT
[Unit]
Description=Push the Mandel paper journal to branch paper/journal
[Service]
Type=oneshot
User=$USER_NAME
ExecStart=/bin/bash $DIR/deploy/paper/push_journal.sh $STATE $REPO $SSH_REPO
UNIT
timer mandel-paper-journal   mandel-paper-journal.service   "Nightly paper journal push"     "Mon..Fri 17:00:00"
sudo systemctl daemon-reload
# 'restart', not only 'enable --now': on a box whose timers already run, the new slots must replace the old ones now.
for t in open options close reconcile journal; do sudo systemctl enable mandel-paper-$t.timer; sudo systemctl restart mandel-paper-$t.timer; done

echo "== 8. dry runs"
for phase in open options close; do .venv/bin/python -m mandel.live.runner $phase --dry-run || true; done
systemctl list-timers 'mandel-paper-*' --no-pager
echo "Installed at commit $COMMIT. Stop all orders: touch $STATE/KILL. Logs: journalctl -u 'mandel-paper@*'"
echo "The journal push exits 2 and pushes nothing if this box's journal is ever shorter than the branch's (mandel/OPERATIONS.md, 'When the box goes silent')."
