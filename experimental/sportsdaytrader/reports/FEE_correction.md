# Fee correction, 2026-12-22: API orders pay 0.0695 p (1-p), not 0.11 p (1-p)

Mandel measured the fee on 261 fills of the live bot: 0.0695 x p x (1-p) x shares, rounded to the cent, matches 257;
0.11 matches 30. I have not checked those fills myself. The registered books used 0.11, so they overcharge each order
by about a third of what was booked. `python3 harness/fee_rescore.py`. Same trades; only the cost changes.

| book, first fresh order book | trades | at 0.11 | at 0.0695 | per $ at 0.0695 |
|---|---|---|---|---|
| SDT-007 tennis $50 | 64 | -18.66 | -8.54 | -0.9%, t -0.09 |
| SDT-017 tennis $10 | 58 | -2.98 | -2.15 | -3.2%, t -0.34 |
| SDT-018 table tennis | 162 | -10.14 | -7.26 | -9.8%, t -1.92 |
| SDT-026 table tennis, own prices | 22 | -0.59 | -0.17 | -5.4%, t -0.30 |

SDT-018 on its registered read (first tick 30 s or more later): +8.4% a dollar, t 0.90 (was +3.3%, t 0.36); second
half -6.4%; without flagged matches (a or b) -2.4%. It still misses all three bars. The FAIL stands.

SDT-007 at 91 of 100 entries, same read: five-minute CLV +0.20c, t 0.17 (was -0.57c, t -0.48); settled +8.97c a
share, t 2.25. The sign of the CLV depends on the fee, so this is fixed before the count is reached: the registered
0.11 decides the verdict and 0.0695 is shown beside it. A CLV t of 2 is missed at either fee so far.

Forward exit and gap tests at 0.0695 (matches after registration): hold to end +0.53 a dollar, t 1.8 (limit, 32) and
+0.26, t 1.1 (market, 38); half stop -0.02 and -0.10. Gaps of 3c, 6c and 10c: nothing at t 2 or more. The formula was used
unrounded there.

The lower fee also means the registered rules, which charge 0.11 when they look for a 3c edge, skip some trades that
a 0.0695 rule would take. Those are not in these figures.
