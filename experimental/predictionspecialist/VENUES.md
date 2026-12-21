# What the venues list at 15 minutes to 1 hour (read 2026-12-21)

Sources: Kalshi `GET /series` (18,235 series; the `frequency` field), one settled event per family for rule text,
`docs.kalshi.com`; Polymarket US `gateway.polymarket.us` and `docs.polymarket.us`; international Polymarket Gamma
(research reading only). Two primary sources refused automated reads and were left alone: the Kalshi fee-schedule
PDF on kalshi.com and cftc.gov product filings. Facts that rest on a secondary source are marked.

## Summary

| | Kalshi | Polymarket US (QCX) | Polymarket international (read only, not tradable by a US person) |
|---|---|---|---|
| Short series | 54 fifteen-minute, 117 hourly (table below). Not all are active: liveness per series is still to be counted | Crypto Up/Down 5m and 15m (BTC, ETH, SOL, XRP, DOGE, BNB, HYPE, ZEC), 1h and 1d (BTC, ETH, SOL, XRP); hourly Above/Below and Price Range ladders (BTC, ETH, SOL, XRP; the BTC ladder showed 93 strikes); Up/Down 15m, 1h, 1d on gold, silver, WTI, natural gas, USA500, USA100, USA30, JAPAN225. No FX, no 4h | Up/Down 5m, 15m, 1h, 4h, 1d on the same eight coins; 15m and 1h on gold, silver, WTI, natgas, three US indices and nine single stocks |
| Taker fee | 0.07 x C x p x (1-p) (fee_type `quadratic`, multiplier 1 on all 171 short series) | Theta x C x p x (1-p). Two sources that do not agree: the market object on the gateway (`GET gateway.polymarket.us/v1/events/slug/btc-updown-15m-...`, field `markets[0].feeCoefficient`) returns 0.11; the fee page (`docs.polymarket.us/fees.md`) says 0.0695 for all API trades, app tiers 0.11 to 0.0695 by 30-day volume, and 70% returned to API takers through 2026-12-31. The 0.0695 figure is from the docs page only, not from an API field or a fill. Resolved 2026-12-21 from docs.polymarket.us/fees.md: 0.11 is the app/web tier-1 coefficient (under $10,000 of 30-day taker volume); API orders pay a flat 0.0695 with a 70% rebate through 2026-12-31; a new account pays 0.0695 for 7 days. Score with the coefficient of the channel the order would use; a real fill should still confirm it | rate x C x p x (1-p); rate 0.05 on BTC 5m/15m, 0.01 on other crypto and on the non-crypto series |
| Maker fee | none on any of the 171 short series (none is `quadratic_with_maker_fees`; that type is on 107 sports, 21 science, 13 financial, 10 economics, 7 entertainment and 2 crypto series, none short-horizon). The 0.0175 maker rate is from a secondary source | 0 below $10M of 30-day maker volume, then a rebate of 0.0035 to 0.0104 x C x p x (1-p) | none; rebate tiers 0% under $200k of 30-day weighted maker volume, up to 15% (Gamma shows `rebateRate` 0.2 on BTC 5m/15m; which governs is unverified) |
| Rounding | per fill, up to $0.000001, plus a balance-rounding fee to $0.01 for retail members; a per-order accumulator returns the overpayment, so an order converges to one rounded fee (docs.kalshi.com/getting_started/fee_rounding) | nearest cent, banker's rounding, per fill, capped at the order's rounded total | 5 decimals |
| Crypto settlement | simple average of the 60 one-second CF Benchmarks RTI values before the close. 15-minute markets compare it with the same average before the window opened (`floor_strike`); hourly ladders compare it with fixed strikes | the same CF Benchmarks RTI 60-second average at window open and close; a tie settles Up | Chainlink 60-second TWAP stream at start and end, every horizon (the hourly is no longer a Binance candle) |
| Other settlement | FX, commodities, Treasury yields, KOSPI, Nikkei, Dow hourly: Pyth aggregate price "at that exact date and time", no averaging stated (FXEURUSD and 10YRRATE contract terms; the link from those terms to the 15M series is unverified). Older FX hourlies name ICE. S&P and Nasdaq: the index value | metals: Chainlink XAU/USD, XAG/USD at the exact start and end, no averaging; energy: Chainlink futures mid stream; indices: Chainlink regular-hours equity mid at the exact second | Chainlink streams at the exact second |
| Tick, size | $1 contract; 1c ticks from 0.10 to 0.90, 0.1c ticks below 0.10 and above 0.90 (`tapered_deci_cent`); fractional contract counts appear on the tape | $1 contract, 1c tick, minimum 0.01 contract | 1c tick, minimum 5 shares |
| Hours | crypto 24/7; index series in cash hours | crypto 24/7 except Thursday 6-8 AM ET; metals and energy Sunday 6:15 PM to Friday 5 PM ET with a daily 5-6:15 PM break; US indices 9:45 AM-4 PM ET (15m) and 10 AM-4 PM (1h) | 24/7 crypto |
| Public data | keyless REST: series, events, markets (with top-of-book size), trades, 1-minute candles of bid/ask. Rate limit unstated and tight in practice (see FETCH_LOG) | keyless REST at 25 requests/s: markets, events, full-depth book, BBO, settlement, price history. Trades only on the authenticated websocket (a keyless REST trades endpoint is unverified) | Gamma, CLOB reads, Data API v2 |

