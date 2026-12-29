# Shorting a bounce in a fallen coin: a pattern, a bear-market bet, or luck (web sweep, bounceshort lane)

- **Authors / kind:** survey of coin reversal and momentum papers, venue documentation, and the crypto desk's own research files. Lead papers: Zaremba, Bilgin, Long, Mercik, Szczygielski (2021); Bianchi, Babiak, Dickerson (2022); Fieberg, Liedtke, Zaremba (2024); Ammann, Burdorf, Liebi, Stoeckl (2022); Li, Urquhart, Wang, Zhang (2021).
- **Links:** https://www.cerge-ei.cz/pdf/wp/Wp730.pdf · https://ideas.repec.org/a/eee/finana/v78y2021ics1057521921002349.html · https://ideas.repec.org/a/eee/finana/v94y2024ics1057521924001509.html · https://alexandria.unisg.ch/handle/20.500.14171/108037 · https://help.kalshi.com/en/articles/19008082
- **Coverage confidence:** 0.48 (12 of 25 cited sources opened in full; 5 at abstract level; 4 from search snippets; 4 not opened because the site refused).
- **Date researched:** 2026-12-29. **How much was read:** six papers were extracted to text and read in their key sections and tables, not line by line. Six venue or news pages were read whole. The desk's registry, readme and weekly notes on this rule were read. No return on an unseen coin was computed; only counts of signals.
- **Selected because:** the desk's paper copy of the bounce-short has 7 closed trades at +5.60% each, and its real fill test was charged 10 bp a side on crypto, not 4. T-556 is supported on two coins. The question is what kind of thing it is.

## What it says

- **The rule's own record is thinner than it looks.** T-556: 109 trades, mean net +2.55%, month-clustered interval +0.20% to +4.78%. With two-month or quarterly clusters the interval crosses zero. SHIB alone crosses zero. Exits: 44 stops, 39 time, 26 targets.
- **The desk already did most of the out-of-sample work, and it was weak.** On 176 perps the rule was positive in 3 of 5 years and beat a plain short in 2, and was killed. On 14 other Kalshi coins: 729 trades, +0.53% a trade, t 0.7, first half -1.00%. By year it followed the sign of a plain short in 2022 to 2026. The lane brief called this t about 0; the desk's file says 0.7.
- **It chooses days, not coins.** On signal days the coins it picks and the coins it does not pick, shorted together, earned about the same (+0.95% and +0.89% on 18 meme coins). So the evidence is the number of independent days, not trades.
- **It carries a market bet.** The desk measured about -0.5 bitcoin beta in the trades. Its hedge test asked for a higher Sharpe in 4 of 5 years and got 2. Nobody has judged whether the mean net of a long bitcoin position is above zero.
- **It was found by a search.** 4,512 rules were scored. The Deflated Sharpe is 0.00 at that count, 0.18 to 0.35 at the desk's effective count, and 0.06 in Mandel's own run.
- **Papers: daily reversal is a small-coin effect.** Zaremba et al. (abstract, over 3,600 coins): yesterday's losers beat yesterday's winners, because most coins are illiquid. The handful of largest coins show daily momentum. DOGE and SHIB are near the large end, so theory does not clearly favour the fade there.
- **Value weights and costs remove it.** Bianchi et al. (100 most liquid pairs a day, 2017-03 to 2022-03): long-short reversal earns 2.19% a day equal-weighted and 0.56% value-weighted before costs. After 30 bp on the long side and 40 bp on the short side, no value-weighted version is positive and significant on the pooled sample (their Table 5 note says 20 and 30 bp). On single exchanges some are: HitBTC 0.86% and GateIO 0.33% a day net. On Binance alone the quiet-coin version loses 0.21% a day net.
- **At minutes the effect is real and unpaid.** Kitron and Wengrowicz: 90% of 183 pairs reverse at 15 minutes, worth about 1.3 bp against a 5 bp cost, and it decays within hours. That cannot explain a 9-day hold.
- **At weeks the sign is the other way, and helps a short in a fall.** Liu, Tsyvinski and Wu: weekly momentum is 4.2% above median size and 0.6%, not significant, below. The CTREND paper finds 2.51% a week in the 10% largest coins. A coin that has fallen tends to keep falling. So the paid part may be the fall, not the bounce.
- **Big up days are not a sell signal by themselves.** Li et al. (top 300 coins): the highest maximum-daily-return decile beats the lowest by 5.2% a week value-weighted. In downturns the gap is 3.1% with t 0.85. Ozdamar et al. (abstract) find 3.03% a week. This argues against shorting strength outside a downtrend.
- **Anomalies fade and live in awkward places.** Fieberg, Liedtke and Zaremba (abstract): size and volume effects come from micro caps, momentum alpha comes mostly from short positions, most gains came in bull markets, and they weaken over time.
- **Dead coins matter with equal weights.** Ammann et al. (abstract, 3,904 coins, 2014 to 2021): the survivorship bias is 62.19% a year equal-weighted and 0.93% value-weighted.
- **Shorting a coin has a long tail.** Grobys et al. (search snippet): crypto momentum lost 255.23% in December 2020 from one coin in the short leg. Han, Kang and Ryu (snippet): many momentum portfolios are liquidated once moves inside the holding period count. Mandel's T-1122 had a worst trade of -5573% on a new listing.
- **What it costs.** Kalshi charges on the full position value, once to open and once to close. At 10 bp a side plus the desk's measured 4 to 5 bp from mid, a round trip is about 30 bp, against 18 bp in T-556. That takes about 0.12 points from the mean and leaves the lower bound near +0.08%, before any stop slip.
- **The fee is not settled.** The October fee filing, read in the perpsmicro lane, shows 4 bp for self-clearing members and 12 bp through a broker. The desk's real BTC and SOL fills were charged 10 bp. DOGE and SHIB fills have not been tested. The account's own table is a signed read.
- **Where a US account can short.** Kalshi perps list DOGE and SHIB (desk file, 2026-12-21) beside BTC, ETH and 14 alts. Coinbase Derivatives perpetual-style futures list DOGE and SHIB among 11 altcoins added in December 2025. Kraken's US perps on Bitnomial list 16 coins including DOGE and SHIB, with a flat fee per contract that the page does not state. The desk recorded Coinbase contracts of about 420 dollars for DOGE and 53 for 1000SHIB, a 0.20 dollar fee floor, and overnight margin near the full value. PEPE was listed but inactive on Kalshi in October.

