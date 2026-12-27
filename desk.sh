#!/usr/bin/env bash
# Day-to-day control of the desk from any terminal, a phone's SSH app
# included: short commands, prompts instead of file editing, nothing to
# remember. Run it from the repo directory on the server.
#
#   ./desk.sh status      what is running, the dashboard URL, preflight, research counts
#   ./desk.sh keys        add or replace API keys in .env (prompts; a pasted PEM is fine)
#   ./desk.sh arm         perp.live: true + CRYPTOBOT_ARM_LIVE=yes, then restart (real money)
#   ./desk.sh disarm      back to paper, then restart
#   ./desk.sh update      git pull, rebuild, restart
#   ./desk.sh logs        follow the desk log
#   ./desk.sh tunnel      how to reach the dashboard from this phone or laptop
#   ./desk.sh remote      one private HTTPS address for the dashboard (Tailscale), phone and desktop alike
#   ./desk.sh url         the dashboard URL(s) to bookmark
#   ./desk.sh digest      today's digest, as the webhook would get it
#   ./desk.sh bankroll N  the real-money bankroll in USD (risk.bankroll_usd), then restart
#   ./desk.sh kalshi ID FILE   the Kalshi key id and private-key file, no prompts, then restart
#   ./desk.sh alpaca ID SECRET the Alpaca (paper or live) key, no prompts, then restart
#   ./desk.sh webhook URL      the Discord/Slack webhook, no prompts, then restart
#   ./desk.sh check            Kalshi's raw answers to the preflight questions (no secrets printed)
#   ./desk.sh rotate      new dashboard token (after the old one was shown somewhere), then restart
#   ./desk.sh review      weekly: live bounce-short vs its backtest, and every forward test's read date
#   ./desk.sh polyus      your Polymarket US API key id and secret (typed hidden, stored in .env)
#   ./desk.sh orbcheck    test every Alpaca call the ORB pilot makes (paper; one share if the market is open)
#   ./desk.sh stocks      the stock day-trading backtest (daytrade-stocks): pulls 2 years of SPY/QQQ/IWM bars, about 5 minutes
#   ./desk.sh meme        the memecoin judge's paper record (meme-judge-forward)
#   ./desk.sh polyhistory your Polymarket US record: where the losses came from, and the opposite side
#   ./desk.sh fav         the Kalshi daily BTC favourite: shadow log and (once armed) the real pilot
#   ./desk.sh favcheck    the favourite bot's key, balance and what it would buy now (no order)
#   ./desk.sh favarm      favourite.live: true (real pilot; refused by the bot until the registry verdict is alive)
#   ./desk.sh favdisarm   favourite.live: false
#   ./desk.sh export      today's status (books, heartbeats, holes, reports; no secrets), also saved in state/export/
#   ./desk.sh pushstatus  export, then push it to the private branch desk/status (refuses while the repo is public)
#   ./desk.sh repairbook  void closed trades booked at an impossible price (shows them, asks, stops and restarts the desk)
#   ./desk.sh real        bounce-short sends REAL orders (needs arm + a funded perps balance; kept across restarts)
#   ./desk.sh paper       bounce-short back to paper (kept across restarts)
#   ./desk.sh account     every fill and settlement on the Kalshi account, from any app or bot (read-only)
#   ./desk.sh strategies  every runner strategy: stage, paper and real record, and whether the next stage is open
#   ./desk.sh strategy NAME STAGE   move a strategy to off | paper | micro | real (real stages are refused until their gate is met)
#   ./desk.sh hourlyfav start|status|read|maker   the hourly BTC favourite test (kalshi-btc-hourly-favourite-oos): start the
#                         background pull (7 to 10 hours, survives closing the terminal), check it, read the verdict; maker = the resting-order variant
#   ./desk.sh tournament  the paper tournament's scoreboard: every rule variant's trades, profit after costs, cuts and flags
#   ./desk.sh filltest    REAL: six ~$15 round trips on Kalshi perps to check the paper fills (shows the plan, then asks)
#   ./desk.sh datakey     save the Alpaca data account's key (prices only, never orders)
#   ./desk.sh ibit        fill the missing IBIT option days from Alpaca, compare with Cboe's, show what is on file
#   ./desk.sh lateday     the late-day momentum backtest on SPY and QQQ (late-day-momentum-etf): pulls six years of bars, about 10 minutes
#
# `keys`, `arm` and `disarm` edit files only; the restart is skipped when
# Docker is not running (so they also work before the first deploy).
set -euo pipefail
cd "$(dirname "$0")"

