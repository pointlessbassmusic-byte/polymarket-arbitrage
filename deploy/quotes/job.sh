#!/usr/bin/env bash
# The quote check's body, run by run.sh as the transient unit mandel-quotes. Usage: job.sh <python> <out dir> <https> <ssh>
set -euo pipefail
PY=$1; OUT=$2; REPO=$3; SSH_REPO=$4
"$PY" -m mandel.data.alpaca_quotes "$OUT"
J=$HOME/mandel-quotes-push
# shellcheck source=deploy/journal_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/../journal_lib.sh"
mj_remote "$REPO" "$SSH_REPO"
mj_sync "$J" "$MJ_REMOTE" capture/quotes
mj_guard_append_only "$OUT/quote_rows.jsonl" "$J/quote_rows.jsonl" quote_rows.jsonl
cp "$OUT/quote_rows.jsonl" "$OUT/quote_summary.json" "$J"/
mj_commit_push "$J" capture/quotes MandelQuotes "quote check $(date -u +%FT%TZ)"
echo "pushed capture/quotes"
