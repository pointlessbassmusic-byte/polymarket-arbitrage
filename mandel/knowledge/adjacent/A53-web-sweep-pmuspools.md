# Polymarket US paid-liquidity programs: what a resting quote earns from the pool, per market and per dollar quoted (web sweep 9, lane pmuspools)

- **Authors / kind:** venue documentation and live public API reads (Polymarket US, Kalshi), plus abstract-level reading of market-maker incentive studies: Clapham and co-authors on Xetra, Bellia and co-authors on Euronext Paris, Chan on dYdX, Heimbach and co-authors on Uniswap, Bartlett and O'Hara on Kalshi. Mandel's own Kalshi LIP test is the measured cousin.
- **Links:** https://docs.polymarket.us/incentives/liquidity.md · https://gateway.polymarket.us/v1/incentives · https://polymarket.us/rewards · https://docs.polymarket.us/faqs/metals-faqs.md · https://help.kalshi.com/incentive-programs/liquidity-incentive-program · https://arxiv.org/pdf/2307.03935
- **Coverage confidence:** 0.37 (11 of 30 cited web sources opened in full).
- **Date researched:** 2026-12-22. **How much was read:** the Polymarket US liquidity, incentives, metals, asset-price and price-history pages in full. The oil and gas, fee and changelog pages in part. The papers at abstract, introduction or conclusion level only. CFTC filings returned 403 and CME pages 503, so both were left alone. Books were sampled for 19 minutes, 03:28 to 03:47 UTC, 35 snapshots for each daily market.
- **Selected because:** the venue pays daily pools on markets that trade little, and it publishes the pool rules, the books, one-minute quote history and the settlement reference without a key. No Mandel row has measured these daily pools. T-820 and T-852 cover sports only and are blocked.

## What it says

- **The formula.** Once a second, at a random moment, the exchange reads the book. Each order scores its size times the discount factor to the power of its ticks from the best price. Each side is worth half the second. The walk stops at Target Size, counted over all makers. Orders beyond the walk score zero.
- **Max Spread is a test of the book.** The two prices where each side reaches Target Size may be at most twice Max Spread apart. If the book fails, nobody is paid and the second is forfeited, not shared out later.
- **A one-sided quote is paid.** There is no personal two-sided rule, no personal minimum size and no cap. Kalshi also scores the sides apart, but excludes any second in which either side misses the target.
- **Retail accounts qualify.** The program is listed as open with no signup. Rewards under 1 dollar are not paid. Rewards are calculated within 5 business days of the period's end and credited within 2 more.
- **An open rule question.** An earlier lane read the November filing in full and noted an optional reward cap and a 0.01% minimum volume term. The current docs page names neither. The filing could not be reopened. If the volume term is live, a quote that never fills may earn nothing.
- **Pools read today.** Gold daily 1,000 dollars, silver 750, WTI 500, natural gas 250. BTC up/down daily is 400 and the alt daily program 150. BTC above-day is 500 and FOMC buckets 200. The rewards page also shows a 15 dollar pool on gold 15-minute windows. No 15-minute crypto pool was listed.
- **What the daily markets settle on.** Gold and silver settle on Chainlink spot values, not on a futures price. WTI and natural gas settle on Chainlink's mid of the front-month NYMEX future. Each is one value at the end against one at the start, and a tie settles Up. The deep reference is therefore spot gold and silver, and CL and NG futures.
- **Subsidy per contract traded.** Over settled windows since the current pools began, pool dollars per contract were 3.5c on gold (27 windows), 5.0c on silver (27), 5.2c on WTI (19) and 6.9c on natural gas (19). On ETH the figure was 0.85c and on BTC 0.2c (41 windows each). Median gold volume was 27,853 contracts a window. These are totals for all makers, not the pay of one quote. They assume the whole pool is paid.
- **Spreads and one-sidedness.** The median one-minute spread in those windows was 1c on every asset except ETH, at 2c. The quote was wider than 6c or missing in 2.1% of gold minutes and 1.7% of WTI minutes.
- **What a marginal 100-contract two-sided quote would score.** In the evening sample the mean share was 1.9% on gold (median 0.5%), 1.8% on silver, 2.2% on WTI, 5.7% on natural gas, 4.3% on BTC, 14.6% on ETH, 18.9% on SOL and 24.2% on XRP. Held for a full day, those shares would be about 19 dollars on gold and 11 on WTI, on about 100 dollars of collateral. That is far too good to accept. It is an evening sample, it counts no fill loss, and the 150 dollar alt pool is shared by three markets.
- **How a pool is divided.** The rewards page says the pool is shared across the program's markets and never summed per market. So the 200 dollar FOMC pool covers 20 markets, about 10 dollars each a day if split evenly. In a verifier's snapshot no FOMC bucket that passed the book test would have paid a 100-contract quote the 1 dollar minimum. The pool day also runs midnight to midnight ET, so a daily window spans two pool days.
- **Qualifying depth is lopsided.** Gold's best bid held a median 13,980 contracts and its best ask 29,838, against a target size of 5,000. BTC held 10,550 at the best bid and 61 at the best ask.
- **Who the makers are.** No public endpoint shows maker identities or counts. Large even sizes at one price suggest a few firms. That is a guess.
- **Can a quoter hedge?** Partly. At daily moves of 1.62% on gold and 2.07% on WTI, 100 contracts at the open carry about 0.7 ounces or 24 barrels. CME lists a 1-ounce gold future and a 100-barrel micro WTI future (search summary only). So hedge granularity works for gold at retail size and does not for WTI, silver or natural gas. Futures also halt at 5:00 PM ET, when the daily window settles.
- **Published work.** A Xetra maker program raised that venue's liquidity and share, with no gain for the whole market: liquidity migrated. On Euronext Paris, more competition among makers cut spreads and small rebate changes did nothing. On dYdX one address took 48.02% of SOL rewards. Uniswap liquidity moved when mining rewards started, and losses to arbitrageurs exceeded fees in many large pools. Bartlett and O'Hara call Kalshi's pools negligible next to maker trading profit.

