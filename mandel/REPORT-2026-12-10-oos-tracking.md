# Out-of-sample tracking of the supported rules, as of 2026-12-10

Data through 2026-12-09. Built by `python -m mandel oos-track` (mandel/experiments/oos_tracking.py); the numbers are in `mandel/state/tracker/oos_tracking.json`.

**This is tracking, not a test.** Each row takes a rule the registry already holds as supported, keeps its registered window fixed, and describes what the rule's own statistic did on the observations since. No verdict moves, no row is a pass or a fail, and a forward window of 30 to 50 sessions cannot confirm or refute any of these rules. Every row carries its n.

How to read a row: *in-sample* is the registered window (the tracker reproduces the recorded run's n and mean where one is recorded); *since* is every observation decided on or after the window's last day and completed after it. `z` is (since-mean - in-sample mean) / (in-sample sd / sqrt(k)), k the number of distinct (non-overlapping) holds since: a rough gauge of whether the days since sit inside what history says to expect. Returns are fat-tailed, so |z| near 2 is not a 5% event. The table notes read the row's n; what moves a row (the window-end day, the capture's last session, another reading of the signal or the print) is in the lines under each table and in section 5, and in each row's full `note` in the JSON.

## 1. The real-money candidate: the calendar sleeve's rules

| rule | window end | unit | in-sample n | in-sample mean | since: n | since: mean | since: sum | hit | z | note |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| T-549/QQQ | 2026-09-30 | bp per night | 6932 | +3.58 | 49 | -2.61 | -128.1 | 49% | -0.5 | n = 49: describes the days since, cannot confirm or refute |
| T-549/IWM | 2026-09-30 | bp per night | 6624 | +3.36 | 49 | +6.04 | +296.0 | 55% | +0.2 | n = 49: describes the days since, cannot confirm or refute |
| T-332 | 2026-09-30 | bp per trade | 1310 | +13.93 | 8 | +42.31 | +338.5 | 75% | +0.6 | too few to read (n = 8) |
| T-59 | 2026-10-13 | bp per turn-of-month day | 2831 | +8.99 | 14 | +18.24 | +255.3 | 57% | +0.3 | too few to read (n = 14) |
| T-345/entry-close | 2026-09-30 | bp per signal month (2-session return) | 128 | -16.28 | 0 | n/a | n/a | n/a | n/a | the rule has not fired since (n = 0; 2 comparison observations) |
| T-345/prev-close | 2026-09-30 | bp per signal month (2-session return) | 128 | -17.49 | 0 | n/a | n/a | n/a | n/a | the rule has not fired since (n = 0; 2 comparison observations) |
| T-349 | 2026-10-13 | bp per pre-holiday session | 238 | +16.20 | 1 | +64.76 | +64.8 | 100% | +0.4 | too few to read (n = 1) |
| T-574/FRED | 2026-09-30 | bp per month-end day | 441 | +12.05 | 2 | +21.48 | +43.0 | 100% | +0.3 | too few to read (n = 2) |
| T-574/IEF (proxy) | 2026-09-30 | bp per month-end session | 291 | +10.95 | 2 | +26.31 | +52.6 | 50% | +0.6 | too few to read (n = 2) |
| T-574/TLT (proxy) | 2026-09-30 | bp per month-end session | 291 | +17.89 | 2 | +36.24 | +72.5 | 100% | +0.3 | too few to read (n = 2) |

- T-332: registered difference (rule minus comparison days) in sample +12.03, since +53.76 (8 rule vs 49 comparison observations; z of the difference +0.8). The comparison days averaged +3.90 in sample and -9.45 since.
- T-59: registered difference (rule minus comparison days) in sample +6.32, since +53.58 (14 rule vs 26 comparison observations; z of the difference +1.2). The comparison days averaged +2.67 in sample and -35.34 since: most of the since-difference is the comparison days, not the rule's own days.
- T-345/entry-close: registered difference (rule minus comparison days) in sample -45.59, since n/a (0 rule vs 2 comparison observations; z of the difference n/a). The comparison days averaged +29.31 in sample and +5.75 since.
- T-345/prev-close: registered difference (rule minus comparison days) in sample -47.76, since n/a (0 rule vs 2 comparison observations; z of the difference n/a). The comparison days averaged +30.27 in sample and +5.75 since.
- T-349: registered difference (rule minus comparison days) in sample +12.28, since +69.18 (1 rule vs 39 comparison observations; z of the difference +0.5). The comparison days averaged +3.92 in sample and -4.42 since.
- T-574/FRED: registered difference (rule minus comparison days) in sample +10.74, since +15.50 (2 rule vs 44 comparison observations; z of the difference +0.1). The comparison days averaged +1.32 in sample and +5.98 since.
- T-574/IEF: registered difference (rule minus comparison days) in sample +10.03, since +21.29 (2 rule vs 47 comparison observations; z of the difference +0.4). The comparison days averaged +0.93 in sample and +5.02 since.
- T-574/TLT: registered difference (rule minus comparison days) in sample +17.01, since +26.94 (2 rule vs 47 comparison observations; z of the difference +0.2). The comparison days averaged +0.88 in sample and +9.30 since.

Two rows read another way (sensitivities, not replacements):

