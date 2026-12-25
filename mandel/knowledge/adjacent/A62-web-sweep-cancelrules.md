# When to pull a small resting order on a short binary (web sweep, cancelrules lane)

- **Authors / kind:** survey of stale-quote and limit order papers, Kalshi's own documents and the desk's records. Lead papers: Albers and co-authors (live maker orders on Binance); Young (Polymarket 15-minute quotes against Binance); Budish, Cramton and Shim (sniping); Aquilina, Budish and O'Neill (races); Bartlett and O'Hara (Kalshi makers); Lehalle and Mounjid (latency).
- **Links:** https://arxiv.org/pdf/2502.18625v2 · https://arxiv.org/pdf/2607.26245 · https://www.fca.org.uk/publication/occasional-papers/occasional-paper-50.pdf · https://conference.nber.org/conf_papers/f243677.pdf · https://arxiv.org/pdf/1610.00261
- **Coverage confidence:** 0.86 (25 of 29 cited sources opened in full; the rest at abstract level, from a search result, or not opened).
- **Date researched:** 2026-12-25. **How much was read:** the papers were downloaded as full text, and the abstract and the parts used here were read, not every page. The NBER copy of the race paper was refused and left alone; the FCA version was used. The Moallemi and Yuan download failed. No Kalshi price was fetched. No live fill was joined to spot. A small path check was run on about four to six hours of Coinbase trades.
- **Selected because:** the live coin sleeve's 60-second markout is -2.28c a contract (t -2.9) over 1,221 fills, and which bids fill decides the whole result.

## What it says

- **The headline mixes two books.** Of the 1,221 fills, 716 are on the nine coins that still trade. The other 505 are on currencies, metals, energy, yields and an index, which now run on paper. Our sums from the export: -0.86c a fill on the coins and -1.40c on the rest. A cancel rule for coins should be judged on the 716.
- **The PS-023 split was corrected.** It showed -7.2c on bids the price fell through and +14.9c on bids never touched. It used minute closes. With intra-minute lows PS-024 found that 84% of bids fill, at -0.32c a fill (first half of the days only; the second half was not read). The plan should start from about zero, not from -7c.
- **Such a split appears in a fair market too.** A bid fills when the price falls. So filled bids look worse than untouched ones with no sniper at all. That is the unavoidable part. Only a bid that was already stale when it was hit could have been saved. That is the avoidable part.
- **We would lose a pure race.** In the Budish model one maker cancels while N-1 firms snipe. In London a race holds 3.07 takes and 0.40 cancels on average, and the median race holds no cancel. On Polymarket's BTC 15-minute market, quotes answered a 5 bp Binance move after a median of 347 ms. Our bot looks once a second and does not read spot.
- **The taker fee may buy us time.** A Kalshi taker pays about 1.75c near one half. A bid that is stale by less than the fee is not worth taking. We call this the fee shelter. It lasts only while spot drifts. It is gone in a jump.
- **A path check shows how much hangs on that shelter.** We used 4.1 hours of BTC and 5.8 hours of ETH trades from a quiet holiday night. A model bid was placed half a cent under fair value at second 8. If takers act the moment fair value falls below the bid, no delay saves anything. If they wait for the fee, a cancel two seconds after fair value reaches the bid comes before 61% of those hits on BTC and 57% on ETH. So a two-second cancel beats a bit over half of the hits. One second gives 69% and 66%. Five seconds gives 45% and 40%. It also cancels about 10% of orders that never needed it. This is a model with overlapping starts on one night. It has no Kalshi data and proves nothing about profit. It also starts the bid below fair value by construction, which real streak bids often are not (next point).
- **A plain fair value sits below the real streak bid.** The market leans toward the reversal. PS-023's ask was 0.519 on average with a spread near 0.8c, and that side won 53.1%. So the average bid is near 0.51, while a no-drift fair value at the open is near 0.50. A rule that cancels when fair value is at or below the bid would then fire on many orders at once, with no stale quote. A basis error of a basis point also moves this fair value by a cent or more. The tests below therefore use the fall in fair value since the order went in, not its level.
- **Cancel rules have a poor record in real tests.** Albers and co-authors ran minimum-size maker orders on Binance. Cancelling on an adverse book imbalance gave -0.492 bp a trade against -0.471 without it, and the naive maker had -0.431. The rule caught slow changes and missed sudden ones. On 12 NASDAQ stocks a learned policy saved 0.210 bp of toxic cost on average, and added delay generally made it worse.
- **Queue place matters when the queue is long.** In the same Binance data, with a long near queue and a short far one, returns ran from -0.058 bp at the front to -0.775 bp at the back. With a short near queue it hardly mattered. The live bids join behind thousands of contracts on BTC and tens on ZEC.
- **Flow alone should not trigger a cancel here.** Bartlett and O'Hara find that one-sided flow predicts maker losses on single-name Kalshi contracts and not on broad ones (t 0.56). They reason that flow on a Bitcoin contract follows the recent price and does not know the end. That is at settlement, not at 60 seconds.
- **A few seconds can hold much of the trading.** IEX reports that 24% of its displayed volume traded in the 0.007% of the day when its warning signal was on. The SEC order quotes the exchange's own numbers.
- **Kalshi can cancel for us.** With order groups the venue pulls every order in a group once fills in a rolling 15 seconds pass a limit. Our own delay does not matter there. A group cancel only reaches orders on one exchange index.

