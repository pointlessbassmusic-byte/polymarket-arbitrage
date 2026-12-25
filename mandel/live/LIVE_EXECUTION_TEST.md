# T-744: the minimum-size live execution test of the calendar sleeve

Decided by the user on 2026-11-03 after the funding summary. Pre-registered the same day
(`mandel/theories/register_live_2026_11_03.py`, ledger `theory.preregistered` T-744) before any real order exists.
Brought in line with the code on 2026-12-10, after the audit that followed the Linode's loss (the box was deleted after
2026-11-16) and still before any real order exists. The registered criterion is unchanged; what changed is when a phase
acts, what the journal records when one does not, and how the tracker counts.

## What it is

The paper test T-559 cannot pass its execution criterion: Alpaca paper runs no auctions, so its fills are 15:44 and
09:33 prints, not the closing and opening auction prints the rules (T-549, T-332, T-59, T-345) are defined on. This arm
places the same rules as real market-on-close and market-on-open orders for **one share** per symbol:

| rule | order | size | at risk |
|---|---|---|---|
| overnight QQQM (every session) | MOC buy 20 minutes before the close, MOO sell 08:30 ET next session | 1 share | ~$290 |
| IBS < 0.2 on SPYM (read 20 minutes before the close) | MOC buy, MOC sell next close | 1 share | ~$90 |
| turn-of-month SPYM (days -4..+3, T-345 skip) | MOC buy, MOC sell next close | 1 share | ~$90 |

The two SPYM rules share one share, so the most the sleeve holds is one QQQM plus one SPYM: about $360 at 2026-11-16
prices (272 + 87), and "about $400" in the registration. Expected P&L at this size is noise and is **not** a criterion;
the test buys execution evidence. The paper arm continues unchanged for the return criterion (250 sessions).

## Pass criterion (registered, cannot change)

At 60 sessions with a fill: mean |fill − official print| ≤ 1.5 bp per side, 95% upper bound ≤ 2.5 bp, and ≥ 95% of
auction orders filled. The tracker reports `fill_gap_bp_mean`, `fill_gap_bp_upper95`, `fill_gap_n` and
`auction_fill_share` from the live journal.

## When a phase acts

Every close-side time hangs on that session's close as Alpaca's `/v2/calendar` gives it, never on a fixed clock time.
The close is 16:00 ET on a normal day and 13:00 ET on an early close (2026-12-24 is the next one; after it NYSE lists
none until 2027-11-26).

| phase | acts when | why the edges are there |
|---|---|---|
| close | close − 30 min ≤ now < close − 10 min | Alpaca rejects a `cls` order submitted from 15:50 until 19:00 ET |
| open | 07:00 ET ≤ now < 09:28 ET | Alpaca rejects an `opg` order from 09:28 until 19:00 ET |

After 19:00 ET Alpaca would not reject either order: it would queue it for the NEXT day's auction. No run can get there.

Alpaca's page (docs.alpaca.markets/docs/orders-at-alpaca, read 2026-12-10) gives the `cls` cutoff only as the clock time
3:50pm and says nothing about early closes. Ten minutes before the calendar's close (12:50 on a 13:00 close) is this
code's reading; the early-close slots (12:40, 12:45) are before either reading. 2026-12-24 is the first test of it.

The timers fire each order phase more than once every weekday (`deploy/live/install.sh`): the close at **12:40, 12:45,
15:40 and 15:45 ET**, the open at 08:30, 08:50 and 09:10 ET. 12:40 and 12:45 serve an early close, 15:40 and 15:45 a
normal day; the second of each pair, and 08:50 and 09:10, are retries. On a normal day the 12:xx runs are before the
window: each prints one line and journals nothing, and the 15:40 run acts. On an early-close day the 12:40 run acts and
the later runs find the day's decision in the journal. A retry decides only when the run before it left no decision (it
failed or was skipped). Until 2026-12-10 an early close had one slot: one failed calendar read at 12:40 lost the session.

- A run **before** its window journals nothing.
- Once a `close.decision` (or `open.decision`) row exists for the day, no later run that day decides again. The journal
  is what makes a phase safe to run twice.
