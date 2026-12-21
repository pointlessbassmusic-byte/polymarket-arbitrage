# Program 4, batch 5 (four tests; written before any quote is fetched, 2026-12-21)

Why: batch 1's reported line showed GLD gaining 3.6 bp (t 8.0) and SLV 7.0 bp (t 8.5) between the 16:00 price and
the last after-hours print. That was not a registered test, and a t of 8 on a liquid fund is a leak until explained.
The obvious leaks are in trade prints: the last print before 16:00 landing on the bid and the last evening print on
the ask, odd-lot or late-reported prints, and stale evening prints. Quotes remove all of them. This batch asks the
question properly, at the national best bid and offer.
Data: Alpaca historical quotes (SIP), read-only, one quote per symbol per time: the last quote at or before the time,
searched in a window before it (16:00:00 uses 15:59:00-16:00:00; 18:00:00 uses 17:50:00-18:00:00; 19:55:00 uses
19:45:00-19:55:00). A quote is used only if bid > 0, ask > bid and the spread is under 1% of the mid; otherwise that
night is dropped for that test and counted. Nights: each full session of 2016-01-04 to 2026-11-30 (PROGRAM.md rule 6;
early closes dropped). No dividend falls inside the window for GLD, SLV or IAU (none pay), so raw prices are right.
One probe before this file: two calls checking that quotes exist for one 2021 date at 16:00 and 20:00 (timestamps and
field names read, no prices).
Registry check: Mandel's gold-session family (T-935 NAV night, T-936 SLV, T-938 AM auction, T-939 Tokyo open on
futures bars, T-920 quote-based open) does not test a fund's after-hours window at quotes.
Disclosure: the direction comes from the same nights' trade prints (batch 1). Parts A and B are therefore a leak
check of a seen number, not an independent discovery; part C (crossing the spread) and 5.3 (a fund not looked at) are
the new information.

5.1 GLD rises after hours at quoted mids: mid at 16:00 to mid at 19:55, in bp. A: 2021-2026, mean > 0, t >= 2.
    B: 2016-2020, t >= 1. C: crossing the spread on both sides (buy at the 16:00 ask, sell at the 19:55 bid),
    2016-2026, mean > 0, t >= 1.
5.2 SLV, the same three parts.
5.3 IAU (a second gold fund, not looked at in any form), the same three parts.
5.4 The gain comes after Asia opens: GLD mid from 18:00 to 19:55 > 0. A: 2021-2026, t >= 2. B: 2016-2020, t >= 1.
    C: the 18:00-19:55 part is larger than the 16:00-18:00 part, paired, 2016-2026, t >= 1.
Reported, not judged: the mean quoted spread at each time; the share of nights dropped; years one by one.
If 5.1-5.3 pass with part C, the idea goes to a forward record at quoted prices (it would trade every night, so a
250-night read takes one year). If A and B pass and C fails, it is real and not capturable by crossing; a resting
order version would need fill evidence. If A fails, batch 1's number was a print artefact.

## After scoring (2026-12-21)
All four fail the three-part bar, each on part C. The pattern is the registered middle case: real, and not capturable
by crossing the spread.
- 5.1 GLD at mids: +4.03 bp 2021-2026 (t 5.57), +4.36 bp 2016-2020 (t 6.14). Crossing both spreads: -2.49 bp (t -4.65).
- 5.2 SLV at mids: +4.94 bp (t 3.85) and +10.93 bp (t 6.32). Crossing: -2.50 bp (t -2.40).
- 5.3 IAU, a fund not looked at before: +4.23 bp (t 5.47) and +6.51 bp (t 4.45). Crossing: -6.25 bp (t -8.69).
- 5.4 GLD 18:00 to 19:55 at mids: +1.96 bp (t 3.05) and +2.58 bp (t 3.05). It is not larger than the 16:00 to 18:00
  part (+2.21 bp, t 6.90; paired difference -0.12 bp, t -0.20): the gain is spread across the evening.
Reported: mean quoted spread, GLD 0.91 bp at 16:00 and 12.37 bp at 19:55 (12.89 bp at 18:00); SLV 4.99 and 14.31 bp;
IAU 4.91 and 18.55 bp. Nights kept of 2,721: GLD 2,291, SLV 2,178, IAU 1,594 (the rest had no quote passing the
filter inside the window). GLD by year at mids was positive in all eleven years (+1.1 to +7.4 bp).
Reading: batch 1's after-hours number was not a print artefact (mids confirm it, and IAU confirms it on a fresh fund),
but the evening spread of 12 to 19 bp is larger than the 4 bp gain. Selling in the evening loses. The only cheap exit
is the next regular session, where the spread is about 1 bp: that is the close-to-open hold already on forward record
(metals_overnight here; Mandel's T-955 at quotes and its paper arm T-957). No new forward record is registered.
A resting-order version would need fill evidence that this data cannot give.