## Evidence quality

**Rating: mixed.** The sniping theory is sound and the race data are strong, for stocks. The best maker evidence is one live experiment on a crypto perpetual. The one paired 15-minute crypto study is on the international Polymarket book and measures timing, not maker profit. We found no published cancel test on a binary venue that charges takers. Linnainmaa supports the wider point that small investors' poor results come largely from how limit orders fill; only its abstract was read.

## What Mandel adopts

- **spot-cancel-two-second-delay-streak-bid-replay:** the main test, on stored public trades and spot. What a late cancel saves and what it gives up.
- **removed-fill-mean-shadow-test-live-coins:** the smallest real-fill test, run as a shadow.
- **fair-below-bid-at-placement-skip:** the skip rule known before the order goes in, net of the usual streak lean.
- **avoidable-share-of-streak-fill-loss:** how much a spot-based cancel could reach. If it is under 1c, stop looking at spot cancels.
- **streak-bid-wait-time-split-thirty-seconds:** a shorter life that needs no spot feed. Now run on the replay first.
- **sibling-coin-fill-order-group-cancel:** let the venue pull the other coins after the first fill.
- **queue-ahead-over-opening-flow-skip:** skip when the queue is longer than the usual flow.
- **taker-burst-flat-spot-not-toxic:** what a cancel rule should ignore.

## What Mandel holds loosely or rejects

- Dropped on review: a skip on spot jumps. One half of the sample gives an error near 1c on a 1.5c claim.
- Dropped on review: BTC as the early warning for thin coins. In a few hours of Coinbase trades the trigger was on in 0.5% to 3.8% of seconds, so 2,500 fills cannot give 250 flagged ones. PS-025 also leans against it.
- Dropped on review: a cancel when the joined level drains. The nearest live test (Albers) found no gain. Log level size in PS-031's recorder instead.
- That the +14.9c on untouched bids is money left on the table. No rule can choose those bids in advance on what we know now.
- That a faster cancel turns the sleeve into an edge. At best it moves a small loss toward zero.
- Moving the bid to a new price after a cancel. That is a second order and is not tighten-only.
- Any change to T-967 before its read at 150 fills. It stood at 139 in the export used here. Its rule and its pass marks stay.
- Choosing coins to drop from the per-coin markouts. The gaps are inside the noise.
- A search over many triggers. PS-024 showed what 480 cells give.
- The 347 ms figure as a Kalshi number. It is another venue and an earlier period.
- Settlement pushing as the cause. It is weak at fifteen minutes, and our bids are gone after two.

## Design implications

**1. Order of work.** Run the avoidable share and the cancel replay on the same rows. If the avoidable share is under 1c, only the skip rules are left. That share limits rules that read spot. It does not limit a rule that reads something else.

**2. Fill bounds.** The replay counts a fill at the first print at or through the bid. It is repeated with prints strictly through. A rule must help under both.

**3. How many real fills.** The clustered spread is 15.6c a fill, from the export's own error. A tighten-only rule helps only if the removed fills lose money. Testing removed fills against zero is the cheapest design. The table gives 80% power at a two-sided 5% level, before any second look.

| True mean of the removed fills | Removed fills needed | All fills, if 30% are removed |
|---|---|---|
| -2c | 479 | 1,596 |
| -3c | 213 | 709 |
| -4c | 120 | 399 |
| -6c | 53 | 177 |

- The 716 past coin fills include T-967's fills (139 at the export), which stay sealed until its read. That leaves about 577, or about 173 removed fills at 30%, which can show about 3.3c. The 150 fills of T-967 could show only about 6.5c, so they are of no use for this.
- Comparing removed with kept fills costs more: 570 fills for a 4c gap at the same split.
- The past fills have been looked at in many ways. They can check a rule. Only new fills can confirm it.
- Reading twice, at 120 and 213, is why each look needs t of -2.2 and not -2.0.

**4. The cancel delay.** The bot's loop runs once a second. A placement took 22 to 75 ms in the orders seen. So one to two seconds is the honest delay without a rebuild. The index feed gives about one value a second.

**5. What to log now.** Venue fill time, queue ahead while resting, and spot or the index each second from placement to the end. None of it changes an order.

**6. One family.** Four of these rules can be scored on the same own fills. They share one Holm correction, and the replay freezes the rules first.

## Sources used

