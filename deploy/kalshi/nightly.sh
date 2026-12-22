#!/usr/bin/env bash
# Run the reviewed nightly Kalshi jobs, then push the summaries. Read-only: every job goes through
# mandel.live.kalshi_read, which checks the key's scopes first and can only send GET.
# Usage: nightly.sh <checkout dir> <data dir> <https repo> <ssh repo>
#
# Jobs: one module name on each line of ~/mandel-kalshi-jobs/nightly.txt. A module is a reviewed file in that
# directory. Nothing from the directory is started unless every file in it is on deploy/kalshi/approved_jobs.sha256
# with approved contents: 'check-jobs' prints each file that is not, with both hashes, and then no module runs.
# A module that ends with exit 3 (the key is not read-only) or 4 (the venue refused) ends the night: the modules after
# it are not started, because each of them would sign one more request. The push still runs.
# summary/nightly_run.json records the UTC time and how each module ended, and it is pushed with the summaries.
# The unit ends non-zero when a module did not end with 0, when a line of nightly.txt could not be used, when no
# module ran at all, or when the push failed.
set -uo pipefail
DIR=$1; DATA=$2; REPO=$3; SSH_REPO=$4
JOBS=${MANDEL_KALSHI_JOBS:-$HOME/mandel-kalshi-jobs}
# One data directory for the jobs and for the push: the one this script was given. The key and its Key ID are read by
# the reader itself from the env file, as text. The file is not run as a script here, and the jobs directory is not
# put on PYTHONPATH: the reader adds it itself, after the scope check and behind every library.
export MANDEL_KALSHI_DATA=$DATA MANDEL_KALSHI_JOBS=$JOBS PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH PYTHONSTARTUP PYTHONHOME
reader() { (cd "$DIR" && exec "$DIR/.venv/bin/python" -B -m mandel.live.kalshi_read "$@" </dev/null); }

mkdir -p "$DATA/summary" || { echo "cannot use the data directory $DATA"; exit 1; }
names=(); codes=(); note=""; unusable=0; crc=0
if [ -f "$JOBS/nightly.txt" ]; then reader check-jobs || crc=$?; fi
if [ ! -f "$JOBS/nightly.txt" ]; then
  note="no module ran: there is no nightly.txt in the jobs directory"
elif [ "$crc" = 7 ]; then
  note="no module was started: the jobs directory does not match the approved list"
elif [ "$crc" != 0 ]; then
  note="no module was started: the check of the jobs directory could not be run"
else
  while IFS= read -r mod <&3 || [ -n "$mod" ]; do                # the last line counts without a final newline
    mod=${mod#"${mod%%[![:space:]]*}"}; mod=${mod%"${mod##*[![:space:]]}"}      # blanks at either end, an editor's CR
    case "$mod" in ''|\#*) continue ;; esac
    if ! [[ "$mod" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
      printf 'skipped (not a module name): %q\n' "$mod"
      unusable=$((unusable + 1)); continue
    fi
    echo "== $mod"
    rc=0; reader job "$mod" || rc=$?
    names+=("$mod"); codes+=("$rc")
    [ "$rc" = 0 ] || echo "   $mod stopped (exit $rc)"
    case $rc in
      3|4) echo "   the key or the venue refused: the modules after $mod are not started tonight"; break ;;
    esac
  done 3< "$JOBS/nightly.txt"
  if [ "${#names[@]}" = 0 ]; then note="no module ran: nightly.txt names no module this script can use"; fi
fi

# How the night went, without a file name or anything about the account: module names and exit codes only.
tmp=$DATA/summary/.nightly_run.json.$$.tmp
{
  printf '{\n "at": "%s",\n "modules": [' "$(date -u +%FT%TZ)"
  sep=""
  if [ "${#names[@]}" -gt 0 ]; then
    for i in "${!names[@]}"; do printf '%s\n  {"module": "%s", "exit": %s}' "$sep" "${names[$i]}" "${codes[$i]}"; sep=","; done
  fi
  printf '\n ],\n "unusable_lines": %s,\n "note": "%s"\n}\n' "$unusable" "$note"
} > "$tmp" && mv -f "$tmp" "$DATA/summary/nightly_run.json" || { rm -f "$tmp"; echo "could not write summary/nightly_run.json"; }

prc=0; bash "$DIR/deploy/kalshi/push_status.sh" "$DATA" "$REPO" "$SSH_REPO" </dev/null || prc=$?

fail=0
[ "${#names[@]}" -gt 0 ] || fail=1                                # none ran: no list, a refused directory, or no usable line
[ "$unusable" = 0 ] || fail=1
for c in ${codes[@]+"${codes[@]}"}; do [ "$c" = 0 ] || fail=1; done
[ -z "$note" ] || echo "$note"
if [ "$fail" != 0 ]; then echo "the night did not go clean: see the lines above and summary/nightly_run.json"; exit 1; fi
if [ "$prc" != 0 ]; then echo "the modules ended with 0 but the push did not go through (exit $prc)"; exit "$prc"; fi