- T-549/QQQ on the first hourly bar's open instead of Yahoo's daily open: n 49, mean -3.26, sum -159.7 (the row: mean -2.61, sum -128.1). The two opens differ most on 2026-11-05: 683.12 daily against 681.26 hourly (+27.4 bp). The registered construction names the daily open; the row follows it.
- T-549/IWM on the first hourly bar's open instead of Yahoo's daily open: n 49, mean +6.21, sum +304.3 (the row: mean +6.04, sum +296.0). The two opens differ most on 2026-10-30: 281.97 daily against 282.22 hourly (-8.9 bp). The registered construction names the daily open; the row follows it.
- T-332 with IBS read at decision time (hourly bars completed by 15:30 ET, entry still at the official close): n 9, mean +1.61, sum +14.5, difference vs comparison days +13.06 (the row: n 8, mean +42.31, difference +53.76). It keeps 6 of the row's 8 trades, drops 2026-10-19 (+31.5 bp; IBS 0.49 at 15:30, 0.14 at the close), 2026-11-06 (+234.6 bp; IBS 0.44 at 15:30, 0.09 at the close) and adds 2026-10-12 (-3.2 bp; IBS 0.12 at 15:30, 0.45 at the close), 2026-12-04 (-97.3 bp; IBS 0.07 at 15:30, 0.23 at the close), 2026-12-07 (+42.7 bp; IBS 0.14 at 15:30, 0.33 at the close). The row is the registered entry-close reading, which reads the close it trades at: the dropped trades did not exist when an order had to be placed.

### The sleeve as the paper runner trades it, replayed

Unit: dollars per $1,000 of calendar-sleeve capital (slots {'overnight': 0.4, 'ibs': 0.3, 'tom': 0.3}), fixed capital, fractional shares. Costs: 1 bp a side; the SPY leg's orders netted across ibs and tom as the runner nets its SPYM target; each round trip booked whole on the session of its outcome. Prices: SPY and QQQ official daily opens and closes for SPYM and QQQM; SPY/TLT adjclose for the month-to-date gap.

The runner decides at 15:45 ET, so the IBS slot is replayed on every reading of the signal the records allow. The first line of each period is the one that uses nothing the decision could not have seen.

| period | IBS reading | sessions | overnight (40%) | ibs (30%) | tom (30%) | total | of which T-345 skip | nights | ibs holds | tom days | days skipped |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| runner recorded (2026-10-20..2026-11-16) | decision time (hourly bars to 15:30 ET) | 20 | -12.00 | +1.71 | +0.61 | -9.68 | +0.00 | 19 | 2 | 7 | 0 |
| runner recorded (2026-10-20..2026-11-16) | the runner's journalled decisions | 20 | -12.00 | +0.09 | +0.61 | -11.31 | +0.00 | 19 | 3 | 7 | 0 |
| runner recorded (2026-10-20..2026-11-16) | official close (registered T-332 reading; look-ahead for the runner) | 20 | -12.00 | +8.81 | +0.61 | -2.58 | +0.00 | 19 | 3 | 7 | 0 |
| outage, replay only (after 2026-11-16) | decision time (hourly bars to 15:30 ET) | 16 | +12.39 | -1.51 | +6.96 | +17.84 | +0.00 | 16 | 5 | 7 | 0 |
| outage, replay only (after 2026-11-16) | official close (registered T-332 reading; look-ahead for the runner) | 16 | +12.39 | +0.07 | +6.96 | +19.42 | +0.00 | 16 | 3 | 7 | 0 |

The readings: *decision time (hourly bars to 15:30 ET)*: IBS read from the hourly SPY bars completed by 15:30 ET (12:30 on an early close): nothing the runner's 15:45 decision could not have seen; a session without those bars has no IBS reading and stays flat. *the runner's journalled decisions*: the runner's own journalled IBS decisions (15:45 snapshot of SPYM; a rejected order counts as no position), priced on official SPY closes: its decisions, not its fills. *official close (registered T-332 reading; look-ahead for the runner)*: IBS read from the official close the position is bought at (T-332's registered entry-close reading): a signal the runner cannot act on, shown for comparison.

- runner recorded: reading IBS on the official close instead of at decision time changes the ibs slot by +7.10 (+8.81 against +1.71; holds on 2026-11-03, 2026-11-06, 2026-11-09 against 2026-11-03, 2026-11-06); on the runner's own decisions the slot is +0.09 (holds on 2026-10-23, 2026-11-03, 2026-11-06) and the period total -11.31, against -2.58 on the official-close reading.
- outage: reading IBS on the official close instead of at decision time changes the ibs slot by +1.58 (+0.07 against -1.51; holds on 2026-11-17, 2026-11-20, 2026-11-23 against 2026-11-17, 2026-11-20, 2026-11-23, 2026-12-07, 2026-12-08).

The two periods are not summed anywhere: neither is the forward record. The forward record is the runner's own journal, which ends on 2026-11-16; the second period is what the rules would have done on official prints while the box was silent. No decision is taken at the 2026-12-09 close (its outcome is not in the data); every round trip shown is complete. Each round trip is booked whole on the session of its outcome, so neither period carries a cost whose profit is in the other.

- runner recorded (decision time reading): the largest single session is 2026-10-30 at -15.54 (overnight -10.22, ibs +0.00, tom -5.32) against a period total of -9.68 over 20 sessions.
- outage, replay only (decision time reading): the largest single session is 2026-11-23 at +45.29 (overnight +31.17, ibs +14.13, tom +0.00) against a period total of +17.84 over 16 sessions.
- overnight slot on the first hourly QQQ bar's open instead of Yahoo's daily open: runner recorded -13.30 against -12.00; outage replay only +12.41 against +12.39. The opens differ most on 2026-11-05 (683.12 daily, 681.26 hourly, +27.4 bp). The registered construction names the daily open.