ENV_FILE=.env
dash_port() { local p; p="$(get_env CRYPTOBOT_DASH_PORT)"; echo "${p:-8080}"; }
CFG=cryptobot_config.yaml

dc() {
  if docker info >/dev/null 2>&1; then docker compose "$@"; else sudo docker compose "$@"; fi
}
have_docker() { command -v docker >/dev/null 2>&1 && (docker info >/dev/null 2>&1 || sudo -n docker info >/dev/null 2>&1); }

ensure_env() {
  if [ ! -f "$ENV_FILE" ]; then
    TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))' 2>/dev/null || openssl rand -hex 32)"
    sed "s/^CRYPTOBOT_DASH_TOKEN=.*/CRYPTOBOT_DASH_TOKEN=$TOKEN/" .env.example > "$ENV_FILE"
    chmod 600 "$ENV_FILE"
    echo "wrote $ENV_FILE with a fresh dashboard token"
  fi
}

# set_env KEY VALUE: replace the line or append it; the value is written verbatim.
set_env() {
  local key="$1" val="$2" tmp
  ensure_env
  tmp="$(mktemp)"
  if grep -q "^${key}=" "$ENV_FILE"; then
    # the value goes through ENVIRON, not -v: awk -v would turn a literal \n into a newline
    K="$key" V="$val" awk 'BEGIN{FS="="} $1==ENVIRON["K"] {print ENVIRON["K"]"="ENVIRON["V"]; next} {print}' "$ENV_FILE" > "$tmp"
  else
    cat "$ENV_FILE" > "$tmp"; printf '%s=%s\n' "$key" "$val" >> "$tmp"
  fi
  cat "$tmp" > "$ENV_FILE"; rm -f "$tmp"; chmod 600 "$ENV_FILE"
}

get_env() { grep "^$1=" "$ENV_FILE" 2>/dev/null | cut -d= -f2- || true; }

# prompt VAR "label" [secret]: read one value; empty keeps what is there.
prompt() {
  local key="$1" label="$2" secret="${3:-}" cur val
  cur="$(get_env "$key")"
  if [ -n "$cur" ]; then label="$label [set, enter keeps it]"; else label="$label [blank to skip]"; fi
  if [ -n "$secret" ]; then read -r -s -p "$label: " val; echo; else read -r -p "$label: " val; fi
  if [ -n "$val" ]; then set_env "$key" "$val"; echo "  $key saved"; fi
}

# prompt_pem KEY "label": a file path, a one-line PEM with literal \n, or a pasted multi-line PEM.
prompt_pem() {
  local key="$1" label="$2" first lines line
  echo "$label: paste the PEM (ends with END ... KEY), or type a file path, or enter to skip"
  read -r first
  [ -z "$first" ] && return 0
  if [ -f "$first" ]; then
    set_env "$key" "$(awk 'BEGIN{ORS="\\n"} {print}' "$first")"
    echo "  $key saved from $first"; return 0
  fi
  if [[ "$first" == *'\n'* ]]; then set_env "$key" "$first"; echo "  $key saved"; return 0; fi
  lines="$first"
  if [[ "$first" != *"END"* ]]; then
    while IFS= read -r line; do
      lines="$lines\\n$line"
      [[ "$line" == *"END"* ]] && break
    done
  fi
  set_env "$key" "$lines"
  echo "  $key saved"
}

cmd_keys() {
  ensure_env
  echo "Keys go into $ENV_FILE (mode 600). Never a key with withdrawal permission."
  echo
  echo "Kalshi (the live venue): key id, then the private key PEM."
  prompt CRYPTOBOT_KALSHI_KEY_ID "Kalshi key id"
  prompt_pem CRYPTOBOT_KALSHI_KEY_PEM "Kalshi private key"
  echo
  echo "Alpaca (stocks, paper or live keys):"
  prompt CRYPTOBOT_ALPACA_KEY_ID "Alpaca key id"
  prompt CRYPTOBOT_ALPACA_SECRET_KEY "Alpaca secret" secret
  echo
  echo "Optional:"
  prompt CRYPTOBOT_ALERT_WEBHOOK "Discord/Slack webhook URL"
  prompt CRYPTOBOT_KRAKEN_KEY "Kraken API key"
  prompt CRYPTOBOT_KRAKEN_SECRET "Kraken API secret" secret
  prompt CRYPTOBOT_TASTY_CLIENT_SECRET "tastytrade client secret" secret
  prompt CRYPTOBOT_TASTY_REFRESH_TOKEN "tastytrade refresh token" secret
  echo
  restart_if_running
  echo "next: ./desk.sh status"
}

