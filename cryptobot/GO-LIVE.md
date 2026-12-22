# Tonight's list: real money on Kalshi tomorrow

Everything is typed into Termius. Expect 30–45 minutes if the server
exists, plus however long Kalshi takes to enable perpetuals. Items are
in order; each one is needed for the next.

## 1. A server (skip if you already have one)

An always-on Linux box with SSH: a Linode or DigitalOcean Ubuntu
droplet at the smallest size is enough. Note its IP, add it to
Termius, log in once.

## 2. Put the desk on it (10 minutes)

In the GitHub app: Settings > Developer settings > Fine-grained tokens
> new token, **read-only Contents** on this repository. Copy it. Then:

```bash
git clone -b claude/crypto-arbitrage-volatility-bot-qic8gv https://TOKEN@github.com/pointlessbassmusic-byte/polymarket-arbitrage.git
cd polymarket-arbitrage
git remote set-url origin https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git
./deploy.sh
```

`deploy.sh` installs Docker, writes `.env` with a random dashboard
token, builds the history seed and starts the desk in paper mode. The
daily collectors start with it. It ends by printing the dashboard URL.

## 3. Kalshi account (the part only you can do)

In the Kalshi app or kalshi.com, all from the phone:

1. Identity verified (if the account is new, this is the slow step).
2. **Perpetuals enabled.** Kalshi rolls perps access out per member;
   the preflight asks the API whether it is on. If the app shows no
   perpetuals section, request access from Kalshi support tonight.
3. Move the trading amount to the **perps (margin) balance**. The desk
   splits half the bankroll (while it is learning) over two coins, so a
   slot is a quarter of it, and a slot must buy one whole contract: the
   minimum is four times the dearer contract, about $20 at the prices of
   2026-12-22 (DOGE about $4.75, SHIB about $3.15). It rises with the
   coins' prices; `./desk.sh status` checks it live. The balance must
   also be at least `risk.bankroll_usd`. Keep the rest of your money out of
   that account; the desk only ever sees the perps balance.
4. Account > API keys > create. Kalshi gives a key id and a private
   key file (PEM). Download or copy the PEM now; it is shown once.
   Kalshi keys cannot withdraw, so there is no permission to restrict.

## 4. Keys into the desk (2 minutes)

```bash
./desk.sh keys
```

Paste the Kalshi key id, then the PEM as it comes (several lines is
fine) or the path of a file you uploaded. Enter skips Alpaca, Kraken
and tastytrade. A Discord webhook is optional but worth it: fills,
exits, halts and the daily digest arrive on the phone.

## 5. Preflight until every line is [ok]

```bash
./desk.sh status
```

The lines that matter and what fixes them:

| line | if it fails |
|---|---|
| Kalshi API key id + private key PEM | re-run `./desk.sh keys` |
| Kalshi perps enabled for this account | step 3.2 |
| perps balance >= the need | step 3.3 |
| inactive Kalshi markets excluded | informational: PEPE is listed but inactive, the desk skips it |
| orders fit under max_trade_usd | leave `max_trade_usd: 500` as is |
| each live slot buys at least one contract | raise the bankroll to four times the contract it names |

The checklist is enforced: `./desk.sh real` and the dashboards refuse to
switch the bounce-short to real while any Kalshi, funding or arming line
fails, or when the balance cannot be read. It is asked only when
switching on. It never blocks a stop, a target or a return to paper.

## 6. One dashboard address for the desktop and the phone

The dashboard listens on the server's localhost only. Two ways in; the
second is the one to set up tonight.

**SSH tunnel** (works now, per device):

```bash
./desk.sh tunnel      # prints the URL and the Termius / ssh -L steps
```

From the desktop: `ssh -L 8080:localhost:8080 user@SERVER-IP`, then
open `http://localhost:8080/?t=TOKEN`. The tunnel must be up each time.

**Tailscale** (one private HTTPS address, same bookmark everywhere):

```bash
./desk.sh remote      # installs Tailscale on the server, signs it in, proxies the dashboard
```

It prints `https://SERVER.TAILNET.ts.net/?t=TOKEN`. Install the
Tailscale app on the phone and the desktop, sign in with the same
account, and that address works on both with no tunnel and no port open
to the internet. Save it as a desktop bookmark and a phone home-screen
icon. `./desk.sh url` prints it again any time.

The token in the URL is the only way in; keep the bookmark private.

## 7. Arm (tomorrow morning, or tonight if preflight is green)

```bash
./desk.sh arm
./desk.sh real
./desk.sh status
```