## What the two US venues share, and what that changes

- Kalshi 15-minute crypto and Polymarket US 15-minute crypto Up/Down now settle on the **same** reference (CF
  Benchmarks RTI, 60-second average at open and close). The brief's "same-named markets are different contracts"
  holds against international Polymarket (Chainlink TWAP), but between the two US venues the 15-minute BTC, ETH,
  SOL, XRP, DOGE, BNB, HYPE and ZEC windows are, on the rule text, the same payoff except for the tie rule
  (Polymarket US: tie = Up; Kalshi: `greater_or_equal`, also Up) and any difference in window boundaries. That makes
  item 9 of the brief a real cross-venue test between two US-legal books, not a comparison of different contracts.
- The hourly ladders also exist on both (Kalshi KXBTCD and KXBTC with $100 steps; Polymarket US `btc-above-hr-`).
  Strike grids must be compared before anything else.
- Metals, energy and index Up/Down do NOT share a reference (Pyth aggregate on Kalshi, Chainlink streams on
  Polymarket US). Those are different contracts.

## Kalshi short-horizon series (all 171)

Structure of one hourly crypto hour (BTC, read from the 02:00 EST event of 2026-12-21): the threshold ladder
(KXBTCD) lists 188 strikes at $100 steps ending in 99.99, of which 21 traded; the range series (KXBTC) lists 188
buckets of $100 that align with those thresholds, of which 10 traded; both open exactly one hour before the close.
Volume that hour: 1.34M contracts on the ladder, 26k on the buckets, 6.35M on the single 15-minute market closing
at the same time. The MAXH/MINH series are hourly high and low contracts (a path-dependent payoff, not measured by
anyone on the desk yet).

