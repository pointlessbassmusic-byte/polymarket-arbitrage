#!/usr/bin/env bash
# The waiting read-only research jobs, in this order: T-1166 (is the late head start already in Kalshi's price? no request), PS-041 (do the
# results of the day so far say how to bet the next window? no request; the user asked for it on 2026-12-29), T-1169 (does a coin's
# own move pay at the ask on later months? about 600 requests). T-1163, T-1164, T-1041, T-976, T-977
# and T-982 are done. PS-031 runs beside them and goes on from its files. It replaces every earlier round of 2026-12-29.
#   curl -fsSL https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/<commit>/deploy/round_2026_12_29d.sh -o ~/round12.sh
#   PIN=<commit> bash ~/round12.sh
# It moves the read-only Kalshi reader to PIN (its key stays), puts the approved job files beside the ones they need, and starts the jobs
# in the background. It places no order, touches no live test and deletes nothing.
set -uo pipefail
PIN=${PIN:?set PIN=<commit>}
[[ "$PIN" =~ ^[0-9a-f]{40}$ ]] || { echo "PIN must be the full 40-character commit id"; exit 1; }
RAW=${RAW:-https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage}
W=$HOME/mandel-round-logs; J=$HOME/mandel-kalshi-jobs; mkdir -p "$W"
SUDO=$([ "$(id -u)" = 0 ] && echo "" || echo sudo)
[ -d "$J" ] || { echo "FAILED: $J is not there, so the 2026-12-22 round has to run first. Nothing was changed."; exit 1; }
if systemctl is-active --quiet mandel-kalshi-backlog; then echo "stopping the earlier background run: every job in it resumes from its own files"; $SUDO systemctl stop mandel-kalshi-backlog; fi
# PS-031 is stopped while the reader moves; it is started again at the end. The nightly timer stays on.
for u in mandel-kalshi-nightly.service mandel-kalshi-ps031.service; do $SUDO systemctl stop "$u" 2>/dev/null || true; done

echo "1. Kalshi reader (a few minutes)"
curl -fsSL "$RAW/$PIN/deploy/kalshi/install.sh" -o "$W/kalshi-install.sh" && PIN=$PIN bash "$W/kalshi-install.sh" >"$W/kalshi-reader.log" 2>&1 </dev/null \
  || { tail -15 "$W/kalshi-reader.log" 2>/dev/null; echo "FAILED: the reader step. No job was started."; exit 1; }

echo "2. the job files"
A=$HOME/mandel-kalshi/deploy/kalshi/approved_jobs.sha256
K=$HOME/mandel-kalshi/mandel/live/kalshi_jobs
good() { grep -qxF "$(sha256sum "$1" | cut -d' ' -f1)  $(basename "$1")" "$A"; }      # is this exact file on the approved list?
for f in t1139_gap_rule.py t1140_own_move.py t1140_moves.json t1163_fx_yields.py speed_prints.py speed_fair.json t1166_turn_price.py t1166_scores.json t1169_own_price.py t1169_moves.json; do
  good "$K/$f" && cp "$K/$f" "$J/" || { echo "FAILED: $f is not the approved one. No job was started."; exit 1; }
done
# PS-041 comes from the prediction desk's branch, at the commit Mandel read; the approved list fixes its exact content.
curl -fsSL "$RAW/a8b905a74de824325afe29a230df4654f278424c/experimental/predictionspecialist/ps041_job.py" -o "$W/ps041_job.py" && good "$W/ps041_job.py" && cp "$W/ps041_job.py" "$J/" \
  || { echo "FAILED: ps041_job.py could not be fetched or is not the approved one. No job was started."; exit 1; }
for f in ps035_job.py ps039_job.py ps039_sizes.json; do
  good "$J/$f" || { echo "FAILED: $f from the earlier rounds is missing or not the approved one. No job was started."; exit 1; }
done
[ -s "$HOME/mandel-kalshi-data/raw/ps039/pages.jsonl" ] || { echo "FAILED: the market list from the 2026-12-27 round is missing. No job was started."; exit 1; }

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
t1166_turn_price t1166 1 0
ps041_job ps041 1 0
t1169_own_price t1169 3 60
L
B
$SUDO systemd-run --collect --unit=mandel-kalshi-backlog --uid="$(id -un)" --setenv=HOME="$HOME" /bin/bash "$HOME/mandel-kalshi-backlog.sh" \
  || { echo "FAILED: the jobs did not start."; exit 1; }
# PS-031 runs beside them until 00:05 UTC; the nightly run at 00:20 UTC then goes on from its files.
LEFT=$(( ( $(date -u -d "$(date -u +%F) 00:05 UTC + 1 day" +%s) - $(date +%s) ) / 3600 ))
[ "$LEFT" -gt 20 ] && LEFT=20                   # the reader stops any process at 21 hours
[ "$(date -u +%H%M)" -lt 0021 ] && LEFT=0      # the nightly run is about to start it
if [ "$LEFT" -ge 1 ]; then
  $SUDO systemd-run --collect --unit=mandel-kalshi-ps031 --uid="$(id -un)" --setenv=HOME="$HOME" --setenv=MANDEL_KALSHI_MAX_HOURS="$LEFT" \
    --setenv=MANDEL_KALSHI_DATA="$HOME/mandel-kalshi-data" --setenv=MANDEL_KALSHI_JOBS="$HOME/mandel-kalshi-jobs" \
    --working-directory="$HOME/mandel-kalshi" "$HOME/mandel-kalshi/.venv/bin/python" -m mandel.live.kalshi_read job ps031_job \
    || { echo "FAILED: PS-031 did not start."; exit 1; }
fi
sleep 5
echo "=== SUMMARY: jobs $(systemctl is-active mandel-kalshi-backlog), PS-031 $([ "$LEFT" -ge 1 ] && systemctl is-active mandel-kalshi-ps031 || echo "starts at 00:20 UTC")"
