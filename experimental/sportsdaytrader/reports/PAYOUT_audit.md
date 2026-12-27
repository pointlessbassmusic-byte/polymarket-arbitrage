# Payouts read before the venue made them final: what was stored, and does it change anything?

27 December 2026, asked for by Mandel. Polymarket US posts a provisional payout while a market is CLOSED; it is final once EXPIRED.
`harness/payout_audit.py` read the market state again for 3,594 markets: every stored history row whose payout is not 0 or 1 or whose
winner disagrees with the final score, and every settled forward row. `harness/payout_rescore.py` re-ran the scorers without the
unfinished rows. When a stored row was taken relative to expiry was never logged, so the test used is: is it final now, and is it the same?

## Stored results
| Set | Doubtful rows | Not final even now | Final and changed |
|---|---|---|---|
| tennis 22 Nov-21 Dec (SDT-029) | 687 of 10,292 | 401 | 1 (0.30 to 1) |
| tennis 23 Oct-21 Nov (SDT-030 arm 1) | 1,049 of 13,770 | 83 | 1 (0.50 to 0) |
| table tennis, three months (SDT-028, 029, 030, 031) | 809 of 38,550 | 1 | 0 |
| tour doubles (SDT-032) | 119 of 902 | 45 | 0 |
| forward books, settled rows | 753 re-read | 0 | 2 (0.01 to 0, 0.99 to 1) |

The unfinished tennis rows carry fractions that look like a last traded price, often on matches with a full score.
A stored 0 or 1 that agrees with the score was not re-read, so a wrong one there would have to be wrong in the score too.

## Verdicts, stored against final payouts only
| Test | Stored | Final only | Verdict |
|---|---|---|---|
| SDT-027 forward | 105 settled, +0.4% a dollar, t 0.08 | the same; all 399 stored tennis results re-read, none changed | still open |
| SDT-028 | -4.39c, n 742, t -2.53 | the same | FAIL stands |
| SDT-029 tennis at the start | -0.82c, n 6,254 | -0.81c, n 6,178, t -1.45 | FAIL stands |
| SDT-030 arm 1 tennis, voids counted | +0.36c, n 9,539, t 0.83 | +0.36c, n 9,506, t 0.83 | INCONCLUSIVE stands |
| SDT-030 arm 1 table tennis | +0.92c, n 9,421, t 1.87 | the same | INCONCLUSIVE stands |
| SDT-030 arm 2 forward | two results corrected on 26 December by added rows | none since; re-read every hour | count unchanged |
| SDT-031 | -6.84c, n 626, t -3.56 | the same | FAIL stands |
| SDT-032 | -0.15c, n 795, t -0.10 | -0.01c, n 785, t -0.00 | FAIL stands, by a hair |

SDT-029's stored column includes voids the first read left out (then -0.80c, n 6,106). SDT-032's kill bar was a mean at or below zero. On
final payouts it is still below, by less than the noise of one match, so read it as "no profit at the ask", not as a proven loss.
It was nowhere near its pass bar either way.

The two changed forward rows are one each in the SDT-007 and SDT-017 books, worth a cent a share. Both verdicts stand.

## Found on the way
`harness/serve_state.py` (SDT-027) still read the payout without looking at the market state, on every scoring run. It now waits for
EXPIRED. The score is unchanged.

# SDT-018: was the head-to-head part joined on ids?
Yes, on the venue's player ids. `harness/h2h_names.py` joins it again on normalized names (accents, capitals, word order and
"Last, First" folded). In table tennis the ids hold: 1,308 names, no name with two ids, and no id in two leagues. Six ids carry two
spellings, where the id is the better key. Of the 157 trades behind the verdict, 156 land in the same head-to-head group; the other has 5
earlier meetings by id and 4 by name, because 1,995 of 15,994 results could not be matched to a name. The groups stay under their
40 minimum, and the verdict stands.

The different id per tour is a tennis matter. No tennis test here joins on ids; the form and rematch searches use the event title.
None of the 46,000 singles names in those titles is written "Last, First", UTR included. 49 of 9,322 people appear under two spellings
(mostly capitals, which the searches already fold).
