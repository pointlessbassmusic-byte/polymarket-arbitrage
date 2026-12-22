#!/usr/bin/env bash
# Install Mandel's READ-ONLY Kalshi reader on the Linode.
#
#   curl -fsSL https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/<commit>/deploy/kalshi/install.sh | PIN=<commit> bash
#
# What it does, as the current user with sudo:
#   1. a separate checkout ~/mandel-kalshi pinned to one commit, and a venv (httpx, cryptography, pytest); the
#      reader's tests must pass in it or the checkout is put back
#   2. asks ONCE, on this terminal, for the Key ID and the private key (pasted, never shown), and stores them as
#      /etc/mandel-kalshi.env and /etc/mandel-kalshi.pem, both mode 600 and owned by this user
#   3. 'verify': the key must sign, and it must be READ-ONLY. A key with any write scope is refused and both files
#      are removed again, so a key that could trade never stays on this box
#   4. 'probe': six public reads, summary written to ~/mandel-kalshi-data/summary
#   5. a nightly push (19:40 New York) of the summary directory only to branch kalshi/status. Raw data stays here.
#   6. a nightly run (00:20 UTC) of the reviewed job modules listed in ~/mandel-kalshi-jobs/nightly.txt, then a push
# It installs no trading code, no order timer, and nothing that sends anything but GET.
# Remove it:  sudo systemctl disable --now mandel-kalshi-push.timer mandel-kalshi-nightly.timer; sudo rm -f /etc/mandel-kalshi.env /etc/mandel-kalshi.pem
set -euo pipefail

REPO=${REPO:-https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git}
SSH_REPO=${SSH_REPO:-git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git}
BRANCH=${BRANCH:-claude/mandel-genesis}
PIN=${PIN:?set PIN=<commit>}
DIR=${DIR:-$HOME/mandel-kalshi}
DATA=${DATA:-$HOME/mandel-kalshi-data}
USER_NAME=$(id -un)
SUDO=$([ "$(id -u)" = 0 ] && echo "" || echo sudo)
ENVF=/etc/mandel-kalshi.env
PEM=/etc/mandel-kalshi.pem

echo "== 1. checkout into $DIR"
FRESH=0
if [ ! -d "$DIR/.git" ]; then git clone -q --branch "$BRANCH" "$REPO" "$DIR"; FRESH=1; fi
OLD=$(git -C "$DIR" rev-parse HEAD)
git -C "$DIR" fetch -q origin "$BRANCH"
git -C "$DIR" checkout -q --detach "$PIN"
echo "   pinned at $(git -C "$DIR" rev-parse --short HEAD)"
if ! ($SUDO apt-get install -y -o DPkg::Lock::Timeout=600 python3-venv >/dev/null </dev/null \
      && python3 -m venv "$DIR/.venv" \
      && "$DIR/.venv/bin/pip" install -q "httpx>=0.25" "cryptography>=41" pytest \
      && cd "$DIR" && "$DIR/.venv/bin/python" -m pytest -q -p no:cacheprovider tests/test_mandel_kalshi_read.py); then
  echo "   the reader's tests did not pass here: nothing was installed, no key was asked for"
  if [ "$FRESH" = 0 ]; then git -C "$DIR" checkout -q --detach "$OLD"; fi
  exit 1
fi
mkdir -p "$DATA/raw" "$DATA/summary"

echo "== 2. the key (asked once, never shown, never leaves this box)"
if [ -f "$ENVF" ] && [ -f "$PEM" ] && [ -z "${REKEY:-}" ]; then
  echo "   $ENVF and $PEM exist: kept (REKEY=1 asks again)"
else
  read -r -p "   Kalshi Key ID: " KID </dev/tty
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
  $SUDO install -m 600 -o "$USER_NAME" "$TMP" "$PEM"; rm -f "$TMP"
  trap - EXIT
  printf 'KALSHI_KEY_ID=%s\nKALSHI_KEY_FILE=%s\nMANDEL_KALSHI_DATA=%s\n' "$KID" "$PEM" "$DATA" | $SUDO tee "$ENVF" >/dev/null
  $SUDO chown "$USER_NAME" "$ENVF"; $SUDO chmod 600 "$ENVF"
  unset KID
fi

echo "== 3. verify: the key signs and is read-only"
run() { (set -a; . "$ENVF"; set +a; cd "$DIR" && "$DIR/.venv/bin/python" -m mandel.live.kalshi_read "$@"); }
rc=0; run verify || rc=$?
if [ "$rc" = 3 ]; then
  $SUDO rm -f "$ENVF" "$PEM"
  echo "   the key can WRITE, so it was removed from this box. Delete it at kalshi.com and create one with the read scope only."
  exit 3
elif [ "$rc" != 0 ]; then
  echo "   verify did not pass (wrong Key ID, a key that does not match, or the venue refused). The files are kept; REKEY=1 asks again."
  exit "$rc"
fi

echo "== 4. probe"
run probe || echo "   probe stopped early; see above"

echo "== 5. nightly push of the summary directory (no raw data, no key) to branch kalshi/status"
$SUDO tee /etc/systemd/system/mandel-kalshi-push.service >/dev/null <<UNIT
[Unit]
Description=Mandel Kalshi reader: push summaries to kalshi/status
[Service]
Type=oneshot
User=$USER_NAME
ExecStart=/bin/bash $DIR/deploy/kalshi/push_status.sh $DATA $REPO $SSH_REPO
UNIT
$SUDO tee /etc/systemd/system/mandel-kalshi-push.timer >/dev/null <<UNIT
[Unit]
Description=Mandel Kalshi reader summaries, 19:40 New York
[Timer]
OnCalendar=*-*-* 19:40 America/New_York
Persistent=true
[Install]
WantedBy=timers.target
UNIT
$SUDO tee /etc/systemd/system/mandel-kalshi-nightly.service >/dev/null <<UNIT
[Unit]
Description=Mandel Kalshi reader: reviewed nightly research jobs (read-only), then push summaries
[Service]
Type=oneshot
User=$USER_NAME
ExecStart=/bin/bash $DIR/deploy/kalshi/nightly.sh $DIR $DATA $REPO $SSH_REPO
UNIT
$SUDO tee /etc/systemd/system/mandel-kalshi-nightly.timer >/dev/null <<UNIT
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
bash "$DIR/deploy/kalshi/push_status.sh" "$DATA" "$REPO" "$SSH_REPO" || echo "   the first push did not go through (no deploy key?); the summary is in $DATA/summary"
echo "installed: the read-only Kalshi reader. Nothing here can place an order."