Replay (decision time reading) against the journal on the 20 sessions both cover (2026-10-20..2026-11-16): the turn-of-month rule decided differently on 0 (none), the IBS rule on 3:
- 2026-10-20: runner IBS 0.007 on SPLG (hold), replay IBS 0.483 (flat): the runner read a snapshot of SPLG and the broker rejected its SPLG order, so no position was opened: a stale-ticker read, not a difference in reading time.
- 2026-10-21: runner IBS 0.007 on SPLG (hold), replay IBS 0.800 (flat): the runner read the same SPLG snapshot as the session before and the broker rejected its SPLG order, so no position was opened: a stale-ticker read, not a difference in reading time.
- 2026-10-22: runner IBS 0.100 on SPYM (hold), replay IBS 0.300 (flat): the runner's 15:45 SPYM snapshot against the replay's hourly SPY bars to 15:30 ET.

Replay (official close reading) against the journal on the 20 sessions both cover (2026-10-20..2026-11-16): the turn-of-month rule decided differently on 0 (none), the IBS rule on 4:
- 2026-10-20: runner IBS 0.007 on SPLG (hold), replay IBS 0.597 (flat): the runner read a snapshot of SPLG and the broker rejected its SPLG order, so no position was opened: a stale-ticker read, not a difference in reading time.
- 2026-10-21: runner IBS 0.007 on SPLG (hold), replay IBS 0.776 (flat): the runner read the same SPLG snapshot as the session before and the broker rejected its SPLG order, so no position was opened: a stale-ticker read, not a difference in reading time.
- 2026-10-22: runner IBS 0.100 on SPYM (hold), replay IBS 0.427 (flat): the runner's 15:45 SPYM snapshot against the replay's official SPY close.
- 2026-11-06: runner IBS 0.310 on SPYM (flat), replay IBS 0.093 (hold): the runner's 15:45 SPYM snapshot against the replay's official SPY close.

The journal's last close decision (2026-11-16) set targets {'QQQM': 1200.0, 'SPYM': 900.0} and its last row is stamped 2026-11-16T21:20:07.763604+00:00: it holds no exit for those positions. The replay sells them at the next open and close; whatever the paper account did with them during the outage is not in any record here.

Where each row's inputs end (the last completed bar or print its series reads): 2026-12-08: T-574/FRED, T-48, T-49, T-246, T-53, T-534, T-535, T-436, T-515, T-320, T-175; 2026-12-09: T-549/QQQ, T-549/IWM, T-332, T-59, T-345/entry-close, T-345/prev-close, T-349, T-574/IEF, T-574/TLT, T-50, T-63, T-64, T-540, T-244, T-271, T-512.

A daily series that should have a bar every calendar day has none for 2026-12-09 (T-49, T-246, T-436, T-515, T-320, T-175): those rows stop at the last bar before it, and no window is scored across the gap.

## 2. Variance-premium family

