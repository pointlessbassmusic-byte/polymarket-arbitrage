# Ideas program 4 (inside the day): summary (closed 2026-12-21)

29 tests in 6 batches on 30-minute bars, option quotes and stock quotes, each registered in three parts: A the main
sample, B and C a held-out era, asset or pre-set variant. **Four passed the bar; one of the four was traced to quoted
spreads and is not recommended.** BH at q 0.10 keeps 11 p-values within program 4 and
31 of 158 jointly with programs 1 to 3.

## What passed
- **2.2 Long-bond auction days (FORWARD, experimental/forward/AUCTION.md).** On 10-, 20- and 30-year auction days TLT
  gains +6.4 bp more from 13:00 to 16:00 than on other days (t 2.17, 338 days); IEF agrees (t 2.12) and the morning is
  weaker (t 2.16). Short the morning, long the afternoon earned +11.5 bp a day before costs (t 3.25), positive in all
  three eras. Frozen rule on forward record net of 4 bp; read once at 68 auction days. 2-, 3- and 5-year auctions show
  nothing (6.3).
- **6.1 The Fed-day basket gain is earned before the statement.** Mandel's T-858 basket gains +21.5 bp from the prior
  close to 14:00 on decision days (t 3.15; both eras pass) and nothing reliable after 14:00 (1.1, 1.3). Mandel added a
  14:00 mark to its five-pair paper arm (T-958), in place before the 2027-01-27 meeting.
- **3.2 Small and growth stocks gain in the dark hours** (QQQ +3.65 bp a night, t 3.46; IWM +3.04, t 2.68; also survives
  BH). A description of where the overnight return sits, not a trade: it needs an after-hours fill at each end.
- **4.3 Sector put premium: passed, then explained away.** Sector SPDR puts looked 5 times richer than SPY puts
  (t 5.44). At mid prices the gap reverses (-0.20%, t -2.21): sector spreads are 1.4 to 2.1% of strike against 0.01 to
  0.02% for SPY. Note row 4.3-note records this. Not recommended. Mandel now requires bid-side results on its T-568 arm.

## What batch 5 settled (gold and silver after hours, at quoted prices)
Batch 1 saw GLD and SLV rise from the close to the last evening print (t about 8), which looked too good. At NBBO mids
it is real: GLD +4.0 bp, SLV +4.9 bp, IAU +4.2 bp in 2021-2026 (t 3.9 to 5.6), and larger in 2016-2020. Buying at the
16:00 ask and selling at the 19:55 bid loses 2.5 to 6.3 bp, because the evening spread is 12 to 19 bp. The gain can
only be kept by holding to the next regular session, which is the close-to-open record already running.

## What failed
The afternoon of Fed, CPI and jobs days; the first half hour; lunchtime; the last hour; month-end and turn-of-month
timing inside the day (the gains sit earlier in the day or overnight than claimed); option-quote tests 4.1, 4.2, 4.4,
4.5; shorter-note auctions.

## Lessons
1. Trade prints outside regular hours overstate what can be earned. Check at quotes, and check both sides of the quote.
2. A result five times the benchmark on thin options is a spread until shown otherwise (4.3).
3. Timing matters more than the day: the Fed-day and month-end effects are earned before the window the daily tests
   implied. A daily close-to-close rule already holds through the right hours; an intraday rule must not enter late.
4. Half days and data gaps must be dropped by a dated rule set before scoring, not by looking at bars.
5. Alpaca data is licensed to the account: it is not in this repository. The shared rate limit is paced and announced.