cmd_datakey() {
  ensure_env
  echo "The Alpaca DATA account's paper key: prices only, never orders. It goes into $ENV_FILE (mode 600)."
  prompt CRYPTOBOT_ALPACA_DATA_KEY_ID "Alpaca data key id"
  prompt CRYPTOBOT_ALPACA_DATA_SECRET_KEY "Alpaca data secret" secret
  restart_if_running
  echo "the desk fills the missing IBIT days by itself now (about 5 minutes); then: ./desk.sh ibit"
}

set_live() {
  local flag="$1" block="${2:-perp}" tmp
  tmp="$(mktemp)"
  # only that block's own `live:` line (the first `  live:` after `^<block>:`)
  awk -v f="$flag" -v b="$block:" '
    $0 ~ "^" b {inb=1}
    inb && /^  live:/ && !done {sub(/live: *(true|false)/, "live: " f); done=1}
    /^[a-z]/ && $0 !~ "^" b {inb=0}
    {print}' "$CFG" > "$tmp"
  cat "$tmp" > "$CFG"; rm -f "$tmp"
}

cmd_pushstatus() {
  bash deploy/push_desk_status.sh || exit 1
  local line="17 22 * * * cd $PWD && bash deploy/push_desk_status.sh >> $PWD/state/export/push.log 2>&1"
  if ! crontab -l 2>/dev/null | grep -q push_desk_status; then
    (crontab -l 2>/dev/null; echo "$line") | crontab -
    echo "daily push installed: 22:17 UTC (crontab -l shows it)"
  fi
}

cmd_trade() {
  # The dashboard's "trade real" / "paper only" buttons, from the terminal.
  ensure_env
  local mode="$1" ok token
  if [ "$mode" = real ]; then
    echo "The bounce-short will send REAL orders on Kalshi from its next signal (up to \$500 an order),"
    echo "and stays real across restarts until ./desk.sh paper or ./desk.sh disarm."
    read -r -p "Type REAL to go on: " ok
    [ "$ok" = REAL ] || { echo "nothing changed"; return 0; }
  fi
  token="$(get_env CRYPTOBOT_DASH_TOKEN)"
  curl -sS -X POST -H "x-dashboard-token: $token" -H "content-type: application/json" \
    -d "{\"strategy\":\"bounce\",\"mode\":\"$mode\"}" "http://127.0.0.1:$(dash_port)/api/strategy_mode" \
    || echo "the desk did not answer on port $(dash_port): is it running? (./desk.sh status)"
  echo
}

cmd_repairbook() {
  dc run --rm desk python -m cryptobot.book_repair --state /data
  local ok
  read -r -p "Stop the desk, void the trades above and start it again? [y/N] " ok
  case "$ok" in y|Y|yes) ;; *) echo "nothing changed"; return 0 ;; esac
  dc stop desk
  dc run --rm desk python -m cryptobot.book_repair --state /data --apply
  dc start desk
  echo "desk restarted; the voided trades are in state/voided_trades.jsonl"
}

cmd_favarm() {
  # The favourite pilot also needs CRYPTOBOT_ARM_LIVE=yes (./desk.sh arm) and the
  # registry verdict of kalshi-btc-daily-favourite-oos alive; the bot checks both.
  set_live "$1" favourite
  echo "favourite.live: $1 (pilot: \$25 a day max, stops itself at a \$100 loss or 30 settled days)"
  restart_if_running
  if have_docker; then dc run --rm desk python -m cryptobot.favourite_bot --state /data --check 2>/dev/null | sed 's/^/  /'; fi
}

