# Kalshi combination (multivariate) contracts: what they are priced at against their legs (web sweep 8, lane kalshicombos)

- **Authors / kind:** venue records, one CFTC filing, one conference paper with a full version, trade press, and the repo's two combo tests. Kalshi's RFQ guide, help page and public API (collections, series, fee change log, trades, market objects, settled combos), the KalshiEX Sports Combo Credit Program filing (2026-12-11), Kalshi's rulebook Chapter 4, Rana, Nadkarni, Moshrefi and Viswanath's ParlayMarket (AFT 2026; arXiv 2603.22596v3), Moshrefi (arXiv 2607.14430), the Polymarket US fee page, and the repo's `COMBO_2026-10-05.md` and `COMBO_HOUSE_SIDE_PREREG_2026-10-14.md`.
- **Links:** https://docs.kalshi.com/getting_started/rfqs.md · https://help.kalshi.com/markets/combos · https://www.cftc.gov/filings/orgrules/rules12102667947.pdf · https://arxiv.org/pdf/2603.22596 · https://docs.polymarket.us/fees · https://api.elections.kalshi.com/trade-api/v2/multivariate_event_collections
- **Coverage confidence:** 0.71 (17 of 24 cited web sources opened in full; 2 abstract only, 4 search snippets, and one SI.com article returned 410 and was left alone).
- **Date researched:** 2026-12-21. **How much was read:** the Kalshi RFQ guide and combos help page in full; the full text of the credit program filing; Chapter 4 and the cover letter of the 2024 rulebook filing; the AFT paper in full and the full version's Appendix B; keyless Kalshi API reads (200 collections, 3 series, the fee change log, 1,000 latest trades, one combo market object, 100 settled combos; a further listing call returned 429 and was not retried).
- **Selected because:** combos are now a large share of Kalshi flow and the user's own combo record lost heavily. Mandel has measured both sides once (maker FAIL, house side FAIL) and registered three combo theories (T-822, T-826, T-827). This lane looks for what those tests did not cover: the quoting side's access, the model-free Frechet bound on sports prints, a new exchange subsidy, and combo flow as pressure on the legs.

## What it says

