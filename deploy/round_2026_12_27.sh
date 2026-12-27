#!/usr/bin/env bash
# Run PS-039 (T-1130: does Kalshi's 15-minute price allow for the size of the run?), then T-1036 (how alike the streak bets
# are; it sends no request), PS-038 (long hourly runs on SOL and XRP) and the rest of PS-022. PS-031 goes on beside them.
# It replaces round_2026_12_26.sh, which need not be run.
#   curl -fsSL https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/<commit>/deploy/round_2026_12_27.sh -o ~/round6.sh
#   PIN=<commit> bash ~/round6.sh
# It moves the read-only Kalshi reader to PIN (its key stays), puts the approved job files in place beside the ones they need, and
# starts the jobs in the background. Every job resumes from its own files. It places no order, touches no live test and deletes nothing.
set -uo pipefail
PIN=${PIN:?set PIN=<commit>}
[[ "$PIN" =~ ^[0-9a-f]{40}$ ]] || { echo "PIN must be the full 40-character commit id"; exit 1; }
RAW=${RAW:-https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage}
W=$HOME/mandel-round-logs; J=$HOME/mandel-kalshi-jobs; mkdir -p "$W"
SUDO=$([ "$(id -u)" = 0 ] && echo "" || echo sudo)
[ -d "$J" ] || { echo "FAILED: $J is not there, so the 2026-12-22 round has to run first. Nothing was changed."; exit 1; }
if systemctl is-active --quiet mandel-kalshi-backlog; then echo "stopping the earlier background run: every job in it resumes from its own files"; $SUDO systemctl stop mandel-kalshi-backlog; fi
# PS-031 is stopped while the reader moves and started again below; it goes on from its files. The nightly timer stays on.
for u in mandel-kalshi-nightly.service mandel-kalshi-ps031.service; do $SUDO systemctl stop "$u" 2>/dev/null || true; done

echo "1. Kalshi reader (a few minutes)"
curl -fsSL "$RAW/$PIN/deploy/kalshi/install.sh" -o "$W/kalshi-install.sh" && PIN=$PIN bash "$W/kalshi-install.sh" >"$W/kalshi-reader.log" 2>&1 </dev/null \
  || { tail -15 "$W/kalshi-reader.log" 2>/dev/null; echo "FAILED: the reader step. No job was started."; exit 1; }

echo "2. the job files"
A=$HOME/mandel-kalshi/deploy/kalshi/approved_jobs.sha256
fetch() {  # <commit> <file> [folder]: download, then check it against the approved list
  curl -fsSL "$RAW/$1/experimental/${3:-predictionspecialist}/$2" -o "$W/$2" && grep -qxF "$(sha256sum "$W/$2" | cut -d' ' -f1)  $2" "$A"
}
fetch f074639178b63862d7ad856f2ec80b6e6d107fcc ps038_job.py && fetch f074639178b63862d7ad856f2ec80b6e6d107fcc ps035_job.py \
  && fetch 8288c6c97021bc9b14df0c08046dc7fa4f3d74b3 ps039_job.py && fetch 8288c6c97021bc9b14df0c08046dc7fa4f3d74b3 ps039_sizes.json \
  && T=$HOME/mandel-kalshi/mandel/live/kalshi_jobs/t1036_streak_risk.py && grep -qxF "$(sha256sum "$T" | cut -d' ' -f1)  t1036_streak_risk.py" "$A" \
  && [ -f "$J/ps023_job.py" ] && [ -f "$J/ps024_job.py" ] \
  && cp "$W/ps039_job.py" "$W/ps039_sizes.json" "$W/ps038_job.py" "$W/ps035_job.py" "$T" "$J/" \
  || { echo "FAILED: a job file is missing or is not the approved one. No job was started."; exit 1; }

echo "3. the jobs, in the background"
cat > "$HOME/mandel-kalshi-backlog.sh" <<'B'
#!/usr/bin/env bash
# The waiting read-only research jobs, one after another. A job that stopped part way is started again, up to its
# number of tries. A refusal, a ceiling or a file mismatch ends the whole run.
cd "$HOME/mandel-kalshi" || exit 1
export MANDEL_KALSHI_DATA=$HOME/mandel-kalshi-data MANDEL_KALSHI_JOBS=$HOME/mandel-kalshi-jobs
push() { bash deploy/kalshi/push_status.sh "$MANDEL_KALSHI_DATA" https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git </dev/null; }
while read -r job summary tries pause; do
  for n in $(seq "$tries"); do
    echo "== $job, try $n $(date -u +%FT%TZ)"
    .venv/bin/python -m mandel.live.kalshi_read job "$job" </dev/null; rc=$?
    echo "   exit $rc"
    case $rc in 3|4|6|7|8) push; exit "$rc" ;; esac
    grep -qE '"status": ?"complete"' "$MANDEL_KALSHI_DATA/summary/$summary.json" 2>/dev/null && break
    [ "$n" = "$tries" ] || sleep "$pause"
  done
  push
done <<'L'
ps039_job ps039 5 60
t1036_streak_risk t1036 1 0
ps038_job ps038 6 60
ps022_job ps022 5 1800
L
B
$SUDO systemd-run --collect --unit=mandel-kalshi-backlog --uid="$(id -un)" --setenv=HOME="$HOME" /bin/bash "$HOME/mandel-kalshi-backlog.sh" \
  || { echo "FAILED: the jobs did not start."; exit 1; }
# PS-031 runs beside them until 00:05 UTC; the nightly run at 00:20 UTC then goes on from its files.
LEFT=$(( ( $(date -u -d "$(date -u +%F) 00:05 UTC + 1 day" +%s) - $(date +%s) ) / 3600 ))
[ "$(date -u +%H%M)" -lt 0021 ] && LEFT=0      # the nightly run is about to start it
if [ "$LEFT" -ge 1 ]; then
  $SUDO systemd-run --collect --unit=mandel-kalshi-ps031 --uid="$(id -un)" --setenv=HOME="$HOME" --setenv=MANDEL_KALSHI_MAX_HOURS="$LEFT" \
    --setenv=MANDEL_KALSHI_DATA="$HOME/mandel-kalshi-data" --setenv=MANDEL_KALSHI_JOBS="$HOME/mandel-kalshi-jobs" \
    --working-directory="$HOME/mandel-kalshi" "$HOME/mandel-kalshi/.venv/bin/python" -m mandel.live.kalshi_read job ps031_job \
    || { echo "FAILED: PS-031 did not start."; exit 1; }
fi
sleep 5
echo "=== SUMMARY: jobs $(systemctl is-active mandel-kalshi-backlog), PS-031 $([ "$LEFT" -ge 1 ] && systemctl is-active mandel-kalshi-ps031 || echo "starts at 00:20 UTC")"
