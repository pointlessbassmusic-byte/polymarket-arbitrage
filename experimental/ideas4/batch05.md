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
