# daytrader program 11: open exploration across US stocks, constraints relaxed (DT-13)

Written 2026-12-21, before the scan was run.

## Scope (the user, 2026-12-21)

"Look for new day trading strategies - ignore current rules and explore outside of current
constraints." Read as lifting the research constraints this child had set itself:
- **short selling is allowed** (a margin account), so both sides of every sort count;
- **the search is exploratory**: a wide scan, not one pre-argued hypothesis per program;
- holds from one session leg up to three sessions.
Not lifted, because they are not research rules: no keys, no real orders, no live switch, US-legal
venues, and honest counting of what was searched.

## Design: scan in sample, confirm once out of sample

Universe and data as program 5 (non-ETF US stocks, previous close > $5, 20-day dollar volume
>= $20M, split-adjusted Alpaca SIP daily bars; survivorship: current symbols plus 6,052 recovered).
Signals (cross-sectional deciles each day), all known at the entry time:
R1, R5, R20 (close-to-close returns over 1, 5, 20 sessions), D1 and N1 (yesterday's day leg and
night leg), ID20 and ON20 (20-session sums of each), RVOL1 (yesterday's volume over its 20-day
mean), RNG1 (yesterday's high-low range over close), IBS1 (yesterday's close within its range),
HI20 (close relative to the 20-day high), and GAP (today's opening gap; open-entry legs only).
Legs: from the open of d: day session, open to next open, open to the open two sessions on;
from the close of d-1: the night, close to close, close to the close two sessions on.
For each signal, leg and extreme decile (top, bottom), both a long and a short are candidates:
69 signal-leg cells x 2 deciles x 2 sides = **276 candidates**.
Close-entry candidates use the day's own close in the signal, so a live version must estimate
the signal a few minutes before the closing auction; flagged in the output.

Cost 10 bp per round trip for longs and shorts (borrow cost ignored for these liquid names;
20 bp shown as sensitivity).

1. **In sample (2020-08-03..2023-12-29):** compute every candidate's daily net series. Keep those
   with net mean > 0 and NW t >= 3; take the five with the highest t, at most two per signal.
2. **Out of sample (2024-01-02..2026-12-18):** score only those five, Holm one-sided 0.05 over
   five trials. A candidate is **confirmed** if OOS net mean > 0 with Holm p < 0.05, OOS net > 0
   on Nasdaq-listed and other-listed names separately, and OOS net > 0 at 20 bp.
The OOS period has been touched by earlier programs for R1, ID20, ON20 and GAP sorts
(programs 4, 5, 9, 10); candidates built on those are marked "seen" and a confirmation of one is
worth less. Cumulative trial count rises by 276 to **332**; DSR is reported at that count and is
expected to be hard to clear. A confirmed candidate is a lead for a forward paper record, nothing more.

## Addendum (2026-12-21, written after step 1 of the single-decile scan, before any spread was computed)

Step 1 result: none of the 276 single-decile candidates reaches net > 0 with t >= 3 in sample
(best: short the top GAP decile for the day session, net +6.8 bp, t 1.30). So nothing went to the
out-of-sample step, and the OOS period was not read for this scan.

A single decile carries the whole market's daily swing, which hides a sort's effect. The scan is
therefore extended to **market-neutral spreads**: long one extreme decile and short the other, in
equal dollars, for each of the 69 signal-leg cells and both directions (**138 more candidates**,
cumulative count 470). Spread return = long decile mean minus short decile mean; cost **20 bp**
(a 10 bp round trip on each side), sensitivity 40 bp. Same procedure: keep in-sample net > 0 with
NW t >= 3, take the five highest t (at most two per signal), score only those out of sample with
Holm over five; confirmed if OOS net > 0 with Holm p < 0.05, positive on Nasdaq-listed and
other-listed names separately, and positive at 40 bp. DSR reported at N = 470.
