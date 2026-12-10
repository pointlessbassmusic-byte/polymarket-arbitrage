#!/usr/bin/env bash
# Push the live runner's journal (fills, decisions, arming rows, halts; no keys) to branch live/journal.
# Usage: push_journal.sh <state dir> <https repo> <ssh repo>
#
# The push clone is first brought to the branch tip, so a rebuilt box does not fail non-fast-forward. Then the push is
# REFUSED, exit 2, when the local journal has fewer lines than the branch's copy or does not begin with it: that is a
# box that was not seeded (deploy/seed_state.sh, run by the installer), never a reason to truncate the record of real
# orders. MANDEL_PUSH_CLONE overrides the clone directory (the tests use it).
set -euo pipefail
STATE=$1; REPO=$2; SSH_REPO=$3
BRANCH=live/journal
J=${MANDEL_PUSH_CLONE:-$HOME/mandel-live-journal}
# shellcheck source=deploy/journal_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/../journal_lib.sh"
mj_remote "$REPO" "$SSH_REPO"
mj_sync "$J" "$MJ_REMOTE" "$BRANCH"
mj_guard_append_only "$STATE/journal.jsonl" "$J/journal.jsonl" journal.jsonl
cp "$STATE"/*.json* "$J"/ 2>/dev/null || true
# HALT is mirrored both ways once the journal check has passed: the branch says whether the box is halted now.
if [ -f "$STATE/HALT" ]; then cp "$STATE/HALT" "$J"/HALT; else rm -f "$J"/HALT; fi
mj_commit_push "$J" "$BRANCH" MandelLive "live journal $(date -u +%FT%TZ)"