`arm` sets `perp.live: true` and `CRYPTOBOT_ARM_LIVE=yes` and
restarts. That only UNLOCKS real money: the bot still trades paper
until `./desk.sh real` (or the dashboard's "trade real" button) switches
it. Since 2026-12-10 that choice is saved in `state/perp_mode.json` and
survives restarts and updates; before, every restart quietly went back
to paper, which is why an armed desk never traded. `./desk.sh status`
shows `bounce-short trades: real|sim`. `./desk.sh paper` or `./desk.sh
disarm` goes back to paper at any time (disarm also clears the saved
choice, so a later `arm` needs `real` again).

## What happens once it is armed

- The bounce-short on DOGE and SHIB reads closed daily candles once a
  day after 00:00 UTC. A first entry can take days; nothing fires
  intraday. Positions are checked hourly against live mids: −20%
  target, +10% stop, 14-day time exit.
- The allocator starts the real book at half its evidence weight and
  grows it with live fills. It halves size on bad slippage, pauses
  after four stop-outs in two hours, and stops new entries when real
  equity is 25% below its peak. The manual override is on the
  dashboard.
- `./desk.sh digest` is the day in one screen; `./desk.sh logs`
  follows the log.

## Runs on its own

Nothing needs a hand day to day once it is armed:

- The container restarts itself (`restart: unless-stopped`), survives a
  server reboot, and rotates its logs.
- The signal runs after 00:00 UTC (8 pm ET) on closed daily candles;
  stops and targets are checked hourly; the collectors run at 21:15 UTC.
- The daily digest and every fill, exit and halt go to the Discord
  webhook if one is set (`./desk.sh keys`); that is the phone's view
  during the day.

The two things that do wait for you, by design:

- A **halt** (four stop-outs in two hours, or real equity 25% below its
  peak) stops new entries until you press resume on the dashboard.
- **Code updates**: `./desk.sh update` pulls, rebuilds and restarts;
  nothing updates itself.

## Daily rhythm

| when | where | what |
|---|---|---|
| morning, phone | dashboard bookmark or the Discord digest | equity, open positions, any halt |
| during the day | Discord alerts | fills and exits; nothing to do |
| evening, desktop | dashboard | the day's fills, the allocator's weights, `./desk.sh status` once a week |

## Not for tomorrow

- The opening-range stock pilot needs Alpaca paper keys (free) and runs
  paper only.
- The Bitcoin volatility premium is real but its safe form needs about
  $25,000 of options margin; the Kalshi hourly-binaries version is
  being judged now and is not traded before a verdict.
- Kraken margin is wired and killed on costs; leave the venue at kalshi.

## Safety, once more

Never a key with withdrawal permission (Kalshi has none). Never the
Hyperliquid wallet from the US. `.env` stays mode 600 and is never
committed. Fund only the amount you are prepared to lose.

## Live readiness, 2026-12-10

**Read on 2026-12-10 (server paste after the restore).** The desk has
never traded real money: no real book file, no fills logged. The Kalshi
perps balance is short of the bankroll, so preflight says NOT ready and the bounce-short
runs in sim even though perp.live and CRYPTOBOT_ARM_LIVE are set. The
earlier funding: checked 2026-12-21 with `./desk.sh account`, it was
moved out of the perps balance for the operator's own manual trading,
not by the desk. Keep the desk's bankroll
in the perps balance and trade by hand from the main balance only: the
desk sizes from the perps balance and has no way to tell a transfer
from a loss. The
bot also starts every run in paper: real needs `./desk.sh real` (or the
dashboard button), which until today was forgotten at each restart. The
paper book carried one trade stopped at a garbage mid (DOGE, 2026-10-29,
-$5.5e15) from a one-sided book; the client now refuses such quotes and
`./desk.sh repairbook` voids the trade.

**State as first recorded.** The operator's server paste of 2026-10-20 had
every preflight line [ok]: perp.live true, CRYPTOBOT_ARM_LIVE=yes,
Kalshi key, perps enabled, kalshi_usd >= $1,000. That reads "READY for
real money". From that day the desk was armed: the bounce-short sends
real IOC orders on DOGE and SHIB perps when its signal fires. The real
book (`state/cryptobot_real_portfolio.json`) has never been read from
outside the server.

**The trades in WEEKLY.md are not fills.** They come from
`cryptobot.shadow_replay`, the rule replayed on public Hyperliquid daily
candles. That includes the two closed on 2026-10-23 (DOGE +7.7%, kSHIB
+8.8%), which opened 2026-10-09, eleven days before the armed paste.
Whether either was a real position depends on when the desk was armed.
The real book answers it.

**What settles it:** `./desk.sh status` and `./desk.sh review` on the
server.
- `armed: perp.live=true, CRYPTOBOT_ARM_LIVE=yes` plus a READY preflight
  means it is armed today.
- The review's `real:` line lists closed real trades against the
  backtest. Its `fills:` line lists real fills against the order price.
  "no closed trades yet" together with "fills: none logged yet" means no
  real order has filled.

**Caps and kill rules in force (config and allocator):**
- bankroll $1,000; at most $500 per order (perp.max_trade_usd)
- 1x, no leverage
- -20% target, +10% stop and 14-day time exit per position
- new entries halt after four stop-outs in two hours, or when real
  equity is 25% below its peak; resume is manual
- daily loss limit 10% of the bankroll
- `./desk.sh disarm` goes back to paper at once

The Kalshi daily favourite pilot (cryptobot.favourite_bot) has its own
caps: $25 a day, stops at a $100 loss or after 30 settled days. It
refuses real orders until its registry verdict is alive.

**The outage, about 2026-11-17 to 2026-12-10.** The hosting account
lapsed and the server was removed; it was restored on 2026-12-10 from a
recovery image onto the same address (booted about 01:54 UTC). The disk
is as it was when the box stopped, so `.env`, the config (armed) and
`state/` are back. The SSH host keys are new: an SSH client that knew
the old ones refuses to connect until the old entry is removed
(`ssh-keygen -R <server-ip>` on that computer). The compose file says
`restart: unless-stopped`, so the desk comes back with Docker, armed.

What the armed bounce-short does when it starts with month-old state:
- it first compares its real book with Kalshi's open positions
  (reconcile). A difference is logged as `reconcile MISMATCH`, alerted
  and shown on the dashboard, and nothing is changed automatically;
- then, every minute, any real position past its 14-day time exit, or
  past its stop or target at today's mid, is closed at market. A short
  opened before the outage is past 14 days, so it is closed on the
  first pass. Funding for the hours in between is booked at today's
  rate, which is an approximation;
- the daily evaluation runs at once and can open a new short if
  today's signal fires.
Kalshi held any real position through the outage with no stop working
(the stops are the bot's, not orders resting at the venue). At 1x a
liquidation needs the coin to roughly double, so the risk was a larger
loss than the 10% stop, not a wipe-out. `./desk.sh export` prints the
real book, the log lines for the startup, reconcile and any failed real
orders, and each recorder's days on file with the hole.

Each recorder's forward test now says how it treats the hole (registry
notes dated 2026-12-10, written before any data after the hole was
read): the order-book test counts days WITH snapshots and is readable
now; hype-mention-fade needs 90 days with rows (about 2027-02-05); the
meme judge needs 45 recorded days (about 2027-01-13); the ORB, day-trade
and macro pilots count only what the bots logged; the IBIT ladder needs
252 recorded rows (2027-11); the carry hedge and the KXBTCD favourite
read public data and are unaffected.

**Facts from the box, 2026-12-10 (read-only checks).** It powered off
in an orderly way at 2026-11-17 17:47:44 UTC, so the hole starts then.
The Alpaca paper account holds QQQ -30: the ORB pilot's short from the
2026-11-17 session, left open by the power-off. orb_bot flattens a
leftover before its next trade and logs it as `flattened_leftover`;
per the registry's HOLE note it is scored at that session's 16:00 ET
close. The paper account is shared with another project's session, so
a QQQ position it opens would be flattened the same way. From the box,
cdn.cboe.com answered 403 to a plain request on 2026-12-10: check the
IBIT surface's row after the 21:15 UTC run (`./desk.sh export`).

**Who can reach the "trade real" switch.** The desk's dashboard is
published on 127.0.0.1 only (`127.0.0.1:${CRYPTOBOT_DASH_PORT}`, 8090 on
this box), so it is not reachable from the internet; the ways in are an
SSH tunnel and Tailscale Serve on the tailnet. Every /api route needs
the dashboard token, and requests whose Host is not localhost or a
configured tailnet name are refused (DNS rebinding). The real switch is
also `./desk.sh real`, which needs root on the box. A listener on
0.0.0.0:8080 seen on 2026-12-10 is NOT the desk: identified 2026-12-21
as another of the operator's projects (a simulation dashboard run as an
enabled systemd service, as root). It listened on every interface; the
operator bound it to 127.0.0.1 the same day. It returned the same page
for every path (checked by comparing fingerprints of the served pages
with the files), so no key file was served. Still worth doing: the
Linode Cloud Firewall dropping inbound traffic other than TCP 22, which
covers anything started later too.

