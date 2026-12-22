#!/usr/bin/env bash
# Push the Kalshi reader's summary directory (and nothing else) to branch kalshi/status.
# Usage: push_status.sh <data dir> <https repo> <ssh repo>.  Raw responses in <data dir>/raw never leave the box.
set -euo pipefail
DATA=$1; REPO=$2; SSH_REPO=$3
BRANCH=kalshi/status
J=${MANDEL_PUSH_CLONE:-$HOME/mandel-kalshi-push}
# shellcheck source=deploy/journal_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/../journal_lib.sh"
mj_remote "$REPO" "$SSH_REPO"
mj_sync "$J" "$MJ_REMOTE" "$BRANCH"
for b in "$J"/*.jsonl; do
  [ -f "$b" ] || continue
  mj_guard_append_only "$DATA/summary/$(basename "$b")" "$b" "$(basename "$b")"
done
cp "$DATA"/summary/*.json* "$J"/ 2>/dev/null || true
mj_commit_push "$J" "$BRANCH" MandelKalshi "kalshi status $(date -u +%FT%TZ)"