These rules enter every day and hold 21 sessions or 30 days, so the entries since the window share most of their returns. No sum is shown (it would count one day's move in every window that holds it and is not a P&L), and z is on the distinct holds.

| rule | window end | unit | in-sample n | in-sample mean | since: daily entries | since: distinct holds | since: mean | hit | z (distinct holds) | z if the entries were independent (they are not) | note |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| T-48 | 2026-10-13 | vol pts^2 (annualised variance x 1e4) per daily entry | 8460 | +97.29 | 19 | 1 | -371.24 | 5% | -0.9 | -3.8 | too few to read (n = 19 overlapping entries = 1 distinct hold) |
| T-50 | 2026-10-13 | vol pts^2 (annualised variance x 1e4) per daily entry | 4268 | +62.28 | 20 | 1 | -396.46 | 0% | -1.7 | -7.7 | too few to read (n = 20 overlapping entries = 1 distinct hold) |
| T-63 | 2026-10-13 | vol pts^2 (annualised variance x 1e4) per daily entry | 4268 | +398.66 | 20 | 1 | +826.92 | 95% | +0.2 | +0.7 | too few to read (n = 20 overlapping entries = 1 distinct hold) |
| T-64 | 2026-10-13 | vol pts^2 (annualised variance x 1e4) per daily entry | 5698 | +31.57 | 20 | 1 | +70.06 | 95% | +0.2 | +0.8 | too few to read (n = 20 overlapping entries = 1 distinct hold) |
| T-49 | 2026-10-14 | vol pts^2 (annualised variance x 1e4) per daily entry | 2001 | +939.59 | 26 | 1 | -1704.28 | 0% | -1.1 | -5.8 | too few to read (n = 26 overlapping entries = 1 distinct hold) |
| T-246 | 2026-10-14 | vol pts^2 (annualised variance x 1e4) per daily entry | 2001 | +939.59 | 26 | 1 | -1704.28 | 0% | -1.1 | -5.8 | too few to read (n = 26 overlapping entries = 1 distinct hold) |
| T-540 | 2026-10-13 | %^2 per month, per daily entry | 8460 | +8.12 | 20 | 1 | -30.40 | 5% | -0.9 | -3.8 | too few to read (n = 20 overlapping entries = 1 distinct hold) |
| T-53 | 2026-10-14 | VIX points over 21 sessions, per backwardation day | 324 | -6.09 | 2 | 1 | -4.37 | 100% | +0.2 | +0.2 | too few to read (n = 2 overlapping entries = 1 distinct hold) |
| T-534 | 2026-10-14 | VIX points per contango day | 2728 | +1.89 | 7 | 1 | -3.97 | 14% | -1.3 | -3.4 | too few to read (n = 7 overlapping entries = 1 distinct hold) |
| T-535 | 2026-10-14 | VIX points per spike event | 23 | +1.03 | 0 | 0 | n/a | n/a | n/a | n/a | the rule has not fired since (n = 0) |

- T-53: registered difference (rule minus comparison days) in sample -6.54, since -9.82 (2 rule vs 16 comparison observations; z of the difference -0.3). The comparison days averaged +0.45 in sample and +5.46 since: most of the since-difference is the comparison days, not the rule's own days.
- T-48: the 19 entries (decided 2026-10-13..2026-11-06) range from -685.8 (decided 2026-10-28) to +91.0 (decided 2026-11-05). They share one stretch of returns, so the mean is one episode seen from each entry day and no single entry is 'the' hold. 21 later entries (2026-11-09..2026-12-08) are not scored because their windows are still open; for 6 of them (2026-11-09..2026-11-16) the variance realised so far already exceeds the implied variance, so they will be negative when they complete and the row will move that way. 1 entry (decided 2026-11-09, -241.9) has a complete price window and is still not scored: the registered harness joins on days that have both an index print and a price bar; the index file ends 2026-12-08 and the prices 2026-12-09, so the join cannot see the last price bar. T-540 runs on the price series' own calendar and scores it: that is the whole difference between T-48's n = 19 and T-540's n = 20.
- T-50: the 20 entries (decided 2026-10-13..2026-11-09) range from -675.4 (decided 2026-10-28) to -222.9 (decided 2026-10-13). They share one stretch of returns, so the mean is one episode seen from each entry day and no single entry is 'the' hold. 21 later entries (2026-11-10..2026-12-09) are not scored because their windows are still open; for 6 of them (2026-11-10..2026-11-17) the variance realised so far already exceeds the implied variance, so they will be negative when they complete and the row will move that way.
- T-63: the 20 entries (decided 2026-10-13..2026-11-09) range from -38.6 (decided 2026-10-14) to +2062.1 (decided 2026-11-05). They share one stretch of returns, so the mean is one episode seen from each entry day and no single entry is 'the' hold. 21 later entries (2026-11-10..2026-12-09) are not scored because their windows are still open; for none of them does the variance realised so far exceed the implied variance yet.
- T-64: the 20 entries (decided 2026-10-13..2026-11-09) range from -1.8 (decided 2026-11-09) to +134.4 (decided 2026-10-22). They share one stretch of returns, so the mean is one episode seen from each entry day and no single entry is 'the' hold. 21 later entries (2026-11-10..2026-12-09) are not scored because their windows are still open; for none of them does the variance realised so far exceed the implied variance yet.
- T-49: the 26 entries (decided 2026-10-14..2026-11-08) range from -5442.3 (decided 2026-11-06) to -74.2 (decided 2026-10-14). They share one stretch of returns, so the mean is one episode seen from each entry day and no single entry is 'the' hold. 30 later entries (2026-11-09..2026-12-08) are not scored because their windows are still open; for 24 of them (2026-11-09..2026-12-02) the variance realised so far already exceeds the implied variance, so they will be negative when they complete and the row will move that way.
- T-246: the same 26 entries as T-49 (one series under two theory ids, never a second observation).
- T-540: the 20 entries (decided 2026-10-13..2026-11-09) range from -57.1 (decided 2026-10-28) to +7.6 (decided 2026-11-05). They share one stretch of returns, so the mean is one episode seen from each entry day and no single entry is 'the' hold. 20 later entries (2026-11-10..2026-12-08) are not scored because their windows are still open; for 5 of them (2026-11-10..2026-11-16) the variance realised so far already exceeds the implied variance, so they will be negative when they complete and the row will move that way.
- T-53: the 2 entries (decided 2026-11-05..2026-11-06) range from -4.9 (decided 2026-11-05) to -3.8 (decided 2026-11-06). They share one stretch of returns, so the mean is one episode seen from each entry day and no single entry is 'the' hold.
- T-534: the 7 entries (decided 2026-10-14..2026-11-04) range from -9.5 (decided 2026-10-21) to +0.2 (decided 2026-10-14). They share one stretch of returns, so the mean is one episode seen from each entry day and no single entry is 'the' hold.

## 3. Crypto calendar

| rule | window end | unit | in-sample n | in-sample mean | since: n | since: mean | since: sum | hit | z | note |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| T-436 | 2026-10-14 | bp per Monday | 630 | +49.09 | 8 | -6.81 | -54.5 | 38% | -0.4 | too few to read (n = 8) |
| T-515 | 2026-10-15 | %^2 per weekend day (squared daily log return x 1e4) | 1021 | +6.96 | 16 | +8.92 | +142.8 | n/a | +0.4 | too few to read (n = 16) |
| T-320 | 2026-10-14 | bp per signal day, net of 60 bp | 492 | -32.19 | 11 | -247.81 | -2725.9 | 73% | -1.7 | too few to read (n = 11) |

- T-436: registered difference (rule minus comparison days) in sample +36.53, since +101.00 (8 rule vs 47 comparison observations; z of the difference +0.5). The comparison days averaged +12.56 in sample and -107.81 since: most of the since-difference is the comparison days, not the rule's own days.
- T-515: registered ratio in sample 0.470, since 0.642 (16 weekend days over 38 weekdays).
- T-320: registered difference (rule minus comparison days) in sample -51.14, since -154.68 (11 rule vs 55 comparison observations; z of the difference -0.8). The comparison days averaged +18.95 in sample and -93.12 since.

## 4. Other supported rules on the same inputs

| rule | window end | unit | in-sample n | in-sample mean | since: daily entries | since: distinct holds | since: mean | hit | z (distinct holds) | z if the entries were independent (they are not) | note |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| T-175 | 2026-10-14 | vol points per daily entry | 2001 | +8.40 | 26 | 1 | -16.17 | 0% | -1.5 | -7.4 | too few to read (n = 26 overlapping entries = 1 distinct hold) |
| T-244 | 2026-10-13 | vol pts^2 (annualised variance x 1e4) per daily entry | 4268 | +62.28 | 20 | 1 | -396.46 | 0% | -1.7 | -7.7 | too few to read (n = 20 overlapping entries = 1 distinct hold) |
| T-271 | 2026-10-13 | vol pts^2 (annualised variance x 1e4) per daily entry | 4259 | +61.90 | 20 | 1 | -396.46 | 0% | -1.7 | -7.6 | too few to read (n = 20 overlapping entries = 1 distinct hold) |
| T-512 | 2026-10-13 | vol pts^2 (annualised variance x 1e4) per daily entry | 4259 | +397.76 | 20 | 1 | +826.92 | 95% | +0.2 | +0.7 | too few to read (n = 20 overlapping entries = 1 distinct hold) |

- T-175: the 26 entries (decided 2026-10-14..2026-11-08) range from -44.2 (decided 2026-11-06) to -0.9 (decided 2026-10-14). They share one stretch of returns, so the mean is one episode seen from each entry day and no single entry is 'the' hold. 30 later entries (2026-11-09..2026-12-08) are not scored because their windows are still open; for 24 of them (2026-11-09..2026-12-02) the variance realised so far already exceeds the implied variance, so they will be negative when they complete and the row will move that way.
- T-244: the same 20 entries as T-50 (one series under two theory ids, never a second observation).
- T-271: the same 20 entries as T-50 (one series under two theory ids, never a second observation).
- T-512: the same 20 entries as T-63 (one series under two theory ids, never a second observation).

## 5. How much each row rests on two choices

Each row counts an observation decided at the window-end close as out of sample when its outcome is after the window (no return in it was in the scored sample), and reads the capture's last closed session. Both are choices. The table gives every row that either choice moves; rows not listed are the same all three ways.

| rule | as shown | without observations decided on the window-end day | without the capture's last session (harness loaders) |
|---|---|---|---|
| T-549/QQQ | n 49, mean -2.61 | n 48, mean -3.40 | n 48, mean -1.63 |
| T-549/IWM | n 49, mean +6.04 | n 48, mean +6.61 | n 48, mean +6.18 |
| T-332 | n 8, mean +42.31, diff +53.76 | n 7, mean +46.09, diff +58.11 | n 8, mean +42.31, diff +54.07 |
| T-59 | n 14, mean +18.24, diff +53.58 | n 14, mean +18.24, diff +50.67 | n 14, mean +18.24, diff +55.21 |
| T-349 | n 1, mean +64.76, diff +69.18 | n 1, mean +64.76, diff +64.23 | n 1, mean +64.76, diff +71.19 |
| T-574/FRED | n 2, mean +21.48, diff +15.50 | n 2, mean +21.48, diff +16.30 | same |
| T-574/IEF (proxy) | n 2, mean +26.31, diff +21.29 | n 2, mean +26.31, diff +21.90 | n 2, mean +26.31, diff +22.11 |
| T-574/TLT (proxy) | n 2, mean +36.24, diff +26.94 | n 2, mean +36.24, diff +27.42 | n 2, mean +36.24, diff +28.60 |
| T-48 | n 19, mean -371.24 | n 18, mean -378.29 | same |
| T-50 | n 20, mean -396.46 | n 19, mean -405.59 | n 19, mean -399.89 |
| T-63 | n 20, mean +826.92 | n 19, mean +865.30 | n 19, mean +772.13 |
| T-64 | n 20, mean +70.06 | n 19, mean +69.98 | n 19, mean +73.85 |
| T-49 | n 26, mean -1704.28 | n 25, mean -1769.49 | same |
| T-246 | n 26, mean -1704.28 | n 25, mean -1769.49 | same |
| T-540 | n 20, mean -30.40 | n 19, mean -30.93 | n 19, mean -30.94 |
| T-53 | n 2, mean -4.37, diff -9.82 | n 2, mean -4.37, diff -10.06 | same |
| T-534 | n 7, mean -3.97 | n 6, mean -4.66 | same |
| T-436 | n 8, mean -6.81, diff +101.00 | n 8, mean -6.81, diff +104.89 | same |
| T-515 | n 16, mean +8.92, ratio 0.642 | n 16, mean +8.92, ratio 0.626 | same |
| T-320 | n 11, mean -247.81, diff -154.68 | n 11, mean -247.81, diff -151.64 | same |
| T-175 | n 26, mean -16.17 | n 25, mean -16.78 | same |
| T-244 | n 20, mean -396.46 | n 19, mean -405.59 | n 19, mean -399.89 |
| T-271 | n 20, mean -396.46 | n 19, mean -405.59 | n 19, mean -399.89 |
| T-512 | n 20, mean +826.92 | n 19, mean +865.30 | n 19, mean +772.13 |

For T-48, T-50, T-63, T-64, T-49 the recorded run's data ran one day past its last scored window. Entries decided strictly after that day: T-48 n 17, mean -389.95; T-50 n 18, mean -413.52; T-63 n 18, mean +915.51; T-64 n 18, mean +70.49; T-49 n 24, mean -1819.51.

No row's since-mean changes sign under any of these readings.

The capture's last session (2026-12-09) is kept because the session had closed when the bundles were captured; the harness loaders would not read it yet. What the archive shows about those bars, and what it does not:

| symbol | volume rounded to 100 (share of the 40 bars before it that are) | daily open vs first hourly bar's open | daily close = Yahoo's 16:00 ET close print | daily close vs last hourly bar's close |
|---|---|---:|---|---:|
| SPY | no (100%) | -14.2 bp | yes | +1.7 bp |
| QQQ | no (100%) | +0.0 bp | yes | -1.8 bp |
| IWM | no (100%) | +0.0 bp | yes | -0.4 bp |
| TLT | no (100%) | +0.0 bp | yes | +0.6 bp |
| IEF | no (100%) | no hourly bundle | n/a | n/a |
| GLD | no (100%) | +0.1 bp | yes | -1.7 bp |
| USO | no (100%) | no hourly bundle | n/a | n/a |

The 40 bars before it in each history all have volumes rounded to 100 shares and the last session's is not (SPY, QQQ, IWM, TLT, IEF, GLD, USO): it is Yahoo's same-evening print, which is revised overnight, and not a settled bar. The close print is Yahoo's own, from the same feed on the same evening, so its agreement shows the daily close is the 16:00 ET print and not a mid-session price; it does not show the print is final. The last hourly bar's close is not the auction print on any day, so that column is no check at all and is shown only to say so. Only the overnight rows read an open, and they read QQQ's and IWM's; every other row that touches the last session reads its close.

## 6. Does each tracker reproduce its registered run in sample?

24 of 25 trackers with a recorded run reproduce its in-sample n and statistic within rounding. The exceptions:
- T-59 (X-371f3448): is_n: tracker 2831 vs recorded 2835; base_n: tracker 5652 vs recorded 5648. The recorded run counted bars inside each month of its data, so it flagged 2026-10-08..10-13 (the last four bars it had) as month-end days; the tracker flags by the NYSE rule calendar, and those four sessions are ordinary days here.

Windows not of the registered length (a missing bar or print inside the window): in sample, kept because the registered harness scored them: T-48 63, T-50 84, T-63 84, T-64 180, T-244 84, T-271 84, T-512 84. None out of sample, so nothing was skipped.

Where a tracker reads something its registered harness did not, or makes a choice the registry does not settle:

- Loader. Every tracker reads through CompletedView, which keeps the capture's last closed session (2026-12-09 for the Yahoo ETF histories). The harness loaders drop it (the archive stamps a daily bar available 24 hours after it opens). In sample the two readings are identical; out of sample they differ by that one session, and section 5 gives every row both ways. The kept bar is Yahoo's same-evening print, not a settled bar.
- Window ends. Where the claim names no end date (T-59, T-349, T-48/49/50/63/64, T-246, T-540, T-53, T-534, T-535, T-436, T-515, T-320 and the rows of group 4) the window end is the last outcome day the recorded run scored, read off its n and reason text, because the run did not store its last day. For T-48/49/50/63/64 that run's data ran one day past it (its loader applied no availability filter and its loop stops one entry short): the entry decided on the window-end day is counted out of sample because no scored window held any of its returns, and section 5 shows each row without it. T-515's recorded run read a 2026-10-15 bar that was still open; that day is kept in sample.
- Open claim windows. For T-345, T-349, T-436, T-515, T-320 and T-540 the claim's own window ('2002-2026', '2014-2026', ...) has not closed: the observations since are after the recorded run, not after the claim's window. Treating them as out of sample is this module's reading, not the registry's.
- Costs. T-549 and T-345 are net as their claims state. T-332's row is net of the claim's 2 bp round trip while its registered statistic is the gross conditional-minus-unconditional difference (shown beside it). T-59, T-349 and T-574 are gross, as their claims are; T-320 is net of its 0.6% round trip.
- Variance rows. The tracker keeps the last completed window; the loop of the T-48/49/50/63/64 harness stops one entry earlier (n = len(r) - window). T-48/49/50/63/64 join on days that have both an index print and a price bar, as their harness does, so an entry whose outcome day has no index print yet is not scored even when its price window is complete; T-540 runs on SPY's own calendar and scores it. A window whose rows do not span the registered 21 sessions or 30 calendar days is kept in sample (the harness scored it) and skipped, by name, out of sample. The join is on the calendar date, as in the harness: the implied reading is Cboe's 16:15 ET print and the first return starts from the 16:00 ET close. Only completed windows are scored; the entries still open are counted beside each row, with how many of them are already sure to end below zero.
- z. The gauge uses the number of distinct (non-overlapping) holds, not the number of daily entries; the registered harnesses handle the overlap with block bootstraps instead. No sum is shown for overlapping entries.
- T-574/IEF and T-574/TLT are the traded form from the 2026-10-20 refutation note, not a registered statistic; their in-sample differences (+10.0 and +17.0 bp) match the note's figures, but the note's window is not recorded.
- T-320. Out of sample the comparison is the unconditional next-day mean of the days since; the harness subtracts its full-sample mean.
- Sleeve replay. (a) The IBS signal is replayed on three readings (decision time, the journal's decisions, the official close); only the last reads the close it trades at, and whatever the reading the positions are priced at official closes, not at the runner's 15:44 fills. (b) The SPY leg's cost is one side on the netted ibs + tom target, shared between the two rules in proportion to each one's own change: the netting is the runner's, the sharing is this module's choice. A round trip's entry side is booked with its outcome, so each period holds complete round trips. (c) Fixed $1,000 and fractional shares; the runner trades whole shares on $3,000. (d) The month-to-date gap uses Yahoo adjclose; the runner reads Alpaca's adjusted daily bars. (e) The sleeve re-reads the gap at every close, so it can skip return day -1 without day -2, where T-345 reads one signal for both days. (f) Sessions come from the NYSE rule calendar, the runner's from Alpaca's; they agree with the bars on every replayed day.

## 7. What these numbers can and cannot say

- What the rows show, plainly: of the 23 rows with an observation since, the since-statistic (the registered difference where there is one, otherwise the mean) is on the side the claim expects in 13 and on the other side in 10 (T-549/QQQ, T-48, T-50, T-49, T-246, T-540, T-534, T-175, T-244, T-271). That is a count of draws, most of them a single hold or a handful of days and several of them the same series, not a score. Only 2 rows have 20 or more distinct observations (T-549/QQQ, T-549/IWM), and there the largest |z| is 0.5.
- They can say whether a rule's recent observations look like draws from its own history. They cannot say a rule still works or has stopped: for the one-day rules the standard error of the mean over these weeks is several times the effect (the QQQ overnight rule's in-sample mean is +3.6 bp a night against a nightly sd of 90 bp, so the standard error of a 49-night mean is about 13 bp).
- 25 of 27 rows are marked 'too few to read' or have not fired: fewer than 20 observations, or fewer than 20 distinct holds. The 13 rows whose entries overlap hold 2 to 26 daily entries each, which is 1 distinct hold each: one episode each, whatever the entry count.
- The out-of-sample observations of different rows are not independent of each other: the same October-December sessions sit behind every equity row, and one volatility episode moves every variance row together. Several rows are the same series under more than one theory id (T-49 / T-246 / T-175; T-50 / T-244 / T-271; T-63 / T-512; T-48 / T-540).
- A mean far from its history over a handful of holds is what a fat-tailed premium looks like when a tail arrives; it is the risk the premium is paid for and not, by itself, evidence that the premium has gone.
- The sleeve replay is a replay on official prints at an assumed 1 bp a side. It is not the paper account's P&L and not the forward test T-559, whose record is the journal.

## 8. Supported theories not tracked

| theories | reason |
|---|---|
| T-06, T-07, T-10, T-36 | Polymarket price histories were not refreshed (captured 2026-10-14/15): no new observation |
| T-11 | engine control on Polymarket histories, which were not refreshed: no new observation |
| T-113, T-114, T-115, T-116, T-123, T-126, T-130, T-131, T-135, T-152, T-216, T-224, T-255, T-279, T-516, T-517 | model-priced option structure (Black-Scholes at an index IV or a fixed smile): its P&L is a model output, not an observed price; tracked by the option-chain captures instead |
| T-148 | 63-session forward window (VIX/VIX3M forward variance vs SPY days 21..63): no entry after the recorded data's end has a completed window before 2027-01 |
| T-168 | cboe-CLLZ-history was not refreshed (captured 2026-10-15): no new observation; the statistic is a monthly Sharpe-ratio difference |
| T-170 | PUT and BXM were refreshed, but the statistic is a monthly Sharpe-ratio difference over 236 months: two more month-ends are not a per-observation mean |
| T-228 | SKEW-implied tail probability vs realised frequency: needs the harness's carried-print alignment on ^GSPC and a binary 21-session outcome; under one distinct hold since the run; not built in this pass |
| T-234 | monthly win rate of VIX^2 over the next 21 sessions' ^GSPC variance: two new monthly entries (2026-10, 2026-11); the same premium is tracked daily in T-48 and T-540 |
| T-357 | annual effect (presidential-cycle year 3): no new complete year |
| T-366 | coinbase-daily-CBETH-ETH was not refreshed (captured 2026-10-15): no new observation |
| T-510 | 63-session forward window (as T-148): no completed out-of-sample observation before 2027-01 |
| T-514 | the statistic is an OLS slope of 20-day forward changes on a z-score, not a per-observation mean; not built in this pass |
| T-548 | seasonal effect over Nov-Apr vs May-Oct on 21 country ETFs: the season year is incomplete until April |
| T-552 | Coinbase/Kraken 1-minute sets and daily-history-BTC-F were not refreshed: no new contract-month |
| T-555 | GC=F was refreshed, but the statistic needs the roll mask and DTB3 accrual around the December roll, where Yahoo's continuous series jumps: not unambiguous on a few weeks; not built in this pass |
| T-556 | coinbase-daily-DOGE-USD / SHIB-USD were not refreshed (captured 2026-10-15): no new trade |
| T-569 | engine meta-theory (MSM vs HMM variance forecast) |
| T-570 | IBS reversal conditioned on a DFA Hurst regime (a model-dependent split); the unconditional rule is tracked as T-332; not built in this pass |
| T-572 | engine meta-theory (HMM refit cadence) |
| T-579 | ML program meta-theory (feature IC scan) |

## 9. The rules behind the rows

- **T-549/QQQ**: Hold QQQ from each close to the next open (ex-date dividend added back), every session. Cost: 1 bp per side (2 bp a night), as the claim states.
- **T-549/IWM**: Hold IWM from each close to the next open (ex-date dividend added back), every session. Cost: 1 bp per side (2 bp a night), as the claim states.
- **T-332**: Buy SPY at a close whose internal bar strength (close - low) / (high - low) is below 0.2; sell at the next close. Cost: 2 bp per round trip (the claim's one round-trip spread, 1 bp a side).
- **T-59**: Hold SPY over the last four and first three sessions of each month (return days -4..+3); compare with the other days. Cost: none (the claim tests a timing effect, gross).
- **T-345/entry-close**: In months where SPY beat TLT month to date by more than 2 pp, signal read at the T-3 close (as worded): SPY's return over the last two sessions (the days the sleeve skips). Cost: 2 bp per leg, 4 bp a signal month, charged against the claimed negative gap.
- **T-345/prev-close**: In months where SPY beat TLT month to date by more than 2 pp, signal read at the previous close (the sleeve's): SPY's return over the last two sessions (the days the sleeve skips). Cost: 2 bp per leg, 4 bp a signal month, charged against the claimed negative gap.
- **T-349**: Hold IWM over the last session before each scheduled NYSE holiday; compare with all other sessions. Cost: none in the claim's statistic (the harness reports 2 bp a round trip beside it).
- **T-574/FRED**: Synthetic 10-year Treasury return (FRED DGS10: carry minus par-bond duration x yield change) on the last observation of each month; compare with the other days. Cost: none (a synthetic return; the claim ignores the futures/ETF bid-ask).
- **T-574/IEF**: Traded proxy: IEF's close-to-close total return on the last session of each month; compare with the other sessions. Cost: none (gross; 1-2 bp a round trip in the note).
- **T-574/TLT**: Traded proxy: TLT's close-to-close total return on the last session of each month; compare with the other sessions. Cost: none (gross; 1-2 bp a round trip in the note).
- **T-48**: VIX-implied variance at the close minus SPY's realised variance over the next 21 trading days (an entry every day). Cost: none (a model-free premium, not a trade).
- **T-50**: GVZ-implied variance at the close minus GLD's realised variance over the next 21 trading days (an entry every day). Cost: none (a model-free premium, not a trade).
- **T-63**: OVX-implied variance at the close minus USO's realised variance over the next 21 trading days (an entry every day). Cost: none (a model-free premium, not a trade).
- **T-64**: VXTLT-implied variance at the close minus TLT's realised variance over the next 21 trading days (an entry every day). Cost: none (a model-free premium, not a trade).
- **T-49**: Deribit DVOL-implied variance at the close minus BTC-USD's realised variance over the next 30 calendar days (an entry every day). Cost: none (a model-free premium, not a trade).
- **T-246**: (DVOL/100)^2 minus BTC's realised variance over the next 30 calendar days (cross_asset.iv_minus_rv, the daily all-phase series the verdict pooled). Cost: none (a model-free premium, not a trade).
- **T-540**: Short 30-day variance struck at VIX^2 at each close, settled on SPY's next 21 close-to-close log returns: (VIX^2 - RV) / 12. Cost: none (variance units, not a traded swap).
- **T-53**: After a close with VIX above VIX3M (backwardation): the change in VIX over the next 21 sessions; compare with closes in contango. Cost: none (an index statistic).
- **T-534**: On closes with VIX3M/VIX above 1.10: the convexity-adjusted forward F_adj minus spot VIX 21 sessions later (positive = VIX ended below the forward). Cost: none (an index statistic; VIX futures are not in the free set).
- **T-535**: After a close with VIX above 30 and above VIX3M (non-overlapping 21-session events): F_adj minus spot VIX 21 sessions later. Cost: none (an index statistic).
- **T-436**: BTC-USD's close-to-close return ending on Mondays (UTC); compare with the other six days. Cost: none in the pass (a 0.4% round trip is reported beside it and was expected to fail).
- **T-515**: BTC-USD's squared UTC daily log return on Saturdays and Sundays; the registered statistic is its mean over the Monday-Friday mean (claimed below 0.9). Cost: none (a variance ratio).
- **T-320**: BTC-USD's next-day return after a bottom-decile day (trailing 60-day decile), net of a 0.6% taker round trip; the claim is that its excess over the unconditional mean is NOT positive. Cost: 0.6% per round trip (one Coinbase taker round trip, as the claim states).
- **T-175**: Deribit BTC DVOL minus BTC's realised volatility over the next 30 calendar days (claimed above 5 vol points) (cross_asset.iv_minus_rv, the daily all-phase series the verdict pooled). Cost: none (a model-free premium, not a trade).
- **T-244**: (GVZ/100)^2 minus GLD's realised variance over the next 21 sessions, since 2009-09 (cross_asset.iv_minus_rv, the daily all-phase series the verdict pooled). Cost: none (a model-free premium, not a trade).
- **T-271**: (GVZ/100)^2 minus GLD's realised variance over the next 21 sessions, from 2009-10 (cross_asset.iv_minus_rv, the daily all-phase series the verdict pooled). Cost: none (a model-free premium, not a trade).
- **T-512**: (OVX/100)^2 minus USO's realised variance over the next 21 sessions, from 2009-10 (cross_asset.iv_minus_rv, the daily all-phase series the verdict pooled). Cost: none (a model-free premium, not a trade).

Each row's window basis and caveat are in the JSON (`window_basis`, `caveat`), with its first and last days, hit share, best and worst single observation, the alternative readings and the sleeve replay's day rows.
