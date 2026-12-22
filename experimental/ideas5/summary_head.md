# Ideas program 5 (execution first): summary (closed 2026-12-22)

{N} tests in 10 batches. The theme limits were relaxed; the safety and pre-registration rules were not. Every test named
its fills and one part was net of costs. **Two passed the bar. One was an artefact and is withdrawn; the other is a marginal
pass on forward paper record.** Nothing here is ready for money. BH at q 0.10 keeps {RANK} p-values within program 5
and {JK} of {JN} jointly with programs 1 to 4.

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
