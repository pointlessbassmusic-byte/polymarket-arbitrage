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
| Linode (Ubuntu) | Mandel's home: scheduled cycles, the live signal map, child sessions via Claude Code CLI | always on, stable IP, can serve the map over HTTPS |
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

### Schedule a daily cycle

A systemd timer (cron works too) that pulls, rebuilds the map, re-verifies
the ledger, and pushes any state changes:

```ini
# /etc/systemd/system/mandel-cycle.service
[Unit]
Description=Mandel daily maintenance cycle
[Service]
Type=oneshot
User=USER
WorkingDirectory=/home/USER/mandel
ExecStart=/bin/bash -lc 'git pull --ff-only && . .venv/bin/activate && python -m mandel verify && python -m mandel social-fetch && python -m mandel options-fetch && python -m mandel options-fetch --smile && python -m mandel book-snapshot && python -m mandel experiment-run all && python -m mandel theories --render && python -m mandel ingest && python -m mandel graph && git add mandel/state mandel/viz mandel/archive mandel/theories && git -c user.name=Mandel -c user.email=mandel@localhost commit -qm "Mandel daily cycle" || true; git push'
```
```ini
# /etc/systemd/system/mandel-cycle.timer
[Unit]
Description=Run the Mandel cycle every morning
[Timer]
OnCalendar=*-*-* 06:40:00
Persistent=true
[Install]
WantedBy=timers.target
```
`sudo systemctl enable --now mandel-cycle.timer`.

Weekly (Sunday), refresh the slower-moving histories the daily job does not touch: `python -m mandel unlock-fetch all` (Yahoo OHLC histories, Ken French and AQR factors, FOMC calendar, Deribit funding/settlement/futures, CBOE VIX futures) followed by `python -m mandel experiment-run all`. A second timer (`OnCalendar=Sun *-*-* 07:30:00`) running the same service with these two commands is enough. The daily cycle is
maintenance only: it never changes trading parameters. Anything that
changes behaviour goes through a proposal and the gate, run by a Claude
Code session (on the Linode or in the cloud) that can read the evidence.

The equivalent inside Claude Code: a scheduled Routine that opens a fresh
session on the repo with the prompt "Run Mandel's maintenance cycle per
mandel/MANDEL.md section 3; do not change trading parameters; report what
changed". Mandel can create that Routine when the user asks for it.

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
  in doubt (`verify --anchor <hash>`). Run it in the daily cycle.

## Suggested next steps for the setup

1. Merge the `claude/mandel-genesis` branch to `main` once the architecture
   phase lands, so every machine pulls the same Mandel.
2. Install Claude Code on the Linode and run `claude` in the repo once from
   the PC and once from the iPhone to confirm both paths work.
3. Decide where the signal map is served (Linode behind auth, or the
   claude.ai artifact link, or both).
4. Ask Mandel to create the daily Routine, or install the systemd timer.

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
The paper runner's journal push now runs `deploy/paper/push_journal.sh` (the earlier inline command was mangled by
systemd's `$` and `%` expansion); re-running deploy/paper/install.sh installs it without changing the runner's code.

### Importing the Linode's results

`python -m mandel.live.import_linode` fetches branches `paper/journal` and `capture/status` (pushed nightly by the
Linode with the deploy key `~/.ssh/mandel_journal`), copies them to `state/linode/`, and rebuilds the tracker and the
evidence graph from them. Then re-upload `state/tracker/*.json` to the dashboard.


## When the box goes silent, and rebuilding it

Added 2026-12-10. The Linode was deleted for non-payment after its last pushes on 2026-11-16 and nothing said so for
24 days. `import_linode` now records when each branch was last pushed and the evidence graph raises an alert when one
stops moving. This is what to do when it does.

### 1. Look

One line, from the PC or the phone (put the box's user and address in):

```bash
ssh USER@HOST 'uptime; date -u; df -h /; last -x reboot shutdown | head -5; systemctl --failed --no-pager; systemctl list-timers --all --no-pager | grep -E "mandel|sportsbot"; journalctl -u mandel-paper-journal -u mandel-capture-push -u mandel-live-journal -n 15 --no-pager; ssh -i ~/.ssh/mandel_journal -o IdentitiesOnly=yes -o BatchMode=yes -T git@github.com'
```

| What comes back | What it means |
|---|---|
| The ssh times out, or "No route to host" | The box is off or gone, not a key problem. Open the Linode Cloud Manager: either it is listed and powered off (boot it, then run the line again), or it is not listed (deleted: go to 2). |
| `Permission denied` for the first ssh | The box is up; your own login key is the problem. Use the Cloud Manager's Lish console. |
| It answers, `date -u` is wrong | The clock drifted: `sudo timedatectl set-ntp true`. A live order phase places nothing while it is more than 30 seconds off. |
| `df` shows 100% | The disk is full (raw chains grow daily): nothing can append to a journal. Free space, then start the failed units. |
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
with `ACCEPT_ACCOUNT_MISMATCH=1`).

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
