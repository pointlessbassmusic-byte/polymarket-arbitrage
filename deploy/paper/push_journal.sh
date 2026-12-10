#!/usr/bin/env bash
# Push the paper runner's journal and spread state to branch paper/journal (deploy key ~/.ssh/mandel_journal when
# present, else HTTPS, which cannot push). Usage: push_journal.sh <state dir> <https repo> <ssh repo>
#
# The push clone is first brought to the branch tip, so a rebuilt box does not fail non-fast-forward. Then the push is
# REFUSED, exit 2, when the local journal has fewer lines than the branch's copy or does not begin with it: that is a
# box that was not seeded (deploy/seed_state.sh, run by the installer), never a reason to truncate the record.
# MANDEL_PUSH_CLONE overrides the clone directory (the tests use it).
set -euo pipefail
STATE=$1; REPO=$2; SSH_REPO=$3
BRANCH=paper/journal
J=${MANDEL_PUSH_CLONE:-$HOME/mandel-paper-journal}
# shellcheck source=deploy/journal_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/../journal_lib.sh"
mj_remote "$REPO" "$SSH_REPO"
mj_sync "$J" "$MJ_REMOTE" "$BRANCH"
mj_guard_append_only "$STATE/journal.jsonl" "$J/journal.jsonl" journal.jsonl
# The spread state is mirrored, not only copied: spread.json is renamed when the spread closes, and a spread.json left
# on the branch would be restored onto a rebuilt box as an open spread (the branch kept the October one for 11 days).
rm -f "$J"/spread*.json
cp "$STATE"/*.json* "$J"/ 2>/dev/null || true
mj_commit_push "$J" "$BRANCH" MandelPaper "paper journal $(date -u +%FT%TZ)"
