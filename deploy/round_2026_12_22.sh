#!/usr/bin/env bash
# One re-install round for the server, before the repository goes private.
#   curl -fsSL https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/<commit>/deploy/round_2026_12_22.sh -o ~/round.sh
#   PIN=<commit> bash ~/round.sh
# It re-runs the existing installers at PIN (paper runner, captures, pairs arm, remote stop, Kalshi reader, the
# 15-minute recorder), saves the approved Kalshi research jobs with their checksums, and starts the waiting jobs in the
# background. Keys already on this server are kept. It places no order, changes no live test and deletes nothing: the
# old jobs directory is moved aside. A step that fails does not stop the others; the summary at the end names it.
set -uo pipefail
PIN=${PIN:?set PIN=<commit>}
[[ "$PIN" =~ ^[0-9a-f]{40}$ ]] || { echo "PIN must be the full 40-character commit id"; exit 1; }
RAW=${RAW:-https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage}
W=$HOME/mandel-round-logs; mkdir -p "$W"
SUDO=$([ "$(id -u)" = 0 ] && echo "" || echo sudo)
RESULTS=()
step() {  # <name> <command...>
  local n=$1; shift
  printf '== %s ... ' "$n"
  if "$@" >"$W/$n.log" 2>&1 </dev/null; then echo ok; RESULTS+=("OK      $n"); else echo "FAILED"; tail -15 "$W/$n.log"; RESULTS+=("FAILED  $n  (log: $W/$n.log)"); return 1; fi
}
installer() { curl -fsSL "$RAW/$PIN/deploy/$1/install.sh" -o "$W/$1-install.sh" && env PIN="$PIN" "${@:2}" bash "$W/$1-install.sh"; }

step remote-stop   installer control
[ -d "$HOME/mandel-paper" ]   && step paper installer paper
[ -d "$HOME/mandel-capture" ] && step capture installer capture
[ -d "$HOME/mandel-pairs" ]   && step pairs installer pairs
step recorder-15m  env PIN=f2d94bc4d437bb061045d1bd5ea7bb6acfcdbfe3 bash -c \
  'curl -fsSL "'"$RAW/$PIN"'/deploy/recorder/install.sh" -o "'"$W"'/rec.sh" && NAME=predspec BRANCH=claude/prediction-specialist MODULE=experimental.predictionspecialist.hosted_recorder LIB_PIN='"$PIN"' bash "'"$W"'/rec.sh"'

jobs_dir() {
  local new=$HOME/mandel-kalshi-jobs.new d=$HOME/mandel-kalshi-jobs
  local p=5d80f4e3f6e38ca2ae02a71b60903091f685c45c/experimental/predictionspecialist
  local c=ac2582370d6639d93bbf61d43948fe4795281187/experimental/combospecialist/harness
  rm -rf "$new"; mkdir -p "$new/draws"; cd "$new" || return 1
  local f
  local q=916b0793c67d94cde2e33384f8ad62d9af13d85f/experimental/predictionspecialist
  for f in ps001_job ps022_job ps031_job; do curl -fsSL -o "$f.py" "$RAW/$q/$f.py" || return 1; done
  for f in ps004b_job ps023_job ps024_job ps024_nightly ps025_job ps027_job; do curl -fsSL -o "$f.py" "$RAW/$p/$f.py" || return 1; done
  curl -fsSL -o ps029_job.py "$RAW/4efeebafaef46a8066c6361bae1b9848e9aff01c/experimental/predictionspecialist/ps029_job.py" || return 1
  curl -fsSL -o draws/ps001_hourly_events.json "$RAW/$p/draws/ps001_hourly_events.json" || return 1
  curl -fsSL -o kalshi_job_cs012.py "$RAW/$c/kalshi_job_cs012.py" || return 1
  for f in t981_candle_clock t990_exit_flip ps001_nonblock; do curl -fsSL -o "$f.py" "$RAW/$PIN/mandel/live/kalshi_jobs/$f.py" || return 1; done
  curl -fsSL "$RAW/$PIN/deploy/kalshi/approved_jobs.sha256" -o "$W/approved.sha256" || return 1
  find . -type f | sed 's|^\./||' | while read -r f; do
    grep -qxF "$(sha256sum "$f" | cut -d' ' -f1)  $f" "$W/approved.sha256" || { echo "not approved: $f"; exit 1; }
  done || return 1
  printf 'ps024_nightly\nps031_job\n' > nightly.txt
  [ -d "$d" ] && { mv "$d" "$d.old-$(date -u +%Y%m%dT%H%M%S)" || return 1; }
  mv "$new" "$d"
}
if step kalshi-jobs jobs_dir && step kalshi-reader installer kalshi; then
  systemctl is-active --quiet mandel-kalshi-backlog && { echo "stopping the earlier backlog: every job in it resumes from its own files"; $SUDO systemctl stop mandel-kalshi-backlog; }
  cat > "$HOME/mandel-kalshi-backlog.sh" <<'B'
#!/usr/bin/env bash
# The waiting read-only research jobs, one after another. Stops at a refusal, a ceiling or a file mismatch.
cd "$HOME/mandel-kalshi" || exit 1
for j in ps001_nonblock t981_candle_clock ps027_job ps025_job ps004b_job ps029_job ps022_job; do
  echo "== $j $(date -u +%FT%TZ)"
  MANDEL_KALSHI_DATA="$HOME/mandel-kalshi-data" MANDEL_KALSHI_JOBS="$HOME/mandel-kalshi-jobs" .venv/bin/python -m mandel.live.kalshi_read job "$j"; rc=$?
  echo "   exit $rc"
  case $rc in 3|4|7|8) break ;; esac
done
bash deploy/kalshi/push_status.sh "$HOME/mandel-kalshi-data" https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git
B
  step kalshi-backlog $SUDO systemd-run --collect --unit=mandel-kalshi-backlog --uid="$(id -un)" --setenv=HOME="$HOME" /bin/bash "$HOME/mandel-kalshi-backlog.sh"
fi
echo; echo "=== SUMMARY"; printf '%s\n' "${RESULTS[@]}"
for u in mandel-rec-pmus-pools mandel-rec-ttpre mandel-rec-predspec mandel-control.timer; do echo "$(systemctl is-active "$u" 2>/dev/null)  $u"; done
