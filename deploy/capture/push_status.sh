#!/usr/bin/env bash
# Push data-free capture summaries to branch capture/status: status.json, scores.json, the calibration files, the run
# logs, shadow.jsonl, and the widened sleeves' journal and spread state (as wide-journal.jsonl, wide-spread-*.json).
# Uses the deploy key ~/.ssh/mandel_journal when present (see mandel/OPERATIONS.md), else HTTPS, which cannot push.
# Usage: push_status.sh <data dir> <https repo> <ssh repo>
#
# The push clone is first brought to the branch tip, so a rebuilt box does not fail non-fast-forward. Then the push is
# REFUSED, exit 2, when an append-only file (shadow.jsonl, the widened journal, and the other .jsonl logs the branch
# holds) has fewer lines locally than on the branch or does not begin with the branch's copy: that is a box that was
# not seeded (deploy/seed_state.sh, run by the installer), never a reason to truncate the record.
# MANDEL_PUSH_CLONE overrides the clone directory (the tests use it).
set -euo pipefail
DATA=$1; REPO=$2; SSH_REPO=$3
BRANCH=capture/status
J=${MANDEL_PUSH_CLONE:-$HOME/mandel-capture-push}
# shellcheck source=deploy/journal_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/../journal_lib.sh"
mj_remote "$REPO" "$SSH_REPO"
mj_sync "$J" "$MJ_REMOTE" "$BRANCH"
for b in "$J"/*.jsonl; do                                  # every .jsonl here is written in append mode on the box
  [ -f "$b" ] || continue
  name=$(basename "$b")
  if [ "$name" = wide-journal.jsonl ]; then mj_guard_append_only "$DATA/wide/journal.jsonl" "$b" "wide journal.jsonl"
  else mj_guard_append_only "$DATA/capture/$name" "$b" "$name"; fi
done
cp "$DATA"/capture/*.json* "$J"/ 2>/dev/null || true
cp "$DATA"/wide/journal.jsonl "$J"/wide-journal.jsonl 2>/dev/null || true
# The widened sleeves' spread state (spread-GLD.json and the set-aside ones), mirrored: without it a rebuilt box does
# not know a spread is open, plans a second one and leaves the first to ride to expiry (found 2026-12-10: the box that
# died on 2026-11-16 held GLD and TLT spreads whose state files existed nowhere else).
rm -f "$J"/wide-spread*.json
for f in "$DATA"/wide/spread*.json; do
  if [ -f "$f" ]; then cp "$f" "$J/wide-$(basename "$f")"; fi
done
mj_commit_push "$J" "$BRANCH" MandelCapture "capture status $(date -u +%FT%TZ)"