cmd_kalshi() {
  # Non-interactive: ./desk.sh kalshi <access key id> <private key file>
  local id="${1:-}" file="${2:-}"
  ensure_env
  if [ -z "$id" ] || [ -z "$file" ] || [ ! -f "$file" ]; then
    echo "usage: ./desk.sh kalshi ACCESS-KEY-ID kalshi.pem   (the file must exist)"; exit 1
  fi
  if ! grep -q "BEGIN" "$file"; then
    echo "$file does not look like a private key (no BEGIN line)"; exit 1
  fi
  set_env CRYPTOBOT_KALSHI_KEY_ID "$(printf '%s' "$id" | tr -d '\r\n ')"
  set_env CRYPTOBOT_KALSHI_KEY_PEM "$(tr -d '\r' < "$file" | awk 'BEGIN{ORS="\\n"} {print}')"   # one line, \n between
  echo "Kalshi key id and private key saved to $ENV_FILE (mode 600). You can delete $file now."
  restart_if_running
}

cmd_alpaca() {
  local id="${1:-}" secret="${2:-}"
  ensure_env
  if [ -z "$id" ] || [ -z "$secret" ]; then echo "usage: ./desk.sh alpaca KEY-ID SECRET"; exit 1; fi
  set_env CRYPTOBOT_ALPACA_KEY_ID "$(printf '%s' "$id" | tr -d '\r\n ')"
  set_env CRYPTOBOT_ALPACA_SECRET_KEY "$(printf '%s' "$secret" | tr -d '\r\n ')"
  echo "Alpaca key saved to $ENV_FILE."
  restart_if_running
}

cmd_polyus() {
  # Prompts with hidden input: the secret never lands in shell history or on screen.
  ensure_env
  local id sec
  read -rp "Polymarket US Key ID: " id
  read -rsp "Polymarket US Secret Key (hidden): " sec; echo
  id="$(printf '%s' "$id" | tr -d '\r\n ')"; sec="$(printf '%s' "$sec" | tr -d '\r\n ')"
  if [ -z "$id" ] || [ -z "$sec" ]; then echo "both values are needed"; exit 1; fi
  if ! printf '%s' "$id" | grep -Eq '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'; then
    echo "the Key ID should look like xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx (36 characters, one line)."
    echo "If it wrapped when you copied it, paste it into a text editor first and copy it again as one line. Nothing was saved."
    exit 1
  fi
  if [ "${#sec}" -lt 40 ]; then
    echo "that secret is only ${#sec} characters; the Secret Key is a long base64 string. Nothing was saved."
    exit 1
  fi
  set_env POLYMARKET_US_KEY_ID "$id"
  set_env POLYMARKET_US_SECRET "$sec"
  echo "saved to $ENV_FILE (mode 600). Run ./desk.sh polyhistory. Revoke the key at polymarket.us/developer when done."
}
cmd_webhook() {
  local url="${1:-}"
  ensure_env
  case "$url" in https://*) ;; *) echo "usage: ./desk.sh webhook https://discord.com/api/webhooks/..."; exit 1;; esac
  set_env CRYPTOBOT_ALERT_WEBHOOK "$(printf '%s' "$url" | tr -d '\r\n ')"
  echo "webhook saved; fills, exits, halts and the daily digest go there."
  restart_if_running
}

cmd_bankroll() {
  local n="${1:-}" tmp
  case "$n" in ''|*[!0-9.]*) echo "usage: ./desk.sh bankroll 250"; exit 1;; esac
  tmp="$(mktemp)"
  # only the risk: block's own `bankroll_usd:` line
  awk -v n="$n" '
    /^risk:/ {inrisk=1}
    inrisk && /^  bankroll_usd:/ && !done {sub(/bankroll_usd: *[0-9.]+/, "bankroll_usd: " n); done=1}
    /^[a-z]/ && !/^risk:/ {inrisk=0}
    {print}' "$CFG" > "$tmp"
  cat "$tmp" > "$CFG"; rm -f "$tmp"
  echo "real bankroll: \$$n (risk.bankroll_usd). Fund the Kalshi perps balance with at least that."
  restart_if_running
}

cmd_rotate() {
  ensure_env
  local token
  token="$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))' 2>/dev/null || openssl rand -hex 32)"
  set_env CRYPTOBOT_DASH_TOKEN "$token"
  echo "dashboard token replaced; the old address no longer works. ./desk.sh url prints the new one."
  restart_if_running
}

cmd_arm() {
  ensure_env
  if [ -z "$(get_env CRYPTOBOT_KALSHI_KEY_ID)" ] || [ -z "$(get_env CRYPTOBOT_KALSHI_KEY_PEM)" ]; then
    echo "no Kalshi key in $ENV_FILE yet: run ./desk.sh keys first"; exit 1
  fi
  set_live true
  set_env CRYPTOBOT_ARM_LIVE yes
  echo "armed: perp.live: true, CRYPTOBOT_ARM_LIVE=yes. Real orders go out once preflight is all [ok]."
  restart_if_running
  echo "next: ./desk.sh status (preflight must be all [ok]; the dashboard's real toggle is then unlocked)"
}