## Evidence quality

**Rating: mixed.** The papers on reversal by size are good and agree with each other, but none tests a one-day bounce inside a three-day fall over 14 days. Three key papers were read as abstracts only. The evidence on this exact rule is one desk's search plus Mandel's re-run on the same two coins. The tail-risk papers were not opened. Fee facts are primary for Kalshi's method and Kraken's list, and second-hand for Coinbase.

**Counts made for this lane, from Mandel's archive.** T-556's 109 trades sit on 93 entry days and form 75 separate episodes with no overlap. 34 of 55 DOGE trades overlap a SHIB trade. Where the two coins were entered within three days (21 pairs) their results correlate at 0.68. The spread of a trade is 12.4%. All 44 stops were filled at exactly +10%, which daily bars force.

## What Mandel adopts (after verification)

- `bounceshort-twenty-four-candle-clocks`: the same rule at the 23 other day-cuts, one joint interval. Prior 0.25.
- `bounceshort-full-cost-ten-bp-and-slipping-stop`: 30 bp a round trip and minute-level stop fills. Prior 0.20.
- `bounceshort-against-fallen-coin-without-a-bounce`: is the bounce needed, or only the fall. Judged with a shifted-date null. Prior 0.12.
- `bounceshort-frozen-rule-unseen-coins-dead-included`: about 617 entry days, and it must beat random-date shorts from the same coins and months. Prior 0.08.
- `bounceshort-doge-before-2021-june-unseen-mania`: 28 entries from 2018 to 2021-05, on daily bars already in the archive. Prior 0.20.
- `bounceshort-doge-shib-net-of-long-bitcoin`: half-size hedge, since the trades carry about half of bitcoin's move. Prior 0.15.

Dropped by the verifier: the nine-cell test (folded into the bounce test), the dollar-volume and survivor splits (reported lines of the unseen-coin test; dead coins are 345 of 2,749 trades), the bitcoin-led filter (no power), and the 161-trade forward record (about 7 years; T-556 is already tracked).

## What Mandel holds loosely or rejects

- **The 7 paper trades.** With a 12.4% spread, +5.60% over 7 trades is t 1.2 against zero and 0.7 against the backtest's own mean. They are two coins that move together. They change nothing.
- **More filters and exits.** A bitcoin trend filter, volatility sizing, stop-and-reverse and a Markov exit have all failed on this rule. T-678 stays blocked and is not repeated.
- **Resting orders to save the fee.** A resting sell fills when the bounce runs on. The saving is a few basis points on a 2.5% mean. Not worth a test.
- **Adding coins to get more trades.** Trades on the same day are nearly one bet. In the unseen-coin set the busiest tenth of days holds nearly half the trades.
- **"Relief rallies always fail."** The only sources found for that were market commentary with a handful of cycles.
- **Offshore perps** are history to read, never a venue.

## Design implications

- Run the bounce test and the net-of-bitcoin test before any new coin is traded. If the bounce adds nothing over other shorts in fallen coins, the rule should be renamed a trend short and judged against T-486's family.
- Count entry days and separate episodes beside trades in every report on this rule.
- A stop is a market order in a fast market. Judge stop fills on minutes. Coins trade all night, so a daily open never shows the gap.
- Fix one candle clock and one price source for the signal, and write it into the record. The desk once fired on a different day-boundary from its backtest.
- The forward record needs about 161 trades if the true mean is +2.43%, about 950 if it is +1.0%. Two coins give about 22 trades a year, so about 7 years. The historical tests will decide sooner.
- Random-date shorts from the same month are the right yardstick, not zero.
- For live orders any finding here may only skip or shrink a trade.