## Evidence quality

**Rating: mixed.** The rules, pools and settlement terms are primary venue records read today. The volume and spread figures come from the venue's own public counters and quote history. The share figures rest on 19 quiet minutes and prove nothing about a US session, a release or a fill. The papers are about other venues and were mostly read as abstracts. No paper found measures net maker income after rewards on a prediction market. The nearest measured result is Mandel's own: the Kalshi LIP test failed in all 10 categories, with a break-even share of 0.23 to 0.70 where fills lost money, against 0.003 to 0.09 achieved there.

## What Mandel adopts

- `pmus-daily-stale-touch-pickoff-replay`: run first. It needs no recorder and estimates the break-even share for four assets from settled windows, at the touch and one tick back.
- `pmus-daily-pool-marginal-share-census`: fifteen days of books to replace the 19-minute sample.
- `pmus-daily-quote-lag-to-reference`: how fast the pooled book follows its reference. A ninth non-member is the likely answer.
- `pmus-daily-pool-net-paper-quote`: pool income minus fill loss, forward, on paper. This is the lane's main claim.
- `pmus-fomc-pool-futures-filtered-quote`: quote only the side fed-funds futures support, judged on fill markout, since the pool share is under the payout floor at this size.
- `pmus-forfeited-seconds-fast-markets`: whether forfeited seconds cluster when pick-off is worst.

Dropped on verification: the thin-side quote (its first half is true by construction), the one-tick-back quote (best levels already fill Target Size), the futures hedge granularity test (settled by arithmetic), the pool elasticity slope (the exchange scales Target Size with the pool), and liquidity migration after Kalshi's program ends (four baseline days and a second change on the same night).

## What Mandel holds loosely or rejects

- The dollars-per-day figures above are held as a warning, not a forecast. Profit that size on 100 dollars, open to anyone, usually means the fill loss or a rule has been missed.
- The claim that professionals already compete the pool away is the honest prior. Gold's book supports it. The alt books do not, on this small sample.
- BTC up/down daily is rejected as a pool play. At 0.2c per contract traded the pool cannot cover a one-tick loss on ordinary fills.
- The hourly and 15-minute pools are not proposed. Gold pays 60 dollars a day on hourly windows and 15 on 15-minute ones. The 1 dollar payout floor and the refresh speed both cut against a small account.
- Range and above ladders are left out of the net tests. The pool is shared across a program's markets, but whether it is split evenly over up to 65 strikes is not stated, and a wrong guess would change the answer many times over.
- The Market Maker Program is by application and is not studied. Trading only to meet a volume term is rejected.
- Maker rebates are out of reach, since they start at 10,000,000 dollars of 30-day maker volume.

