#!/usr/bin/env bash
# Push one file, summary.json, of a hosted recorder to branch rec/<name>. Raw rows never leave the box.
# Usage: push_summary.sh <name> <https repo> <ssh repo>. A summary over 200 kB is refused: it is not a summary.
set -euo pipefail
NAME=$1; REPO=$2; SSH_REPO=$3
SRC=/var/lib/mandel-rec-$NAME/summary.json
J=${MANDEL_PUSH_CLONE:-$HOME/mandel-rec-push-$NAME}
sudo test -f "$SRC" || { echo "no summary yet for $NAME: nothing to push"; exit 0; }
SIZE=$(sudo stat -c %s "$SRC")
[ "$SIZE" -le 200000 ] || { echo "refusing: $SRC is $SIZE bytes; a summary must be under 200 kB (raw data stays local)"; exit 2; }
sudo python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$SRC" || { echo "refusing: $SRC is not JSON"; exit 2; }
# shellcheck source=deploy/journal_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/../journal_lib.sh"
mj_remote "$REPO" "$SSH_REPO"
mj_sync "$J" "$MJ_REMOTE" "rec/$NAME"
sudo cat "$SRC" > "$J/summary.json"
mj_commit_push "$J" "rec/$NAME" MandelRecorder "recorder $NAME summary $(date -u +%FT%TZ)"
