# Program 4, batch 4 (off the intraday theme; written before any fetch of prices or any score, 2026-12-21)

Why: the one idea in program 3 that came close at real prices was the SPY put premium (4.2: +3.5% of maximum loss a
month, t +1.92; now PUTSPREAD forward). A premium that is real should show on other underlyings at their own quotes.
This batch tests that on the nine original sector SPDRs, which is both a replication and a way to more independent
bets a month (the readiness ladder's point 4).
Data: DoltHub post-no-preference/options (public, keyless, CC BY-SA 4.0; the source of Mandel's dolt-chain-SPY):
end-of-day put quotes with bid, ask and model delta for XLB XLE XLF XLI XLK XLP XLU XLV XLY, on the snapshot dates of
program 3's SPY entries (first quote date of each month, and the date nearest the 15th), 2019-02 to 2026-09.
Underlying closes from Mandel's archive (daily-history). dolt-volhistory (on disk) for implied and historical vol.
Disclosure: one probe query ran before this file was written. It returned row counts and expiry ranges per symbol for
one date (2023-03-01), no prices.
Registry check: Mandel's quote-priced option tests (T-550 and batch 6b) are SPY only; a registered implied-correlation
theory uses sector ATM implied vols from volhistory, model-based. Nothing sells sector puts at their own quotes.
Accounting (rule 4): cash-secured put excess return = (bid received - max(K - S_T, 0)) / K; the collateral's bill
interest is left out on both sides of every comparison, so every number is an excess over cash. Put spread: credit =
short bid - long ask; return = (credit - payoff) / (width - credit). A trade with credit <= 0 or a zero bid is not
made and is counted. Hold to expiry; settle on the underlying's close on the expiry date (the last close within 4
days before it). Expiry: nearest 30 days, within 21-45. Strikes by moneyness use the spot implied by the chain (the
strike of the put with delta nearest -0.50) so that fund splits cannot misalign strikes and closes; the settle price
is the archive close times (chain spot / archive close at entry), and a trade whose ratio changes by more than 20%
between entry and the next entry date (a split inside the trade) is dropped and counted.
Statistic: one number a month = the equal-weight mean over the sector funds traded that month; one-sample t over
months. Three-part bar as PROGRAM.md.

4.1 Sector put spreads earn a premium: sell the put nearest 5% below spot at its bid, buy the put nearest 10% below at
    its ask. A: first-of-month entries, monthly mean return on maximum loss > 0, t >= 2. B: mid-month entries, t >= 1.
    C: strikes by delta instead (short nearest -0.20, long nearest -0.10), first-of-month, t >= 1.
4.2 Sector cash-secured puts earn a premium: sell the put nearest 5% below spot at its bid. A: first-of-month, monthly
    mean excess return > 0, t >= 2. B: mid-month, t >= 1. C: the put nearest -0.20 delta, t >= 1.
4.3 The index put is richer than its sectors' puts (the correlation premium, at real quotes): SPY's cash-secured
    excess return minus the sector mean, same month, both at the put nearest -0.20 delta (equal delta, so the
    comparison is not driven by sectors being more volatile). A: first-of-month, mean > 0, t >= 2. B: mid-month,
    t >= 1. C: the puts nearest -0.50 delta, t >= 1.
4.4 Selling when implied vol is high in its own range pays more: for each fund-month, rank = (iv_current - iv_year_low)
    / (iv_year_high - iv_year_low) from the latest volhistory row at or before entry. Statistic: mean excess return of
    4.2's put on fund-months with rank >= 0.5 minus rank < 0.5, t clustered by month. A: first-of-month, > 0, t >= 2.
    B: mid-month, t >= 1. C: SPY alone on all its entry dates (both rules pooled, Welch), t >= 1.
4.5 Across sectors, a wider implied-minus-historical vol gap pays more: each month rank the funds by iv_current -
    hv_current; top three minus bottom three, 4.2's put. A: first-of-month, monthly mean > 0, t >= 2. B: mid-month,
    t >= 1. C: the -0.50 delta put, t >= 1.
Family note: 4.1-4.3 extend program 3's 4.2/5.4 family (now seven put-premium tests); the BH family is the program's.

## Amendment before any price was read (2026-12-21; the fetch is running, no quote has been looked at)
The spot rule above (strike of the -0.50 delta put) would put up to 1-2% of strike-grid error into every settle price,
which is large against a 5% out-of-the-money put. Tighter rule, same purpose: ratio = (strike of the -0.50 delta put)
/ (archive close at entry), snapped to the nearest of 0.5, 1, 2, 3, 4 when within 6% of it (a fund-date that snaps to
none is dropped and counted). Spot at entry = archive close x snapped ratio; settle = archive close at expiry x the
same ratio. A split inside the trade is detected as a different snapped ratio on the first fetched date on or after
the expiry (the last fetched date when there is none); such trades are dropped and counted.
4.4's clustered t is the dummy coefficient of an OLS of the return on (rank >= 0.5), standard errors clustered by month.

## After scoring (the registration and amendment above are unchanged)
- 4.1 FAIL: sector put spreads at their own quotes lose (-6% of maximum loss a month, t -1.58), and most months could
  not be traded at all: 1,576 fund-entries had no positive credit and 610 had a zero bid, so only 45 of 92 months had
  three funds to average.
- 4.2 FAIL: sector cash-secured puts at the bid earn nothing (-0.09% of strike a month, t -0.47).
- 4.3 PASS as registered, and explained away the same hour: SPY's put beat the sector mean by 0.50% of strike a month
  (t +5.44; +0.97% at the money, t +7.26). A t that high was treated as a leak. The check (batch04_check43.json,
  description only) found it: at mid prices the gap is -0.20% (t -2.21) and -0.04% (t -0.36). Sector puts in this
  end-of-day file are quoted 1.4% to 2.1% of strike wide, SPY 0.01% to 0.02%. The "premium" is the sectors' spread.
  At mids the sectors earn as much as SPY (+0.6% a month against +0.4%), so the premium exists but cannot be taken at
  these quotes. Note row 4.3-note added; 4.3 is not recommended for adoption.
- 4.4 FAIL: implied-vol rank does not sort put returns (t -0.97; SPY +0.35 on 25 high-rank entries).
- 4.5 FAIL: the implied-minus-historical gap does not sort sectors (t +0.71).
Meaning for the put-spread forward record: keep it on SPY. The premium is an index-liquidity product; on sector funds
the quoted spread takes all of it. (End-of-day quotes may overstate daytime spreads; that cannot be shown from this file.)
