#!/usr/bin/env bash
# Push the pairs arm's journal and state to branch pairs/journal (deploy key ~/.ssh/mandel_journal when present).
# Usage: push_journal.sh <state dir> <https repo> <ssh repo>. Append-only: refuses a journal shorter than the branch's.
set -euo pipefail
STATE=$1; REPO=$2; SSH_REPO=$3
BRANCH=pairs/journal
J=${MANDEL_PUSH_CLONE:-$HOME/mandel-pairs-journal}
[ -f "$STATE/journal.jsonl" ] || { echo "no pairs journal yet: nothing to push"; exit 0; }
# shellcheck source=deploy/journal_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/../journal_lib.sh"
mj_remote "$REPO" "$SSH_REPO"
mj_sync "$J" "$MJ_REMOTE" "$BRANCH"
mj_guard_append_only "$STATE/journal.jsonl" "$J/journal.jsonl" journal.jsonl
cp "$STATE"/journal.jsonl "$J"/journal.jsonl
rm -f "$J"/pairs.json
cp "$STATE"/pairs.json "$J"/ 2>/dev/null || true
mj_commit_push "$J" "$BRANCH" MandelPairs "pairs journal $(date -u +%FT%TZ)"
