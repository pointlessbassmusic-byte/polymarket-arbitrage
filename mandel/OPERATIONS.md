# Operating Mandel across a Linode server, a PC and an iPhone

The user's setup: a Linode Ubuntu server, a Windows PC (PowerShell, Python),
an iPhone, all tied to the same GitHub repositories and Claude Code
sessions. This document is Mandel's recommendation for running itself on
that setup with the least friction and the least waste.

## The one rule

**The repository is the only memory.** Mandel's state (`mandel/state/`),
knowledge (`mandel/knowledge/`), and the signal map (`mandel/viz/`) are
committed files. Any machine that has pulled `main` has all of Mandel. No
machine holds anything the others cannot get with `git pull`.

## Roles for each machine

| Machine | Role | Why |
|---|---|---|
| Linode (Ubuntu) | Mandel's home: the scheduled jobs (paper runner, capture box, recorders; the daily cycle timer is not in use), the live signal map, child sessions via Claude Code CLI | always on, stable IP, can serve the map over HTTPS |
| Claude Code cloud sessions (like this one) | heavy research and multi-agent workflows | parallel agents, fresh containers, nothing to clean up |
| PC (PowerShell) | reviewing, approving, editing the knowledge files, running tests | a real screen for reading the map and the ledger |
| iPhone | watching the map, nudging a session, approving a proposal | Claude app follows the cloud session; a terminal app (Termius, Blink) reaches the Linode |

## Linode: the minimal install

```bash
# as a non-root user with sudo
sudo apt update && sudo apt install -y git python3 python3-venv nginx
git clone https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git ~/mandel
cd ~/mandel && git checkout main
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m pytest tests/test_mandel_*.py -q -n 4     # the engine's own tests (4 workers: ~5 min instead of 14)
python -m mandel status                              # ledger integrity and counts
python -m mandel graph                               # rebuild viz/graph.json and viz/index.html
```

Install Claude Code on the server so Mandel and the children can run there
from any device over SSH: `curl -fsSL https://claude.ai/install.sh | bash`
(or `npm install -g @anthropic-ai/claude-code`), then `claude` inside the
repo. From the iPhone, SSH in with Termius or Blink and run the same
command; the session is the same whichever screen you hold.

### Serve the signal map

The map is one static file. Serve `mandel/viz/index.html` with nginx and it
updates every time `python -m mandel graph` runs:

```nginx
server {
    listen 80;
    server_name mandel.example.com;          # or the Linode IP
    root /home/USER/mandel/mandel/viz;
    index index.html;
    location / { try_files $uri $uri/ =404; }
}
```

Put it behind HTTPS with `certbot --nginx` and, because the map reveals
what Mandel knows, behind basic auth (`htpasswd`) or Tailscale.

### The daily cycle timer: not in use

An earlier version of this section gave a systemd unit, `mandel-cycle.timer`, that was to pull the repository on the
Linode every morning, run the maintenance commands and push the result. It is not in use: no commit with its message
exists on any branch (checked 2026-12-22). Do not install it. It would commit to a working branch from the box while
cloud sessions commit to the same branch, and two writers on one branch push over each other.

What does that work instead:

- The capture box's timers fetch the daily and weekly data on the Linode (see "Linode capture box" below). Each job
  on the box pushes a small branch of its own and never writes to a working branch.
- Claude Code sessions run the import, the tracker, the evidence graph and the grades, and commit the result (see
  "Importing the Linode's results" and "Control center, grades and the feedback loop").
- The weekly refresh this section also described (`python -m mandel unlock-fetch all`, then
  `python -m mandel experiment-run all`, on a Sunday timer) is not installed either. The capture box's weekly job
  fetches the slower histories on the box; run the two commands from a session when a read needs them here.

Maintenance never changes trading parameters. Anything that changes behaviour goes through a proposal and the gate,
run by a Claude Code session (on the Linode or in the cloud) that can read the evidence.

If the maintenance is to run on a schedule, the place for it is a Claude Code Routine: a fresh session on the repo
with the prompt "Run Mandel's maintenance cycle per mandel/MANDEL.md section 3; do not change trading parameters;
report what changed". Mandel can create that Routine when the user asks for it.

## PC (PowerShell)

```powershell
git clone https://github.com/pointlessbassmusic-byte/polymarket-arbitrage.git
cd polymarket-arbitrage
py -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
py -m pytest tests\test_mandel_*.py -q -n 4
py -m mandel status
py -m mandel graph; start .\mandel\viz\index.html     # opens the map locally
```

Everything Mandel does is `py -m mandel <command>`; `py -m mandel --help`
lists them. The commands that matter day to day:

- `status`, `verify`: is the ledger intact, what is open.
- `insights --tag adopt`, `insights --status validated`: what Mandel believes.
- `proposals`, `proposal-show ID`: what is being tested and what passed.
- `forecasts`: the scoreboard. Whoever has the lowest Brier score and a
  positive skill versus the market is actually predicting.
- `children`, `child-show NAME`: what each child has reported and been told.

## Secrets and safety

- API keys never go in the repo. `config.yaml` carries placeholders; real
  keys live in environment variables on the Linode only (`/etc/mandel.env`,
  mode 600, loaded by the service that trades).
- `trading_mode: dry_run` stays the default everywhere. The only machine
  that may hold live keys is the Linode, and only after a proposal has
  passed the gate and the user has said yes.
- The ledger is a hash chain with a head anchor (`mandel/state/ledger.head`).
  `python -m mandel verify` reports an edited, inserted or truncated line
  and any proposal whose file status disagrees with the ledger. It cannot
  detect a full rewrite of both files; git history is the anchor for that,
  so keep `mandel/state` committed and compare heads across commits when
  in doubt (`verify --anchor <hash>`). Run it in the session that commits the state: no daily cycle runs on the
  box (see "The daily cycle timer: not in use").

## Suggested next steps for the setup

1. Merge the `claude/mandel-genesis` branch to `main` once the architecture
   phase lands, so every machine pulls the same Mandel.
2. Install Claude Code on the Linode and run `claude` in the repo once from
   the PC and once from the iPhone to confirm both paths work.
3. Decide where the signal map is served (Linode behind auth, or the
   claude.ai artifact link, or both).
