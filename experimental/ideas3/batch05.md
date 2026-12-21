# Program 3, batch 5 (written before any fetch or score, 2026-12-21)

New data: Alpaca daily stock bars (SIP, split- and dividend-adjusted; the user's paper market-data keys, read-only,
data.alpaca.markets only). Alpaca stock history starts 2016, so index-change tests use effective dates 2016-2026 from
the archive's wikipedia-sp500-changes; removed stocks without Alpaca bars (often acquired) drop out, stated now.
Registry check (harness names and claim text, ledger fetched today): the post-addition reversal is registered (T-334,
b6c_events_index_addition_reversal, inconclusive); 5.1 is a different window (before the effective date), labelled a
variation. Nothing on index deletions, deleted-versus-added long-run returns, weekly puts at real quotes, or slope momentum.
Three-part bar (PROGRAM.md); where no second asset exists, part C is a pre-set variant (stated per test).
Returns are measured against SPY over the same window. No result is printed before all five are recorded.

5.1 (variation of T-334) Run-up before an addition takes effect: index funds buy at the close before the effective date.
    Added stock minus SPY from close(t-5) to close(t-1), t = effective date. A: effective dates 2021-2026, t >= 2.
    B: 2016-2020, t >= 1. C: the mirror, removed stocks over the same window, should fall (t <= -1; sign-flipped check).
5.2 Deletions rebound after forced selling: removed stock minus SPY from close(t) to close(t+5). A: 2021-2026, t >= 2.
    B: 2016-2020, t >= 1. C: the mirror, added stocks over the same window, should fall (t <= -1; sign-flipped).
5.3 Treasury slope momentum (batch 4's reversed finding) on fresh data only: every 20 business days, z of the slope
    against its trailing 250 days; the next 20 days' change in the slope. A: 10y-2y, 1977-1989, slope t >= 2.
    B: 5y-2y (DGS5 - DGS2), 1990-2026, t >= 1. C: tradeable form 2003-2026: when z > 0, hold a duration-neutral
    steepener (long IEF / 7.5, short TLT / 17 per $ of duration) for 20 sessions; mean return per window, t >= 1.
5.4 Weekly SPY puts at real quotes (variation of the variance-premium family): on the first quote date of each week, the
    expiry 7-14 days away nearest 10 days; sell the put nearest 2% below spot at its bid; cash-secured return
    (bid - max(K - S_T, 0)) / K at expiry. A: entries 2022-2026, mean > 0, t >= 2. B: 2019-2021, t >= 1.
    C: the put nearest 1% below, 2022-2026, t >= 1.
5.5 Deleted stocks beat added stocks over the following year (published for older samples): mean over effective dates of
    (removed minus added) return from close(t) to close(t+250), 2016-2025 effective dates. A: t >= 2. C and B are
    pre-set horizons: B 125 sessions, t >= 1; C 60 sessions, t >= 1. (Overlapping windows across events; t uses one
    observation per event.)

Amendment before any score (2026-12-21): Alpaca bars downloaded for 389 of 392 tickers (834,505 daily bars, 2015-11 to
2026-12-18). The extract (data/alpaca_sp500changes.jsonl.gz) is NOT committed: the repo is public and Alpaca market data
is licensed to the account holder. Re-fetch with `fetch3.py alpaca <symbols> 2015-11-01 2026-12-19 sp500changes`.
Alpaca's own rate limit (HTTP 429) was waited out, not treated as a refusal.

## After scoring (the registration above is unchanged)
All five fail the three-part bar.
- 5.1 additions run-up: A (2021-2026) +281 bp against SPY over t-5..t-1, t +3.85; B (2016-2020) -20 bp, t -0.49; the
  mirror on removed stocks -158 bp (t -2.27). A's p survives BH, but B points the wrong way, so it is not a pass.
  Check (batch05_check51.json, description only): the run-up is the announcement jump, not a drift. Close of the
  announcement day to the next close: +410 bp in 2021-2026 (t 6.5), +28 bp in 2016-2020 (t 0.9). Buying at the close
  AFTER the jump and selling at the close before the effective date earned +73 bp (t 1.12) in 2021-2026 and -62 bp
  (t -2.39) in 2016-2020. So there is no tradeable rule without knowing additions before they are announced. The
  announcement effect itself has grown a great deal since 2021.
- 5.2 removed stocks do not rebound (A -54 bp, t -0.89). 5.5 deleted minus added over a year: nothing (t -0.00).
- 5.3 slope momentum on fresh data: the fresh era 1977-1989 shows none (t -0.65), though the 5y-2y slope (t +2.48) and
  the TLT/IEF steepener (+2.7 bp a window, t +3.35) agree with batch 4. A fails, so the reversed claim is not confirmed.
- 5.4 weekly SPY puts at real bids: +14.8 bp a week cash-secured (t +1.68; 2019-21 t +1.20; 1% OTM t +1.80): positive
  everywhere, short of the bar, like the monthly put spread (4.2).
