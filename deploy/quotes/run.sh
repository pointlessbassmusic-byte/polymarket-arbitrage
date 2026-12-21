#!/usr/bin/env bash
# One-off quote check for T-920 and T-932 on the paper box: GDX, GDXJ, SIL and their placebos, quotes at 09:31 ET and at
# the close, 2018 to yesterday, from Alpaca's free SIP history, with the PAPER keys already in /etc/mandel-paper.env.
#
#   curl -fsSL "https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/claude/mandel-genesis/deploy/quotes/run.sh?v=1" | PIN=<commit> bash
#
# It places no order and touches no running sleeve: its own checkout (~/mandel-quotes), the paper install's venv, a
# transient systemd unit (mandel-quotes) that survives logging out, about an hour of reads. Raw quotes are never
# stored: each session is reduced at once to basis-point rows (spreads, mid-vs-print gaps; no prices), which are pushed
# with a summary to branch capture/quotes, with the deploy key the other pushes use. Re-running resumes where it stopped.
# Watch:  journalctl -fu mandel-quotes        Stop: sudo systemctl stop mandel-quotes
set -euo pipefail
REPO=${REPO:-https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git}
SSH_REPO=${SSH_REPO:-git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git}
BRANCH=${BRANCH:-claude/mandel-genesis}
PIN=${PIN:?set PIN=<commit>}
DIR=${DIR:-$HOME/mandel-quotes}
OUT=${OUT:-$HOME/mandel-quotes-data}
PY=${PY:-$HOME/mandel-paper/.venv/bin/python}
[ -f /etc/mandel-paper.env ] || { echo "no /etc/mandel-paper.env: install the paper runner first (deploy/paper/install.sh)"; exit 1; }
[ -x "$PY" ] || { echo "no venv at $PY: install the paper runner first"; exit 1; }
if [ ! -d "$DIR/.git" ]; then git clone -q --branch "$BRANCH" "$REPO" "$DIR"; fi
git -C "$DIR" fetch -q origin "$BRANCH"
git -C "$DIR" checkout -q --detach "$PIN"
echo "== checkout $(git -C "$DIR" rev-parse --short HEAD); tests"
(cd "$DIR" && "$PY" -m pytest -q tests/test_mandel_alpaca_quotes.py) || { echo "tests failed: nothing started"; exit 1; }
echo "== one-session probe (2026-03-02) against the live data API"
(cd "$DIR" && set -a && . /etc/mandel-paper.env && set +a && "$PY" - <<'PYEOF'
import json, os
from datetime import date
import httpx
from mandel.data import alpaca_quotes as Q
h = {"APCA-API-KEY-ID": os.environ["ALPACA_API_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_API_SECRET_KEY"]}
c = httpx.Client(timeout=30)
def get(u, p):
    r = c.get(u, params=p, headers=h); r.raise_for_status(); return r.json()
rows = Q.session_rows(date(2026, 3, 2), "16:00", Q.Fetcher(get), {}, syms=("GDX", "SIL"))
print(json.dumps([{k: r[k] for k in ("s", "open_spread_bp", "close_spread_bp", "open_lag_s")} for r in rows]))
assert all(r["open_spread_bp"] is not None for r in rows), "no valid quote came back: the SIP history is not readable with these keys"
PYEOF
) || { echo "probe failed: the data API did not serve SIP quotes to these keys; nothing started"; exit 1; }
sudo systemctl stop mandel-quotes 2>/dev/null || true
sudo systemctl reset-failed mandel-quotes 2>/dev/null || true
sudo systemd-run --unit=mandel-quotes --uid="$(id -un)" --property=EnvironmentFile=/etc/mandel-paper.env \
  --working-directory="$DIR" --setenv=HOME="$HOME" \
  /bin/bash "$DIR/deploy/quotes/job.sh" "$PY" "$OUT" "$REPO" "$SSH_REPO"
echo "== started: journalctl -fu mandel-quotes (about an hour; it pushes branch capture/quotes when done)"