4. Ask Mandel to create the daily Routine if the maintenance should run on a schedule. The systemd cycle timer is
   not in use (see "The daily cycle timer: not in use").

## Paper sleeves (T-559, T-560), added 2026-10-20

`mandel.live.runner` trades the Alpaca PAPER account. Live money needs both `--live` and
`MANDEL_ALPACA_LIVE=I-UNDERSTAND` in the environment; Mandel never sets either. Keys:
`ALPACA_API_KEY_ID` and `ALPACA_API_SECRET_KEY` in the environment of the machine that runs it (the
Linode), never in the repository. A file `mandel/state/paper/KILL` stops every order-placing phase.

`deploy/paper/install.sh` installs it on the Linode as systemd timers, in New York time, weekdays (2026-12-10; the
first install used cron lines with one slot per phase):

```
open       08:30
options    12:25 and 15:25
close      12:44 and 15:44
reconcile  16:20
journal    17:00   push to branch paper/journal
```

Before it writes a unit the installer reads the account (`status`) and compares it with the restored state
(`runner verify`): the shares the journal's fills leave open and the short leg of `spread.json` must be in the account
the keys open. A mismatch stops the install with no timer enabled; `ACCEPT_ACCOUNT_MISMATCH=1` goes on when the
positions really left the account.

What the next options run settles by itself is printed as a `verify: note:` line and does not stop anything: a spread
whose own closing order filled, an opening order that ended unfilled or is still working, a spread that expires today
or has expired, option legs no state file names. The check asks the broker about an order the journal has not caught
up with (a closing order fills at 15:28, the reconcile journals it at 16:20). It stops only on what a run cannot
repair: the opening order filled, no closing order of ours did, and the leg is not there; the short leg is held with
no long leg under it (the text says the account is the right one and a person must look; on the spread's expiry day
this is a note, all day, so on that one day a long leg that went missing in the morning does not stop an install);
the broker accepted an order (the journal's `order.sent`) that this account does not have; a state file that lacks
`short`, `long`, `expiry` or a numeric `credit`; or, when no state-named spread is held, the account has no filled
order under the newest share order id the journal saw filled (both sleeves ask since 2026-12-15).

`verify` exits 0, 3 or 1. Exit 3 is a mismatch, listed line by line: the installer stops and names the switch that
goes on (`ACCEPT_ACCOUNT_MISMATCH=1`, or under the bootstrap the one it prints). Exit 1 means the check could not be
made: the traceback, then one line that says so. No switch passes exit 1. Two causes share it. The broker did not
answer, or answered in a shape nothing reads: re-run when it answers. Or a local file could not be read (a state
file that is not JSON, a journal that cannot be opened; the error names the file): that does not pass by waiting, a
person sets the file right or aside and re-runs.

If the paper account is reset at Alpaca, or the box runs on the keys of another account, the broker no longer has
the orders and positions the journal holds. The options runs then journal `spread.unknown` every day, keep the state
file and plan nothing on that underlying. What ends that depends on what the journal holds for the spread:

- The journal holds the opening order's fill and no order of that spread waits on an answer (the usual case for a
  spread that was held). This ends by itself: once the spread's expiry day has passed, one run journals `spread.gone`
  (`end_seen: the expiry day has passed`) and plans again. Setting the state file aside does not shorten the wait.
  The journal still shows a spread opened and not ended, with or without the file, and a second spread is never
  opened beside one that may still be held.
- The journal holds an order of that spread as accepted (`order.sent`) with no outcome, and the broker answers 404
  for it: `spread.unknown` with "the keys of another account, or an account that was reset?". While the state file
  names the spread this does not end by itself, on purpose, expiry or not. With the right keys in place and the
  account really reset, set the state file aside by hand:

  ```bash
  mv ~/mandel-paper-state/spread.json ~/mandel-paper-state/spread-reset-$(date +%F).json            # the paper runner
  mv ~/mandel-capture-data/wide/spread-GLD.json ~/mandel-capture-data/wide/spread-GLD-reset-$(date +%F).json   # one underlying
  ```

  If the unanswered order was the opening order, the next run plans. If the opening order's fill is journaled, the
  wait of the first case applies: planning starts again after the expiry. When the unanswered order is a closing
  order, no end row is written for that spread (each run prints that the sweep failed and goes on). No command
  records a reset by hand and frees planning at once. One was listed as deferred in the 2026-12-15
  `forward.amendment` row; it was never built and was dropped on 2026-12-22. The two `mv` lines above and the wait
  for the expiry day are the whole procedure.

Rules the options runs follow since 2026-12-15 (ledger: the `forward.amendment` row of that day):

- A spread is journaled `spread.gone` only when an end was seen: an expiration, assignment, exercise or buy-back in the
  broker's activities, or the expiry day has passed. One positions answer without the leg is `spread.unknown`: the
  state file stays and nothing is planned on that underlying that day.
- No closing order is sent unless both legs pass one quote test (`sleeves.leg_quotes`): a bid and an ask that are numbers, an ask above zero, a bid not above the ask, a short-leg bid above zero and a long-leg bid not below zero. The `spread.check` row then carries `no_order` and `quote_fault`, its `closing_price_rule` starts with `none`, and the check is made again next session. A closing order is never a debit when the two mids say the book would pay. The paper XSP sleeve also sends no closing order priced within 0.05 of the spread's width, because a cash settlement cannot cost more than the width.
- A held spread whose closing order filled is `spread.closed` even while the account still lists its legs; what stays
  listed is `spread.orphan` and nothing is planned beside it.
- Both sleeves record, once, the end of a spread their journal shows opened and no row shows ended, after its expiry
  and once the account no longer lists its legs (`spread.gone` with `swept`, or `spread.closed` when one of our own
  closing orders for it filled), and plan nothing beside one that has not expired (`spread.unknown`).
