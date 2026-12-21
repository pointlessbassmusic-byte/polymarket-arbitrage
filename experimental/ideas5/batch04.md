# Program 5 batch 4 (registered 2026-12-21, before any fetch): the opening-range result on fresh funds

Batch 3's 3.3 was a near miss on TLT and GLD. This batch applies the identical rule (range = 09:30 bar, stop entry at
the range, exit 16:00, first break only, both-sides bars skipped, 3 bp a round trip) to three funds whose bars with
highs and lows have not been fetched or looked at: SLV (silver), IEF (7-10 year Treasuries), USO (oil).
They are fresh funds but not independent ones: SLV moves with GLD and IEF with TLT. USO is the independent one.
Data: Alpaca 30-minute bars with high and low, 2016-01-04 to 2026-11-30 (about 500 calls at 50 a minute; announced
to Mandel first; not committed).
4.1 SLV. A: 2016-2026 gross mean > 0, t >= 2. B: 2016-2026 net of 3 bp, t >= 1. C: 2016-2020 gross, t >= 1
    (the era that failed for TLT).
4.2 IEF, the same three parts.
4.3 USO, the same three parts.
If at least two pass, the rule goes to a forward record on GLD and TLT with fills read from one-minute bars.
If fewer pass, the family is parked.

## After scoring (2026-12-21)
One of three passes; by the rule set above the family is parked.
- 4.1 SLV PASS: +6.30 bp a trade gross (t 3.07, 2,494 days), +3.30 bp net of 3 bp (t 1.61), +5.40 bp in 2016-2020
  (t 2.22). Longs +7.2 bp, shorts +5.4 bp. Survives BH within program 5.
- 4.2 IEF fail: +2.09 bp gross (t 4.53) but -0.91 bp net (t -1.96). The move is too small for a 3 bp cost.
- 4.3 USO fail: +5.37 bp gross (t 1.80, bar 2.0); net +2.37 bp (t 0.79).
Across batches 3 and 4 the gross mean is positive on all five non-equity funds (TLT t 3.1, GLD t 3.8, SLV t 3.1,
IEF t 4.5, USO t 1.8) and on neither equity fund over the full sample. So the continuation looks real before costs
in bonds, metals and oil. What is left after costs is +1 to +3 bp a trade on the volatile funds and nothing on the
quiet ones, and every figure assumes a stop fill at the range level.
Parked, with the reason: the pre-set bar (two of three fresh funds) was not met. What would reopen it: evidence from
one-minute bars or quotes that a stop order on SLV or GLD fills within about 1 bp of the level, registered as a new
test before that data is read.
