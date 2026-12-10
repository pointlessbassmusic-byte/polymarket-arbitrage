#!/usr/bin/env bash
# Push the desk's daily status bundle (cryptobot.status_export: positions,
# trades, every bot's report, heartbeats; no keys, no token, no logs) to the
# branch desk/status, so a Claude session can read the desk without pastes.
#
#   bash deploy/push_desk_status.sh            once, from the repo directory
#   ./desk.sh pushstatus                       the same, and installs a daily cron line (22:17 UTC)
#
# Refuses while the GitHub repo is public: the bundle has real P&L in it.
# Needs a deploy key with write access: ~/.ssh/desk_status, or the Mandel
# box's ~/.ssh/mandel_journal if this server already has it.
set -euo pipefail
cd "$(dirname "$0")/.."
SLUG=${REPO_SLUG:-pointlessbassmusic-byte/polymarket-arbitrage}
BRANCH=desk/status
WORK=${DESK_STATUS_WORK:-$HOME/desk-status-push}

code=$(curl -s -m 20 -o /dev/null -w '%{http_code}' "https://api.github.com/repos/$SLUG" || echo 000)
if [ "$code" = 200 ]; then
  echo "refusing: github.com/$SLUG is PUBLIC and the bundle holds real P&L."
  echo "make it private first: GitHub > the repo > Settings > General > Danger Zone > Change visibility"
  exit 1
elif [ "$code" != 404 ]; then
  echo "could not confirm the repo is private (GitHub answered $code); not pushing this time"; exit 1
fi

KEY=""
for k in "${DESK_STATUS_KEY:-}" "$HOME/.ssh/desk_status" "$HOME/.ssh/mandel_journal"; do
  [ -n "$k" ] && [ -f "$k" ] && { KEY=$k; break; }
done
if [ -z "$KEY" ]; then
  echo "no deploy key. Make one (no passphrase, it only pushes this repo):"
  echo "  ssh-keygen -t ed25519 -N '' -C desk-status -f ~/.ssh/desk_status && cat ~/.ssh/desk_status.pub"
  echo "then GitHub > the repo > Settings > Deploy keys > Add deploy key: paste the .pub line, tick 'Allow write access'."
  exit 1
fi
export GIT_SSH_COMMAND="ssh -i $KEY -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"

if docker info >/dev/null 2>&1; then DC="docker compose"; else DC="sudo docker compose"; fi
$DC run --rm desk python -m cryptobot.status_export --state /data --out /data/export >/dev/null
[ -f state/export/status.md ] || { echo "export failed: no state/export/status.md"; exit 1; }

SSH_URL="git@github.com:$SLUG.git"
if [ ! -d "$WORK/.git" ]; then
  git init -q "$WORK"
  git -C "$WORK" remote add origin "$SSH_URL"
  if git -C "$WORK" fetch -q origin "$BRANCH" 2>/dev/null; then
    git -C "$WORK" checkout -q -B "$BRANCH" FETCH_HEAD
  else
    git -C "$WORK" checkout -q --orphan "$BRANCH"
  fi
fi
git -C "$WORK" remote set-url origin "$SSH_URL"
mkdir -p "$WORK/latest" "$WORK/daily"
cp state/export/status.md state/export/status.json "$WORK/latest/"
cp state/export/status.md "$WORK/daily/$(date -u +%F).md"
git -C "$WORK" add -A
git -C "$WORK" -c user.name=DeskStatus -c user.email=desk@localhost commit -qm "desk status $(date -u +%FT%TZ)" || { echo "no change"; exit 0; }
git -C "$WORK" push -q origin "HEAD:$BRANCH"
echo "pushed desk status to $BRANCH"
