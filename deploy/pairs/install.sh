#!/usr/bin/env bash
# Install the FOMC pairs PAPER arm (T-958) on the Linode. Paper only: the module refuses a live client.
#
#   curl -fsSL "https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/claude/mandel-genesis/deploy/pairs/install.sh?v=1" | PIN=<commit> bash
#
# It needs its OWN Alpaca paper account (dashboard: create a second paper account, then its API keys). The pairs short
# GLD and SPY; the first paper account holds a GLD share every night and is shared with other pilots, so a short there
# would net against someone else's long. The installer refuses keys that match /etc/mandel-paper.env.
#
# What it does: a checkout ~/mandel-pairs pinned to one commit, a venv, the module's tests, /etc/mandel-pairs.env
# (mode 600), a dry run, and three timers (close 15:44 ET, reconcile 16:20 ET, journal push 17:10 ET on weekdays).
# Stop all orders: touch ~/mandel-pairs-state/KILL.
set -euo pipefail
REPO=${REPO:-https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git}
SSH_REPO=${SSH_REPO:-git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git}
BRANCH=${BRANCH:-claude/mandel-genesis}
PIN=${PIN:?set PIN=<commit>}
DIR=${DIR:-$HOME/mandel-pairs}
STATE=${STATE:-$HOME/mandel-pairs-state}
ENVF=/etc/mandel-pairs.env
USER_NAME=$(id -un)

echo "== 1. checkout into $DIR"
[ -d "$DIR/.git" ] || git clone --branch "$BRANCH" "$REPO" "$DIR"
OLD=$(git -C "$DIR" rev-parse HEAD)
git -C "$DIR" fetch origin "$BRANCH"
git -C "$DIR" checkout --detach "$PIN"
COMMIT=$(git -C "$DIR" rev-parse --short HEAD); echo "   pinned at $COMMIT"

echo "== 2. venv and tests"
if ! (python3 -m venv "$DIR/.venv" && "$DIR/.venv/bin/pip" install -q "httpx>=0.25" tzdata pytest \
      && cd "$DIR" && "$DIR/.venv/bin/python" -m pytest -q tests/test_mandel_pairs.py -k "not stored_calendar"); then
  echo "   $COMMIT does not pass the pairs tests here: restoring the previous checkout. Nothing else was touched."
  git -C "$DIR" checkout -q --detach "$OLD"; exit 1
fi

echo "== 3. keys (the SECOND Alpaca paper account; never the live keys, never the first paper account's)"
if ! sudo grep -Eq '^ALPACA_API_KEY_ID=PK[A-Z0-9]+$' "$ENVF" 2>/dev/null; then
  read -r -p "   ALPACA_API_KEY_ID (second paper account): " KEY </dev/tty
  read -r -s -p "   ALPACA_API_SECRET_KEY: " SECRET </dev/tty; echo
  [[ "$KEY" =~ ^PK[A-Z0-9]+$ ]] || { echo "   that is not a paper key id (PK...). Nothing written."; exit 1; }
  [[ "$SECRET" =~ ^[A-Za-z0-9]+$ ]] || { echo "   the secret should be letters and digits only. Nothing written."; exit 1; }
  if sudo grep -q "^ALPACA_API_KEY_ID=$KEY\$" /etc/mandel-paper.env 2>/dev/null; then
    echo "   that is the FIRST paper account's key. The pairs need their own account. Nothing written."; exit 1
  fi
  printf 'ALPACA_API_KEY_ID=%s\nALPACA_API_SECRET_KEY=%s\nMANDEL_PAIRS_STATE=%s\n' "$KEY" "$SECRET" "$STATE" | sudo tee "$ENVF" >/dev/null
  sudo chmod 600 "$ENVF"
fi
sudo grep -q MANDEL_ALPACA_LIVE "$ENVF" && { echo "refusing: $ENVF contains MANDEL_ALPACA_LIVE"; exit 1; }
mkdir -p "$STATE"

echo "== 4. status and a dry run"
cd "$DIR"
( set -a; . <(sudo cat "$ENVF"); set +a; .venv/bin/python -m mandel.live.pairs status && .venv/bin/python -m mandel.live.pairs close --dry-run ) \
  || { echo "   the status read or the dry run failed (the error is above). No unit or timer was written."; exit 1; }

echo "== 5. systemd units"
sudo tee /etc/systemd/system/mandel-pairs@.service >/dev/null <<UNIT
[Unit]
Description=Mandel FOMC pairs phase %i (Alpaca PAPER, T-958)
After=network-online.target
[Service]
Type=oneshot
User=$USER_NAME
WorkingDirectory=$DIR
EnvironmentFile=$ENVF
ExecStart=$DIR/.venv/bin/python -m mandel.live.pairs %i
UNIT
sudo tee /etc/systemd/system/mandel-pairs-journal.service >/dev/null <<UNIT
[Unit]
Description=Push the Mandel pairs journal to branch pairs/journal
[Service]
Type=oneshot
User=$USER_NAME
ExecStart=/bin/bash $DIR/deploy/pairs/push_journal.sh $STATE $REPO $SSH_REPO
UNIT
timer() {  # timer name, unit, description, OnCalendar (New York time)
  printf '[Unit]\nDescription=%s\n[Timer]\nOnCalendar=%s America/New_York\nUnit=%s\nAccuracySec=10s\n[Install]\nWantedBy=timers.target\n' "$3" "$4" "$2" \
    | sudo tee "/etc/systemd/system/$1.timer" >/dev/null
}
timer mandel-pairs-close     mandel-pairs@close.service     "Mandel pairs: close"         "Mon..Fri 15:44:00"
timer mandel-pairs-reconcile mandel-pairs@reconcile.service "Mandel pairs: reconcile"     "Mon..Fri 16:20:00"
timer mandel-pairs-journal   mandel-pairs-journal.service   "Nightly pairs journal push"  "Mon..Fri 17:10:00"
sudo systemctl daemon-reload
for t in close reconcile journal; do sudo systemctl enable mandel-pairs-$t.timer; sudo systemctl restart mandel-pairs-$t.timer; done
systemctl list-timers 'mandel-pairs-*' --no-pager
echo "Installed at commit $COMMIT. Stop all orders: touch $STATE/KILL. Logs: journalctl -u 'mandel-pairs@*'"
