#!/usr/bin/env bash
# Halt-only remote switch. Every run reads control.json from branch control/desk and, when it asks for a halt, writes
# the KILL file the runners already obey. It can only stop order phases:
#   * it never removes a KILL file (resuming is the user's own `rm` on this box);
#   * it never touches keys, env files, the live switch, sizes or units;
#   * a failed or malformed read changes nothing.
# Usage: poll.sh [paper state dir] [live state dir] [another paper order-placing state dir ...]
# "halt paper" stops EVERY paper program that places orders, not only the runner: until 2026-12-22 it wrote the KILL
# file in the runner's directory alone, and the wide sleeves (GLD, TLT, USO, IWM, IEF) and the pairs arm, which read
# their own KILL files, would have kept trading through a remote halt. A directory that does not exist is skipped.
set -uo pipefail
PAPER=${1:-$HOME/mandel-paper-state}
LIVE=${2:-$HOME/mandel-live-state}
if [ $# -gt 2 ]; then MORE=("${@:3}"); else MORE=("$HOME/mandel-capture-data/wide" "$HOME/mandel-pairs-state"); fi
URL=${MANDEL_CONTROL_URL:-https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/control/desk/control.json}
# A private repository answers a keyless read with 404, so the second route is git over SSH with this box's own deploy
# key (the one the journal pushes use). A failure of both changes nothing and exits 1, so the unit shows it.
KEY=${MANDEL_CONTROL_KEY:-$HOME/.ssh/mandel_journal}
SSH_REPO=${MANDEL_CONTROL_SSH_REPO:-git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git}
over_ssh() {
  [ -f "$KEY" ] || return 1
  local c=$HOME/mandel-control/desk.git
  export GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="ssh -i '$KEY' -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=15"
  [ -d "$c" ] || git init -q --bare "$c" || return 1
  timeout 60 git -C "$c" fetch -q --depth 1 "$SSH_REPO" control/desk 2>/dev/null && git -C "$c" show FETCH_HEAD:control.json
}
BODY=$(curl -fsS -m 20 "$URL?t=$(date +%s)" 2>/dev/null) || BODY=$(over_ssh) || {
  echo "$(date -u +%FT%TZ) control: read failed on both routes, nothing changed"; exit 1; }
read -r HP HL REASON < <(printf '%s' "$BODY" | python3 -c '
import json, re, sys
try:
    j = json.load(sys.stdin)
    hp, hl = j.get("halt_paper") is True, j.get("halt_live") is True
    r = re.sub(r"[^A-Za-z0-9 .,:;_-]", "", str(j.get("reason") or ""))[:160].replace(" ", "_") or "-"
    print(int(hp), int(hl), r)
except Exception:
    print(0, 0, "malformed")
') || exit 0
halt() {  # <state dir> <name>
  [ -d "$1" ] || return 0
  if [ ! -e "$1/KILL" ]; then
    printf 'remote halt %s %s\n' "$(date -u +%FT%TZ)" "$REASON" > "$1/KILL"
    echo "$(date -u +%FT%TZ) control: wrote $1/KILL ($2; $REASON)"
  fi
}
if [ "$HP" = 1 ]; then
  halt "$PAPER" paper
  for d in "${MORE[@]}"; do halt "$d" paper; done
fi
[ "$HL" = 1 ] && halt "$LIVE" live
exit 0