- **A sale that did not reach the broker is sent again; a buy never is.** The decision row is written before the orders
  go out. If a sale in today's decision has no `order.sent` row (the submit failed with an HTTP 500 or a reset
  connection, or the process died first), the next run inside the window asks Alpaca for the order by its client order
  id. If Alpaca has it, one `order.found` row and nothing is sent. If Alpaca answers 404, the same order is sent again
  after the checks a live order passes (arming row, clock, no open sleeve order on that symbol, the share still held)
  and journaled `order.sent` or `order.rejected` with `retry: true`; a share no longer in the account gets one
  `order.unsent` row instead. If Alpaca
  cannot be asked, the run fails (`phase.failed`) and sends nothing. Before this, the 08:50 and 09:10 slots printed
  "already decided" and the QQQM share was held through the session. A sale of held shares cannot double: Alpaca
  refuses an order for more shares than are available and a client order id an active order already carries
  (alpaca.markets/learn/how-to-fix-common-trading-api-errors-at-alpaca, items 26 and 11). A buy has only the second
  protection, so a buy whose submit failed is not repeated: that session goes without the purchase.
- A run **after** its window with no decision for the day places nothing and journals one `phase.missed` row
  (`phase`, `day`, `window`, `now`), once per phase and day. A missed close means no purchase that night, and no sale
  of an SPYM share that was due to be sold: it goes at a later close. A missed open means the QQQM share is still held
  and is sold at the next session's open. Either late sale closes an outage trip (see below), not a trip of the rule.
- On a normal day no timer fires after the close window, so a close that every run failed or skipped, or that the box
  was down for, leaves no `phase.missed` row. The tracker counts those from the gap in the decisions themselves
  (`sessions_undecided`, below).
- A calendar row with no close time stops the phase (nothing is placed; see `phase.failed`). A close is never assumed.
- A calendar answer that is not a calendar (an empty body, an empty list, rows without a date, sessions on one side of
  today only) also fails the phase. It used to read as "today is not a session": exit 0, nothing journaled, the share
  unsold for as long as the fault lasted.
- `--dry-run` ignores the windows: it prints what would be sent at any hour and sends nothing.

## Guards (code, tested in tests/test_mandel_live.py and tests/test_mandel_live_calendar.py)

- Real orders need `--live` **and** `MANDEL_ALPACA_LIVE=I-UNDERSTAND` in the environment. The installer never writes
  the switch; the user types it. Without it the client is read-only and `submit` refuses.
