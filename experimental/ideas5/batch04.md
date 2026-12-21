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
