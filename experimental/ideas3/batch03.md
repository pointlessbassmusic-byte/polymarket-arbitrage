# Program 3, batch 3 (written before any fetch or score, 2026-12-21)

Registry check (harness names and claim text, ledger fetched today): quad witching appears only as a straddle (volatility)
test (macro_triple_witching_straddle), not a price reversal; no theory on commodity roll windows, gold's festival season,
or Treasury coupon/maturity cash days. Relative-volume momentum is registered for equities (b13_volume_b_rvol_momentum);
3.5 is a variation on crypto hourly volume shocks.
Three-part bar (PROGRAM.md). Archived ETF prices end 2026-09-30. No result is printed before all five are recorded.

3.1 Quad-witching reversal: index funds and option hedgers trade at the close of the quarterly expiry Friday (third
    Friday of March, June, September, December); Monday reverses Friday. OLS of SPY's Monday return on its witching-
    Friday return. A: 2005-2026, slope t <= -2. B: 1994-2004, t <= -1. C: QQQ 2005-2026, t <= -1.
3.2 Treasury cash days: on a day when maturing Treasuries (bills, notes, bonds, by maturity date) exceed new issues
    settling (by issue date), holders get cash to reinvest. Net cash ($bn) on the 15th and the last business day of each
    month, z against the trailing 24 such days. IEF's return that day on z. A: 2003-2026, HC1 slope t >= 2.
    B: 10-year yield change (DGS10) on those days, 1990-2002, slope t <= -1 (yields fall). C: TLT 2003-2026, t >= 1.
    Bills from FiscalData (batch 1 extract); notes and bonds from the archive's treasury-auctions file.
3.3 Commodity roll window: index and fund rolls (business days 5-9 of each month) sell the front oil contract. USO's
    return on those days against other days. A: 2006-2026, Welch t <= -2. B: front-month crude (CL=F, continuous)
    2001-2005, t <= -1. C: DBC 2006-2026, t <= -1. (CL=F splices contracts at rolls; noted, not corrected.)
3.4 Gold festival season (unrelated): Indian wedding and festival buying, August to November. GLD's monthly return in
    those months against the others. A: 2005-2026, Welch t >= 2. B: gold futures (GC=F) 2001-2004, t >= 1. C: SLV
    2006-2026, t >= 1.
3.5 (variation of b13_volume_b_rvol_momentum) Crypto volume shocks reverse: an hour whose Coinbase BTC-USD volume is more
    than 3 sd above its trailing 168-hour mean; the next 24 hours' return signed by that hour's return (positive = it
    continued). A: 2022-2026, t <= -2 (reversal). B: 2019-2021, t <= -1. C: ETH-USD 2024-2026, t <= -1.

## After scoring (the registration above is unchanged)
All five fail. 3.1 witching Monday reversal: none in 2005-2026 (slope -0.07, t -0.24; 1994-2004 t -1.77). 3.2 Treasury
cash days: no lift in IEF (t -0.50). 3.3 oil roll window: USO not weaker (t +0.17). 3.4 gold festival season: GLD flat
(t +0.08). 3.5 crypto volume shocks: they CONTINUE rather than reverse, in every part (BTC 2022-26 +13 bp, t +1.22;
BTC 2019-21 +25 bp, t +1.29; ETH +31 bp, t +1.74); each part is under 2 alone. Queued for a fresh reversed test
(continuation) on a new asset and era: SOL-USD and BTC 2016-2018 from Coinbase.