- **How a combo is made.** Combo contracts on Kalshi are ordinary binary markets inside multivariate event collections. A combo market must exist before it can be quoted. Anyone creates it through the collection endpoint (5,000 new combos per user per 7 days; an existing leg set returns the existing market). It then trades by request-for-quote (RFQ): the requester sends a size, makers return private yes and no bids for the full size, and the requester accepts one side. Combos are high-volatility markets: a 3 s maker confirmation window and a 1 s execution timer. A quote with both bids above $0.75 is rejected. No minimum size is stated; size goes in 0.01-contract steps. About 100 open RFQs per subaccount.
- **Who quotes.** Kalshi's guide and its 2026-12-15 explainer say "every eligible maker" sees a request, but neither defines eligibility. Rulebook Chapter 4 makes Market Maker designation discretionary and tied to an agreement. Trade press names Susquehanna and White Swan as combo quoters and says Polymarket US has "hundreds" of RFQ makers, including one- and two-person shops. Whether a plain retail API account may quote on Kalshi is not stated anywhere I read.
- **Grid, fees and settlement.** Combo prices step $0.0001 below $0.01 and above $0.99, $0.001 between. On 2026-12-21 KXMVECROSSCATEGORY and KXMVESPORTSMULTIGAMEEXTENDED carry fee type `quadratic_with_combo_maker_fees` (scheduled 2026-08-20), while the per-game same-game collections KXMVENBASINGLEGAME and KXMVENFLSINGLEGAME show plain `quadratic`. Verifier check (2026-12-21): no same-game collection is open now. The last KXMVENBASINGLEGAME collection opened 2026-10-07, and the open-status listing returns only four collections (KXMVECROSSCATEGORY, its -SHARD1 and -1MISS, KXMVESPORTSMULTIGAMEEXTENDED). Same-game legs now trade inside KXMVECROSSCATEGORY combos, which carry the combo-maker fee type. One sampled combo held four legs from the same NFL game, DET-MIN. The collection rules say "Scalar outcomes are multiplied (rounded down)". The help page says there is no partial payout, a leg settling between $0 and $1 pays per contract terms, injury does not void a leg, and "Forgive 1" (one allowed miss) is priced separately. A two-miss collection (4-8 legs) is listed to open 2027-01-01.
- **Public data.** The keyless tape carries combos: 316 of the latest 1,000 prints were combos, median YES price $0.0003. That is one snapshot. The verifier's pull an hour or so later found 244 of 1,000, median $0.09 and taker YES 151 / NO 93, and those 1,000 prints spanned about 4 seconds. The share and price level swing from minute to minute. The tape now carries `taker_book_side` and `taker_outcome_side` as well as `taker_side`. Market objects list `mve_selected_legs` with sides. Settled combos are listed keylessly with `mve_filter=only`, with `settlement_value_dollars`.
- **Pricing against the legs.** ParlayMarket's authors requested 33 two-leg NBA x ATP quotes. All 33 sat above the leg product, and 13 (39%) above the Frechet upper bound min(p1, p2). Combo spreads averaged 11.89c against 5.12c for base markets of similar open interest, and 26.02c at 2 legs falling to 8.66c at 5+ legs. A second maker's quote tightened the spread by only 0.19c. On one NBA slate (2026-03-07) quoters won 84.5% of 5,436 accepted combo trades for $244,190.77 at Kalshi execution prices. This is the paper's replay emulation (Table 2, market-competitive filter), with no fees modelled. Moshrefi's abstract reports a markup over the leg product that grows with leg count.
- **What buyers lose.** Citizens/Juice Reel put median retail ROI at -18% on prediction-market combos and -12% on sportsbook parlays (Oct 2025 to May 2026), and an implied Kalshi combo margin of 14.7%, method not given. State parlay holds near 18-25% come from snippets only. Against that, the repo's tests found Kalshi combo buyers paid about fairly at executed prices (YES 20.1% at 19.5c; maker side +1.11c in one half, -0.74c in the other).
- **A new subsidy.** The Sports Combo Credit Program (filed 2026-12-11, effective no earlier than 2026-12-23, through 2027-06-01) refunds the price paid, excluding fees and capped at $25, for the earliest-placed combo of 5 or more NFL, NBA, NCAA football or basketball legs on a Designated Day if exactly one leg loses. It is for Self-Clearing Members; designated Market Makers are excluded; canceled or tied legs are disregarded. Each program credit is paid by Kalshi outside the contract. Appendix A also says the purchase can be of the YES or NO side, every leg must be on a game scheduled for the Designated Day, and multiple legs on the same game are permitted. The cover letter says effective no earlier than December 24, Appendix A says December 23. The verifier got a 403 from cftc.gov and did not open the filing. It read only the researcher's saved text of it.
- **Polymarket US.** Combo takers pay C x p x [0.0695 x (1-p) + 0.06 x (1-p)^4] on the API, about 10% of price at $0.10, plus 0.60 x p^8 x C x p x (1-p) from 2026-12-17. Combo makers pay 0.03 x C x p x (1-p) and get no rebate. Through 2026-12-31, API taker trades (straight and combo) also get a 70% rebate of the taker fee, which any cross-venue cost comparison must include.

## Evidence quality

**Rating: mixed.** The mechanics, fees and the credit program are primary venue records read today and exact for today. The pricing evidence is thin: one 33-quote experiment (quotes, not trades), one slate replay before maker fees, one abstract, and trade-press wallet ROIs with no method. The two Kalshi samples disagree: Moshrefi finds a markup, the repo finds buyers paid fairly. The repo's house-side test covered only Aug 17-30 because the settled listing capped at 20,000 rows. Some ParlayMarket violations (80c quoted on legs of 82c and 14c) look like a possible YES/NO side mix-up and must be checked before use. No source measures whether quoters hedge on the legs.

## What Mandel adopts

