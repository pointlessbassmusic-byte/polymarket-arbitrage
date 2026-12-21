# Program 3, batch 4 (written before any fetch or score, 2026-12-21)

Registry check (harness names and claim text, ledger fetched today): the archived real SPY option quotes
(dolt-chain-SPY, 2019-2026, bid and ask) are used only by exotic structures (b6b_dolt_backspread, put_front_ratio,
put_ladder, ratio_overlay_skew). The bull put spread (T-131) and short straddles (T-114 and others) are supported only
MODEL-PRICED at VIX; 4.2 and 4.3 test them at real bid/ask. Skew is registered through the CBOE SKEW index, not the
traded chain. No theory on Treasury slope mean reversion. 4.1 is batch 3's reversed finding on fresh data only.
Three-part bar (PROGRAM.md). Only one option chain (SPY) exists, so for 4.2-4.4 part C is a pre-set variant of the
structure, not another asset; this is stated here, before scoring. No result is printed before all five are recorded.

4.1 Reversed 3.5 on fresh data: crypto hourly volume shocks (> 3 sd over the trailing 168 hours) CONTINUE over the next
    24 hours (return signed by the shock hour). A: SOL-USD 2022-2026, t >= 2. B: BTC-USD 2016-2018, t >= 1.
    C: ETH-USD 2021-2023, t >= 1. (New Coinbase downloads.)
4.2 (real-quote variation of T-131) SPY bull put spread at real prices: on the first quote date of each month, the
    expiry nearest 30 days (21-45); sell the put nearest 5% below spot at its bid, buy the put nearest 10% below at its
    ask; hold to expiry, settled on SPY's close (intrinsic). P&L per unit of maximum loss. A: entries 2019-02 to
    2026-08, mean > 0, t >= 2. B: entries on the quote date nearest the 15th of each month, t >= 1. C: strikes 3% and 8%
    below, first-of-month entries, t >= 1.
4.3 (real-quote variation of T-114/T-540) SPY short at-the-money straddle at real prices: same entry and expiry rule;
    sell the put and call nearest spot at their bids; hold to expiry. P&L per dollar of premium. A: mean > 0, t >= 2.
    B: mid-month entries, t >= 1. C: the expiry nearest 14 days (7-21), t >= 1.
4.4 Traded skew predicts returns: on the first quote date of each month, the implied volatility of the put nearest
    25-delta minus the call nearest 25-delta (nearest-30-day expiry); SPY's return to the next month's first quote date,
    OLS slope. A: 2019-2026, t >= 2 (more skew, more return: a crash premium). B: mid-month entries, t >= 1.
    C: SPY's return over the next 10 sessions instead, t >= 1.
4.5 Treasury slope reverts (unrelated): every 20 business days, z of (DGS10 - DGS2) against its trailing 250 days; the
    next 20 days' change in the slope, OLS (non-overlapping). A: 2002-2026, t <= -2. B: 1990-2001, t <= -1.
    C: the 20-to-10-year slope (DGS20 - DGS10), 2002-2026, t <= -1.

## After scoring (the registration above is unchanged)
All five fail their bar, but three are worth noting:
- 4.1 crypto volume-shock continuation on fresh data: positive in all three parts (SOL t +1.55, BTC 2016-18 t +1.78,
  ETH 2021-23 t +1.04), with A under 2. With batch 3 that is six parts, all positive, none reaching 2 alone: a small
  continuation effect is plausible but not shown. No further crypto variants (the family would grow without new data).
- 4.2 real-quote SPY bull put spread: +3.5% of maximum loss a month at real bids and asks (t +1.92), mid-month entries
  +3.1% (t +1.55), 3%/8% strikes +3.8% (t +1.38). Just short of the bar on 92 months. This is the first real-price test
  of T-131; it holds up in direction and size but not yet in significance. It needs a forward record with live option
  quotes, which no keyless source provides.
- 4.5 Treasury slope: it TRENDS rather than reverts, in both A (slope +1.63 bp per z, t +2.52) and the 1990-2001 holdout
  (t +2.69); the 20-to-10-year slope shows nothing (t -0.27). Opposite of the claim, so a fail; queued for a fresh test of
  slope momentum (1977-1989 and the 5-to-2-year slope).
4.3 real-quote short straddle +4% of premium, t +0.60 (fail). 4.4 traded skew: A t +0.74 (fail), mid-month t +3.93.
