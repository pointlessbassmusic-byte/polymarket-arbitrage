# Program 4, batch 6 (written before any batch 6 score, 2026-12-21; batches 1-4 are scored, batch 5 is downloading)

Purpose: follow-ups that decide how the forward and paper ideas should be entered. Each test below was chosen after
seeing batches 1-3, so each says which numbers were already seen and takes its part A on a number that was not.
Data: the half-hour bars on disk; calendars as before; no new fetch. Conventions: PROGRAM.md rule 6.
Registry check: unchanged from batches 1-3 (T-861 is Mandel's forward split of the FOMC basket; nothing registered
splits short-maturity auction days, the bond month-end session, or turn-of-month by session for IWM/EFA).

6.1 The T-858 basket earns its FOMC-day gain before the statement. Seen: XLY-XLP prior close to 14:00 (+20.7 bp) and
    the basket after 14:00 (+8.9 bp). Not seen: the basket before 14:00. Basket = mean of EFA-SPY, SLV-GLD, SPHB-SPLV,
    XLK-XLU; r = prior 16:00 price to 14:00; decision days minus other days. A: 2016-2026, > 0, t >= 2.
    B: 2016-2020 alone, t >= 1. C: 2021-2026 alone, t >= 1.
6.2 Within the FOMC day, the pre-statement gain is earned in the session, not overnight. Not seen: any split of the
    pre-statement window. A: XLY-XLP from the 09:30 open to 14:00, decision days minus other days, > 0, t >= 2.
    B: the basket, same window, t >= 1. C: XLY-XLP session part minus overnight part (prior 16:00 to 09:30 open),
    each less its other-day mean, paired over decision days, t >= 1.
6.3 Short- and belly-maturity auctions show 2.2's pattern too. Seen: 10/20/30-year days (2.2) and IEF on 7/10-year
    days. Not seen: days with a 2-, 3- or 5-year nominal auction closing at 13:00 and no 7-year or longer auction.
    A: IEF from 13:00 to 16:00 on those days minus all other full sessions without any auction in 2.2's sets, > 0,
    t >= 2. B: IEF from 09:30 to 13:00 on those days, < 0, t <= -1. C: TLT 13:00 to 16:00 on those days, t >= 1.
6.4 The turn-of-month gain is a day-session gain on other funds too. Seen: SPY and QQQ day session (+6.1, +8.4 bp,
    t about 1.5) after 3.5 failed the other way. Not seen: IWM, EFA, XLK. A: IWM from the 09:30 open to 16:00 on
    turn-of-month sessions (last full session of a month and the next three) minus other sessions, > 0, t >= 2.
    B: EFA, t >= 1. C: XLK, t >= 1.
6.5 The bond month-end gain is earned in the session before 15:00, not overnight. Seen: IEF prior close to 15:00
    (+7.5 bp). Not seen: its split. A: IEF from the 09:30 open to 15:00 on the last full session of a month minus
    other sessions, > 0, t >= 2. B: TLT, t >= 1. C: IEF session part minus overnight part, each less its other-day
    mean, paired over month-ends, t >= 1.

## After scoring (the registration above is unchanged)
- 6.1 PASS: the T-858 basket gains 21.5 bp more than on other days from the prior close to 14:00 on decision days
  (t +3.15, 86 meetings); +22.1 bp in 2016-2020 (t +2.57) and +21.0 bp in 2021-2026 (t +2.03). With 1.1 (after the
  statement: +8.9 bp, t +1.74) about 70% of the basket's decision-day gain is in before the statement. Same days as
  T-858 from 2016, so this locates the gain; it does not add evidence that the gain exists. It survives BH in the
  program (rank 4 of 25). Consequence for the paper arm: an exit at 14:00 keeps most of the gain and skips the
  announcement; proposed to Mandel as a second column, not a change to the registered close-to-close arm.
- 6.2 FAIL: the pre-statement gain is not specifically a session gain. XLY-XLP: session 09:30-14:00 +9.8 bp (t +1.40),
  overnight +10.9 bp (t +1.97); no difference (t -0.13). Entry at the prior close is needed to get both halves.
- 6.3 FAIL: 2/3/5-year auction days do not show the pattern (IEF afternoon -0.9 bp, t -1.05; TLT -3.3). The auction
  effect in 2.2 belongs to long bonds; the forward record's event set stays as registered.
- 6.4 FAIL: no turn-of-month day-session gain on IWM (t +0.66), EFA (+0.26) or XLK (+1.06). The SPY/QQQ numbers seen
  after 3.5 do not generalise.
- 6.5 FAIL, close: IEF 09:30-15:00 on month-end +3.7 bp over other days (t +1.92); the overnight part is the same size
  (+3.7 bp, t +1.61). The month-end gain is spread across the night and the session up to 15:00.
With four survivors the program's BH cut-off now also keeps 2.2 (auction days), already on forward record.