- `kalshi-samegame-combo-house-side`: split the failed maker test by collection; same-game combos, with correlated legs and a plain-quadratic fee type, are where a quoter margin would survive.
- `kalshi-combo-buyer-calibration-2026h2`: the buyer curve by price bucket with full date coverage, as the gate for every quoter idea.
- `kalshi-sports-combo-frechet-prints`: the model-free Frechet bound on executed sports prints, which needs no correlation model (T-786 covers only CPI).
- `kalshi-combo-hedge-flow-leg-drift`: maker hedge flow on legs after large combo prints, and whether it reverts.
- `kalshi-combo-inclusion-leg-close-bias`: legs most demanded inside parlays close rich if quoters hedge them; hedge flow on the legs as a pressure variable.
- `kalshi-combo-credit-designated-day-ev`: the combo credit program's value to a buyer on Designated Days (five legs near 0.80: P(all) 0.328, P(exactly one loss) 0.410).
- `kalshi-combo-credit-markup-passthrough`: whether quoters lift the correlation-adjusted overround on eligible combos on Designated Days.
- `kalshi-partially-resolved-combo-markup`: combos trading after some legs are won, priced against the leg product of the live legs.
- `kalshi-rfq-quoter-access-check`: whether a retail API account can quote a combo RFQ at all (demo, user's key).
- `kalshi-combo-scalar-settlement-control`: settle combos by `settlement_value_dollars`, never the binary result.
- `kalshi-pmus-identical-combo-gap`: all-in cost for identical leg sets on Kalshi and Polymarket US.

## What Mandel holds loosely or rejects

- Buying combos on price alone is rejected. The base rate for price-only buyers is negative and the user's record agrees.
- The ParlayMarket slate result ($244k, 84.5% maker wins) is one slate before maker fees; it does not override the pooled repo result of about zero.
- The "14.7% Kalshi combo margin" and "-18% median ROI" are trade-press numbers with no method; they are context, not inputs.
- An RFQ responder is not built on any of this. Every quoter row first needs the access check and a positive buyer-curve gate.
- Creating many RFQs just to harvest quotes is rejected: it burns the write budget and may look abusive under Rule 5.17.
- The Designated Day value is a capped subsidy (at most $25 of program credit a day), not a market edge, and needs a Self-Clearing Member account Mandel does not hold.
- T-826 and T-827 already cover sub-cent longshots and allowed-leg-miss combos (including the two-miss collection from 2027-01-01); not repeated.

## Design implications

- Page the settled combo listing by close date and back off on 429; the 20,000-row cap is what broke the first house-side test.
- Read combo legs and sides from `mve_selected_legs`, leg quotes from 1-minute candles strictly before the combo print, and drop legs older than 120 s.
- Use each series' dated fee type: combo maker fees on cross-category and multigame series from 2026-08-20, none on plain-quadratic same-game series.
- Mark 2026-12-17 (Polymarket US p^8 term), 2026-12-23 or later (credit program), 2027-01-01 (two-miss collection) and 2027-06-01 (program end) as ledger events.
- Treat every combo result as part of one DSR family; this lane adds up to eleven trials.

## Sources used

- Kalshi RFQ guide (full): https://docs.kalshi.com/getting_started/rfqs.md
- Kalshi help, combos (full): https://help.kalshi.com/markets/combos
- Kalshi API, multivariate event collections (full): https://api.elections.kalshi.com/trade-api/v2/multivariate_event_collections?limit=200
- Kalshi API, series KXMVECROSSCATEGORY, KXMVESPORTSMULTIGAMEEXTENDED, KXMVENBASINGLEGAME (full): https://api.elections.kalshi.com/trade-api/v2/series/KXMVECROSSCATEGORY
- Kalshi API, fee change log (full): https://api.elections.kalshi.com/trade-api/v2/series/fee_changes?show_historical=true
- Kalshi API, trades (full): https://api.elections.kalshi.com/trade-api/v2/markets/trades?limit=1000
- Kalshi API, one combo market (full): https://api.elections.kalshi.com/trade-api/v2/markets/KXMVECROSSCATEGORY-S2026OUOK4WFB5ZSCLWY2-M5XOUT2I7
- Kalshi API, settled combos (full): https://api.elections.kalshi.com/trade-api/v2/markets?mve_filter=only&status=settled&limit=100
- KalshiEX Sports Combo Credit Program, CFTC filing (full): https://www.cftc.gov/filings/orgrules/rules12102667947.pdf
- Kalshi rulebook amendments 2024-11-14, Chapter 4 (abstract; cover letter and Chapter 4 only): https://cftc.gov/filings/orgrules/rules1114248723.pdf
- Kalshi, Understanding RFQs (full): https://news.kalshi.com/p/understanding-rfqs-request-for-quote-kalshi
- Rana, Nadkarni, Moshrefi, Viswanath, ParlayMarket, AFT 2026 (full): https://drops.dagstuhl.de/storage/00lipics/lipics-vol395-aft2026/LIPIcs.AFT.2026.15/LIPIcs.AFT.2026.15.pdf
- ParlayMarket full version v3, Appendix B (full): https://arxiv.org/pdf/2603.22596
- Moshrefi, Prices, Probabilities, and Parlays (abstract): https://arxiv.org/abs/2607.14430
- Covers, prediction market parlays and RFQ (full): https://www.covers.com/industry/prediction-market-parlays-market-makers-rfq-problems-profit-potential-october-2026
- Casino.org, combos vs sportsbook parlays (full): https://www.casino.org/news/prediction-market-combos-bigger-losers-for-bettors-than-sportsbook-parlays/
- Polymarket US fees (full): https://docs.polymarket.us/fees
- Polymarket combos for market makers, international, read-only reference (full): https://docs.polymarket.com/market-makers/combos.md
- CDC Gaming, Polymarket US parlays and Kalshi maker fees (full): https://cdcgaming.com/brief/polymarket-u-s-fully-launches-parlays-as-kalshi-adds-parlay-maker-fees/
- DeucesCracked, parlay hold by state (snippet): https://www.deucescracked.com/blog/parlay-math-hold-by-leg-count-state-data
- Davis, Dawson, Krieger 2018, correlated parlays (snippet): https://ircommons.uwf.edu/esploro/outputs/journalArticle/Correlated-parlay-betting/99380090298406600
- OddsShopper, Kalshi leg voids (snippet): https://www.oddsshopper.com/articles/prediction-markets/kalshi-parlay-leg-voids
- SI.com, who wins on Kalshi parlays (not opened, 410): https://www.si.com/betting/prediction-market/kalshi/who-is-really-winning-on-kalshi-parlays-according-to-the-data
- Repo: /home/user/pointless-repo/docs/COMBO_2026-10-05.md and /home/user/pointless-repo/docs/COMBO_HOUSE_SIDE_PREREG_2026-10-14.md

## Verifier notes (2026-12-21)

- Kept or fixed: `kalshi-combo-credit-designated-day-ev`, rescored ex ante from leg mids, because the realised EV of 30 single combos is too noisy to clear its bar. Also `kalshi-rfq-quoter-access-check`, `kalshi-combo-credit-markup-passthrough`, `kalshi-samegame-combo-house-side`, which now finds same-game combos by shared game code inside KXMVECROSSCATEGORY, `kalshi-sports-combo-frechet-prints`, restricted to 2-4 legs, `kalshi-partially-resolved-combo-markup`, restricted to pre-game remaining legs with no in-play taker trade, and `kalshi-combo-scalar-settlement-control`.
- Dropped: `kalshi-combo-buyer-calibration-2026h2`, which reruns the house-side FAIL and overlaps T-826 and T-822. Both hedge-flow rows, because hedges spread over deep pre-game leg books are small, the rows rest on an unmeasured premise, and the leg-close test is underpowered within one season. `kalshi-pmus-identical-combo-gap`, because the headline is fee arithmetic and Polymarket US combo prints were not verified.