- Fixed size `MANDEL_LIVE_SHARES` (1); a buy is skipped and journalled when cash does not cover it: nothing is borrowed.
- Loss halt `MANDEL_LIVE_MAX_LOSS_USD` (40), on the MARKED loss (every closed round trip, including today's fills read
  from the broker, plus the unrealised P&L of what is held): a `HALT` file is written and no further BUY is placed until
  the user removes it; every sell a rule calls for still goes out, so a halt never strands a position. "Every closed
  round trip" includes the outage trips the tracker books apart from the rule's P&L (`realised_pnl_usd`, not `pnl_usd`):
  a share carried because an open was missed is the likeliest to lose, and the halt is on money lost. Lifting a halt
  does not forget the loss: with the file removed and the loss still past the cap, the next run writes it again. To
  trade on, raise `MANDEL_LIVE_MAX_LOSS_USD`. `KILL` stops every order phase at once (then the user closes any position
  by hand; the tracker retires the lot at the next decision, see below, and whatever that hand sale lost is in no
  figure, the halt's included). **The halt is not a loss bound: read the next section.**
- Clock check. Before it places anything, a live order phase compares the box's clock with Alpaca's (`/v2/clock`). More
  than 30 seconds apart, or Alpaca's clock unreadable, and the phase places nothing and journals `live.skipped` with
  `clock_skew_s`. A box back from an outage with an unsynchronised clock would otherwise send an auction order at the
  wrong real time. The installer's dry run prints the measured skew: read that line before arming.
- A phase inside its window also places nothing, and journals why (`live.skipped`), when a sleeve order is still open
  (a second order would double the position) or when the account holds more than the fixed size of a sleeve symbol
  (not the sleeve's position: nothing is touched). An account that reports itself blocked places nothing
  (`live.blocked`).
- An order phase that dies (the broker unreachable, a reply in an unexpected shape, no close time in the calendar)
  prints its traceback, journals one `phase.failed` row (`phase`, `error`) and exits non-zero, so systemd marks the unit
  failed. It placed nothing further. A `KILL` file or a blocked account is not a failure.
- Own state directory and journal (`~/mandel-live-state`), own systemd units, own branch `live/journal`. The options
  sleeve never runs live.
- Every order phase that reaches the point of acting journals a `live.armed` row (switch, size, cap, realised and
  unrealised P&L, held, open orders) first; `import_linode` mirrors armed and halted rows into Mandel's ledger as the
  box's report (`actor="box"`, with what the row attests). The ledger never claims a human act it did not witness: a
  branch anyone with push could write is not evidence of the user's hand, only the env file on the box is.
- Re-running the installer on an armed install refuses to move the code unless `PIN=<commit>` is given. "Armed" there
  means any mention of the switch in the env file, or a file that cannot be read: systemd strips a trailing space and
  quotes, so a line typed that way arms the units. The new commit is checked out beside the running checkout
  (`~/mandel-live.next`) and its tests must pass there before the checkout the timers run from moves; timers are
  enabled only after the keys were exercised and the account compared with the restored journal (`runner verify`).
  Avoid re-running it within a few minutes of a slot all the same: the move itself is one `git checkout`.

## What the halt does not do

The 40-dollar halt is **not a loss bound**. It stops new buys once the marked loss has passed 40 dollars; it sells
nothing by itself and it cannot act between runs. What can be lost is the value of the shares held: one QQQM plus one
SPYM, about 360 dollars at 2026-11-16 prices. In the 2026-12-10 audit's simulation an 18 percent overnight gap realised
about −61 dollars before the halt was written. The bound on the loss is the position size, which is why the size is one
share; the halt bounds how long a losing sleeve keeps buying.

## Reconcile (16:20 ET) and the prints

The reconcile journals every sleeve order the broker has closed in the last **14 days** that the journal does not hold
yet (it read 3 days until 2026-12-10: one failed run on a Friday, or any outage, dropped fills from the record for
good). Rows are deduplicated by order id and status, so the long reach is safe to run daily.

It then journals the official open and close (`print.official`, Yahoo) for every day on which a sleeve order filled,
however old, and reaches back as far as the oldest day still lacking one. Today's bar is left until 16:15 ET, because
before the close Yahoo's "close" is only the last trade. A filled order more than one day old that still has no print
gets one `print.official.missing` row, and a later run that does get the day still journals the print.

## How the tracker counts (`mandel/live/tracker.py`, tested in tests/test_mandel_tracker_outage.py)

**Fill share, criterion (b).** `auction_fill_share` = filled orders / (filled + unfilled). Unfilled is the sum of two
things, reported as `unfilled`:

- orders Alpaca accepted that ended `canceled` (after the auction), `expired` or `rejected` (`order.fill` rows),
  reported as `expired`;
- orders Alpaca refused at submission (`order.rejected` rows: these never became an Alpaca order, so no `order.fill`
  row can follow). Each is counted once, by client order id, as `rejected_auction`.

Until 2026-12-10 the second kind was left out of the share. Counting it is the stricter reading of the registered text,
applied before any live order exists.

**Sessions with no order at all.** The fill share cannot see a close on which nothing was placed, because no order
exists. Four counts stand next to it, and the T-744 row's status line shows each when it is not zero:

- `sessions_undecided`: NYSE sessions between the first and the last close decision that have no `close.decision` row.
  It is the one count that does not depend on the box having been up to write a row.
- `phase_missed`: `phase.missed` rows (a run after its window found no decision for the day).
- `phase_failed` and `skipped`: runs that died or refused (`phase.failed`, `live.skipped`). These count attempts, not
  sessions: a retry inside the window may still have placed the order.

The registered criterion does not count any of them; they are reported with the result at 60 sessions so that the
reader can.

**Fill gap, criterion (a).** Every filled order is compared with the official print of its own day (the close for a
`cls` order, the open for an `opg` order), whatever happens to the round trip it belongs to. `fills_without_print`
counts filled orders more than one day old that no print scores yet.

**Round trips and outage trips.** P&L is reported only, and only over the holdings the rules asked for:

- a QQQM trip is the rule's when its sale is an opening order on the next NYSE session after the purchase;
- an SPYM trip is the rule's when its sale is a closing order and every session strictly between purchase and sale has
  a `close.decision` row whose target for SPYM is above zero (the rule was asked on each of those days and said hold).
  A decision that targeted zero asked to be flat: if the share was still held the next day its closing sale went
  unfilled or was refused, and the extra night is an outage trip. (Until 2026-12-10 any decision on the day counted.)

Any other closed trip is an **outage trip**: shares held because nothing was running, not because a rule said hold.
That is what the paper sleeve's last purchases are (4 QQQM and 10 SPYM bought at the close of 2026-11-16, the last day
the box ran). It also covers a sale whose auction order went unfilled so the share rode another night, and an order
that filled on another day than the one in its id. Outage trips are left out of `pnl_usd`, `shadow_pnl_usd`,
`slippage_usd`, `shadowed_trips` and `round_trips`, and reported apart as `outage_trips`, `outage_pnl_usd` and
`outage_trip_list` (symbol, entry day, exit day). `realised_pnl_usd` is every closed trip, outage or not: the money
that actually moved, and the figure the loss halt reads. Sessions come from an offline NYSE holiday table
(`mandel/live/nyse.py`, 2026 to 2028, from nyse.com); a trip in a year the table lacks is booked as an outage trip,
never assumed normal.

**Lots that left the account.** Every close and open decision journals what the account held (`held`). When the book
built from the fills holds more of a symbol than the account did at a decision, the oldest lots are retired down to the
account's quantity: `lots_retired`, `lots_retired_list` (symbol, entry day, shares, the day it was noticed). That is a
share sold by hand, a reset account, or another account's keys. A retired lot has no sale in the journal, so no price
and no P&L: it is in no figure. Without this the lot stayed at the head of the FIFO book for ever, every later sale
paired with the previous night's purchase, and every later trip was booked as an outage trip.

## Limits of the measurement

- Amended 2026-12-25, before any live order: the fill gap is read against `print.auction`, the listing exchange's own
  cross from Alpaca's auction record. Yahoo's bar stays beside it. On QQQM Yahoo's open was more than 5 bp from the
  Nasdaq cross on 8 of 14 sessions in December 2026, so a perfect fill would have failed the 1.5 bp criterion.
- The older reference, `print.official`, is Yahoo's daily bar, fetched once a day, not the exchange's auction record. Three opens in the
  paper journal are sub-penny values (SPYM 2026-11-06 86.495, QQQM 2026-11-09 272.875, QQQM 2026-11-16 276.291), which no
  opening auction prints. Half a cent is 0.2 bp on QQQM and 0.6 bp on SPYM, against a 1.5 bp criterion: the fill-gap
  statistic has a reference error of its own, and a pass or a fail within that margin should be read with it in mind.
- The changes of 2026-12-10 (windows taken from the calendar's close, the clock check, the 14-day reconcile, the
  resend of an unsent sale) follow Alpaca's documentation and are tested with fakes. None of them has run against
  Alpaca yet: the installer's dry runs are their first contact, which is one more reason to read that output before
  arming. Two of them rest on behaviour Alpaca's reference does not document: that an unknown client order id answers
  404 (the reference lists only the 200; any other status makes the run fail and send nothing), and where the `cls`
  cutoff falls on an early close.
- A clock that stays unreadable or more than 30 seconds off strands the opening sale for as long as it lasts: all three
  open slots journal `live.skipped` and exit 0. The tracker's status line counts skipped runs; nothing else alerts.

## Ask Alpaca before arming

Alpaca's order page marks time in force `opg` and `cls` for whole-share market orders "Yes*", with the footnote "Please
contact the sales team for any TIF marked with a*" (docs.alpaca.markets/docs/orders-at-alpaca, read 2026-12-10). The
code cannot find out whether THIS live account accepts them without placing an order. If only `opg` were refused, a
share bought at the close would have no sale path: the open phase would journal a rejection each morning and the share
would stay held until sold by hand. Two questions for Alpaca support, before the switch is typed:

1. Does this live account accept `time_in_force` `opg` and `cls` on whole-share market orders through the Trading API?
2. On an early-close day (13:00 ET), until what time is a `cls` order accepted?

## Procedure for the user (Linode)

1. Create a **live** Alpaca account (margin account, the default) and fund it with about **$1,000**: the sleeve uses at
   most ~$400; the rest is a settlement buffer so nightly round trips never trip a good-faith violation. Create live API
   keys (key id starts with `AK`). Never reuse the paper keys.
2. Install, pinned to the commit that carries this file:
   ```
   curl -fsSL "https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage/claude/mandel-genesis/deploy/live/install.sh?v=1" | PIN=<commit> bash
   ```
   It asks for the live keys once (stored in `/etc/mandel-live.env`, mode 600), runs a read-only status, an account
   check and dry runs of both order phases against the live account, and installs the timers. Nothing can be placed yet.
3. Read the dry-run output (equity, cash, the orders it would send, and the `DRY RUN note` line with the clock
   comparison). Then arm it with the one line it prints:
   ```
   echo MANDEL_ALPACA_LIVE=I-UNDERSTAND | sudo tee -a /etc/mandel-live.env
   ```
   Type it exactly: one line, no quotes, no trailing space. The first real orders go in the next close window (the
   15:40 ET run; the 12:40 ET run on an early-close day).
4. Disarm at any time: remove that line, or `touch ~/mandel-live-state/KILL`.

Known gap: a nightly journal push that fails (no deploy key, network) is silent; the tracker then shows the live row
stale. Check `journalctl -u mandel-live-journal` if the row stops moving.

## Optional: the IEF and IWM extension (T-931, off by default)

Two more rules from the paper wide sleeve can run on the same live account, one share each, through the same close
phase and the same guards:

- **IEF (T-576):** bought in the closing auction the session before the month's last session, sold in the next
  closing auction. About 12 nights a year, about $95 a share.
- **IWM (T-567):** bought in the closing auction the session before a pre-holiday session (the day before the half
  day of Dec 24, the Wednesday before Thanksgiving, and so on), sold in the next closing auction. About 9 nights a
  year, about $230-250 a share.

They come after QQQM and SPYM in the loop, so a small account's cash goes to the registered sleeve first and the
extension's buy is skipped ("never borrow") when cash is short. The halt is pooled: a loss on any symbol counts toward
the $40. The tracker scores IEF and IWM apart (row T-931), so T-744's QQQM/SPYM statistic is unchanged.

Capital: about $360 more than the calendar sleeve needs, so about **$1,400** for everything with the settlement
buffer. At $300 the extension mostly skips; that is expected and journalled.

Turn it on (after T-744 is armed and you have read a few nights of its journal):
```
echo MANDEL_LIVE_WIDE=1 | sudo tee -a /etc/mandel-live.env
```
Turn it off: remove that line. The next run reads the file again; nothing needs restarting. A share already held is
sold by its rule only while the line is there, so remove the line on a night the extension holds nothing (the
`close.decision` row's `held` shows it), or sell that share by hand.

Honest caveat, recorded at registration: T-576's month-end excess has shrunk toward zero since 2024 and its decay test
(T-911) is inconclusive. T-931 measures execution, not return; the return claims stay on paper.

Mandel's part is done when the code is pushed and T-744 is registered. Mandel does not and cannot arm it.

## Size ramp after the 60-session read (T-956, registered before arming)

The steps are fixed now, before any live fill exists, so the first read cannot shape the next size.

| Step | Shares per symbol | Sessions with a fill | Loss halt (cumulative) | To step up |
|---|---|---|---|---|
| 0 | 1 | 60 (T-744) | $40 | T-744 passes |
| 1 | 3 | 40 | $100 | mean gap <= 1.5 bp, upper <= 2.5 bp, fills >= 95% |
| 2 | 10 | 60 | $250 | same bars; then hold at 10 |

- Only the user changes the size, by editing `MANDEL_LIVE_SHARES` in `/etc/mandel-live.env`. Mandel reports each read
  and never edits it.
- A step that fails its bars goes back down one step at once.
- Size never rises because of profit and never after a loss. It never goes above 10 shares until the paper arm's
  250-session return criterion (T-559) has passed.
- The whole ramp passes if every step passes and the mean fill gap at 10 shares is within 0.5 bp of the gap at 1 share.
  That is an execution result. It says nothing about return.
- The halt is `MANDEL_LIVE_MAX_LOSS_USD` in the same env file (default 40). The user sets it to the step's figure in
  the same edit as the size; a larger halt than the table is outside this registration.