cmd_disarm() {
  ensure_env
  set_live false
  set_env CRYPTOBOT_ARM_LIVE ""
  # a later arm must not go real by itself: ./desk.sh real is asked again
  if [ -d state ]; then printf '{"mode": "sim", "ts": %s}\n' "$(date +%s)" > state/perp_mode.json; fi
  echo "disarmed: paper trading only"
  restart_if_running
}

restart_if_running() {
  if have_docker && dc ps --status running 2>/dev/null | grep -q desk; then
    echo "restarting the desk…"; dc up -d --force-recreate >/dev/null
  else
    echo "(desk not running; ./deploy.sh starts it)"
  fi
}

cmd_status() {
  ensure_env
  local token ip
  token="$(get_env CRYPTOBOT_DASH_TOKEN)"
  ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
  if have_docker; then
    echo "containers:"; dc ps 2>/dev/null | sed 's/^/  /'
  else
    echo "docker is not installed or not running: ./deploy.sh"
  fi
  echo
  echo "armed: perp.live=$(grep -A40 '^perp:' "$CFG" | grep -m1 '^  live:' | awk '{print $2}'), CRYPTOBOT_ARM_LIVE=$(get_env CRYPTOBOT_ARM_LIVE | sed 's/^$/(blank)/')"
  echo "bounce-short trades: $(grep -o '"mode": *"[a-z]*"' state/perp_mode.json 2>/dev/null | grep -o 'real\|sim' || echo sim) (real needs the line above, a funded perps balance and ./desk.sh real)"
  echo "keys: kalshi=$([ -n "$(get_env CRYPTOBOT_KALSHI_KEY_ID)" ] && echo yes || echo no) alpaca=$([ -n "$(get_env CRYPTOBOT_ALPACA_KEY_ID)" ] && echo yes || echo no) webhook=$([ -n "$(get_env CRYPTOBOT_ALERT_WEBHOOK)" ] && echo yes || echo no)"
  cmd_url | sed "s/?t=.*/?t=<token: .\/desk.sh url>/; s/^/dashboard /"
  echo
  if have_docker && dc ps --status running 2>/dev/null | grep -q desk; then
    echo "preflight:"; dc run --rm desk python -m cryptobot.desk --state-dir /data --preflight 2>/dev/null | sed 's/^/  /'
    echo
    echo "research data:"; dc run --rm desk python -m cryptobot.vrp_collect --state /data --report 2>/dev/null | head -4 | sed 's/^/  /'
    dc run --rm desk python -m cryptobot.orb_bot --state /data --report 2>/dev/null | sed 's/^/  /'
    dc run --rm desk python -m cryptobot.macro_bot --state /data --report 2>/dev/null | sed 's/^/  /'
    dc run --rm desk python -m cryptobot.book_recorder --state /data --report 2>/dev/null | sed 's/^/  /'
  fi
}

HF_NAME=desk-hourlyfav
hf_docker() { if docker info >/dev/null 2>&1; then docker "$@"; else sudo docker "$@"; fi; }
cmd_hourlyfav() {
  local running=""
  case "${1:-status}" in
    start)
      running="$(hf_docker ps -q -f "name=^${HF_NAME}$")"
      if [ -n "$running" ]; then echo "the pull is already running; ./desk.sh hourlyfav status"; return 0; fi
      hf_docker rm "$HF_NAME" >/dev/null 2>&1 || true
      dc run -d --name "$HF_NAME" desk python -m cryptobot.hourly_favourite_read pull --state /data/hourly_fav >/dev/null
      echo "started in the background: it lists two months of hourly Bitcoin contracts, then pulls their minute prices."
      echo "The first 20 to 30 minutes are the listing; status says \"still listing\" until it is done."
      echo "It takes 7 to 10 hours and keeps going after you close this window. A restart picks up where it stopped."
      echo "Check on it:  ./desk.sh hourlyfav status      When it says COMPLETE:  ./desk.sh hourlyfav read"
      ;;
    status)
      running="$(hf_docker ps -q -f "name=^${HF_NAME}$")"
      if [ -n "$running" ]; then echo "background pull: running"; else echo "background pull: not running (./desk.sh hourlyfav start resumes it if it is not complete)"; fi
      dc run --rm desk python -m cryptobot.hourly_favourite_read status --state /data/hourly_fav
      hf_docker logs --tail 3 "$HF_NAME" 2>&1 | sed 's/^/  log: /' || true
      ;;
    read) dc run --rm desk python -m cryptobot.hourly_favourite_read read --state /data/hourly_fav ;;
    maker) dc run --rm desk python -m cryptobot.hourly_favourite_read maker --state /data/hourly_fav ;;
    stop) hf_docker stop "$HF_NAME" >/dev/null 2>&1 && echo "stopped; ./desk.sh hourlyfav start resumes it" || echo "it was not running" ;;
    *) echo "usage: ./desk.sh hourlyfav start|status|read|maker|stop"; exit 1 ;;
  esac
}

