# Maker quotes on a thin venue that follows a deeper one: does the fill come before the gap closes? (web sweep 7, lane followmaker)

- **Authors / kind:** survey of the microstructure literature on stale quote sniping and cross-venue adverse selection (Aquilina-Budish-O'Neill; Budish-Cramton-Shim; Foucault-Kozhan-Tham; Chen-Foley-Goldstein-Ruf on the TSX Alpha speed bump; Dobrev-Schaumburg), on queue position (Moallemi-Yuan; Albers et al. live Binance maker quotes), on markout horizons (Cheung et al., Dec 2026), on prediction-market price discovery (Aktug-Torul; Ng et al.; OpenMarket), plus venue API documentation (Kalshi, Polymarket US, international Polymarket) and Mandel's own Result 15 record.
- **Links:** https://www.bis.org/publ/work955.pdf · https://wrap.warwick.ac.uk/83159 · https://business.columbia.edu/sites/default/files-efs/pubfiles/25461/queue-value-2016.pdf · https://arxiv.org/html/2502.18625v2 · https://conference.nber.org/conf_papers/f90137/f90137.pdf · https://academics.bogazici.edu.tr/torul/pridis.pdf · https://docs.polymarket.us/api-reference/markets/get-market-bbo.md · https://docs.kalshi.com/api-reference/market/get-trades
- **Coverage confidence:** 0.53 (10 of 19 cited web sources opened in full, 4 at abstract level, 2 as search snippets, 3 not opened).
- **Date researched:** 2026-12-20. **How much was read:** Moallemi-Yuan, Chen et al. and Aktug-Torul were read as extracted full text (sections on queue value, quote fade and the Kalshi window checked). Albers et al. was read to 100,000 of 161,281 characters. Aquilina et al. (BIS version) was read for its abstract and headline findings. Cheung et al. was read for its abstract and method section only. Six venue documentation pages were read in full. Not opened: the NBER page of Aquilina et al. (403), the CEPR working paper of Foucault et al. (403) and Ng et al. on SSRN (403); all left alone. Budish-Cramton-Shim and Dobrev-Schaumburg are search snippets.
- **Selected because:** three open Mandel questions share one design. Polymarket's book follows Kalshi's (t 5.3) but the taker loses; the deep international measles book leads the thin US ladders (T-896); the touch maker earns +0.8c at the queue front and about zero on strict fills. All three ask whether a maker on the lagging venue is filled before or after the gap closes.

## What it says

- **Stale quote sniping is a large share of trading where venues are linked.** Aquilina, Budish and O'Neill: on FTSE 100 stocks a latency arbitrage race happens about once per minute per symbol and the modal race lasts 5 to 10 millionths of a second. About 20% of volume is in races. A race is worth about half a tick. Races account for 33% of the effective spread and 31% of price impact. Removing them would cut the cost of liquidity by 17%. The top six firms take over 80% of race wins and losses. Budish, Cramton and Shim (snippet) show that correlations between related instruments break down at millisecond horizons, which creates the races.
- **Toxic arbitrage.** Foucault, Kozhan and Tham (abstract): short-lived arbitrage arises when prices adjust with a lag. It is toxic to dealers because they can be caught at stale quotes. Illiquidity is higher on days when a larger fraction of opportunities end in an arbitrageur's trade and when arbitrageurs are faster. The key split is how a gap ends: by trade (toxic) or by quote revision (not toxic). That gap termination split is the quantity a follow-maker needs.
- **Seeing the other venue first is worth money to makers.** Chen, Foley, Goldstein and Ruf: in Canada, trade strings that hit several venues are 53% of volume and give makers negative realized spreads; single-venue strings give positive realized spreads. After TSX Alpha's speed bump, quote fade on Alpha rose from about 14% to about 60% of displayed liquidity. Makers cancelled after trades began elsewhere. On the other venues the adverse selection component rose 0.67 bp and realized spreads fell about 0.19 bp. A quote fade rule keyed to another venue is a measured mechanism in equities.
- **Queue position filters the counterparty.** Moallemi and Yuan: adverse selection cost rises with queue position, because an order at the back fills only against large trades. On BAC the value gap between the front of the queue and an average position was 0.26 ticks (2013-08-09) and 0.21 ticks (2013-08-20). Albers et al. ran live minimum-size maker orders on the Binance BTC perp (232,897 orders, 127,051 filled). One-second markouts were -0.058 bp at the queue front against -0.775 bp at the back with a large near queue and a small far queue. The average five-second return was about -0.8 bp, or -0.3 bp after the rebate. A naive two-sided maker lost almost 60% in about three days.
- **The markout horizon matters.** Cheung et al. (abstract and methods) set each stock's markout horizon at the earliest horizon where the mean signed markout reaches 90% of its long-run value, a price signature rule. Their toxicity detection works at short horizons and vanishes at long ones.
- **Prediction-market price discovery is hierarchical but unstable.** Aktug and Torul, on nine venues pricing a Trump win in 2024 at 5-minute resolution: Polymarket and Betfair carry nearly 85% of information shares and no dealer sportsbook exceeds 11%. In Kalshi's first 32 days Polymarket took 44% and Kalshi 41%, but the 90% bounds were wide (Polymarket 1.3% to 64.8%, Kalshi 0.8% to 41.7%). The mean cross-venue spread was 6.2 points, falling from 7.2 to 4.2 after Kalshi entered. They report that Ng et al. find Polymarket leading Kalshi on a 30-minute VAR, mostly in liquid periods. OpenMarket finds Polymarket quotes reacting to large Binance moves after a median 347 ms.
- **What data each pair can get without keys.** Kalshi GET /markets/trades declares no security and gives each print's taker side and time; the Kalshi WebSocket needs API-key auth even for public channels, so keyless work must poll REST. Polymarket US public /bbo declares no security and carries best bid and ask, resting shares per side and a sharesTraded counter, with one timestamp; per-print trades with taker and maker side come only on the authenticated markets WebSocket. The international Polymarket market channel subscribes without credentials and pushes price changes with best bid and ask and trade prints with side and ms timestamps. It is a read-only reference.
- **A repo fact that changes the question.** The two-book logger behind the t 5.3 follow result pairs Kalshi with the international Polymarket CLOB, not Polymarket US (`sportsbot/substrate_bridge/twobook.py`). Polymarket US against Kalshi was measured once, at 20 s resolution (`docs/PMUS_KALSHI_RESULT_2026-10-14.md`, 114 games, one 60-minute session 10:34-11:34Z, ledger FAIL): in play Polymarket US closes about 93% of the gap within 20 s (beta +0.925, t 33.4); pre-game the slope is +0.007 at 60 s and +0.016 at 180 s (t 2.7-2.8), i.e. nothing to trade, and the descriptive maker leg marked +0.70c [+0.46, +1.01] at 180 s on n = 2,069 with no fill model. That session was a quiet European-morning hour for US games, and the international samples showed a follow only in active sessions, so an active-session pre-game replication is what remains open. [Verifier correction: the original text said this was unmeasured.] Result 15 addendum 3 gives the fill bounds: on NHL, strict sweeps ran 0.04 per market-hour on Polymarket US and 0.28 on Kalshi; being first at a new best price broke even (Kalshi +0.07 +- 0.12 on 41 joins).

## Evidence quality

**Rating: mixed.** The equity and FX results on latency arbitrage, quote fade and queue value are rigorous and replicated across markets and authors. None measures a prediction market, where makers and takers act at human or retail-bot speed and books update in seconds, not microseconds. The prediction-market price discovery papers use 5-minute or 30-minute data on one election, with wide bounds. No source measures maker fills on a lagging prediction-market venue. Mandel's own record is the closest evidence, and it says the touch edge disappears once the queue is counted.

## What Mandel adopts

- `followmaker-pooled-strict-fill-recorder`: one rule, one markout horizon and one bar across PMUS vs Kalshi sports, PMUS vs Kalshi politics, measles ladders vs the international book, and PMUS vs Kalshi tennis, with an unconditional touch maker as the paired control. Pass: pooled +5 min net markout >= +0.3c (t >= 2) and excess >= +0.3c (t >= 1.65), >= 550 strict fills over >= 50 events.
- `pmus-book-follows-kalshi-keyless-bbo`: stage 1, keyless. Does Polymarket US (not the international book) close >= 10% of the gap to Kalshi in 90 s?
- `follow-gap-termination-trade-share`: how the gap ends, trade-terminated vs quote revision, on keyless international and Kalshi data.
- `follow-maker-fill-before-vs-after-update`: split follow-maker fills by whether the lagging touch had already moved.
- `pmus-new-price-follow-maker-vs-unconditional`: refines T-792 with a random-minute new-price-join control.
- `leader-print-confirmed-follow-trigger`: count only leader moves backed by a leader print.
- `maker-markout-horizon-price-signature`: fix the markout horizon by the price signature rule before any maker bar is judged.
- `kalshi-touch-quote-fade-on-intl-move`: a cross-venue quote fade rule on the Kalshi touch maker (low prior).
- `kalshi-index-hourly-maker-follow-es`: new market, KXINXU maker on the side ES moved (low prior, needs a real-time ES feed).

## What Mandel holds loosely or rejects

- Equity race numbers (half a tick per race, a third of the spread) do not transfer in size. Prediction-market gaps last seconds to minutes, so the sniper here is a slow bot or a person.
- The t 5.3 follow is on a venue Mandel cannot trade. It is a reason to measure Polymarket US, not evidence that Polymarket US follows; the one Polymarket US measurement (20 s, quiet session) found a pre-game follow of 1-2% of the gap in 3 minutes.
- Aktug-Torul's information shares are descriptive, on one event, with bounds wide enough to hold either venue as the leader.
- Rejected: any taker version of the follow. Measured at -1.9 to -2.2 points.
- Rejected: scaling any at-or-through number. It is an upper bound only.

## Design implications

- Power: with an assumed per-fill markout SD of 2c and a design effect of 2, detecting +0.3c at one-sided 5% and 80% power needs about 550 strict fills; at 3c SD about 1,240. These SDs are planning assumptions, not measured values.
- At 0.04 strict sweeps per market-hour, Polymarket US alone cannot supply that many conditional strict fills in a season. Pooling does not fix this: Polymarket US is the lagging (quoting) venue in three of the four pairs, and Kalshi lags only in the measles pair, so Kalshi's higher strict-fill rate (0.28 per market-hour) mostly sits on the leader side. [Verifier correction.]
- Report both fill bounds every time: strict trade-through as the bar, at-or-through as the ceiling.
- Keyless now: Kalshi REST books and trades, Polymarket US /bbo (2 s polling), the international market channel. Needs keys: Polymarket US per-print tape (markets WebSocket) and the Kalshi WebSocket.
- Timestamp every fill against the lagging touch revision on the same venue clock. The before or after split is the mechanism test.
- Stage 1 (does PMUS follow at all) gates every maker stage. If the slope is under 0.10, retire the PMUS sports leg of the pooled recorder.

## Sources used

- Aquilina, Budish, O'Neill, BIS WP 955 (abstract and headline findings): https://www.bis.org/publ/work955.pdf ; NBER page not opened (403): https://www.nber.org/papers/w29011
- Foucault, Kozhan, Tham, Toxic Arbitrage (abstract): https://wrap.warwick.ac.uk/83159 ; CEPR DP 9925 not opened (403).
- Moallemi and Yuan, queue position valuation (full): https://business.columbia.edu/sites/default/files-efs/pubfiles/25461/queue-value-2016.pdf
- Albers, Cucuringu, Howison, Shestopaloff (full, first 100,000 characters): https://arxiv.org/html/2502.18625v2
- Cheung, Feng, Srinivas, Ramakrishnan (abstract and methods): https://arxiv.org/pdf/2612.12087
- Chen, Foley, Goldstein, Ruf, The Value of a Millisecond (full): https://conference.nber.org/conf_papers/f90137/f90137.pdf
- Aktug and Torul (full): https://academics.bogazici.edu.tr/torul/pridis.pdf
- Ng, Peng, Tao, Zhou, not opened (403): https://papers.ssrn.com/abstract=5331995
- OpenMarket (abstract): https://arxiv.org/abs/2607.26245
- Budish, Cramton, Shim (snippet): https://ideas.repec.org/a/oup/qjecon/v130y2015i4p1547-1621.html
- Dobrev and Schaumburg, Liberty Street Economics (snippet): https://libertystreeteconomics.newyorkfed.org/2015/08/high-frequency-cross-market-trading-in-us-treasury-markets.html
- Kalshi trades endpoint (full): https://docs.kalshi.com/api-reference/market/get-trades
- Kalshi WebSocket connection (full): https://docs.kalshi.com/websockets/websocket-connection
- Polymarket US BBO (full): https://docs.polymarket.us/api-reference/markets/get-market-bbo.md
- Polymarket US markets WebSocket (full): https://docs.polymarket.us/api-reference/websocket/markets.md
- Polymarket US docs index (full): https://docs.polymarket.us/llms.txt
- International Polymarket market channel (full): https://docs.polymarket.com/developers/CLOB/websocket/market-channel
- Repo: /home/user/pointless-repo/docs/EDGE_VERDICT_2026-09-23.md (Result 15 addendum 3); /home/user/pointless-repo/sportsbot/substrate_bridge/twobook.py; /home/user/pointless-repo/sportsbot/exchanges/polymarket_us.py.

## Verifier decisions (2026-12-20)

- Kept with fixes: `pmus-book-follows-kalshi-keyless-bbo` (restated as an active-session replication of the 2026-10-14 quiet-session null), `follow-gap-termination-trade-share`, `leader-print-confirmed-follow-trigger`, `maker-markout-horizon-price-signature` (restated: Results 15 and 24 mark to the last pre-start mid, not +5 min, so the check targets the +60 s / +5 min / 180 s bars of T-792, T-798 and T-874).
- Dropped: the pooled recorder (duplicates T-792, T-798 and T-896; pooling is an analysis plan for those, and Polymarket US lags in three of four pairs), the before/after-update split (a secondary of T-792), the new-price follow maker (T-792 plus a control, which belongs in T-792), the Kalshi quote fade on international moves (Kalshi follows nothing in every Mandel sample; near T-793), and the KXINXU maker following ES (near T-874, needs a paid real-time ES feed).