## All tests
| id | idea | A / B / C | p (A) | three-part bar | BH (program 4) |
|---|---|---|---|---|---|
| 1.1 | FOMC-day XLY-XLP gain is earned after the 14:00 statement (14:00-16:00, FOMC minus other days) | A +5.39 t +0.71 n 86 | B +8.93 t +1.74 n 86 | C +0.02 t +0.00 n 86 | 0.237 | fail |  |
| 1.2 | gold overnight gain is earned while the US market is dark (last print to first print) | A +1.98 t +2.01 n 2720 | B +2.59 t +1.22 n 2720 | C -1.58 t -1.08 n 2720 | 0.022 | fail | yes |
| 1.3 | half-hour momentum (variation of T-427): sign(prior close to 10:00) x 15:30-16:00, 2016-01 to 2023-10 | A -0.61 t -0.80 n 1953 | B -0.09 t -0.10 n 1951 | C -1.35 t -1.67 n 1945 | 0.787 | fail |  |
| 1.4 | month-end last-hour rebalancing: the month's leader (SPY vs TLT) gives back from 15:00 to 16:00 | A +4.92 t +1.09 n 130 | B +6.72 t +2.76 n 130 | C +9.47 t +1.73 n 130 | 0.137 | fail |  |
| 1.5 | drift after a macro release's first reaction (08:30 reaction sign x 09:30-16:00) | A +5.30 t +0.67 n 127 | B +1.44 t +0.25 n 125 | C -4.29 t -0.56 n 128 | 0.251 | fail |  |
| 2.1 | rest-of-day momentum (variation of T-699): sign(prior close to 15:30) x 15:30-16:00, 2016-01 to 2023-10 | A +1.41 t +1.84 n 1946 | B +2.04 t +2.37 n 1952 | C +1.52 t +1.88 n 1951 | 0.033 | fail | yes |
| 2.2 | supply is absorbed inside the auction day: TLT 13:00-16:00 on 10/20/30-year auction days minus other days | A +6.39 t +2.17 n 338 | B +2.38 t +2.12 n 253 | C +6.03 t +2.16 n 338 | 0.015 | PASS | yes |
| 2.3 | GLD's opening print is rich: 09:30 open to 10:00 is negative | A +0.57 t +0.76 n 1473 | B +1.52 t +2.27 n 1248 | C +2.17 t +2.14 n 2721 | 0.222 | fail |  |
| 2.4 | a gap on heavy pre-market volume continues, on thin volume it does not (high minus low third) | A -4.06 t -0.89 n 806 | B -10.10 t -1.73 n 873 | C +2.67 t +0.88 n 964 | 0.814 | fail |  |
| 2.5 | the first hour sets the day: sign(09:30-10:30) x 10:30-15:30 | A +1.18 t +0.92 n 2707 | B +3.69 t +2.27 n 2707 | C -1.48 t -1.54 n 2673 | 0.180 | fail |  |
| 3.1 | bond month-end gain is earned in the last hour (IEF 15:00-16:00, month-end minus other days) | A +0.80 t +0.76 n 130 | B -1.31 t -0.47 n 130 | C -6.68 t -2.31 n 130 | 0.224 | fail |  |
| 3.2 | QQQ night gain is earned while the US market is dark (last print to first print) | A +3.65 t +3.46 n 2720 | B +3.04 t +2.68 n 2720 | C +2.12 t +1.31 n 2720 | 0.000 | PASS | yes |
| 3.3 | a release's bond reaction carries into XLY-XLP for the day (sign of TLT reaction x pair 09:30-16:00) | A -5.70 t -0.67 n 127 | B +0.92 t +0.10 n 125 | C -12.38 t -1.23 n 127 | 0.749 | fail |  |
| 3.4 | pressure into the 15:00 Treasury futures settlement reverses (slope of 15:00-15:30 on 14:30-15:00, TLT) | A -0.05 t -0.70 n 2721 | B +0.00 t +0.11 n 2721 | C -0.05 t -0.63 n 5442 | 0.757 | fail |  |
| 3.5 | turn-of-month gain is earned overnight (SPY night into TOM sessions minus other nights) | A -3.37 t -1.04 n 520 | B -4.44 t -1.09 n 520 | C -9.50 t -2.05 n 520 | 0.850 | fail |  |
| 4.1 | sector put spreads at real quotes (5%/10% below spot, ~30 days): monthly mean return on max loss | A -0.06 t -1.58 n 45 | B -0.03 t -1.18 n 57 | C -0.05 t -1.50 n 39 | 0.943 | fail |  |
| 4.2 | sector cash-secured puts at real bids (5% below spot): monthly mean excess return, % of strike | A -0.09 t -0.47 n 91 | B -0.00 t -0.01 n 91 | C -0.07 t -0.49 n 91 | 0.679 | fail |  |
| 4.3 | index put richer than sector puts: SPY minus sector mean, cash-secured excess return, equal delta (-0.20) | A +0.50 t +5.44 n 91 | B +0.36 t +5.12 n 91 | C +0.97 t +7.26 n 91 | 0.000 | PASS | yes |
| 4.4 | selling puts when implied vol is high in its own year range pays more (rank >= 0.5 minus < 0.5, % of strike) | A -0.73 t -0.97 n 753 | B +0.31 t +0.62 n 783 | C +0.20 t +0.35 n 25 | 0.834 | fail |  |
| 4.5 | across sectors, a wider implied-minus-historical vol gap pays more (top 3 minus bottom 3 put-write, % of strike) | A +0.09 t +0.71 n 88 | B +0.02 t +0.15 n 89 | C -0.04 t -0.20 n 90 | 0.240 | fail |  |
| 4.3-note | note on 4.3: the SPY-minus-sector gap is the sectors' quoted spread, not a correlation premium (batch04_check43.json): at mids the gap is -0.20% of strike (t -2.21) at -0.20 delta and -0.04% (t -0.36) at -0.50 delta; sector end-of-day spreads are 1.4-2.1% of strike against 0.01-0.02% for SPY. 4.3 stands as scored; it is not recommended for adoption. | description |  | note |  |
| 6.1 | T-858 basket earns its FOMC-day gain before the statement (prior close to 14:00, FOMC minus other days) | A +21.52 t +3.15 n 86 | B +22.12 t +2.57 n 39 | C +21.02 t +2.03 n 47 | 0.001 | PASS | yes |
| 6.2 | the pre-statement FOMC gain is earned in the session (XLY-XLP 09:30 to 14:00), not overnight | A +9.79 t +1.40 n 86 | B +7.35 t +1.79 n 86 | C -1.06 t -0.13 n 86 | 0.081 | fail |  |
| 6.3 | 2/3/5-year auction days show the auction-day pattern (IEF 13:00-16:00 minus no-auction days) | A -0.93 t -1.05 n 342 | B +2.05 t +1.77 n 342 | C -3.28 t -1.42 n 342 | 0.853 | fail |  |
| 6.4 | turn-of-month gain is a day-session gain on other funds (IWM 09:30-16:00, TOM minus other sessions) | A +3.64 t +0.66 n 520 | B +0.80 t +0.26 n 520 | C +6.35 t +1.06 n 520 | 0.254 | fail |  |
| 6.5 | bond month-end gain is earned in the session before 15:00 (IEF 09:30-15:00, month-end minus other days) | A +3.74 t +1.92 n 130 | B +5.79 t +1.26 n 130 | C +0.00 t +0.00 n 130 | 0.027 | fail | yes |
| 5.1 | GLD rises after hours at quoted prices (NBBO mid 16:00 to 19:55; C crosses the spread) | A +4.03 t +5.57 n 1423 | B +4.36 t +6.14 n 868 | C -2.49 t -4.65 n 2291 | 0.000 | fail | yes |
| 5.2 | SLV rises after hours at quoted prices (NBBO mid 16:00 to 19:55; C crosses the spread) | A +4.94 t +3.85 n 1432 | B +10.93 t +6.32 n 746 | C -2.50 t -2.40 n 2178 | 0.000 | fail | yes |
| 5.3 | IAU rises after hours at quoted prices (NBBO mid 16:00 to 19:55; C crosses the spread) | A +4.23 t +5.47 n 1267 | B +6.51 t +4.45 n 327 | C -6.25 t -8.69 n 1594 | 0.000 | fail | yes |
| 5.4 | GLD's after-hours gain comes after Asia opens (mid 18:00 to 19:55; C: larger than 16:00 to 18:00) | A +1.96 t +3.05 n 1275 | B +2.58 t +3.05 n 592 | C -0.12 t -0.20 n 1859 | 0.001 | fail | yes |