cmd_filltest() {
  local ans
  dc run --rm desk python -m cryptobot.fill_test --state /data || exit 1
  echo
  echo "This sends REAL orders: each market above is bought and sold straight back (about \$15 a side)."
  printf "Type REAL to continue: "
  read -r ans
  [ "$ans" = REAL ] || { echo "nothing sent"; exit 1; }
  dc run --rm desk python -m cryptobot.fill_test --state /data --confirm REAL
}

cmd_strategy() {
  local name="$1" stage="$2" ans
  case "$stage" in off|paper|micro|real) ;; *) echo "usage: ./desk.sh strategy NAME off|paper|micro|real   (./desk.sh strategies lists them)"; exit 1;; esac
  if [ "$stage" = micro ] || [ "$stage" = real ]; then
    echo "This sends REAL orders for $name on the Kalshi perps balance ($stage size)."
    printf "Type REAL to continue: "
    read -r ans
    [ "$ans" = REAL ] || { echo "nothing changed"; exit 1; }
  fi
  dc run --rm desk python -m cryptobot.strategy_runner --state /data --stage "$name" "$stage"
}

cmd_update() {
  # The config carries local settings (armed, bankroll) that desk.sh wrote;
  # keep them across the pull.
  if ! git diff --quiet -- cryptobot_config.yaml 2>/dev/null; then
    git stash push -q -- cryptobot_config.yaml && local stashed=1
  fi
  # A failed pull (no login for a private repo, no network) must still put
  # the local settings back, and must not hang on a password prompt.
  local pulled=1
  GIT_TERMINAL_PROMPT=0 git pull --ff-only || pulled=0
  if [ "${stashed:-}" = 1 ]; then
    git stash pop -q || { echo "config merge needs a hand: git stash pop"; exit 1; }
  fi
  if [ "$pulled" = 0 ]; then
    echo "could not pull: nothing was changed, the desk keeps running on the current code and your settings are in place."
    echo "If the repo was just made private, this server needs a deploy key (GO-LIVE.md, \"Private repo\")."
    exit 1
  fi
  if have_docker; then
    dc build && dc up -d && echo "rebuilt and restarted"
  else
    echo "docker is not running; code updated only"
  fi
}

tailscale_name() {
  command -v tailscale >/dev/null 2>&1 || return 0
  tailscale status --json 2>/dev/null | python3 -c 'import json,sys
d=json.load(sys.stdin); print((d.get("Self") or {}).get("DNSName","").rstrip("."))' 2>/dev/null || true
}

cmd_url() {
  ensure_env
  local token name
  token="$(get_env CRYPTOBOT_DASH_TOKEN)"
  name="$(get_env CRYPTOBOT_DASH_HOSTS | cut -d, -f1)"
  echo "through an SSH tunnel (./desk.sh tunnel):  http://localhost:$(dash_port)/?t=$token"
  if [ -n "$name" ]; then
    echo "from any device on your tailnet:            https://$name/?t=$token"
  else
    echo "(./desk.sh remote gives one HTTPS address that works from the phone and the desktop)"
  fi
}