- A closing or opening order the journal holds as accepted and the broker answers 404 for is `spread.unknown` ("another
  account"), never "not filled": read as not filled, our own closing fill looked like someone else's buy-back.
- A dry run of the options phase decides from the rows it has printed so far as well as the journal, so it previews
  the rows the real run writes.

The runner takes each session's close from Alpaca's calendar and acts in one slot a day: the 12:xx slots are for early
closes (13:00 on 2026-12-24), and on an ordinary day they print one line and journal nothing. Closing-auction orders
must reach Alpaca more than 10 minutes before the close and opening-auction orders by 09:28 ET. Run each phase with
`--dry-run` once by hand first; `status` prints equity, positions and the open spread.

### Live execution test (T-744), added 2026-11-03

The user's decision. `deploy/live/install.sh` installs a separate checkout, env file (`/etc/mandel-live.env`, live keys,
no switch), timers (open 08:30, 08:50 and 09:10; close 12:40, 12:45, 15:40 and 15:45; reconcile 16:20; journal push
17:00 ET to branch `live/journal`) and runs read-only dry runs. The extra slots are retries and the early-close pair:
the runner places nothing while a sleeve order is open, and once the day's decision is journaled a later run does one
thing only: a sale that did not reach the broker is looked up there and, if absent, sent again. It is armed only by the
user adding `MANDEL_ALPACA_LIVE=I-UNDERSTAND` to that file (exactly that line; the installer treats ANY mention of the
switch as armed, and tests a new commit beside the running checkout before moving it). One share per symbol, no
borrowing, a $40 marked-loss halt that counts every closed trip, `KILL` and `HALT` files. Full text, including the two
questions to put to Alpaca before arming: `mandel/live/LIVE_EXECUTION_TEST.md`. If the read-only status step fails, the
installer keeps the key file unless this run wrote it and Alpaca answered 401 or 403; a file holding the switch is
never deleted. Its closing message prints a one-line key check that shows two HTTP codes and never the key.

### Paper strategy tracker

`python -m mandel.live.tracker --journal <copy of the Linode's paper journal>` rebuilds
`state/tracker/strategies.json` (one row per paper, live or forward test, Mandel's and the children's) and appends the
day to `state/tracker/history.jsonl` / `history.json`. Those two files feed the "Paper Strategy Tracker" dashboard
(https://claude.ai/artifact/YW11NMqwusSM59jktjYmSW): Mandel re-uploads them after each refresh. The children's rows come
from `state/children/forward_tests.json`, their own figures; update its counts and `as_of` when a child reports again.

Sleeve capital: the runner trades a fixed `MANDEL_PAPER_CAPITAL` (default 5000; set it in /etc/mandel-paper.env to
change), never the account's equity, and the calendar slot never borrows (capped by cash plus its own SPLG/QQQM). The
first install landed on a paper account shared with the crypto child's QQQ/XLF pilots; a dedicated Alpaca paper account
keeps the two forward records apart.

### Evidence graph

`python -m mandel.live.evidence_graph` (after the tracker) maps every tracked strategy to the signals it reads, the
data streams behind them, its venue, account and risk factors, and writes `state/tracker/{evidence_graph,alerts,
dependencies,next_tests}.json` for the dashboard: stale streams with everything downstream (strategies and blocked
theories), shared accounts and factor exposure against caps, conflicting measured results, tests at their decision
point, and a value-of-information ranking of what to test next. It recommends only; `checkpoint_size` (quarter Kelly
shrunk by the deflated Sharpe, capped) is applied only at a pre-registered decision point. Wiring for a new strategy
goes in `WIRING` in mandel/live/evidence_graph.py.

### Linode capture box, HMM shadows, widened sleeves

`deploy/capture/install.sh` (one command on the Linode, beside the paper runner) installs a second pinned checkout
`~/mandel-capture` with its data outside it (`~/mandel-capture-data`, via `MANDEL_ARCHIVE_ROOT` / `MANDEL_DATA_ROOT`):

- `mandel.live.capture daily` (18:30 ET) runs the daily fetches (CBOE chains + surfaces, Deribit books, VIX/FRED/DVOL
  histories, social, Polymarket books) and `score` (T-542's parity share on the box's captures); `weekly` (Sunday) the
  slower histories and the Cboe PUT index. Raw Cboe chains stay on the box.
- `mandel.live.shadow record` (16:35 ET) writes the frozen HMMs' readings for T-565 / T-566 (`shadow_params.json`,
  fitted through 2026-09-30, never refitted). Nothing is traded.
