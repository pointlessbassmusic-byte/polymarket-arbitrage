#!/usr/bin/env bash
# Finish the Kalshi research jobs that stopped part way on 2026-12-23, and run the new one (PS-032).
#   curl -fsSL https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/<commit>/deploy/round_2026_12_23.sh -o ~/round2.sh
#   PIN=<commit> bash ~/round2.sh
# It moves the read-only Kalshi reader to PIN (its key stays), adds one approved job file, and starts four jobs in the
# background. Every job resumes from its own files. It places no order, touches no live test and deletes nothing.
set -uo pipefail
PIN=${PIN:?set PIN=<commit>}
[[ "$PIN" =~ ^[0-9a-f]{40}$ ]] || { echo "PIN must be the full 40-character commit id"; exit 1; }
RAW=${RAW:-https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage}
W=$HOME/mandel-round-logs; J=$HOME/mandel-kalshi-jobs; mkdir -p "$W"
SUDO=$([ "$(id -u)" = 0 ] && echo "" || echo sudo)
[ -d "$J" ] || { echo "FAILED: $J is not there, so the 2026-12-22 round has to run first. Nothing was changed."; exit 1; }
if systemctl is-active --quiet mandel-kalshi-backlog; then echo "The earlier jobs are still running. Nothing was changed; run this again later."; exit 1; fi

echo "1. Kalshi reader (a few minutes)"
curl -fsSL "$RAW/$PIN/deploy/kalshi/install.sh" -o "$W/kalshi-install.sh" && PIN=$PIN bash "$W/kalshi-install.sh" >"$W/kalshi-reader.log" 2>&1 </dev/null \
  || { tail -15 "$W/kalshi-reader.log" 2>/dev/null; echo "FAILED: the reader step. No job was started."; exit 1; }

echo "2. the new job file"
curl -fsSL "$RAW/b9c0f6f3064cca76c48d25966726544a07a41926/experimental/predictionspecialist/ps032_job.py" -o "$W/ps032_job.py" \
  && grep -qxF "$(sha256sum "$W/ps032_job.py" | cut -d' ' -f1)  ps032_job.py" "$HOME/mandel-kalshi/deploy/kalshi/approved_jobs.sha256" \
  && cp "$W/ps032_job.py" "$J/ps032_job.py" \
  || { echo "FAILED: the job file is missing or is not the approved one. No job was started."; exit 1; }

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
t981_candle_clock t981 2 60
ps032_job ps032 2 60
ps004b_job ps004b 3 60
ps022_job ps022 5 1800
L
B
$SUDO systemd-run --collect --unit=mandel-kalshi-backlog --uid="$(id -un)" --setenv=HOME="$HOME" /bin/bash "$HOME/mandel-kalshi-backlog.sh" \
  || { echo "FAILED: the jobs did not start."; exit 1; }
sleep 5
echo "=== SUMMARY: jobs $(systemctl is-active mandel-kalshi-backlog)"
