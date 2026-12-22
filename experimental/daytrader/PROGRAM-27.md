# daytrader program 27: shorting extreme opening gap-downs for the day (DT-29)

Written 2026-12-22, after Program 26's in-sample table and before any 2024-2026 extreme-gap
return was read.

## Why

Program 26 asked whether stocks that open 15% or more below the previous close rebound. In
sample (2020-08..2023) they do the opposite: the long loses 184 to 536 bp by the same close with
t between -4.3 and -5.2. Under Program 11's convention a result that strongly negative is a lead
for the mirror trade, to be registered and scored once on unread data. Shorts are allowed under
the user's "explore outside of current constraints". The lead came from six looked-at cells, so
the six mirror candidates are all counted.

## Rule

Data, eligibility and events exactly as Program 26. Short at the opening auction when the gap is
at or below the threshold; cover at that day's closing auction (no overnight short). Thresholds
-15%, -25%, -40%; only the same-close hold. In sample (2020-08-03..2023-12-29) pick the threshold
with the highest NW t of the per-day mean net of costs. Cost **40 bp per round trip** (30 bp as
Program 26 plus 10 bp for a day's borrow and locate), sensitivity 80 bp.

## Claim DT-29 (scored once on 2024-01-02 onward)

**Supported** if OOS per-day mean net > 0 with NW t >= 2, positive at 80 bp, median trade
positive, positive among stocks with prior dollar volume of at least $20M, and positive in at
least 2 of the 3 calendar years. Reported: worst day, worst trade, share of days losing more than
5%, trades per year.

## What a pass would and would not mean

A pass is a statistical result on auction prices. Three things it cannot show, each of which
could make it untradeable, and each of which would need checking before any paper order:
1. **Borrow.** Alpaca only lets accounts short easy-to-borrow names; whether these stocks were
   borrowable on the morning of the gap is not in the data.
2. **The short-sale price test.** A fall of 10% from the previous close triggers Rule 201, after
   which short sales cannot execute at or below the best bid. The opening auction order may or may
   not be accepted depending on when the trigger fires.
3. **Knowing the gap before the open.** The rule needs the opening price to be at or below the
   threshold; an on-open order placed from a pre-market indication can be wrong either way.

Trial count rises by 6 (the mirrors of Program 26's cells) to 1,200.