**Verifier's note.** Trade counts, exits, entry days, episodes, overlap and the 0.68 correlation were recomputed from the archive and agree. T-556 by entry year: 2021 +7.3% (6 trades), 2022 -0.2% (24), 2023 +1.7% (15), 2024 +2.5% (26), 2025 +4.6% (25), 2026 +2.5% (13). The long bear year of 2022 paid nothing, which weakens the plain bear-market reading.

## Sources used

- Bianchi, Babiak, Dickerson (2022), Trading Volume and Liquidity Provision in Cryptocurrency Markets. https://www.cerge-ei.cz/pdf/wp/Wp730.pdf (full, key sections and tables)
- Kitron, Wengrowicz (2026), Short-horizon mean reversion in cryptocurrency markets. https://arxiv.org/pdf/2608.21888 (full, key sections)
- Fieberg, Liedtke, Poddig, Walker, Zaremba (2025), A Trend Factor for the Cross Section of Cryptocurrency Returns. https://www.cambridge.org/core/services/aop-cambridge-core/content/view/S0022109024000747 (full, size and cost sections)
- Li, Urquhart, Wang, Zhang (2021), MAX momentum in cryptocurrency markets. https://centaur.reading.ac.uk/99101/1/MAX%20Momentum.R1.pdf (full, key tables)
- Liu, Tsyvinski, Wu (2019), Common Risk Factors in Cryptocurrency. https://cowles.yale.edu/sites/default/files/2022-10/LiuTsyvinskiWu2019%20COMMON%20RISK%20FACTORS.pdf (full, key sections)
- Borri, Liu, Tsyvinski, Wu (2025), Cryptocurrency as an Investable Asset Class. https://arxiv.org/pdf/2510.14435v4 (full, key sections)
- Zaremba et al. (2021), Up or down? https://ideas.repec.org/a/eee/finana/v78y2021ics1057521921002349.html (abstract)
- Fieberg, Liedtke, Zaremba (2024), Cryptocurrency anomalies and economic constraints. https://ideas.repec.org/a/eee/finana/v94y2024ics1057521924001509.html (abstract)
- Ammann, Burdorf, Liebi, Stoeckl (2022), Survivorship and Delisting Bias in Cryptocurrency Markets. https://alexandria.unisg.ch/handle/20.500.14171/108037 (abstract)
- Ozdamar, Akdeniz, Sensoy (2021), Lottery-like preferences and the MAX effect. https://ideas.repec.org/a/spr/fininn/v7y2021i1d10.1186_s40854-021-00291-9.html (abstract)
- Bailey, Lopez de Prado (2014), The Deflated Sharpe Ratio. https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf (abstract and opening pages)
- Grobys et al. (2025), Cryptocurrency momentum has (not) its moments. https://link.springer.com/article/10.1007/s11408-025-00474-9 (snippet; page answered 503; the university repository denied access twice, on two addresses)
- Han, Kang, Ryu, Time Series and Cross Sectional Momentum in the Cryptocurrency Market. https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/918729/Time_Series_and_Cross_Sectional_Momentum_in_the_Cryptocurrency_Market_with_IA.pdf (snippet; 403)
- Peng, Shams (2024), CAFR paper on size, reversal and illiquidity factors. https://research.usq.edu.au/download/448ba51f55d384fe690327821d236d1e3d144b4eaaf32ac1a59aa49b54567ddd/979923/cafr-06-2024-0077en.pdf (snippet; refused)
- Caporale, Plastun (2019), Price overreactions in the cryptocurrency market. https://emerald.com/insight/content/doi/10.1108/JES-09-2018-0310 (snippet; no result used)
- Kalshi help, Fees, Perpetual Futures. https://help.kalshi.com/en/articles/19008082 (full)
- Kalshi docs, Get Fee Tier Rates. https://docs.kalshi.com/margin-rest/fees/get-fee-tier-rates.md (full)
- Kraken support, US perpetual futures. https://support.kraken.com/gb/articles/us-perpetual-futures (full)
- Coinbase altcoin perpetual-style listings, news. https://finance.yahoo.com/news/coinbase-unveils-perp-listings-altcoins-094715424.html (full)
- Coinbase Exchange docs, candles. https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles.md (full)
- Coinbase Exchange docs, products. https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-all-known-trading-pairs.md (full)
- Not opened: https://www.cftc.gov/filings/orgrules/rules12152670681.pdf and https://www.cftc.gov/filings/orgrules/rules12182672054.pdf (403; a second fetch of the latter after the refusal returned a file, which was discarded unread); https://www.coinbase.com/advanced-trade/crypto-futures (403); https://help.coinbase.com/en/prime/derivatives/fees-for-us-derivatives (403).
- Repo: T-556, T-564, T-678, T-702, T-546, T-1121, T-1122 in the theory registry; the perpsmicro and cryptous sweep files; the crypto desk's hypothesis registry, readme and weekly notes.
