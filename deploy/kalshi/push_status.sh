#!/usr/bin/env bash
# Push the Kalshi reader's summary directory (and nothing else) to branch kalshi/status.
# Usage: push_status.sh <data dir> <https repo> <ssh repo>.  Raw responses in <data dir>/raw never leave the server.
#
# The branch is public and its history cannot be taken back, so every file is checked before it is copied:
#   * it is a regular file, never a symbolic link, and its name looks like ps023.json or rows.jsonl;
#   * it is at most 512 kB, and the files of one push are at most 5 MB together;
#   * it holds no key material, no account word and no path of this server (the fixed list below, plus this server's
#     Key ID, read from the env file as text).
# A file that fails a check is skipped and named, the rest is pushed, and the script ends non-zero so the unit shows it.
# Only the files copied in this run are committed, so nothing else lying in the push clone reaches the branch.
# A summary here may be rewritten from one night to the next, because a job replaces its own file. The append-only
# rule the journal branches keep (mj_guard_append_only) is therefore not applied to this branch.
set -euo pipefail
DATA=$1; REPO=$2; SSH_REPO=$3
BRANCH=kalshi/status
J=${MANDEL_PUSH_CLONE:-$HOME/mandel-kalshi-push}
ENVF=${MANDEL_KALSHI_ENV:-/etc/mandel-kalshi.env}
MAX_FILE=524288                    # bytes in one summary file
MAX_TOTAL=5242880                  # bytes in all the files of one push
LOCK_WAIT_S=${MANDEL_PUSH_LOCK_WAIT_S:-300}
# One push at a time in this clone. The nightly run ends with a push and the 19:40 timer starts another, and after a
# boot both timers can fire in the same second. The second push waits here for the first instead of failing inside
# git. flock closes its lock before it starts the command (-o), so nothing git starts can hold the lock afterwards.
# Where there is no flock from util-linux the push runs without the lock, as it did before.
if [ -z "${MANDEL_PUSH_LOCKED:-}" ] && flock --version 2>/dev/null | grep -q util-linux; then
  mkdir -p "$J"
  rc=0
  MANDEL_PUSH_LOCKED=1 flock -o -E 75 -w "$LOCK_WAIT_S" "$J" bash "${BASH_SOURCE[0]}" "$@" || rc=$?
  if [ "$rc" = 75 ]; then
    echo "another push was still at work in $J after $LOCK_WAIT_S s: nothing was copied and nothing was pushed" >&2
    exit 1
  fi
  exit "$rc"
fi
# shellcheck source=deploy/journal_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/../journal_lib.sh"
# A transfer that stalls must end: a unit that never finishes starting keeps the next night's run from starting too.
if [ -f "$MJ_KEY" ] && [ -z "${GIT_SSH_COMMAND:-}" ]; then
  export GIT_SSH_COMMAND="ssh -i '$MJ_KEY' -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=15 -o ServerAliveCountMax=4"
fi
export GIT_HTTP_LOW_SPEED_LIMIT=${GIT_HTTP_LOW_SPEED_LIMIT:-1000} GIT_HTTP_LOW_SPEED_TIME=${GIT_HTTP_LOW_SPEED_TIME:-60}
mj_remote "$REPO" "$SSH_REPO"
mj_sync "$J" "$MJ_REMOTE" "$BRANCH"

words=$(mktemp); stage=$(mktemp -d)
trap 'rm -rf "$words" "$stage"' EXIT
cat > "$words" <<'WORDS'
PRIVATE KEY
KALSHI-ACCESS
api_key
portfolio
"balance"
fill_id
order_id
realized_pnl
"position"
member_id
user_id
subaccount
/home/
/root/
/etc/
WORDS
kid=""
if [ -r "$ENVF" ]; then kid=$(sed -n 's/^KALSHI_KEY_ID=//p' "$ENVF" | head -n 1 | tr -d '[:space:]'); fi
if [[ "$kid" =~ ^[A-Za-z0-9-]{8,64}$ ]]; then
  printf '%s\n' "$kid" >> "$words"
elif [ -e "$ENVF" ]; then
  echo "note: no Key ID could be read from the env file, so the summaries are not checked for it" >&2
fi

skipped=0; total=0; names=()
skip() { printf 'not pushed: %q: %s\n' "$1" "$2" >&2; skipped=$((skipped + 1)); }
shopt -s nullglob
for f in "$DATA"/summary/*; do
  n=${f##*/}
  case "$n" in *.tmp) continue ;; esac                     # a write in progress: it is renamed into place when it is whole
  if [ -L "$f" ]; then skip "$n" "a symbolic link"; continue; fi
  if [ ! -f "$f" ]; then skip "$n" "not a regular file"; continue; fi
  if ! [[ "$n" =~ ^[A-Za-z0-9_][A-Za-z0-9_.-]*\.jsonl?$ ]]; then skip "$n" "not a .json or .jsonl name"; continue; fi
  size=$(wc -c < "$f" 2>/dev/null | tr -d '[:space:]') || size=""
  if [ -z "$size" ]; then skip "$n" "it could not be read"; continue; fi
  if [ "$size" -gt "$MAX_FILE" ]; then skip "$n" "$size bytes, and one file may have $MAX_FILE"; continue; fi
  if [ $((total + size)) -gt "$MAX_TOTAL" ]; then skip "$n" "with it this push would be over $MAX_TOTAL bytes"; continue; fi
  # What is checked from here on is the copy that will be pushed, so a job that rewrites the file meanwhile changes nothing.
  if ! cp -P -- "$f" "$stage/$n" 2>/dev/null || [ -L "$stage/$n" ] || [ ! -f "$stage/$n" ]; then
    rm -f -- "$stage/$n"; skip "$n" "it changed while it was being read"; continue
  fi
  size=$(wc -c < "$stage/$n" | tr -d '[:space:]')
  if [ "$size" -gt "$MAX_FILE" ] || [ $((total + size)) -gt "$MAX_TOTAL" ]; then
    rm -f -- "$stage/$n"; skip "$n" "it grew past the size allowed while it was being read"; continue
  fi
  if LC_ALL=C grep -a -i -q -F -f "$words" "$stage/$n"; then
    rm -f -- "$stage/$n"; skip "$n" "it holds key material, an account word or a path of this server"; continue
  fi
  total=$((total + size)); names+=("$n")
done
for n in ${names[@]+"${names[@]}"}; do
  rm -f -- "$J/$n"                                         # whatever lies there under this name, a link included
  cp -- "$stage/$n" "$J/$n"
done
mj_commit_push_names "$J" "$BRANCH" MandelKalshi "kalshi status $(date -u +%FT%TZ)" ${names[@]+"${names[@]}"}
if [ "$skipped" -gt 0 ]; then
  echo "$skipped file(s) in the summary directory were not pushed (named above); everything else was" >&2
  exit 3
fi
