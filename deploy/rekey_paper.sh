#!/usr/bin/env bash
# Replace the Alpaca PAPER keys on the box in one go. Run it as one line so the prompts read the keyboard:
#   bash <(curl -fsSL https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/claude/mandel-genesis/deploy/rekey_paper.sh)
# It changes a file only when that file holds the same old key id as /etc/mandel-paper.env, keeps a .bak copy, refuses
# a key id that is not a paper one (PK...), and never touches /etc/mandel-live.env. Keys are read hidden, never echoed.
set -uo pipefail
PAPER=${MANDEL_REKEY_PAPER:-/etc/mandel-paper.env}
FILES=${MANDEL_REKEY_FILES:-"/etc/mandel-paper.env /etc/mandel-wide.env /etc/mandel-capture.env"}
SUDO=${MANDEL_REKEY_SUDO-sudo}
TTY=${MANDEL_REKEY_TTY:-/dev/tty}
OLD=$($SUDO sed -n 's/^ALPACA_API_KEY_ID=//p' "$PAPER" 2>/dev/null | head -1)
[ -n "$OLD" ] || { echo "No key found in $PAPER. Nothing changed."; exit 1; }
read -r -p "New paper key id: " K <"$TTY"
read -r -s -p "New paper secret (hidden): " S <"$TTY"; echo
[[ "$K" =~ ^PK[A-Z0-9]+$ ]] || { echo "That is not a paper key id (letters and digits, starting PK). Nothing changed."; exit 1; }
[[ "$S" =~ ^[A-Za-z0-9]+$ ]] || { echo "The secret should be letters and digits only. Nothing changed."; exit 1; }
for f in $FILES; do
  if ! $SUDO grep -q "^ALPACA_API_KEY_ID=$OLD\$" "$f" 2>/dev/null; then echo "left alone: $f"; continue; fi
  $SUDO cp -p "$f" "$f.bak"
  $SUDO sed -i -e "s|^ALPACA_API_KEY_ID=.*|ALPACA_API_KEY_ID=$K|" -e "s|^ALPACA_API_SECRET_KEY=.*|ALPACA_API_SECRET_KEY=$S|" "$f"
  echo "updated: $f"
done
