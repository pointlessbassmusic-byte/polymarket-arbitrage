# Ideas program 5 (execution first): summary (closed 2026-12-22)

44 tests in 10 batches. The theme limits were relaxed; the safety and pre-registration rules were not. Every test named
its fills and one part was net of costs. **Two passed the bar. One was an artefact and is withdrawn; the other is a marginal
pass on forward paper record.** Nothing here is ready for money. BH at q 0.10 keeps 5 p-values within program 5
and 35 of 202 jointly with programs 1 to 4.

## What passed
- **6.1 SPY put spread entered every week (FORWARD, experimental/forward/PUTSPREAD_W.md): a marginal pass.** Selling the
  5% / 10% out-of-the-money spread, about 30 days, at real bid and ask earned +3.7% of maximum loss a trade (t 2.44, 401
  entries, 93 expiry months). A second session rebuilt it: across reasonable versions of the rule t runs from 1.9 to 2.7.
  2019-2022 alone is weak (t 1.2 to 1.6) and holds 5 of the 6 full losses. It is the monthly rule measured more often,
  not a second edge, and a fall of more than 10% in a month loses about four open spreads together. The forward read at 104
  entries has about a one in four chance of passing even if the effect is fully real.
- **4.1 SLV opening-range breakout: passed, then failed at real fills. NOT recommended** (the code still flags it, because
  verdicts are never edited; see 4.1-note). On half-hour bars it earned +3.3 bp net. On one-minute bars, with the days
  that broke both sides put back, it lost 4.3 bp (t -2.12).

## Near miss
- **10.10 Gold nights into long-bond auction days** (+16.9 bp against +3.9 on other nights; t 1.79 on the fresh half). It gets
  one free forward read (AUCTION_GOLD.md). It is the best of 108 scanned cells, so expect less.

## What failed
- Put spreads on DIA, XBI and KRE: about zero or negative at bid and ask, positive only at mids. The quoted spread takes
  11% to 51% of the credit.
- Shorter SPY put spreads (about 10 days, 2% / 4%): t 0.87.
- Opening-range breakouts on SPY, QQQ, TLT, GLD, IEF and USO.
- Price levels: resting orders at the prior day's high and low, the prior close, the weekly open, and VIX-implied one- and
  two-sigma moves. None passed; most lost 1 to 5 bp a fill after costs.
- Night-against-day sorts across funds, down-gap buying, bond night to stock day, metal night reversal.
- Drift after earnings and run-up before earnings in 28 very large stocks.
- Selling the earnings straddle on the same stocks: -44 bp of strike an event at the bid (t -1.82), -86 bp since 2023. At mids
  it is about zero, and buying it at the ask loses too.
- An event calendar scan: 11 candidates from 108 cells on 2016-2020, none confirmed on 2021-2026.

## Useful by-products
- **A measured cost map** (costmap.json; full quoted spread, median). Midday to close: SPY 0.2 bp, GLD 0.4 to 0.7, TLT about
  1.1, SLV 2.8. At 19:00 only SPY and QQQ stay near 1 bp; GLD, SLV, IEF and the sector funds cost 7 to 40 bp.
- **A combined book** (combined_book.json). The surviving ideas barely move together (correlations -0.10 to +0.10). The
  equal-risk Sharpe of 1.40 is an upper bound, selected in sample.

## Lessons
1. Coarse bars cannot test a stop order. Skipping ambiguous bars removes the losing days.
2. Trading more often raises the cost bill faster than the evidence. Weekly entries on overlapping spreads gave 401
   trades but only 93 independent-looking months.
3. A premium that exists only at mid prices is the market maker's, not ours.
4. Split a scan before believing it: ten of eleven strong-looking cells reversed or shrank on fresh data.
5. Have a second party rebuild a pass. Small choices (how entries are dated, what a stale flag drops) moved t by 0.8.
6. State the power of a forward read before it starts, and what each outcome will mean.