- `mandel.live.wide` runs T-567 (pre-holiday IWM, 12:46 and 15:46 ET runs that act only near that session's close) and
  T-568 (GLD/TLT/USO put spreads, 12:27 and 15:27 ET runs that act only 15 to 45 minutes before that session's close,
  once per underlying and day) on its own keys (`/etc/mandel-wide.env`; a second Alpaca paper account is
  recommended), capital `MANDEL_WIDE_CAPITAL` (5,000), state `~/mandel-capture-data/wide`, KILL file there.
- 19:30 ET: `deploy/capture/push_status.sh` pushes status.json, scores.json, shadow.jsonl, the widened journal and the
  widened sleeves' spread state (`wide-spread-*.json`; no raw data) to branch `capture/status`. Mandel copies
  status.json to `state/tracker/capture_status.json` before running the evidence graph, which then reads stream
  freshness from the box.
What a run row says about refusals (since 2026-12-15). A collector that is refused carries on and its step still ends
rc 0, so each step in a `daily.jsonl` / `weekly.jsonl` row carries:

- `http_failures`: one entry per host and failure, `{host, status or error, n, also_ok}`, for every answer of 400 or
  more and every transport error the step saw. The host is the one that answered (after any redirect); `also_ok` says
  the same host also gave a successful answer in that step. `[]` means the step was noting and nothing failed. `null`
  with a short `http_log_error` (an exception class name and a fixed phrase, never a path) means the step's notes are
  missing, unreadable or incomplete: not known.
- `kept`: the stored undated histories the step re-stored with no rows, which the runner put back (an empty answer
  never replaces a stored history; the ledger on the box gets an `archive.kept` event). `null` with `keep_error` when
  that guard itself failed. This covers runs through `mandel.live.capture` only: a fetch command run by hand is not
  guarded.
- `tail`: the step's last three output lines, with URLs cut to scheme and host and paths to their last component.

The row carries `refused`, the hosts that answered 401, 403, 404 or 451 and gave no successful answer in that step,
and `refused_unknown`, the steps whose notes are not known. An empty `refused` means "nothing refused" only when
`refused_unknown` is empty too. A CDN that answers 403 for one missing file on an otherwise clean run shows in
`http_failures` with `also_ok` true and not in `refused`. A dated bundle (Polymarket books, the social families) is
never written with zero rows: the step's summary says "no bundle written" and the family's latest day stays at the
last real capture. A source's refusal is honoured: asked once, never retried, never worked around.

The paper runner's journal push now runs `deploy/paper/push_journal.sh` (the earlier inline command was mangled by
systemd's `$` and `%` expansion); re-running deploy/paper/install.sh installs it without changing the runner's code.

### Importing the Linode's results

`python -m mandel.live.import_linode` asks origin once which of the box's branches exist and fetches those in one
request. It copies the journals and summaries to `state/linode/`, writes `state/tracker/box_pushes.json` (when each
branch was last pushed, as read at that moment) and rebuilds the tracker and the evidence graph. Then re-upload
`state/tracker/*.json` to the dashboard. The box pushes with the deploy key `~/.ssh/mandel_journal`.

A push commits only when a file changed, so a branch's last push is the last time its job had something new. The
evidence graph reads each branch by its own clock (`evidence_graph.BOX_CADENCE`; a test pins it to the installers'
timers). New York time is UTC minus 5 hours in winter and minus 4 in summer.

| Branch | Unit on the box | When it pushes | The monitor's rule |
|---|---|---|---|
| `paper/journal` | `mandel-paper-journal` | weekdays 17:00 New York (22:00 UTC in winter, 21:00 in summer) | late after two ended weekday sessions with no push |
| `live/journal` | `mandel-live-journal` | weekdays 17:00 New York | the same; critical once the live arm is past waiting |
| `pairs/journal` | `mandel-pairs-journal` | weekdays 17:10 New York (22:10 UTC in winter, 21:10 in summer) | late after two ended full sessions with no push; a 13:00 close owes none |
| `capture/status` | `mandel-capture-push` | weekdays 19:30 New York (00:30 UTC in winter, 23:30 in summer) | late after two ended weekday sessions with no push |
| `kalshi/status` | `mandel-kalshi-nightly`, `mandel-kalshi-push` | every night: the jobs start at 00:20 UTC and push when they end; a second push at 19:40 New York carries what changed since | late when 06:20 UTC passes with no push since 00:20 UTC (a run still going after six hours reads late too) |
| `rec/pmus-pools` | `mandel-rec-pmus-pools-push` | every night at 03:43 UTC | late when 04:43 UTC passes with no push since 03:43 UTC |
| `control/desk` | read by `mandel-control.timer` every two minutes | written from a session, when the user asks for a halt or clears one | none: its age is reported and it is never an alert |
| `capture/quotes` | none (the one-off quote check, see below) | not on origin on 2026-12-22 | not watched |

How to read what the monitor says:

- **`not yet seen`.** Origin does not hold the branch: it has never been pushed. Such a branch is never late. That
  is `live/journal` before the live install and a recorder's branch before its first nightly push. Nothing turns
  `not yet seen` into an alert later, because no record says when a first push was due: after an install, look for
  the branch on the report line once its first push time has passed.
- **Late, and another branch has pushed since.** The box was up after the missing push was owed. A journal reads
  `push path broken, box alive`. A nightly branch reads `nothing new pushed, box alive`, because from here a night
  that changed no file looks the same as a push that failed: `kalshi/status` moves only when a file in the reader's
  `summary/` directory changed. The nightly runner writes its own record, `summary/nightly_run.json`, on every run,
  so a checkout pinned at a version that writes it pushes every night. One pinned earlier pushes only when a job
  rewrote a summary, and with an empty `~/mandel-kalshi-jobs/nightly.txt` it reads late every night.
- **Late, and nothing has pushed since.** `no push when one was due`: a nightly push missed on a weekend, with the
  journals last pushed on Friday evening. Nothing shows whether the box is up.
- **Every journal two sessions behind.** One critical line, exactly as before the nightly branches were watched. It
  says the box is up when a nightly branch or the sports telemetry still arrives.
- **The report line.** Every run adds one information line, `box branches as read ...`, with each branch's last push
  and the age of `control/desk`. That branch is written from here, so its age says when the switch was last used and
  nothing about the box; it can never stand as the branch that shows the box alive.

The import mirrors the state files the box's push scripts mirror: `spread*.json` on `paper/journal`,
`wide-spread*.json` on `capture/status`, `HALT` on `live/journal` and `pairs.json` on `pairs/journal`. When the box
drops one (a spread ended and its file was renamed) the import deletes the local copy and prints its name under
`removed`. Journals and the other `.jsonl` records are never deleted. Nothing is copied or removed for a branch the
import could not read.

A recorder that is retired on purpose leaves `evidence_graph.BOX_CADENCE` and `import_linode.TIME_ONLY` in the same
change, or its branch reads late every night from then on.


## When the box goes silent, and rebuilding it

Added 2026-12-10. The Linode was deleted for non-payment after its last pushes on 2026-11-16 and nothing said so for
24 days. `import_linode` now records when each branch was last pushed and the evidence graph raises an alert when one
stops moving (the branches, their push times and the rule for each are in the table under "Importing the Linode's
results"). This is what to do when it does.

### 1. Look

One line, from the PC or the phone (put the box's user and address in):

```bash
ssh USER@HOST 'uptime; date -u; df -h /; du -sh ~/mandel-capture-data ~/mandel-kalshi-data 2>/dev/null; last -x reboot shutdown | head -5; systemctl --failed --no-pager; systemctl list-timers --all --no-pager | grep -E "mandel|sportsbot"; journalctl -u mandel-paper-journal -u mandel-capture-push -u mandel-live-journal -u mandel-pairs-journal -u mandel-kalshi-nightly -u mandel-kalshi-push -u mandel-rec-pmus-pools-push -n 40 --no-pager; ssh -i ~/.ssh/mandel_journal -o IdentitiesOnly=yes -o BatchMode=yes -T git@github.com'
```

| What comes back | What it means |
|---|---|
| The ssh times out, or "No route to host" | The box is off or gone, not a key problem. Open the Linode Cloud Manager: either it is listed and powered off (boot it, then run the line again), or it is not listed (deleted: go to 2). |
| `Permission denied` for the first ssh | The box is up; your own login key is the problem. Use the Cloud Manager's Lish console. |
| It answers, `date -u` is wrong | The clock drifted: `sudo timedatectl set-ntp true`. A live order phase places nothing while it is more than 30 seconds off. |
| `df` shows 100% | The disk is full: nothing can append to a journal. The `du` line names the two directories that grow, the capture box's raw chains (`~/mandel-capture-data`, daily) and the Kalshi reader's raw responses (`~/mandel-kalshi-data`). Free space, then start the failed units. |
| A push unit failed with exit status 2 | The push refused because the box's record is shorter than the branch's, or differs from it. Go to 4. |
| `Permission denied (publickey)` from the last command | The deploy key is no longer on the repository: every push fails while everything else runs. Add `~/.ssh/mandel_journal.pub` again at github.com/pointlessbassmusic-byte/polymarket-arbitrage/settings/keys, with write access. |
| "Hi pointlessbassmusic-byte/polymarket-arbitrage! You've successfully authenticated" | The good answer. GitHub gives no shell, so exit status 1 there is normal. |
| Timers listed, nothing failed, branches still stale | Read `journalctl -u 'mandel-*' --since yesterday`: the phases are running and failing before they push. |

### 2. If the Linode was deleted

- Linode keeps a **recovery image** of a deleted Linode's disks (Cloud Manager, Images). It expires: the time allowed
  is about as long as the Linode had been running, capped at 21 days, and after that it is deleted for good
  (techdocs.akamai.com/cloud-computing/docs/images, read 2026-12-10). Past the date only Linode Support can say whether
  anything is left. Ask on the day you find out.
- If an image exists, deploy a new Linode from it: everything is back as of the deletion, including the raw chains and
  the env files with the keys. Its journals are at least as long as the branches', so the pushes go through; if one
  exits 2 anyway, go to 4.
- If not, rebuild (3). The journals, the open spreads and the calibration record come back from the branches; the raw
  data does not.

### 3. Rebuild from nothing

A fresh Ubuntu 24.04 Linode, as root or a sudo user (python3 must be 3.12 or later; the bootstrap refuses Ubuntu
22.04's 3.10 before it installs anything). `PIN` is the commit every checkout is pinned to:

```bash
curl -fsSL https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/claude/mandel-genesis/deploy/bootstrap.sh | PIN=<commit> bash
```

It installs the packages, stops unless the clock is synchronised, creates the deploy key `~/.ssh/mandel_journal` and
waits while you add its public half at the repository's settings/keys page with write access (delete the dead box's
key there), proves the key can push, then runs the paper and capture installers. Each installer restores its state
from its branch before it enables a timer (`deploy/seed_state.sh`): the paper journal and `spread.json`; the shadow
record, run logs and calibration files; the widened journal and its open spreads. It prints what it restored, with
line counts, never overwrites a file that is there, and stops before any timer if the branch cannot be read. In each
set the journal is copied last, so a seed that is interrupted is done again by the next run. The branch tips of
2026-11-16 carry no widened spread files, so those are rebuilt from the widened journal: a spread is open when its
opening order FILLED and no closing order of ours has. On the journal of 2026-11-16 that is GLD 340/335 (opened 11-03;
its closing order of 11-05 expired), TLT 77/75 (opened 11-04) and USO 152/150 (opened 10-20, expiry 2026-11-20, its
closing order of 10-30 expired): the three spreads the paper journal's last `open.decision` shows in the account. The
USO spread expired while the box was down; the first options run journals it `spread.gone` with the broker's activity
rows. A `spread.check` row is not evidence: the journal has two for a GLD 335/330 spread whose opening order was
rejected. Safe to re-run.

Then each installer reads the account and compares it with the restored state (`runner verify`, `wide verify`) before
it enables a timer. If the account the keys open does not hold the restored shares and spreads it stops and says what
is missing: wrong keys (remove the env file it names and re-run), or positions that really left the account (re-run
that installer with `ACCEPT_ACCOUNT_MISMATCH=1`). `deploy/bootstrap.sh` does not pass that switch on, because one
switch would wave both checks through: under the bootstrap use `ACCEPT_PAPER_ACCOUNT_MISMATCH=1` or
`ACCEPT_WIDE_ACCOUNT_MISMATCH=1`, for the one check whose output you have read (each installer's stop message names
the switch that applies to it). An installer whose packages or tests fail on the box puts the previous checkout back,
so timers from an earlier install do not go on running a commit that failed. When the run made the checkout itself
there is no earlier one: the checkout is moved to `<dir>.failed.<time>` and the message says so. Two gaps remain.
While the packages install and the tests run (a few minutes) the new commit is already checked out, so a timer that
fires in that window runs it untested, and an install that is interrupted there (Ctrl-C, a lost connection) leaves
it checked out: start an install when no timer is about to fire, and re-run one that was interrupted. And a first
install that dies after its own clone and before the tests (a `PIN` that does not exist) leaves a checkout the next
run takes for an earlier install. Both installers run their tests from inside the checkout, so they can be started
from any directory.

Have ready: new API keys for the SAME Alpaca paper accounts as before (generate a new pair on each account's
dashboard; the old pairs died with the box). The restored journals and spreads are positions in those accounts. On
2026-11-16 the widened sleeves shared the paper runner's account (the paper journal shows their legs beside the XSP
ones), so at the second prompt press Enter to reuse the paper runner's keys.

The live arm is not part of the bootstrap. `deploy/live/install.sh` is run on its own, when the user decides, and
installs unarmed.

### 4. A push that exits 2

The three push scripts bring their clone to the branch tip and then refuse, exit 2 with one line, when a local
append-only file (`journal.jsonl`, `shadow.jsonl`, the run logs, the widened journal) has fewer lines than the branch's
copy or does not begin with it. A shorter local record is a box that was rebuilt without seeding, or restored from an
older image; pushing it would replace the record. Nothing is lost while it refuses. To clear it:

- The local file is an older copy of the branch's (a disk restored from a backup taken before the last push): stop the
  timers, copy the branch's file over the local one (the push clones `~/mandel-paper-journal`, `~/mandel-capture-push`
  and `~/mandel-live-journal` hold the branch tip after any push attempt), check the spread state beside it against
  the Alpaca account, start the timers. **For the live arm copy `HALT` too** when `~/mandel-live-journal/HALT` exists
  and `~/mandel-live-state/HALT` does not: the next push mirrors the box's HALT onto the branch, so a missing one would
  delete the branch's. Re-running `deploy/live/install.sh` (with `PIN`) does this check itself: the seed restores a
  HALT the branch holds whenever the box has none and its journal is not ahead of the branch's.
- The local file holds rows the branch does not (the box ran unseeded): the rows must be merged by hand, branch rows
  first, then the local ones, into the local file. Tell Mandel; do not delete either side.

### 5. What a rebuild cannot bring back

- **Raw Cboe chains.** They are snapshots of that day's quotes, kept only on the box, and cannot be fetched again.
  Every weekday the box was down is a capture day lost (16 of them from 2026-11-17 to 2026-12-09).
- **Family counts.** The archive on a rebuilt box starts empty, so status.json's dated-family counts and T-542's count
  of capture days restart from zero there. The earlier figures are in the branch history (`git log capture/status`)
  and in `mandel/state/linode/`; they are a record, no longer data on the box.
- **The sessions in between.** Shares and spreads held when the box stopped stayed in the paper accounts with nothing
  managing them. The first runs after a rebuild pick them up again; a round trip that spans the outage is not an
  observation of the rule.
- **The deploy key and the Alpaca API keys.** Both were only on the box: a new deploy key, new API key pairs.

### 6. So it does not happen again

- **Autopay** on the Linode account (Cloud Manager, Billing). This is the one that prevents the deletion.
- **Linode Backups** on the box (Cloud Manager, the Linode's Backups tab): daily, weekly and biweekly copies of the
  disk, for a disk that breaks or a mistake on a living box. They are deleted with the Linode
  (techdocs.akamai.com/cloud-computing/docs/backup-service, read 2026-12-10), so they do not protect against a deleted
  Linode: the branches do, and for the raw chains nothing does yet.

### Control center, grades and the feedback loop

Nightly, after the tracker and evidence graph are rebuilt:

```
python3 -m mandel grades --record          # grades every arm; writes state/tracker/{grades,feedback}.json, one live.feedback ledger row a day
python3 -m mandel.live.control_center      # rebuilds mandel/viz/control.html
```

Then republish `mandel/viz/control.html` to the "Mandel desk control" artifact
(https://claude.ai/artifact/M1b2ywcnPGJmBAu8kuCA4Y). The discovery sweep reads the newest `live.feedback` row: its
attention list and conversion backlog choose the influence lane, and one lane a week turns a backlog result into a
forward arm. Guide reads `feedback.json` as forward evidence for its link weights; `guide_weights.json` is re-imported
by `grades.import_guide_weights()` when Guide publishes a new graph.

Remote stop: `python3 -m mandel.live.control halt paper|live --reason "..."` writes `control.json` on branch
`control/desk`; `deploy/control/poll.sh` on the box (installed once by the user) reads it every two minutes and can only
create KILL files. Mandel uses it when the user says so in chat, or when the watchdog finds the account does not match
the records. Clearing the flag resumes nothing: the user removes the KILL file on the box. Going live, sizes and loss
halts are never set from here. The evidence graph reports how old `control/desk` is and never alerts on it: the branch
is written from here, so a fresh one is no sign that the box is up.

### GLD overnight paper arm (T-957)

Off by default. The paper runner buys one share of GLD at every close and sells it at the next open only when
`/etc/mandel-paper.env` holds `MANDEL_PAPER_GLD_NIGHT=1`. It never runs on the live account. It buys only when the
account holds no GLD share, never sells GLD at the close, and at the open sells only a share its own closing order
bought: GLD shares from an assigned put spread of the wide sleeve are left for a person. The tracker scores GLD rows
apart from T-559 (`tracker.split_syms`). To start it: re-run `deploy/paper/install.sh` with the new PIN after a
session's reconcile, then add the env line. To stop it: remove the line; a share already held is sold at the next
open only while the line is present, so remove it after an open, or sell the share by hand.

### FOMC pairs paper arm (T-958)

`mandel/live/pairs.py`, installed by `deploy/pairs/install.sh` with a PIN. It runs on its OWN Alpaca paper account
(`/etc/mandel-pairs.env`; the installer refuses the first paper account's key), keeps its state in
`~/mandel-pairs-state` (KILL file stops orders) and pushes to branch `pairs/journal` on weekdays at 17:10 New York
(timers: close 15:44, reconcile 16:20). It trades on two sessions per scheduled FOMC decision: the close before
(enter, short leg first) and the decision day's close (exit). `DECISION_DAYS` in the module is pinned to the stored
calendar by a test: add the next year's days when the Fed publishes them.

Since 2026-12-22 `pairs/journal` is in `import_linode.BRANCHES` and `evidence_graph.BOX_PATHS`: the import mirrors
it and the box-silence monitor reads it. The 15:44 run journals one `pairs.decision` row on every full session
(`action: none` when there is nothing to trade); on a 13:00 close that run is outside the close window and decides
nothing. So the journal grows on every full session at least, not only around FOMC meetings, and the monitor reads
the branch late after two full sessions with no push. It never counts a 13:00 close, whatever else a later pin
writes on such a day. A pin whose arm also ends every run with a `pairs.heartbeat` row (added 2026-12-22) grows the
journal on every weekday the timers fire. The monitor keeps the weaker rule, so it reads either pin correctly.

On 2026-12-22 the branch had not been pushed yet. `deploy/pairs/push_journal.sh` as it stood that day (last changed
in commit d6214c6) copies `pairs.json` to the branch and not `journal.jsonl`, so with that script the branch appears
only while a pair is held and the journal stays on the box. Until the box runs a pin whose script copies the
journal, `not yet seen` on this branch says nothing about the arm, neither that it is idle nor that it runs.

### Hosted recorders for children

`deploy/recorder/install.sh` runs a child's public-read recorder on the Linode as a sandboxed, keyless service
(`DynamicUser`, no env file, read-only file system, 300 MB, half a core), pinned to a commit Mandel has reviewed.
Only `summary.json` leaves the box, on branch `rec/<name>`. The contract and the review steps are in
`deploy/recorder/README.md`. Mandel never gives the user an install line for a module it has not read at that commit.

The push timer fires every night at 03:MM UTC, where MM is the POSIX `cksum` of the recorder's name modulo 60, so
that recorders do not all push in one minute: 03:43 UTC for `pmus-pools`. A recorder installed after that minute
first pushes the next night. The box-silence monitor derives the same minute from the name
(`evidence_graph.recorder_push_minute`) and reads the branch late one hour after it. A new recorder is watched
once its branch is added to `evidence_graph.BOX_PATHS`, `BOX_PUSH_UNITS` and `BOX_CADENCE` and to
`import_linode.TIME_ONLY`.

### One-off quote check (T-920, T-932, T-955)

`deploy/quotes/run.sh` is a one-off job, not a schedule. It starts a transient unit (`mandel-quotes`) with no timer,
which reads Alpaca's quote history with the paper keys for about an hour, keeps basis-point rows and no prices, and
stops. Nothing of it stays scheduled: do not describe it as running, and expect no timer for it on the box. The check
is done. Its rows are the bundle `alpaca-quote-rows` (31,556 rows, stored 2026-12-21), which the three tests were
read on. The job pushes its rows to branch `capture/quotes`; on 2026-12-22 origin held no such branch, and the bundle
is not in git, so the file in the archive of the session that stored it is the only copy known (see "Local-only
bundles do not survive a container" below). Running the job again is a new fetch with the box's keys and is the
user's decision.

## Local-only bundles do not survive a container

A bundle whose entry in `mandel/archive/INDEX.json` has `in_git` false is a file on the machine that fetched it and
nowhere else. A cloud session's container is replaced without notice and its files go with it. The index is in git,
so the entry stays and goes on naming a bundle that is gone. On 2026-12-22 the index listed about 3,700 bundles,
about 3,500 of them not in git, and about 3,400 of those were not on the disk of the session that counted.

So every registration that rests on a bundle says, in its data line, which of these holds:

- the bundle is in git, or on a branch the box pushes;
- it can be fetched again and gives the same rows (a history the source keeps): name the command;
- it cannot be fetched again (a snapshot of that day's quotes or books, a rolling window that has moved on): say
  where the one copy is, and that the theory can be read only while that file exists.

"Archived" in a trial text does not mean present. Check that the file is there before planning a read on it.

## Two record-only columns added 2026-12-21

- **T-959, two-session weak-close shadow.** `tracker.ibs_two_session_shadow` scores each of the paper sleeve's IBS
  signal days from 2026-12-22 on: SPYM official close to the close one and two sessions later, each minus 2 bp, from
  the journal's own `print.official` rows. No order. One formal read at 60 signals. The sleeve's rule is unchanged.
- **T-958, 14:00 ET mark.** On a decision day the pairs reconcile journals one `pairs.mark1400` row: each leg's last
  IEX one-minute bar that closed at or before 14:00 ET. A failed read is one `mark.failed` row and is never filled
  in later. The tracker row counts the marks. It gates nothing.

## T-568 bid-side columns (2026-12-21)

From the pin that carries `wide.quoted_sides`, each `spread.plan` row with a plan also stores the two legs' bid and
ask, `quoted_width` and `credit_bid_side` (short bid minus long ask), and each `spread.check` row stores
`buyback_ask_side` (short ask minus long bid). An opening order still goes at the mid credit whatever these columns say. On a closing row they are no longer record-only: since 2026-12-22 the closing order is priced from the same two legs through the same quote test (`sleeves.leg_quotes`), `buyback_ask_side` is the quoted cost the limit steps toward, and legs that give no columns get no closing order. A change to that test is a change to orders. The
tracker's T-568 row reports how many plans carry quotes and the bid-side credit as a share of the mid credit. T-568's
read uses the bid-side column, never the mid alone: on DIA, XBI and KRE a put spread that paid at mids lost at quotes.

## Closing spreads earlier in expiry week (2026-12-22, the user's instruction)

Both option sleeves (the paper XSP sleeve in `runner.py` and the wide sleeve in `wide.py`) used to send every closing
order as a day limit at the mid. A mid order can sit unfilled for weeks: GLD 340/335 had closing orders at the mid on
2026-11-05 and on each of 2026-12-15..18, none filled, and on its expiry day the broker closed both legs itself for
5.22 on a 5.00-wide spread.

`sleeves.closing_columns` prices the closing order from the two legs' quotes, by days to expiry:

| Days to expiry | Limit |
|---|---|
| more than 10 | the mid, as before |
| 6 to 10 | halfway between the mid and the quoted cost |
| 5 or fewer | the quoted cost: the short leg's ask minus the long leg's bid |

Never above the spread's width, never below zero. A review on the same day added four guards, and none of them can raise a limit. With no two-sided quote on both legs no closing order is sent at all (`no_order`, `quote_fault`). The step toward the quoted cost is taken only while the two legs' bid-ask widths together are at most a quarter of the spread's width; wider than that the limit stays at the mid and the row carries `step_skipped` with the widths. The XSP sleeve sends no order priced within 0.05 of the width (`withheld_limit` keeps the price that was not sent). When the width cap lowers the price the row carries `cap_binds: true` and `uncapped_price`; such an order is not expected to fill, and on an assignable spread's expiry day the broker then closes the spread itself. Every `spread.check` row whose exit rule fired carries `closing_limit` (null when no order is sent), `closing_price_rule`, `cap_binds`, `uncapped_price` and `quoted_cost`. `closing_price_rule` names the price that was used and starts with exactly one of `mid`, `halfway`, `quoted cost` or `none`. Nothing else in the exit rule changed: the 21-day and 50%-of-credit triggers are as they were. The change reaches a box only when the user re-pins it.

Each evening's reconcile (wide and paper) writes one `spread.close_missed` row per closing order that ended unfilled while its spread is still held (`underlying`, `expiry`, `short`, `long`, `days_to_expiry`, `closing_id`, `last_limit`, `reason`), once per closing id. The row is not a decision. When such a spread has one day or less to its expiry the reconcile exits with status 4 after its other work, so the wide or paper reconcile unit shows failed that evening and again on the expiry day; status 1 still means the reconcile could not run. Every journal row of the paper, wide and pairs runners carries `commit`, the commit of the checkout that wrote it. The pairs runner ends every close and reconcile run with one `pairs.heartbeat` row (`phase`, `day`, `outcome`), so a weekday with no heartbeat is a day on which no run reached its end.

## The read-only Kalshi reader (2026-12-22)

`mandel/live/kalshi_read.py`, installed by `deploy/kalshi/install.sh`. Kalshi signs each request with a private key,
so the key lives on the server: `/etc/mandel-kalshi.env` and `/etc/mandel-kalshi.pem`, mode 600, asked for once on the
server's own terminal. Kalshi's public API has no leaderboard endpoint (docs index read 2026-12-22), so the key does
not serve the leaderboard itself: it serves trades, books, combos and history at a usable rate.

What the reader holds itself to (each line has a test in `tests/test_mandel_kalshi_read.py`):

- It sends GET and nothing else, and it signs only the public market-data routes in `ROUTES`. An account route, a
  route that is not listed, and a path with `..`, `//`, `%`, `?`, `#`, a backslash or a blank are refused before
  anything is signed. A new route is one reviewed line in `ROUTES`.
- Every command that uses the key first reads the key's scopes from `GET /api_keys`. The key is used only when every
  scope is `read` or starts with `read::`. Anything else ends the command with exit 3.
- Two signed calls a second and one public call a second at most, for all reader processes on the server together.
- A 401, 403 or 429 ends the run. Nothing more goes to that host from that process, the nightly run starts no further
  module, and `refused.<host>.stamp` in the data directory keeps work for that host from starting again until the next
  UTC day. Deleting that file starts it sooner.
- Nothing is sent twice. A timeout, a 5xx, a 404 or an answer that is not JSON ends a job that does not handle it,
  with one line and exit 5.
- One process sends at most 10,100 signed and 25,100 public requests and runs for at most 21 hours
  (`MANDEL_KALSHI_MAX_SIGNED`, `MANDEL_KALSHI_MAX_PUBLIC`, `MANDEL_KALSHI_MAX_HOURS`). The nightly unit is stopped
  after 22 hours whatever happens.
- No job starts with less than 2 GB free under the data directory (exit 8).

Exit codes: 0 done. 1 an error in a job or in the reader, one line. 2 usage. 3 the key is not read-only. 4 refused by
a venue. 5 an HTTP or network error, not sent again. 6 a ceiling. 7 the jobs directory does not match the approved
list. 8 not enough free disk.

**Jobs.** A job is one reviewed file in `~/mandel-kalshi-jobs` with a `job(reader, out_dir)` function. The files that
may run are listed with their sha256 in `deploy/kalshi/approved_jobs.sha256`. Nothing in the directory runs while any
file in it, in any subdirectory, is missing from that list or differs from it: the reader prints the file's name with
both hashes and ends with exit 7. `nightly.txt` is the one file there that is not listed. A new or changed job
therefore needs three things, in this order: the ledger row that records the review, its line in the list in the same
commit, and a new pin of the installer, because the list the server uses is the one in its checkout. Then the file is
fetched into the jobs directory. `check-jobs` compares the directory with the list; it needs no key and sends nothing.
A job is handed an object with `get`, `public_get`, `calls`, `public_calls` and `write_atomic`, and the `KALSHI_*`
variables are gone from its environment. That is a tripwire against a careless job and not a sandbox: a job runs as
the user that owns the key, and the review of the file is what the list stands for.

A job run by hand, as the user that installed the reader:

```
cd ~/mandel-kalshi && .venv/bin/python -B -m mandel.live.kalshi_read job ps023_job
```

The reader reads the env file itself, as text, so nothing is sourced first. A run with the jobs directory on
`PYTHONPATH` is refused, and so is a dotted module name. A run by another user leaves stamp files in the data
directory that the nightly user cannot open.

**Nightly.** `mandel-kalshi-nightly` (00:20 UTC) runs the module names in `~/mandel-kalshi-jobs/nightly.txt`, one on
a line, and then pushes. It writes `summary/nightly_run.json` on every run: the UTC time, each module with its exit
code, and a note when no module was started. The unit ends failed when a module did not end with 0, when a line of
`nightly.txt` is not a module name, when no module ran at all, or when the push failed. A module that ends with 3 or 4
ends the night for the modules after it.

**What leaves the server.** Raw answers stay in `~/mandel-kalshi-data/raw`. Only `summary/` is pushed to branch
`kalshi/status`, by the nightly run and again at 19:40 New York. A file is pushed only when it is a regular file named
like `x.json` or `x.jsonl`, at most 512 kB (5 MB for one push), with no key material, account word or server path in
it. A file that fails is skipped and named in the journal, the rest is pushed, and the unit ends failed. A summary may
be rewritten from one night to the next: the append-only rule of the journal branches is not applied to this branch.

**Disk.** Nothing prunes `raw/`. A test's directory there can be deleted once the test has its verdict, with two
exceptions: `raw/ps023` while `ps024_job`, `ps024_nightly` or `ps025_job` still run, because they read it, and
`raw/ps022` while PS-022 is under way, because its state file and its polls are its record. CS-012 keeps its files
directly under `raw/`. Before a job starts, the reader sets aside a cache file that an interrupted write cut short,
so that the job fetches it again, and moves a cut-short last line of a `.jsonl` file into a `.torn` file beside it.
It does that only when no other job is running on the same data directory.

**Installer.** `PIN` is the full 40-character commit id. The commit is tested in a second checkout beside the running
one, and the running checkout moves only when the reader's tests pass there. A key pasted in a run is stored only
after the scope check passed; if the check fails for any reason nothing of it stays. Key files that were already there
are checked too, and left in place if they fail, with no unit changed. A second run must be by the same user with the
same data directory. The two units wait for the network and the clock, end after a set time, and see the file system
read-only except for the data directory, the push clone and `~/.ssh/known_hosts`. If the push clone
(`~/mandel-kalshi-push`) or the data directory is ever deleted, run the installer again: it creates the directories
the units may write to. Removal is in the installer's header: it stops a run that is under way and removes the units
and both key files. Deleting the key at kalshi.com is what ends its access.

A hand run does not set PYTHONPATH: the reader adds the jobs directory itself and refuses the run otherwise. An empty
or absent `nightly.txt` makes the nightly unit fail every night.