cmd_remote() {
  # Tailscale Serve: the dashboard stays on the server's localhost; Tailscale
  # proxies it to https://<server>.<tailnet>.ts.net for devices signed into
  # your tailnet only. No port is opened to the internet.
  ensure_env
  if ! command -v tailscale >/dev/null 2>&1; then
    echo "installing tailscale…"
    curl -fsSL https://tailscale.com/install.sh | sh
  fi
  if [ -z "$(tailscale_name)" ]; then
    echo "sign this server into your tailnet (a login link prints once; open it on any device):"
    sudo tailscale up
  fi
  local name
  name="$(tailscale_name)"
  if [ -z "$name" ]; then
    echo "tailscale is not signed in yet; run ./desk.sh remote again afterwards"; exit 1
  fi
  set_env CRYPTOBOT_DASH_HOSTS "$name"
  sudo tailscale serve --bg "$(dash_port)" >/dev/null 2>&1 || sudo tailscale serve --bg "http://127.0.0.1:$(dash_port)" >/dev/null
  restart_if_running
  echo "install Tailscale on the phone and the desktop, sign in with the same account, then bookmark:"
  echo "  https://$name/?t=$(get_env CRYPTOBOT_DASH_TOKEN)"
}

cmd_tunnel() {
  local token ip
  token="$(get_env CRYPTOBOT_DASH_TOKEN)"
  ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
  cat <<EOF
The dashboard listens on the server's localhost only. Reach it through SSH:

  laptop:   ssh -L 8080:localhost:$(dash_port) $USER@$ip
  Termius:  open the host > Port Forwarding > Local: port 8080 to localhost:$(dash_port),
            connect, then open the URL below in the phone's browser

  http://localhost:8080/?t=$token
EOF
}

case "${1:-}" in
  status) cmd_status ;;
  keys) cmd_keys ;;
  datakey) cmd_datakey ;;
  ibit) dc run --rm desk python -m cryptobot.ibit_alpaca --state /data ;;
  arm) cmd_arm ;;
  disarm) cmd_disarm ;;
  update) cmd_update ;;
  logs) dc logs -f --tail 100 ;;
  tunnel) cmd_tunnel ;;
  remote) cmd_remote ;;
  url) cmd_url ;;
  bankroll) cmd_bankroll "${2:-}" ;;
  kalshi) cmd_kalshi "${2:-}" "${3:-}" ;;
  alpaca) cmd_alpaca "${2:-}" "${3:-}" ;;
  webhook) cmd_webhook "${2:-}" ;;
  check) dc run --rm desk python -m cryptobot.execution.kalshi_perps --check ;;
  rotate) cmd_rotate ;;
  orbcheck) dc run --rm desk python -m cryptobot.orb_bot --state /data --check ;;
  stocks) dc run --rm desk python -m cryptobot.daytrade_stocks_study --cache /data/stocks --fetch ;;
  hourlyfav) cmd_hourlyfav "${2:-status}" ;;
  tournament) dc run --rm desk python -m cryptobot.tournament --state /data --report ;;
  filltest) cmd_filltest ;;
  lateday) dc run --rm desk python -m cryptobot.late_day_study --cache /data/late_day --fetch ;;
  strategies) dc run --rm desk python -m cryptobot.strategy_runner --state /data --report ;;
  strategy) cmd_strategy "${2:-}" "${3:-}" ;;
  meme) dc run --rm desk python -m cryptobot.meme_judge --state /data --report ;;
  fav) dc run --rm desk python -m cryptobot.favourite_bot --state /data --report ;;
  favcheck) dc run --rm desk python -m cryptobot.favourite_bot --state /data --check ;;
  favarm) cmd_favarm true ;;
  favdisarm) cmd_favarm false ;;
  export)
    dc run --rm desk python -m cryptobot.status_export --state /data --out /data/export --print
    echo "## desk log: startups, daily evaluations, reconcile, real orders that failed, errors"
    dc logs --no-color desk 2>&1 | grep -E "perp bot up|daily evaluation|reconcile|real short|real close|ERROR|Traceback" \
      | sed -E 's/([?&]t=)[^ &]+/\1[removed]/g' | tail -25 || true ;;
  pushstatus) cmd_pushstatus ;;
  repairbook) cmd_repairbook ;;
  real) cmd_trade real ;;
  account) dc run --rm desk python -m cryptobot.account_check --state /data ;;
  paper) cmd_trade sim ;;
  review) dc run --rm desk python -m cryptobot.review --state /data ;;
  polyus) cmd_polyus ;;
  polyhistory) dc run --rm desk python -m cryptobot.polymarket_us_history --out /data/polymarket_us_record.json ;;
  digest) dc run --rm desk python -m cryptobot.desk --digest --state-dir /data ;;
  *) sed -n '2,46p' "$0" | sed 's/^# \{0,1\}//' ;;
esac
