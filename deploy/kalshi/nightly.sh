#!/usr/bin/env bash
# Run the reviewed nightly Kalshi jobs, then push the summaries. Read-only: every job goes through
# mandel.live.kalshi_read, which checks the key's scopes first and can only send GET.
# Usage: nightly.sh <checkout dir> <data dir> <https repo> <ssh repo>
# Jobs: one module name per line in ~/mandel-kalshi-jobs/nightly.txt (files Mandel reviewed, fetched with a sha256 check).
set -uo pipefail
DIR=$1; DATA=$2; REPO=$3; SSH_REPO=$4
JOBS=$HOME/mandel-kalshi-jobs
set -a; . /etc/mandel-kalshi.env; set +a
if [ -f "$JOBS/nightly.txt" ]; then
  while IFS= read -r mod; do
    case "$mod" in ''|\#*) continue ;; esac
    [[ "$mod" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || { echo "skipped (not a module name): $mod"; continue; }
    echo "== $mod"
    (cd "$DIR" && PYTHONPATH="$JOBS" "$DIR/.venv/bin/python" -m mandel.live.kalshi_read job "$mod") || echo "   $mod stopped (exit $?)"
  done < "$JOBS/nightly.txt"
fi
bash "$DIR/deploy/kalshi/push_status.sh" "$DATA" "$REPO" "$SSH_REPO"