**Operator steps still open, in order:**
1. The server is back (2026-12-10). Nothing from it has reached GitHub
   since about 2026-11-16.
2. Run `./desk.sh update`, then `status`, `export` and `favcheck`, and
   paste the output. That reads the real book for the first time.
3. Make the GitHub repository private, then `./desk.sh pushstatus` with a
   write deploy key. From then the server reports daily on desk/status.
4. Rotate any Kalshi key that was ever printed in a terminal or a chat.
5. Only after the 2026-12-13 read, and only if it passes: `./desk.sh
   favarm`.

## Private repo: letting the server pull

A private repo needs a login to pull. Use a read-only deploy key: it opens
this one repo and cannot write to it. Do this on the server:

1. `ssh-keygen -t ed25519 -N "" -f ~/.ssh/desk_deploy`
2. `cat ~/.ssh/desk_deploy.pub` and copy the line (the `.pub` file only;
   the file without `.pub` is the private half and never leaves the server)
3. On GitHub: the repo, Settings, Deploy keys, Add deploy key; paste the
   line and leave "Allow write access" off
4. `git config core.sshCommand "ssh -i ~/.ssh/desk_deploy -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"`
5. `git remote set-url origin git@github.com:pointlessbassmusic-byte/polymarket-arbitrage.git`
6. `git fetch` should return without an error

This can be done before the repo is made private. `./desk.sh pushstatus`
needs a key with write access; a read-only key is enough for updates.