## All tests
| id | idea | A / B / C (mean, t, n) | p (A) | three-part bar | BH (program 5) |
|---|---|---|---|---|---|
| 1.1 | fund-level tug of war: long the 3 weakest nights, short the 3 strongest, open to close (C net of 4 bp) | A -1.46 t -0.58 n 1473; B -0.43 t -0.21 n 1233; C -4.99 t -3.01 n 2706 | 0.720 | fail |  |
| 1.2 | fund-level intraday momentum: long the 3 strongest to 15:30, short the 3 weakest, 15:30 to 16:00 (C net of 6 bp) | A -0.01 t -0.02 n 1473; B +0.22 t +0.51 n 1233; C -5.91 t -17.73 n 2706 | 0.509 | fail |  |
| 1.3 | large down gaps are bought back in the session (SPY day after a lowest-fifth night, minus other days) | A +5.56 t +1.03 n 497; B -2.92 t -0.46 n 526; C +3.95 t +0.77 n 497 | 0.152 | fail |  |
| 1.4 | the bond night leads the stock day (slope of SPY open-to-close on TLT night; C: sign rule net of 2 bp) | A +0.02 t +0.46 n 1473; B -0.04 t -0.63 n 1247; C -0.34 t -0.21 n 2705 | 0.322 | fail |  |
| 1.5 | a strong metal night is given back in the session (slope of GLD day on GLD night, negative; C: fifths rule net of 2 bp) | A -0.06 t -1.86 n 1473; B -0.05 t -1.12 n 2720; C -5.98 t -2.70 n 1053 | 0.969 | fail |  |
| 2.1 | DIA bull put spread at real bid/ask (short -0.25 delta, long -0.10, ~30 days) earns > 0 on max loss; B mid-month; C -0.30/-0.15 | A -0.00 t -0.14 n 92; B +0.03 t +1.06 n 90; C -0.02 t -0.53 n 92 | 0.557 | fail |  |
| 2.2 | XBI bull put spread at real bid/ask (short -0.25 delta, long -0.10, ~30 days) earns > 0 on max loss; B mid-month; C -0.30/-0.15 | A -0.02 t -0.51 n 87; B -0.00 t -0.11 n 88; C -0.05 t -1.00 n 87 | 0.695 | fail |  |
| 2.3 | KRE bull put spread at real bid/ask (short -0.25 delta, long -0.10, ~30 days) earns > 0 on max loss; B mid-month; C -0.30/-0.15 | A -0.03 t -0.63 n 35; B -0.05 t -1.20 n 38; C -0.06 t -0.90 n 34 | 0.737 | fail |  |
| 2.5 | DIA, XBI and KRE put spreads together (monthly mean over funds with an entry); B mid-month; C 2023-2026 | A -0.01 t -0.37 n 93; B +0.00 t +0.10 n 92; C +0.03 t +0.87 n 46 | 0.643 | fail |  |
| 3.1 | SPY opening-range breakout (09:30 bar; stop entry at the range, exit 16:00); C: QQQ net of 3 bp | A +6.06 t +2.93 n 1363; B -1.67 t -0.74 n 1199; C -0.38 t -0.20 n 2598 | 0.002 | fail | yes |
| 3.2 | large-move days (/prior close to 15:30/ >= 1%) continue in the last half hour; A SPY, B QQQ, C SPY net of 3 bp | A +0.13 t +0.07 n 618; B +1.34 t +0.85 n 948; C -2.87 t -1.43 n 618 | 0.473 | fail |  |
| 3.3 | TLT opening-range breakout (09:30 bar); C: GLD net of 3 bp | A +5.35 t +3.57 n 1361; B +1.35 t +0.80 n 1161; C +1.09 t +1.02 n 2502 | 0.000 | fail | yes |
| 3.4 | failed breaks fade (first break bar closes back inside the range; enter against it at that close); A SPY, B QQQ, C SPY net of 3 bp | A -1.95 t -0.90 n 1138; B +0.96 t +0.36 n 1234; C -4.95 t -2.28 n 1138 | 0.815 | fail |  |
| 3.5 | SPY first-hour range breakout (09:30 and 10:00 bars); C: QQQ net of 3 bp | A +2.37 t +1.26 n 1428; B +0.02 t +0.01 n 1204; C -1.17 t -0.68 n 2606 | 0.104 | fail |  |
| 4.1 | SLV opening-range breakout (09:30 bar, stop entry, exit 16:00); A gross, B net of 3 bp, C 2016-2020 gross | A +6.30 t +3.07 n 2494; B +3.30 t +1.61 n 2494; C +5.40 t +2.22 n 1150 | 0.001 | PASS | yes |
| 4.1-note | note on 4.1 (SLV opening-range breakout): not recommended | batch 5 refilled the rule from one-minute bars: SLV net -4.31 bp (t -2.12) at a conservative fill, GLD -2.58 bp (t -2.48). The half-hour test dropped days that broke both sides in one bar (whipsaw days, which lose) and assumed a fill at the level; mean slippage is 4.7 bp on SLV and 2.4 bp on GLD. |  | note |  |
| 4.2 | IEF opening-range breakout (09:30 bar, stop entry, exit 16:00); A gross, B net of 3 bp, C 2016-2020 gross | A +2.09 t +4.53 n 2553; B -0.91 t -1.96 n 2553; C +0.97 t +1.63 n 1170 | 0.000 | fail | yes |
| 4.3 | USO opening-range breakout (09:30 bar, stop entry, exit 16:00); A gross, B net of 3 bp, C 2016-2020 gross | A +5.37 t +1.80 n 2480; B +2.37 t +0.79 n 2480; C +7.46 t +1.59 n 1139 | 0.036 | fail |  |
| 5.1 | SLV opening-range breakout at realistic fills from one-minute bars, net of 2 bp (A conservative fill, B worst-case fill, C conservative 2016-2020) | A -4.31 t -2.12 n 2653; B -8.41 t -4.13 n 2653; C -4.40 t -1.82 n 1217 | 0.983 | fail |  |
| 5.2 | GLD opening-range breakout at realistic fills from one-minute bars, net of 2 bp (A conservative fill, B worst-case fill, C conservative 2016-2020) | A -2.58 t -2.48 n 2678; B -4.80 t -4.62 n 2678; C -1.43 t -1.04 n 1233 | 0.993 | fail |  |
| 6.1 | SPY bull put spread (5%/10% below, ~30 days) entered every week, bid/ask, t clustered by expiry month; B weeks 4.2 did not use; C 2023-2026 | A +0.04 t +2.44 n 401; B +0.04 t +2.42 n 347; C +0.04 t +3.87 n 200 | 0.007 | PASS | yes |
| 6.2 | SPY short put spread (2%/4% below, ~10 days; amendment A1) entered every week, bid/ask, t clustered by expiry month; B 2023-2026; C 3%/6% | A +0.02 t +0.87 n 399; B +0.03 t +1.19 n 196; C +0.03 t +2.04 n 394 | 0.193 | fail |  |
| 7.1 | fade the prior day's range with resting limits, exit 16:00, net; A SPY, B QQQ, C SPY 2021-2026 | A -0.65 t -0.45 n 2708; B -1.98 t -1.04 n 2693; C -1.83 t -0.93 n 1492 | 0.672 | fail |  |
| 7.2 | fade the prior day's range with resting limits, exit 16:00, net; A GLD, B TLT, C USO | A -2.33 t -1.93 n 2628; B -2.48 t -2.20 n 2674; C -0.19 t -0.07 n 2669 | 0.973 | fail |  |
| 7.3 | fade the prior day's range, exit at the close of the next half-hour bar, net; A SPY, B QQQ, C GLD | A -0.86 t -1.21 n 2623; B +0.22 t +0.22 n 2644; C -1.49 t -1.93 n 2607 | 0.887 | fail |  |
| 7.4 | prior close as a level after a gap (limit at the prior close, exit 16:00), net; A SPY, B QQQ, C GLD | A -2.23 t -1.13 n 1579; B -3.47 t -1.44 n 1619; C +0.73 t +0.46 n 1173 | 0.871 | fail |  |
| 7.5 | weekly open as a level (limit at the week's open, exit 16:00), net; A SPY, B QQQ, C TLT | A -3.11 t -1.08 n 719; B -5.12 t -1.41 n 694; C -3.68 t -1.68 n 577 | 0.859 | fail |  |
| 8.1 | selling the earnings straddle at archived bids on the 2019 Dow stocks (return on strike, bp; t clustered by expiry month); B 2023-2026; C minus a non-earnings placebo | A -44.25 t -1.82 n 709; B -85.99 t -2.68 n 417; C -21.50 t -0.89 n 709 | 0.966 | fail |  |
| 8.2 | drift after earnings: sign of the two-day reaction, held 20 days, stock minus SPY, net of 4 bp; B /reaction/ >= 3%; C 2023-2026 | A +8.07 t +0.38 n 729; B +31.79 t +1.01 n 350; C +22.93 t +0.82 n 433 | 0.353 | fail |  |
| 8.3 | run-up before earnings: stock minus SPY over the 5 days before, net of 4 bp; B 2023-2026; C minus a placebo window 30 days later | A +4.76 t +0.33 n 729; B -8.62 t -0.45 n 433; C -4.45 t -0.27 n 729 | 0.370 | fail |  |
| 9.1 | buy the one-sigma (VIX-implied) drop with a resting limit, exit 16:00, net; A SPY, B QQQ, C SPY 2021-2026 | A +0.50 t +0.11 n 454; B -4.98 t -0.99 n 535; C +0.34 t +0.06 n 255 | 0.457 | fail |  |
| 9.2 | sell the one-sigma rise with a resting limit, exit 16:00, net; A SPY, B QQQ, C SPY 2021-2026 | A -1.85 t -0.48 n 435; B -9.20 t -2.28 n 515; C -1.76 t -0.32 n 232 | 0.685 | fail |  |
| 9.3 | buy the one-sigma drop, exit the next session's 16:00, net; A SPY, B QQQ, C SPY minus the unconditional daily mean | A +12.80 t +1.43 n 454; B +3.66 t +0.43 n 535; C +6.82 t +0.74 n 454 | 0.076 | fail |  |
| 9.4 | buy the two-sigma drop, exit 16:00, SPY and QQQ pooled by day; B 2021-2026; C exit next 16:00 | A +15.07 t +1.38 n 119; B +8.05 t +0.46 n 51; C +20.25 t +1.03 n 119 | 0.084 | fail |  |
| 10.1 | event scan: E1 monthly option expiry, IWM-SPY, day window, higher than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A -1.27 t -0.14 n 72; B +16.43 t +2.30 n 60; C -26.54 t -2.17 n 132 | 0.557 | fail |  |
| 10.2 | event scan: E4 session before FOMC, XLY-XLP, day window, higher than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A -3.86 t -0.26 n 47; B +25.44 t +2.23 n 39; C -4.38 t -0.42 n 86 | 0.601 | fail |  |
| 10.3 | event scan: E5 session after FOMC, SPY, night window, lower than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A -14.76 t -1.33 n 47; B +23.26 t +2.31 n 39; C -3.18 t -0.30 n 86 | 0.908 | fail |  |
| 10.4 | event scan: E5 session after FOMC, XLY-XLP, night window, lower than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A -27.31 t -1.94 n 47; B +21.31 t +2.69 n 39; C -4.04 t -0.33 n 86 | 0.974 | fail |  |
| 10.5 | event scan: E6 CPI day, TLT, night window, higher than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A +6.05 t +0.62 n 70; B +15.62 t +2.09 n 58; C +5.92 t +1.65 n 128 | 0.269 | fail |  |
| 10.6 | event scan: E6 CPI day, IWM-SPY, night window, lower than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A -14.59 t -2.07 n 70; B +6.92 t +2.34 n 58; C -7.83 t -1.06 n 128 | 0.981 | fail |  |
| 10.7 | event scan: E10 session after a holiday, GLD, day window, higher than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A -8.59 t -1.12 n 52; B +18.73 t +2.11 n 40; C -0.05 t -0.00 n 92 | 0.869 | fail |  |
| 10.8 | event scan: E10 session after a holiday, IWM-SPY, night window, higher than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A -2.08 t -0.42 n 52; B +12.05 t +2.07 n 40; C -15.19 t -1.64 n 92 | 0.661 | fail |  |
| 10.9 | event scan: E10 session after a holiday, IWM-SPY, day window, lower than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A +11.42 t +1.21 n 52; B +24.94 t +2.66 n 40; C -18.32 t -1.24 n 92 | 0.114 | fail |  |
| 10.10 | event scan: E11 long-bond auction day, GLD, night window, higher than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A +11.12 t +1.79 n 210; B +15.92 t +2.65 n 128; C +28.73 t +3.44 n 338 | 0.037 | fail |  |
| 10.11 | event scan: E11 long-bond auction day, GLD, day window, lower than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund) | A -0.83 t -0.17 n 210; B +15.53 t +2.60 n 128; C +13.11 t +1.83 n 338 | 0.566 | fail |  |
