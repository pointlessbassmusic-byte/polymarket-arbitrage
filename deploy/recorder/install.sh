#!/usr/bin/env bash
# Host one public-read recorder on the Linode so a forward record survives the cloud session that wrote it.
#
#   curl -fsSL "https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/claude/mandel-genesis/deploy/recorder/install.sh?v=1" \
#     | NAME=<short-name> BRANCH=<branch> PIN=<commit> MODULE=<python.module> LIB_PIN=<mandel-genesis commit> bash
#
# A recorder is research code from a child session. It gets NO keys and NO access to anything else on this box:
#   * it runs as a throwaway system user (DynamicUser), not as root and not as the login user;
#   * it has no EnvironmentFile, so it never sees /etc/mandel-*.env; home directories are hidden from it;
#   * the whole file system is read-only to it except its own state directory /var/lib/mandel-rec-<name>;
#   * it may use the network (public reads are its job) and at most 300 MB of memory and half a core.
# It cannot place an order because it holds no credential. Mandel reviews the module at the pinned commit before
# giving the user this line; the PIN is required so the code cannot change under the service.
#
# The recorder writes whatever it likes under its state directory. Only one small file leaves the box: summary.json,
# pushed nightly to branch rec/<name> (raw rows stay local; the repository is public).
# Running this again with a new PIN replaces the code AND restarts the service: a running process keeps the old
# code in memory until it is restarted, so a new checkout alone changes nothing. The recorder's state directory is
# kept, and the recorder shows the restart in its next summary.
#   stop:    sudo systemctl disable --now mandel-rec-<name>.service
#   logs:    journalctl -u mandel-rec-<name> -n 50
set -euo pipefail
NAME=${NAME:?set NAME}; BRANCH=${BRANCH:?set BRANCH}; PIN=${PIN:?set PIN}; MODULE=${MODULE:?set MODULE}
LIB_PIN=${LIB_PIN:?set LIB_PIN (the claude/mandel-genesis commit whose push script is used)}
[[ "$LIB_PIN" =~ ^[0-9a-f]{7,40}$ ]] || { echo "LIB_PIN must be a commit id"; exit 1; }
[[ "$NAME" =~ ^[a-z][a-z0-9-]{1,30}$ ]] || { echo "NAME must be lowercase letters, digits and hyphens"; exit 1; }
[[ "$MODULE" =~ ^[A-Za-z_][A-Za-z0-9_.]*$ ]] || { echo "MODULE must be a dotted python module path"; exit 1; }
[[ "$PIN" =~ ^[0-9a-f]{7,40}$ ]] || { echo "PIN must be a commit id"; exit 1; }
REPO=${REPO:-https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git}
SSH_REPO=${SSH_REPO:-git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git}
DIR=/opt/mandel-rec/$NAME
UNIT=mandel-rec-$NAME

echo "== 1. checkout $BRANCH at $PIN into $DIR (root-owned, read-only to the recorder)"
sudo mkdir -p /opt/mandel-rec
[ -d "$DIR/.git" ] || sudo git clone -q --branch "$BRANCH" "$REPO" "$DIR"
sudo git -C "$DIR" fetch -q origin "$BRANCH"
sudo git -C "$DIR" checkout -q --detach "$PIN"
echo "   pinned at $(sudo git -C "$DIR" rev-parse --short HEAD)"

echo "== 1b. the push script, from claude/mandel-genesis at $LIB_PIN (a child's branch may predate it)"
RAW=https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/$LIB_PIN/deploy
LIB=/opt/mandel-rec/_lib
sudo mkdir -p "$LIB/recorder"
for f in journal_lib.sh recorder/push_summary.sh; do
  curl -fsSL "$RAW/$f" | sudo tee "$LIB/$f.new" >/dev/null
  sudo bash -n "$LIB/$f.new"; sudo mv "$LIB/$f.new" "$LIB/$f"
done

echo "== 2. venv (httpx and tzdata only; a recorder that needs more says so in its brief)"
sudo python3 -m venv "$DIR/.venv"
sudo "$DIR/.venv/bin/pip" install -q "httpx>=0.25" tzdata ${EXTRA_PIP:-}
# A file test, not an import: nothing from the checkout is ever executed as root.
MODPATH=$DIR/${MODULE//.//}
sudo test -f "$MODPATH.py" || sudo test -f "$MODPATH/__main__.py" || { echo "module $MODULE not found at this commit"; exit 1; }

echo "== 3. service"
sudo tee "/etc/systemd/system/$UNIT.service" >/dev/null <<UNITFILE
[Unit]
Description=Mandel hosted recorder $NAME ($MODULE at $PIN; public reads, no keys)
After=network-online.target
[Service]
Type=simple
DynamicUser=yes
StateDirectory=$UNIT
WorkingDirectory=$DIR
Environment=MANDEL_REC_STATE=/var/lib/$UNIT PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ExecStart=$DIR/.venv/bin/python -m $MODULE
Restart=on-failure
RestartSec=60
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
NoNewPrivileges=yes
InaccessiblePaths=-/etc/mandel-paper.env -/etc/mandel-wide.env -/etc/mandel-capture.env -/etc/mandel-live.env -/etc/mandel-pairs.env -/opt/sportsbot -/opt/pointless-repo
MemoryMax=300M
CPUQuota=50%
[Install]
WantedBy=multi-user.target
UNITFILE
sudo tee "/etc/systemd/system/$UNIT-push.service" >/dev/null <<UNITFILE
[Unit]
Description=Push the summary of hosted recorder $NAME to branch rec/$NAME
[Service]
Type=oneshot
User=$(id -un)
ExecStart=/bin/bash $LIB/recorder/push_summary.sh $NAME $REPO $SSH_REPO
UNITFILE
printf '[Unit]\nDescription=Nightly summary push for recorder %s\n[Timer]\nOnCalendar=*-*-* 03:%02d:00 UTC\nUnit=%s-push.service\n[Install]\nWantedBy=timers.target\n' \
  "$NAME" "$(( $(printf '%s' "$NAME" | cksum | cut -d' ' -f1) % 60 ))" "$UNIT" | sudo tee "/etc/systemd/system/$UNIT-push.timer" >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable "$UNIT.service" "$UNIT-push.timer"
sudo systemctl start "$UNIT-push.timer"
# restart, not start: a unit that is already running must pick up the code at the new PIN
sudo systemctl restart "$UNIT.service"
echo "   $UNIT.service (re)started at $(date -u +%FT%TZ) on $PIN"
sleep 5
systemctl --no-pager --lines=5 status "$UNIT.service" || true
echo "Installed recorder $NAME. Stop: sudo systemctl disable --now $UNIT.service   Logs: journalctl -u $UNIT -n 50"