- https://arxiv.org/pdf/2607.26245 : Young: OpenMarket. Polymarket BTC 15-minute quotes against Binance; median quote response 347 ms after a 5 bp move; 43 features do not beat the book. Read: full.
- https://arxiv.org/pdf/2502.18625v2 : Albers and co-authors: live maker orders on Binance; post-fill returns by queue position and book imbalance; an imbalance cancel rule barely helps. Read: full.
- https://arxiv.org/pdf/1610.00261 : Lehalle and Mounjid: cancel on imbalance; latency erodes the gain. Read: full.
- https://arxiv.org/pdf/2612.12087 : Cheung and co-authors: favourable and toxic fills as competing risks on 12 NASDAQ stocks; cancel policy cuts toxic cost by 0.210 bp on average. Read: full.
- https://www.fca.org.uk/publication/occasional-papers/occasional-paper-50.pdf : Aquilina, Budish and O'Neill: races on the London exchange; 3.07 takes and 0.40 cancels a race, median race has no cancel. Read: full.
- https://faculty.chicagobooth.edu/-/media/faculty/eric-budish/research/hft-frequentbatchauctions.pdf : Budish, Cramton and Shim: one liquidity provider tries to cancel while N-1 firms snipe the stale quote. Read: full.
- https://opus.lib.uts.edu.au/bitstream/10453/149350/3/Algos%20Gone%20Wild%20What%20Drives%20the%20Extreme%20Order%20Cancellation%20Rates%20in%20Modern%20Markets.pdf : Khomyn and Putnins: a maker monitors a signal only while the picking-off loss it saves exceeds its cost. Read: full.
- https://www.govinfo.gov/content/pkg/FR-2020-09-01/pdf/2020-19204.pdf : SEC order on the IEX D-Limit order: 24% of displayed volume traded in the 0.007% of the day when the crumbling quote signal was on. Read: full.
- https://conference.nber.org/conf_papers/f243677.pdf : Bartlett and O'Hara: on Kalshi broad-based contracts one-sided flow does not predict maker losses (OLS t 0.56). Read: full.
- https://arxiv.org/pdf/2407.16527 : DeLise: negative drift of limit order fills in 10-year Treasury futures, about -0.48 ticks conditional on a fill. Read: full.
- https://arxiv.org/pdf/2409.12721 : Lalor and Swishchuk: 767 of 941 simulated ES fills were adverse. Read: full.
- https://arxiv.org/pdf/2607.17991 : Feil and Nendel: optimal quotes on a binary contract; spread widens near settlement for prices near one half. Read: full.
- https://people.orie.cornell.edu/sfs33/LimitOrderBook.pdf : Avellaneda and Stoikov: quotes set around a reservation price that moves with inventory. Read: full.
- https://arxiv.org/pdf/1105.3115 : Gueant, Lehalle and Fernandez-Tapia: at the inventory limit the maker stops quoting that side. Read: full.
- https://skbi.smu.edu.sg/sites/skbi.smu.edu.sg/files/Research/Settlement%20Manipulation%20in%20Prediction%20Markets.pdf : Settlement pushing is sharp at five minutes and much weaker at fifteen. Read: full.
- https://ideas.repec.org/a/bla/jfinan/v65y2010i4p1473-1506.html : Linnainmaa: the poor post-trade returns of individuals in Finland come largely from limit orders being price-contingent. Read: abstract.
- https://drupalgsb-test.paas.cc.columbia.edu/sites/default/files-efs/pubfiles/25461/queue-value-2016.pdf : Moallemi and Yuan: value of queue position. Download failed; known here only from search results. Read: not opened.
- https://arxiv.org/pdf/2403.02572 : Lokin and Yu: state-dependent fill probabilities with queue imbalance. Read: abstract.
- https://ora.ox.ac.uk/objects/uuid:006addde-3a03-4d75-89c1-04b59026e1c0/files/me4008e0ecca779b45d59231ebca3e69c : Cartea, Donnelly and Jaimungal line of work on order book signals and adverse selection. Read: snippet.
- https://docs.kalshi.com/api-reference/market/get-trades.md : Kalshi public trades: price, size, time, taker outcome side, block flag. Read: full.
- https://docs.kalshi.com/getting_started/order_groups.md : Kalshi order groups: the venue cancels every order in the group once fills in a rolling 15 seconds exceed a limit. Read: full.
- https://docs.kalshi.com/api-reference/orders/get-order-queue-position.md : Kalshi order queue position: contracts resting ahead at the same price. Read: full.
- https://docs.kalshi.com/websockets/cfbenchmarks-value.md : Kalshi feed of the settlement index, about one value a second, with trailing 60-second averages, all nine coins. Read: full.
- https://docs.kalshi.com/getting_started/historical_data.md : Kalshi live and historical tiers with cutoffs. Read: full.
- https://docs.kalshi.com/getting_started/rate_limits.md : Kalshi token costs; a batch of 25 cancels costs 50 tokens. Read: full.
- https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-trades.md : Coinbase Exchange public trades, paged. Read: full.
- repo:pointless-repo telemetry/latest/sleeve_crypto15.txt (origin/telemetry) : Live export: markouts by market, order fields, queue ahead at placement. Read: full.
- repo:pointless-repo sportsbot/sleeves/crypto15.py (origin/main) : The live rule: entry about 8 to 10 seconds after the open, cancel at two minutes, one-second loop, no spot price read. Read: full.
- repo:polymarket-arbitrage experimental/predictionspecialist/REGISTRY.md (origin/claude/prediction-specialist) : PS-001, PS-002, PS-014, PS-023, PS-024, PS-025, PS-031. Read: full.
