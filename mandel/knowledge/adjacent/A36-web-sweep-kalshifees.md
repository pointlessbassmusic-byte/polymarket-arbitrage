# Venue fee and incentive changes and what they do to the measured maker edges (web sweep 3, lane kalshifees)

- **Authors / kind:** venue records and rule filings, no papers. Kalshi's public API (series, series fee change log, incentive programs), Kalshi's fee rounding and LIP pages, Kalshi's DLP filing, Polymarket US's fee page, reward schedule and three CFTC filings, and the international Polymarket maker rebate page (read-only reference). Repo results 15 and 24 and the LIP test for the measured side.
- **Links:** https://api.elections.kalshi.com/trade-api/v2/series/fee_changes?show_historical=true · https://api.elections.kalshi.com/trade-api/v2/incentive_programs · https://docs.kalshi.com/getting_started/fee_rounding.md · https://docs.polymarket.us/fees · https://polymarket.us/rewards · https://www.cftc.gov/filings/orgrules/rules11032642173.pdf
- **Coverage confidence:** 0.87 (13 of 15 cited web sources opened in full; Kalshi's fee schedule PDF returned 429 and its Volume Incentive Program page returned 404, both left alone).
- **Date researched:** 2026-12-16. **How much was read:** the Kalshi API answers in full (one page of 1,000 upcoming incentive programs plus filtered reads; paging further hit 429 and was stopped), the full text of the Kalshi DLP amendment and both Polymarket US Liquidity Provider filings and the amended Market Liquidity Incentive Program, the whole Polymarket US fee page, and the 217 programs embedded in polymarket.us/rewards.
- **Selected because:** Kelly reported that Kalshi now returns fee_multiplier 1 where the tests expected 0.5. The touch maker's measured edge (+0.80c at the queue front, about 0 on strict fills) is smaller than most fees, so a dated fee change can flip it.

## What it says

- **Kalshi changed the MLB fee twice.** The series fee change log has 125 dated records from 2025-10-04 to 2026-12-14. KXMLBGAME ran at fee multiplier 1 from 2025-10-04, 0.5 from 2026-08-07, and 1 again from 2026-12-14 01:16Z. Eighteen MLB prop series went to plain quadratic at 0.5 on 2026-08-07, and seventeen came back to 1 on 2026-12-14 (KXMLBEXTRAS has no restore record). [Verifier: corrected from 'seventeen ... and back'.] On 2026-12-16 the series endpoint shows KXMLBGAME, KXNHLGAME, KXNFLGAME, KXNBAGAME, KXATPMATCH and KXFED all at quadratic_with_maker_fees, multiplier 1. This confirms Kelly's report. The repo's fallback table KNOWN_FEE_MULTIPLIERS still says 0.5 for KXMLBGAME. The live KalshiClient.fee_multiplier reads /series and gets 1, but the offline studies (`sportsbot kalshi-touch`, the Kalshi market backtest, twobook) read the static table, so they cost every MLB game at 0.5. That includes games before 2026-08-07, when the real multiplier was 1. [Verifier: clarified.]
- **Result 24 was measured inside the half-rate window.** Its 396 games run from 2026-09 to 2026-10-12, net of a maker fee at 0.5. Restoring 1 adds 0.0175 x 0.5 x p(1-p) a contract, up to 0.22c at p = 0.5. That is about a quarter of the front-of-queue +0.80c and more than the strict +0.14c.
- **Kalshi formulas.** Taker 0.07 x mult x C x p(1-p). Maker 0.0175 x mult x C x p(1-p) on series whose fee type includes maker fees; plain quadratic series charge makers nothing. The 0.0175 coefficient is still known only from secondary sources, because the fee schedule PDF refused us.
- **Kalshi fee rounding.** The trade fee is the model fee rounded up to six decimals. Direct members' balances are aligned to $0.0001, non-direct (FCM) members' to $0.01. Rounding overpayment goes into a fee accumulator kept per order across taker and maker fills, and is rebated in whole units. A one-contract maker order through an FCM pays a full cent.
- **Kalshi incentives a small account can see.** The LIP pays $1-$1,000 per market per day for two-sided depth at one fifth of a Target Size between 100 and 20,000, with snapshots once a second. Its help page gives a sunset date of January 1, 2027. The upcoming programs listed today all use target 1,000 and discount factor 0.5, with rewards of $50-$515 a period (centi-cents per the API docs). None has ever been posted on KXNHLGAME, KXNBAGAME or KXMLBGAME. KXFEDDECISION had 22 "long_dated" LIP programs (May to July 2026, $70-$265 a period) and 3 volume programs. KXBTC15M ran $20 volume programs per 15-minute window on 2026-05-09 to 05-12.
- **Kalshi programs a small account cannot use.** The DLP needs a Market Maker Agreement and bids for weekly rewards. Its filing lets Kalshi cut incentives so no trade has net-negative maker plus taker fees. The Taker Rebate Program (repo note from yesterday's venue lane) starts at 2M monthly effective volume.
- **Polymarket US fees.** Fee = theta x C x p x (1-p). API takers pay 0.0695; app takers 0.11 to 0.0695 by volume. Makers pay nothing, and maker rebates are zero below $10,000,000 of 30-day maker volume. A 70% API taker rebate runs from 2026-11-21 to 2026-12-31, which puts the API taker at about 0.0209 for that promotional window. A combo taker surcharge of 0.60 x p^8 x C x p(1-p) starts 2026-12-17.
- **Polymarket US rewards.** The Market Liquidity Incentive Program enrols everyone. Each second one random snapshot is scored as discount factor to the power of ticks from the best price, times size, within Target Size. The pool is "the total amount paid out for a time period, shared across the program's markets". Optional Max Spread, Reward Cap and a 0.01% minimum volume can apply. Of 217 programs posted today, Live periods hold 27,160 of 39,932 pool units (68%) and Day-of 1,321. NHL Regular Moneyline Live has 265 against 25 Day-of; NFL Spreads Live 4,000 against 7 Day-of. Each live-period pool pays most where in-play pick-off risk is highest. The separate Liquidity Provider Program needs $1,000,000 of monthly notional and bars its members from the published rebates.
- **International Polymarket (reference only).** Maker fee 0; rebates 0% below $200,000 of maker weighted volume. Sports taker rate is now 0.05 and economics and weather 0.01, which differs from the rates in the repo guide.

## Evidence quality

**Rating: mixed.** The fee and incentive facts are primary venue records read today and are exact for today. They change often: Kalshi changed MLB fees twice in four months and Polymarket US runs a dated promotion. The fee change log only shows new values, so the fee before a series' first record is unknown. Only 21 of its 103 series have more than one record. Eighteen of those are the MLB pair of dates and two are NCAAF records with no change, so a pooled panel of changes comes down to about one event. [Verifier: added.] The Polymarket US page defines its periods: Early runs from listing to 6 h before the event, Day-of from 6 h before to the start, Live from the start to settlement, and Daily from midnight to midnight ET. Pools for periods of different lengths are summed in the 68% figure, so it is a share of posted dollars, not dollars per hour. Rewards under $1.00 a period are not paid. [Verifier: corrected.] No paper measures fee pass-through on these venues; every candidate below is a test, not a finding.

## What Mandel adopts

- `kalshi-mlb-touch-net-at-restored-fee-2027`: Result 24 rerun on 2027 games at fee multiplier 1; MLB stays a Kalshi touch arm only if strict fills stay positive.
- `pmus-maker-test-promo-split`: split the live $1 Polymarket US maker test at the end of the API taker rebate, since its verdict window sits inside the promotion.
- `kalshi-mlb-fee-cut-touch-passthrough`: the 2026-08-07 MLB fee cut as a natural experiment for pass-through, against ATP and WTA.
- `kalshi-fee-rounding-min-size-maker`: confirm the $0.0001 rounding on the first direct-API maker fills before any Kalshi $1 maker runs.
- `kalshi-fed-long-dated-lip-futures-anchor`: the LIP on far-dated FOMC buckets with a fed-funds futures filter, the one place a reward meets a deep reference.
- `pmus-api-rebate-promo-flow-diff`: public trade counts across the promotion end, Kalshi as control (an instance of T-796).
- `kalshi-lip-sunset-touch-spread`: what the LIP did to everyone's spread, read from its program sunset.
- `pmus-reward-yield-census`: reward yield per contract-hour at the touch for all 217 programs, the missing numerator of T-820.
- `pmus-live-reward-vs-inplay-pickoff`: whether the Live pool pays for being picked off on goals.
- `kalshi-fee-change-panel-spread-passthrough`: a method row pooling every dated Kalshi fee change.

## What Mandel holds loosely or rejects

- Reward farming as a strategy stays rejected. The Kalshi LIP test failed in all 10 categories (break-even share 0.23-0.70 against 0.003-0.09 achievable). Nothing read today changes the pool sizes or the crowding.
- Kalshi's volume incentives are not proposed. The 15-minute crypto program ran four days and the 15-minute markets already failed three strategies. A volume reward also invites trading for the reward, which Mandel does not test.
- Polymarket US maker rebates and the Liquidity Provider Program are out of reach: $10,000,000 and $1,000,000 a month.
- A fee holiday or zero-fee series (several politics and crypto-year series on Kalshi) is not proposed alone: price-only rules there start from a negative base rate whatever the fee.
- Kalshi against Polymarket US on the same games, net of each fee, is already the queue study's job. Not duplicated here.
- The international book's rebates are cited for context only.

## Design implications

- Store fees as dated schedules read from /series/fee_changes, not constants. KNOWN_FEE_MULTIPLIERS = 0.5 for KXMLBGAME is now wrong for 2027 and was wrong for games before 2026-08-07. (The MLB fee test checks only the fee arithmetic at 0.5, not the table. Verifier: corrected.)
- Every maker result must carry the fee regime it was measured under, and be re-costed when the regime changes before it is cited.
- Cost minimum-size Kalshi orders with the fee rounding rule of the account type actually used. The FCM route costs a whole cent per one-contract order.
- Mark promotion dates (Polymarket US API rebate to 2026-12-31) and sunset dates (Kalshi LIP 2027-01-01) as events in the ledger. A live test inside a promotional window must report both sides of the end date.
- Reward pools belong in their own column, after fees, and only when the published parameters were saved before the data.
- Watch for pass-through: a fee cut can leave the net maker edge unchanged if competing makers tighten.

## Sources used

- Kalshi API, series endpoint, read 2026-12-16 (full): https://api.elections.kalshi.com/trade-api/v2/series/KXMLBGAME
- Kalshi API, series fee change log (full): https://api.elections.kalshi.com/trade-api/v2/series/fee_changes?show_historical=true
- Kalshi API, incentive programs (full; first page plus filtered reads): https://api.elections.kalshi.com/trade-api/v2/incentive_programs
- Kalshi API docs, Get Incentives (full): https://docs.kalshi.com/api-reference/incentive-programs/get-incentives.md
- Kalshi docs, Fee Rounding (full): https://docs.kalshi.com/getting_started/fee_rounding.md
- Kalshi help, Liquidity Incentive Program (full): https://help.kalshi.com/incentive-programs/liquidity-incentive-program
- Kalshi help, Volume Incentive Program (not opened, 404): https://help.kalshi.com/incentive-programs/volume-incentive-program
- Kalshi fee schedule PDF (not opened, 429): https://kalshi.com/docs/kalshi-fee-schedule.pdf
- KalshiEX, DLP Market Making Program amendment, 2026-10-14 (full): https://www.cftc.gov/filings/orgrules/rules10142633803.pdf
- Polymarket US fee page (full): https://docs.polymarket.us/fees
- QCX LLC d/b/a Polymarket US, Amended Market Liquidity Incentive Program (full): https://www.cftc.gov/filings/orgrules/rules11032642173.pdf
- QCX LLC, Liquidity Provider Program, December filing (full, incentive sections redacted): https://www.cftc.gov/filings/orgrules/rules12032662223.pdf
- QCX LLC, Liquidity Provider Program, November filing (full, incentive sections redacted): https://www.cftc.gov/filings/orgrules/rules11032642168.pdf
- Polymarket US rewards schedule (full): https://polymarket.us/rewards
- Polymarket (international) maker rebates (full): https://docs.polymarket.com/market-makers/maker-rebates.md
- Repo: docs/EDGE_VERDICT_2026-09-23.md Result 24, docs/KALSHI_TOUCH_RESULT_2026-10-14.md, docs/LIP_HIST_2026-10-03.md, docs/GO_LIVE_PLAN_2026-12-10.md, sportsbot/exchanges/kalshi.py.
