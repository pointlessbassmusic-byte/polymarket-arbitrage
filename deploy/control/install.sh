#!/usr/bin/env bash
# Install the halt-only remote switch (deploy/control/poll.sh) as a systemd timer, every 2 minutes.
#   curl -fsSL "https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/claude/mandel-genesis/deploy/control/install.sh?v=1" | PIN=<commit> bash
# It gives Mandel one power on this box: to STOP order phases by writing KILL files. Nothing else. A paper halt covers
# every paper program that places orders: the runner, the wide sleeves and the pairs arm. To resume, the user removes
# the KILL files here:  rm ~/mandel-paper-state/KILL ~/mandel-capture-data/wide/KILL ~/mandel-pairs-state/KILL
# (live: rm ~/mandel-live-state/KILL)
# Remove the switch:  sudo systemctl disable --now mandel-control.timer
set -euo pipefail
PIN=${PIN:?set PIN=<commit>}
RAW=https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/$PIN/deploy/control/poll.sh
DEST=$HOME/mandel-control
mkdir -p "$DEST"
curl -fsSL "$RAW" -o "$DEST/poll.sh.new"
bash -n "$DEST/poll.sh.new"
mv "$DEST/poll.sh.new" "$DEST/poll.sh"; chmod +x "$DEST/poll.sh"
sudo tee /etc/systemd/system/mandel-control.service >/dev/null <<UNIT
[Unit]
Description=Mandel halt-only remote switch (reads control/desk, writes KILL files only)
[Service]
Type=oneshot
User=$USER
ExecStart=/bin/bash $DEST/poll.sh $HOME/mandel-paper-state $HOME/mandel-live-state $HOME/mandel-capture-data/wide $HOME/mandel-pairs-state
UNIT
sudo tee /etc/systemd/system/mandel-control.timer >/dev/null <<UNIT
[Unit]
Description=Mandel halt-only remote switch, every 2 minutes
[Timer]
OnBootSec=60
OnUnitActiveSec=120
AccuracySec=10s
[Install]
WantedBy=timers.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now mandel-control.timer
# the route that still works when the repository is private: say now whether it does
if MANDEL_CONTROL_URL=file:///nonexistent bash "$DEST/poll.sh" "$DEST/none" "$DEST/none" "$DEST/none"; then
  echo "private-repository route: OK"
else
  echo "private-repository route: NOT WORKING. Do not make the repository private yet; send this output to Mandel."
fi
bash "$DEST/poll.sh" "$HOME/mandel-paper-state" "$HOME/mandel-live-state" "$HOME/mandel-capture-data/wide" "$HOME/mandel-pairs-state"
for d in "$HOME/mandel-paper-state" "$HOME/mandel-capture-data/wide" "$HOME/mandel-pairs-state" "$HOME/mandel-live-state"; do
  if [ -d "$d" ]; then echo "covered: $d"; else echo "not on this box (skipped until it exists): $d"; fi
done
echo "installed: mandel-control.timer (halt-only). Log: journalctl -u mandel-control.service -n 20"