| series | horizon | category | title | fee | settlement source (as listed) |
|---|---|---|---|---|---|
| KXBRENT15M | 15-minute | Commodities | Brent 15-minute | quadratic x1 | Pyth - Brent |
| KXCOFFEE15M | 15-minute | Commodities | Coffee 15-minute | quadratic x1 | Pyth - Coffee |
| KXCOPPER15M | 15-minute | Commodities | Copper 15-minute | quadratic x1 | Pyth - Copper |
| KXGOLD15M | 15-minute | Commodities | Gold 15-minute | quadratic x1 | Pyth - Gold |
| KXNATGAS15M | 15-minute | Commodities | Natural Gas 15-minute | quadratic x1 | Pyth - NATGAS |
| KXPALLADIUM15M | 15-minute | Commodities | Palladium 15-minute | quadratic x1 | Pyth - Palladium |
| KXPLATINUM15M | 15-minute | Commodities | Platinum 15-minute | quadratic x1 | Pyth - Platinum |
| KXSILVER15M | 15-minute | Commodities | Silver 15-minute | quadratic x1 | Pyth - Silver |
| KXWTI15M | 15-minute | Commodities | WTI 15-minute | quadratic x1 | Pyth - WTI |
| KXADA15M | 15-minute | Crypto | Cardano 15 Minute | quadratic x1 | CF Benchmarks |
| KXBCH15M | 15-minute | Crypto | Bitcoin Cash 15 Minute | quadratic x1 | CF Benchmarks |
| KXBNB15M | 15-minute | Crypto | BNB 15 min | quadratic x1 | CF Benchmarks |
| KXBTC15M | 15-minute | Crypto | BTC 15 min | quadratic x1 | CF Benchmarks |
| KXCRYPTOCOMP15M | 15-minute | Crypto | Crypto Comparison 15 minute | quadratic x1 | CF Benchmarks |
| KXCRYPTOLEAD15M | 15-minute | Crypto | Coin Race 15 minutes | quadratic x1 | CF Benchmarks |
| KXDOGE15M | 15-minute | Crypto | DOGE 15 min | quadratic x1 | CF Benchmarks |
| KXETH15M | 15-minute | Crypto | ETH 15 min | quadratic x1 | CF Benchmarks |
| KXHYPE15M | 15-minute | Crypto | HYPE 15 min | quadratic x1 | CF Benchmarks |
| KXNEAR15M | 15-minute | Crypto | NEAR 15m | quadratic x1 | CF Benchmarks |
| KXSOL15M | 15-minute | Crypto | SOL 15 min | quadratic x1 | CF Benchmarks |
| KXTON15M | 15-minute | Crypto | TON 15m | quadratic x1 | CF Benchmarks |
| KXXRP15M | 15-minute | Crypto | XRP 15 min | quadratic x1 | CF Benchmarks |
| KXZEC15M | 15-minute | Crypto | Zcash 15min | quadratic x1 | CF Benchmarks |
| KXKPOWMID15M | 15-minute | Elections | KPOW Midterms 15-minute | quadratic x1 | Pyth - KPOW Midterms |
| KX10YRRATE15M | 15-minute | Financials | 10-year Treasury yield 15-minute | quadratic x1 | Pyth - 10Y UST |
| KX2YRRATE15M | 15-minute | Financials | 2-year Treasury yield 15-minute | quadratic x1 | Pyth - 2Y UST |
| KX30YRRATE15M | 15-minute | Financials | 30-year Treasury yield 15-minute | quadratic x1 | Pyth - 30Y UST |
| KX5YRRATE15M | 15-minute | Financials | 5-year Treasury yield 15-minute | quadratic x1 | Pyth - 5Y UST |
| KXAUDUSD15M | 15-minute | Financials | 15-minute AUDUSD | quadratic x1 | Pyth |
| KXDJIA15M | 15-minute | Financials | Dow Jones 15-minute | quadratic x1 | For example, Google Finance |
| KXEURUSD15M | 15-minute | Financials | 15-minute EURUSD | quadratic x1 | Pyth |
| KXGBPUSD15M | 15-minute | Financials | 15-minute GBPUSD | quadratic x1 | Pyth - GBPUSD |
| KXGBPUSD15MTEST | 15-minute | Financials | GBPUSD 15M TEST | quadratic x1 | Pyth |
| KXINX15M | 15-minute | Financials | S&P 500 15-minute | quadratic x1 | S&P Dow Jones Indices - S&P 500 |
| KXNDQ15M | 15-minute | Financials | Nasdaq 100 15-minute | quadratic x1 | For example, Google Finance |
| KXUSDCAD15M | 15-minute | Financials | 15-minute USDCAD | quadratic x1 | Pyth |
| KXUSDCNH15M | 15-minute | Financials | 15-minute USDCNH | quadratic x1 | Pyth - USDCNH |
| KXUSDCNY15M | 15-minute | Financials | 15-minute USDCNY | quadratic x1 | Pyth - USDCNY |
| KXUSDCZK15M | 15-minute | Financials | 15-minute USDCZK | quadratic x1 | Pyth - USDCZK |
| KXUSDHKD15M | 15-minute | Financials | 15-minute USDHKD | quadratic x1 | Pyth - USDHKD |
| KXUSDHUF15M | 15-minute | Financials | 15-minute USDHUF | quadratic x1 | Pyth - USDHUF |
| KXUSDIDR15M | 15-minute | Financials | 15-minute USDIDR | quadratic x1 | Pyth - USDIDR |
| KXUSDINR15M | 15-minute | Financials | 15-minute USDINR | quadratic x1 | Pyth - USDINR |
| KXUSDJPY15M | 15-minute | Financials | Fifteen-min USDJPY | quadratic x1 | Pyth |
| KXUSDKRW15M | 15-minute | Financials | 15-minute USDKRW | quadratic x1 | Pyth - USDKRW |
| KXUSDMXN15M | 15-minute | Financials | 15-minute USDMXN | quadratic x1 | Pyth |
| KXUSDMYR15M | 15-minute | Financials | 15-minute USDMYR | quadratic x1 | Pyth - USDMYR |
| KXUSDPHP15M | 15-minute | Financials | 15-minute USDPHP | quadratic x1 | Pyth - USDPHP |
| KXUSDPLN15M | 15-minute | Financials | 15-minute USDPLN | quadratic x1 | Pyth - USDPLN |
| KXUSDSGD15M | 15-minute | Financials | 15-minute USDSGD | quadratic x1 | Pyth - USDSGD |
| KXUSDTHB15M | 15-minute | Financials | 15-minute USDTHB | quadratic x1 | Pyth - USDTHB |
| KXUSDTRY15M | 15-minute | Financials | 15-minute USDTRY | quadratic x1 | Pyth - USDTRY |
| KXUSDTWD15M | 15-minute | Financials | 15-minute USDTWD | quadratic x1 | Pyth - USDTWD |
| KXUSDZAR15M | 15-minute | Financials | 15-minute USDZAR | quadratic x1 | Pyth - USDZAR |
| KXBIGGESTQUAKEH | Hourly | Climate and Weather | Biggest earthquake hourly | quadratic x1 | the United States Geological Survey |
| KXHIGHNYD | Hourly | Climate and Weather | Hourly Directional NYC Temperature | quadratic x1 | The Weather Company |
| KXTEMPAUSH | Hourly | Climate and Weather | Hourly Directional Austin Temperature | quadratic x1 | The Weather Company |
| KXTEMPBOSH | Hourly | Climate and Weather | Hourly Directional Boston Temperature | quadratic x1 | The Weather Company |
| KXTEMPCHIH | Hourly | Climate and Weather | Hourly Directional Chicago Temperature | quadratic x1 | The Weather Company |
| KXTEMPCHIHS | Hourly | Climate and Weather | Hourly Directional Chicago Metro Temperature | quadratic x1 | Kalshi |
| KXTEMPCHIMETROHS | Hourly | Climate and Weather | Hourly Directional Chicago Metro Temperature | quadratic x1 | Kalshi |
| KXTEMPDCH | Hourly | Climate and Weather | Hourly Directional DC Temperature | quadratic x1 | The Weather Company |
| KXTEMPLAHS | Hourly | Climate and Weather | Hourly Directional Coastal LA Temperature | quadratic x1 | Kalshi |
| KXTEMPLAXH | Hourly | Climate and Weather | Hourly Directional Los Angeles Temperature | quadratic x1 | The Weather Company |
| KXTEMPLAXHS | Hourly | Climate and Weather | Hourly Directional Coastal LA Temperature | quadratic x1 | Synoptic Data |
| KXTEMPMIAH | Hourly | Climate and Weather | Hourly Directional Miami Temperature | quadratic x1 | Synoptic Data |
| KXTEMPNYCH | Hourly | Climate and Weather | Hourly Directional NYC Temperature | quadratic x1 | The Weather Company |
| KXTEMPNYCHS | Hourly | Climate and Weather | Hourly Directional NYC Temperature | quadratic x1 | Synoptic Data |
| KXCOFFEEH | Hourly | Commodities | Coffee Hourly | quadratic x1 | Pyth - Coffee |
| KXGOLDH | Hourly | Commodities | Gold Hourly | quadratic x1 | Pyth - Gold |
| KXPALLADIUMH | Hourly | Commodities | Palladium Hourly | quadratic x1 | Pyth - Palladium |
| KXPLATINUMH | Hourly | Commodities | Platinum Hourly | quadratic x1 | Pyth - Platinum |
| KXSILVERH | Hourly | Commodities | Silver Hourly | quadratic x1 | Pyth - Silver |
| KXWTIH | Hourly | Commodities | WTI Hourly | quadratic x1 | Pyth - WTI |
| KXBNB | Hourly | Crypto | BNB | quadratic x1 | CF Benchmarks |
| KXBNBD | Hourly | Crypto | BNB Directional | quadratic x1 | CF Benchmarks |
| KXBNBMAXH | Hourly | Crypto | How high will BNB get this hour? | quadratic x1 | CF Benchmarks |
| KXBNBMINH | Hourly | Crypto | How low will BNB get this hour? | quadratic x1 | CF Benchmarks |
| KXBTC | Hourly | Crypto | Bitcoin range | quadratic x1 | CF Benchmarks |
| KXBTCD | Hourly | Crypto | Bitcoin price Above/below | quadratic x1 | CF Benchmarks |
| KXBTCMAXH | Hourly | Crypto | How high will BTC get this hour? | quadratic x1 | CF Benchmarks |
| KXBTCMINH | Hourly | Crypto | How low will BTC get this hour? | quadratic x1 | CF Benchmarks |
| KXDOGE | Hourly | Crypto | Dogecoin range | quadratic x1 | CF Benchmarks |
| KXDOGED | Hourly | Crypto | Dogecoin price Above/below | quadratic x1 | CF Benchmarks |
| KXDOGEMAXH | Hourly | Crypto | How high will DOGE get this hour? | quadratic x1 | CF Benchmarks |
| KXDOGEMINH | Hourly | Crypto | How low will DOGE get this hour? | quadratic x1 | CF Benchmarks |
| KXETH | Hourly | Crypto | Ethereum range | quadratic x1 | CF Benchmarks |
| KXETHD | Hourly | Crypto | Ethereum price Above/below | quadratic x1 | CF Benchmarks |
| KXETHMAXH | Hourly | Crypto | How high will ETH get this hour? | quadratic x1 | CF Benchmarks |
| KXETHMINH | Hourly | Crypto | How low will ETH get this hour? | quadratic x1 | CF Benchmarks |
| KXHYPE | Hourly | Crypto | Hype | quadratic x1 | CF Benchmarks |
| KXHYPED | Hourly | Crypto | Hype Directional | quadratic x1 | CF Benchmarks |
| KXHYPEMAXH | Hourly | Crypto | How high will HYPE get this hour? | quadratic x1 | CF Benchmarks |
| KXHYPEMINH | Hourly | Crypto | How low will HYPE get this hour? | quadratic x1 | CF Benchmarks |
| KXNEAR | Hourly | Crypto | NEAR range | quadratic x1 | CF Benchmarks |
| KXNEARD | Hourly | Crypto | NEAR Directional | quadratic x1 | CF Benchmarks |
| KXNEARH | Hourly | Crypto | NEAR Directional | quadratic x1 | CF Benchmarks |
| KXNEARMAXH | Hourly | Crypto | How high will NEAR get this hour? | quadratic x1 | CF Benchmarks |
| KXNEARMINH | Hourly | Crypto | How low will NEAR get this hour? | quadratic x1 | CF Benchmarks |
| KXRIPPLE | Hourly | Crypto | Ripple range | quadratic x1 | CF Benchmarks |
| KXSOL | Hourly | Crypto | Solana range | quadratic x1 | CF Benchmarks |
| KXSOLD | Hourly | Crypto | SOL Directional | quadratic x1 | CF Benchmarks |
| KXSOLE | Hourly | Crypto | SOL Range | quadratic x1 | CF Benchmarks |
| KXSOLMAXH | Hourly | Crypto | How high will SOL get this hour? | quadratic x1 | CF Benchmarks |
| KXSOLMINH | Hourly | Crypto | How low will SOL get this hour? | quadratic x1 | CF Benchmarks |
| KXTON | Hourly | Crypto | TON range | quadratic x1 | CF Benchmarks |
| KXTOND | Hourly | Crypto | TON Directional | quadratic x1 | CF Benchmarks |
| KXTONH | Hourly | Crypto | TON Directional | quadratic x1 | CF Benchmarks |
| KXTONMAXH | Hourly | Crypto | How high will TON get this hour? | quadratic x1 | CF Benchmarks |
| KXTONMINH | Hourly | Crypto | How low will TON get this hour? | quadratic x1 | CF Benchmarks |
| KXXRP | Hourly | Crypto | XRP Range | quadratic x1 | CF Benchmarks |
| KXXRPD | Hourly | Crypto | XRP Price above/below | quadratic x1 | CF Benchmarks |
| KXXRPMAXH | Hourly | Crypto | How high will XRP get this hour? | quadratic x1 | CF Benchmarks |
| KXXRPMINH | Hourly | Crypto | How low will XRP get this hour? | quadratic x1 | CF Benchmarks |
| KXZEC | Hourly | Crypto | Zcash Range | quadratic x1 | CF Benchmarks |
| KXZECD | Hourly | Crypto | Zcash Directional | quadratic x1 | CF Benchmarks |
| KXZECH | Hourly | Crypto | Zcash Directional | quadratic x1 | CF Benchmarks |
| KXZECMAXH | Hourly | Crypto | How high will ZEC get this hour? | quadratic x1 | CF Benchmarks |
| KXZECMINH | Hourly | Crypto | How low will ZEC get this hour? | quadratic x1 | CF Benchmarks |
| KXKPOWMIDH | Hourly | Elections | KPOW Midterms Hourly | quadratic x1 | Pyth - KPOW Midterms |
| AUDUSDH | Hourly | Financials | AUD/USD over/under | quadratic x1 | ICE |
| GBPUSD | Hourly | Financials | GBP/USD over/under | quadratic x1 | ICE |
| GBPUSDH | Hourly | Financials | GBP/USD over/under | quadratic x1 | ICE |
| INXI | Hourly | Financials | S&P500 hourly | quadratic x1 | For example, Google Finance |
| KX10YRRATEH | Hourly | Financials | US 10Y Treasury yield hourly | quadratic x1 | Pyth - 10Y UST |
| KX20YRRATEH | Hourly | Financials | US 20Y Treasury yield hourly | quadratic x1 | Pyth |
| KX2YRRATEH | Hourly | Financials | US 2Y Treasury yield hourly | quadratic x1 | Pyth - 2Y UST |
| KX30YRRATEH | Hourly | Financials | US 30Y Treasury yield hourly | quadratic x1 | Pyth - 30Y UST |
| KX5YRRATEH | Hourly | Financials | US 5Y Treasury yield hourly | quadratic x1 | Pyth - 5Y UST |
| KX7YRRATEH | Hourly | Financials | US 7Y Treasury yield hourly | quadratic x1 | Pyth - 7Y UST |
| KXAUDUSDAH | Hourly | Financials | AUDUSD Daily | quadratic x1 | Pyth - AUDUSD |
| KXAUDUSDH | Hourly | Financials | AUD/USD over/under | quadratic x1 | ICE |
| KXDJI | Hourly | Financials | DJI Hourly | quadratic x1 | Pyth |
| KXDJIAH | Hourly | Financials | Dow Jones hourly | quadratic x1 | Pyth |
| KXEURUSDAH | Hourly | Financials | EURUSD hourly | quadratic x1 | Pyth - EURUSD |
| KXEURUSDH | Hourly | Financials | EUR/USD over/under | quadratic x1 | ICE  |
| KXEURUSDHA | Hourly | Financials | EURUSD Hourly | quadratic x1 | Pyth - EURUSD |
| KXGBPUSD | Hourly | Financials | GBP/USD over/under | quadratic x1 | ICE |
| KXGBPUSDAH | Hourly | Financials | GBPUSD Hourly | quadratic x1 | Pyth - GBPUSD |
| KXGBPUSDH | Hourly | Financials | GBP/USD over/under | quadratic x1 | ICE |
| KXINXI | Hourly | Financials | S&P500 hourly | quadratic x1 | For example, Google Finance |
| KXINXU | Hourly | Financials | S&P 500 above/below | quadratic x1 | S&P Dow Jones Indices - S&P 500 |
| KXKR200 | Hourly | Financials | KOSPI | quadratic x1 | Pyth - KOSPI |
| KXNASDAQ100U | Hourly | Financials | Nasdaq above/below | quadratic x1 | For example, Google Finance |
| KXNKY | Hourly | Financials | NKY Hourly | quadratic x1 | Pyth |
| KXNZDUSDAH | Hourly | Financials | NZDUSD Hourly | quadratic x1 | Pyth - NZDUSD |
| KXUSDBRLAH | Hourly | Financials | SDBRL Hourly | quadratic x1 | Pyth - USDBRL |
| KXUSDCADAH | Hourly | Financials | USDCAD Hourly | quadratic x1 | Pyth - USDCAD |
| KXUSDCHFAH | Hourly | Financials | USDCHF Hourly | quadratic x1 | Pyth - USDCHF |
| KXUSDCNHAH | Hourly | Financials | USDCNH Hourly | quadratic x1 | Pyth - USDCNH |
| KXUSDCNYAH | Hourly | Financials | USDCNY Hourly | quadratic x1 | Pyth - USDCNY |
| KXUSDCZKAH | Hourly | Financials | USDCZK Hourly | quadratic x1 | Pyth - USDCZK |
| KXUSDHKDAH | Hourly | Financials | USDHKD Hourly | quadratic x1 | Pyth - USDHKD |
| KXUSDHUFAH | Hourly | Financials | USDHUF Hourly | quadratic x1 | Pyth - USDHUF |
| KXUSDIDRAH | Hourly | Financials | USDIDR Hourly | quadratic x1 | Pyth - USDIDR |
| KXUSDINRAH | Hourly | Financials | USDINR Hourly | quadratic x1 | Pyth - USDINR |
| KXUSDJPYH | Hourly | Financials | USD/JPY daily over/under | quadratic x1 | ICE  |
| KXUSDKRWAH | Hourly | Financials | USDKRW Hourly | quadratic x1 | Pyth - USDKRW |
| KXUSDMXNAH | Hourly | Financials | USDMXN Hourly | quadratic x1 | Pyth - USDMXN |
| KXUSDMYRAH | Hourly | Financials | USDMYR Hourly | quadratic x1 | Pyth - USDMYR |
| KXUSDNOKAH | Hourly | Financials | USDNOK Hourly | quadratic x1 | Pyth - USDNOK |
| KXUSDPHPAH | Hourly | Financials | USDPHP Hourly | quadratic x1 | Pyth - USDPHP |
| KXUSDPLNAH | Hourly | Financials | USDPLN Hourly | quadratic x1 | Pyth - USDPLN |
| KXUSDSGDAH | Hourly | Financials | USDSGD Hourly | quadratic x1 | Pyth - USDSGD |
| KXUSDTHBAH | Hourly | Financials | USDTHB Hourly | quadratic x1 | Pyth - USDTHB |
| KXUSDTRYAH | Hourly | Financials | USDTRY Hourly | quadratic x1 | Pyth - USDTRY |
| KXUSDTWDAH | Hourly | Financials | USDTWD Hourly | quadratic x1 | Pyth - USDTWD |
| KXUSDZARAH | Hourly | Financials | USDZAR Hourly | quadratic x1 | Pyth - USDZAR |
| NASDAQ100I | Hourly | Financials | Nasdaq-100 hourly | quadratic x1 | For example, Google Finance |
| WTIH | Hourly | Financials | WTI oil over/under | quadratic x1 | ICE |
| KXTPSMYANMAR | Hourly | Politics | Myanmar | quadratic x1 | ABC, Fox News, MSNBC, The Wall Street Journal |

Polymarket US market objects also carry `assetPriceTerms.priceToBeat` (the window's strike) and `settlementPrice`, and name one-second chart buckets of the index. The index history itself is keyless at `/v1/asset-prices/history` (assets `crypto:btc`, `commodity:gold`, `equity:usa500` and so on; buckets from 1 second to 1 day; 3,600 candles a call; read back one week on 2026-12-21; 1 to 3 seconds behind real time). Book-derived price history is at `/v1/price-history` (not read; held out).