## Design implications

- Save `/v1/incentives` once a day, before the windows open. Settled gold daily windows were not returned when queried, so past parameters cannot be recovered later.
- Always add the test order to the book before computing its share. Always walk whole price levels, and read each market's tick size.
- Report the break-even pool share next to the achieved share. Those two numbers decide a program before any profit model is needed.
- Cap simulated fills with the public trade counter. The counter is unsigned, so a fill also needs the touch to move through the price.
- Divide a pool by the number of markets in its program, and count income and the 1 dollar floor per market and ET date.
- Keep pool income in its own column. The exchange cut pools several times in 2026, so an edge that lives only on the pool ends when the pool does.
- Check the stamps on the price-history and asset-price endpoints against each other before any lag study.
- Only a live account can confirm the share model, through its own earnings endpoint. That is a later question for the user and the pre-live gate, not for this sweep.

## Sources used

- Polymarket US Liquidity Incentive Program: one random book snapshot per second; score = discount^ticks x size; Target Size counted over all participants; Max Spread is a half-width test of the book; failed seconds are forfeited; a one-sided quote still earns; no cap per person; under $1.00 not paid; calculated within 5 business days and credited within 2 more (full): https://docs.polymarket.us/incentives/liquidity.md
- Incentives API fields: rewardPool is the total pool for the period in USD; maxSpread in dollars; public endpoint, 5 requests a second (full): https://docs.polymarket.us/api-reference/incentives/overview.md
- Live programs read 2026-12-22: gold daily 1,000 (discount 0.3, target 5,000, max spread 0.03), silver 750 (target 3,000), WTI 500 (2,500), natural gas 250 (1,250), BTC up/down daily 400 (10,000), alt up/down daily 150 (2,000, max spread 0.05), BTC above-day 500 (discount 0.4, target 1,500), FOMC 200 (discount 0.25, target 5,000, max spread 0.045) (full): https://gateway.polymarket.us/v1/incentives
- Public book with sharesTraded counter; sampled 35 times from 03:28 to 03:47 UTC on 2026-12-22 for each daily market, and read once for each settled daily window (full): https://gateway.polymarket.us/v1/markets/cpausp-gold-updown-1d-2026-12-21-2315z/book
- Live rewards schedule; "Daily (per event)" is a per-day pool, midnight to midnight ET (read through a page extract) (full): https://polymarket.us/rewards
- Gold and silver windows settle on one Chainlink XAU/USD or XAG/USD spot value at the end against one at the start; ties settle Up; daily window 6:15 PM to 5:00 PM ET, five a week (full): https://docs.polymarket.us/faqs/metals-faqs.md
- WTI and natural gas windows settle on the Chainlink mid of the front-month NYMEX futures; not a trade or a settlement price (read to the holiday calendar) (abstract): https://docs.polymarket.us/faqs/oil-gas-faqs.md
- Keyless OHLC history of the settlement references down to 1-second buckets (full): https://docs.polymarket.us/api-reference/asset-prices/overview.md
- Keyless one-minute history of best ask (Yes) and one minus best bid (No) for any market, including settled ones (full): https://docs.polymarket.us/api-reference/price-history/get-price-history.md
- Makers pay no fee; no maker rebate below $10,000,000 of 30-day maker volume; API taker 0.0695 with a 70% rebate through 2026-12-31 (first half of the page read) (abstract): https://docs.polymarket.us/fees.md
- Dated pool changes, for example MLB $20,000 to $12,500 a game on 2026-07-13 and politics $500 to $250 a day on 2026-07-03 (searched for rewards entries, not read whole) (abstract): https://docs.polymarket.us/changelog.md
- Kalshi LIP: one-fifth-of-target reference price, both sides must meet the target, $1 to $1,000 a day per market, most regular US members, ends January 1, 2027 (read through a page extract) (full): https://help.kalshi.com/incentive-programs/liquidity-incentive-program
- First 1,000 active liquidity rows on 2026-12-22: target 1,000 and discount 5000 bps on every series listed (abstract): https://api.elections.kalshi.com/trade-api/v2/incentive_programs
- Clapham, Gomber, Lausen, Panz 2018: a Xetra maker rebate raised that venue's liquidity and share but not turnover or liquidity of the whole market (summary read) (abstract): https://publikationen.ub.uni-frankfurt.de/files/46925/SSRN-id2970452.pdf
- Bellia et al. 2019, Euronext Paris: more competition among designated makers cuts spreads through lower adverse selection; small rebate changes do nothing tangible (abstract): https://publikationen.ub.uni-frankfurt.de/files/49242/SSRN-id3354400.pdf
- Chan 2023, dYdX rewards review: in SOL one address took 48.02% of rewards; rewards favour depth and uptime over traded maker volume (abstract, method and section 7 read) (abstract): https://arxiv.org/pdf/2307.03935
- Heimbach, Wang, Wattenhofer 2021: Uniswap liquidity moves between pools mostly when liquidity mining starts (abstract, section 6 end, conclusion read) (abstract): https://arxiv.org/pdf/2105.13822
- Fritsch and Canidio 2024: losses to arbitrageurs exceed fees in many of the largest Uniswap pools (abstract): https://arxiv.org/pdf/2404.05803
- Bartlett and O'Hara: Kalshi makers net 0.82c a contract on broad-based markets and 1.91c on single-name; LIP pools called negligible against that; large firms partly deterred by the lack of a hedge (introduction read) (abstract): https://conference.nber.org/conf_papers/f243677.pdf
- Jornell, Perez, Saguillo 2026: about 160,000 international Polymarket contracts; states that it does not separate rewards from other forces (abstract, introduction, section 2.1 read) (abstract): https://dspace.networks.imdea.org/bitstream/handle/20.500.12761/2065/Polymarket_Initial_Liquidity-3.pdf?sequence=1
- CME 1-Ounce Gold futures, 1 troy ounce (page returned 503; search summary only) (snippet): https://www.cmegroup.com/articles/faqs/faq-1-oz-gold-futures.html
- CME Micro WTI futures, 100 barrels (page returned 503; search summary only) (snippet): https://www.cmegroup.com/markets/energy/crude-oil/micro-wti-crude-oil.contractSpecs.html
- Amended Market Liquidity Incentive Program filing; 403 this run. An earlier Mandel lane read it in full on 2026-12-16 and recorded an optional Reward Cap and a 0.01% minimum volume requirement (not opened): https://www.cftc.gov/filings/orgrules/rules11032642173.pdf
- Kalshi LIP historical test: FAIL in all 10 categories; 100-lot share 0.003 to 0.212, break-even share 0.23 to 0.70 where fills lost money (full): /home/user/pointless-repo/docs/LIP_HIST_2026-10-03.md
- incentives/overview.md, access list: Liquidity Incentive Program is open, no signup or application (full): https://docs.polymarket.us/incentives/overview.md
- Kalshi incentives essay, UFO Holdings Substack, opinion with no measured earnings (full, page extract): https://ufoholdings.substack.com/p/kalshis-new-liquidity-incentives
- Chainlink Data Streams market hours (partial): https://docs.chain.link/data-streams/market-hours.md
- Dalen 2026, design for measuring incentives and market makers, synthetic data only (abstract): https://arxiv.org/abs/2604.10005
- Burgi, Deng and Whelan, Makers and Takers on Kalshi (abstract): https://www.ifo.de/en/cesifo/publications/2025/working-paper/makers-and-takers-economics-kalshi-prediction-market
- Malinova and Park, Subsidizing Liquidity (snippet; the open copy returned 403): https://core.ac.uk/download/205753229.pdf
- Polymarket US December program filing (snippet; not opened after the CFTC site returned 403): https://www.cftc.gov/filings/orgrules/rules12072666003.pdf

