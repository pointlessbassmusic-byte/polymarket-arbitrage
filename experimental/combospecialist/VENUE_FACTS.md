# Combo facts by venue

Read 2026-12-21 by combospecialist. Every line names its source. "Docs" pages were fetched as `.md` from the venue's
own documentation site. "Object" means a field read from the venue's public API. Where I could not verify a fact
myself, the line says who did and that I did not.

## The short version

| | Polymarket US | Kalshi |
|---|---|---|
| What a combo is | one instrument with 2 to 50 legs (API); the app FAQ says 2 to 10 markets | one binary market inside a "multivariate event collection" |
| Leg sides | each leg is buy or sell of an existing market | each leg is yes or no of an existing market |
| How it trades | its own order book under an opaque symbol; a request for quote (RFQ) is the usual way to get a price | its own order book; prices come from an RFQ, and the matched orders then go through the public book |
| Who can read prices without a key | nobody: no combo, RFQ or RFQ-trade endpoint answers without a key | anyone: combo prints are on the public trade tape and combo objects list their legs; RFQ quotes are private |
| Settlement | product of the leg values; $0 as soon as one leg loses; a leg that cannot resolve counts at its last fair market price | $1 if every leg resolves as selected, else $0; no partial payout; "Forgive 1" combos allow one miss and are separate markets |
| Taker fee per contract | p x [T x (1-p) + 0.06 x (1-p)^4] + 0.60 x p^8 x p x (1-p), T = 0.0695 by API, 0.11 to 0.0695 in the app | 0.07 x p x (1-p) (not re-read by me, see below) |
| Maker fee per contract | 0.03 x p x (1-p), no rebate | a combo maker fee on the cross-category series (Mandel's read, not mine) |
| Same-game legs | allowed, unless impossible or redundant | allowed; 94 of 137 combos in one tape snapshot had two or more legs on one game |
| 15-minute crypto legs | allowed: `comboEnabled` is true on every one of 15,659 market objects read | none seen among 1,765 legs in one tape snapshot |

## Polymarket US

1. **Definition.** "A combo is a user-defined instrument containing 2-50 legs. Each leg identifies an existing market
   symbol and whether the combo buys or sells that leg." Source: docs.polymarket.us/api-reference/combos/overview.md.
   The retail FAQ says "A combo combines 2 to 10 markets" (docs.polymarket.us/faqs/combos-faqs.md). The two pages
   disagree on the maximum; the app limit is probably 10 and the API limit 50, but neither page says so.
2. **Which markets can be combined.** The market object carries `comboEnabled` and the event object carries
   `combos.enabled`. Read on the gateway: the live event `btc-updown-15m-2026-12-21-2230z` had `comboEnabled: true`;
   all 15,659 settled 15-minute BTC, ETH, SOL and XRP markets from 2026-10-16 to 2026-11-25 that I pulled had it
   true; NBA and NFL moneyline, full-game spread and full-game total markets had it true
   (`gateway.polymarket.us/v1/events/slug/...`). `CreateCombo` rejects a leg "whose market is not eligible for
   combos" (docs.polymarket.us/partners/orders/combos-takers.md).
3. **Leg rules.** Legs on the same game are allowed, "including a spread with the moneyline, as long as the set is
   possible and not redundant". Rejected: fewer than 2 legs, a repeated symbol, legs that "cannot all settle as
   selected", and a leg "already implied by another leg, for example buying a team's spread and the same team to
   win". There is no endpoint to validate legs without creating the combo. Source: combos-takers.md.
4. **How it is quoted.** Request for quote over an order book. The requester sends a contract quantity or a cash
   amount and no side. A maker answers with two prices: `buyPrice` (the maker sells) and `sellPrice` (the maker
   buys). Lowest ask and highest bid win; ties go to the earlier quote. The maker has a 3-second last look after
   acceptance, then both orders are submitted 1 second later, maker first. The quote response target is 200 ms.
   With `restRemainder: false` the requester's order is immediate-or-cancel on the combo's book, so it can fill in
   part or not at all. Source: docs.polymarket.us/trader-guide/combos.md and combos-takers.md.
5. **Tick and size.** The combo's `tickSize` is on the combo or RFQ object (the docs example shows 0.001). A
   quantity "must meet the instrument minimum"; the number is not given for combos. Single 15-minute markets show
   `minimumTradeQty: 0.01` and `orderPriceMinTickSize: 0.01` (market object). The docs' worked example is a $10.00
   cash RFQ. Source: trader-guide/combos.md, combos-takers.md, market object.
6. **RFQ on single markets.** "An RFQ can be for any open, tradable instrument, not only a combo." The 15-minute BTC
   market object carries `singlesRfqConfig` with `minOrderValueUsd: 500`, so a single-market RFQ there needs a
   $500 order. Source: trader-guide/combos.md, market object.
7. **Settlement.** "The combo settles at the product of those values", a buy leg counting its settlement price and
   a sell leg one minus it. "Once any leg settles against its side, the combo's value is fixed at $0, and it settles
   without waiting for the remaining legs." A leg that cannot resolve "settles at its last fair market price", and
   the payout is multiplied by it. Source: combos-takers.md and combos-faqs.md.
8. **Fees.** Source for all of this: docs.polymarket.us/fees.md.
   - Single market taker: T x C x p x (1-p). T is 0.0695 for every API order; in the app it is 0.11 below $10,000
     of 30-day taker volume, falling to 0.0695 at $250,000. A new account pays 0.0695 for its first 7 days. The
     market object shows `feeCoefficient: 0.11`, the app's first tier.
   - Combo taker: C x p x [T x (1-p) + 0.06 x (1-p)^4], and from 1:00 PM ET on 2026-12-17 one more term,
     0.60 x p^8 x C x p x (1-p). "The curve applies to the combo execution as a whole, not separately to its
     component legs." The page's own example: 100 contracts at $0.10 cost $1.02 in taker fee.
   - Combo maker: 0.03 x C x p x (1-p). "Combo fills carry no maker rebate." On single markets a maker pays nothing
     and earns a rebate only above $10 million of 30-day maker volume.
   - API takers get 70% of taker fees back, single and combo, through 2026-12-31.
   - Fees round to the cent per fill, half to even.
   - A cash RFQ's amount includes the combo taker fee (combos-takers.md).
9. **Creation limit.** 3,000 new combos per participant per week on the combos overview page; the docs index line
   for "Create combo" says 1,000. The pages disagree.
10. **What can be read without a key.** Nothing about combos. `gateway.polymarket.us/v1/combos`, `/v1/rfqs` and
    `/v1/rfqs/trades` return 404; `api.polymarket.us/v1/rfqs/trades` returns 401 "Missing required API key
    headers". With a key, `GET /v1/rfqs/trades` "Returns anonymous original fills where either order originated
    from an RFQ", for all participants, which would be the tape of combo prints. I hold no key and asked for none.
11. **The 15-minute crypto contract.** Up if the index price at the window's end is greater than or equal to the
    price at its start; index `BRTI` for BTC (market object `assetPriceTerms`, market description). Slugs are
    `{coin}-updown-15m-YYYY-MM-DD-HHMMz`. DOGE had no resolved 15-minute market in 2026-10-16 to 2026-11-25 (zero of
    3,909 window starts), so DOGE cannot be in a combo study of those dates.

### What the fee costs, per contract

Computed from the formulas above (`harness/fees.py`). The percentage is the fee over the price paid.

| combo price | PMUS combo taker, app tier 1 (0.11) | PMUS combo taker, API (0.0695) | same after the 70% rebate (to 2026-12-31) | PMUS combo maker | PMUS single-market taker, API | Kalshi taker 0.07 p(1-p) |
|---|---|---|---|---|---|---|
| 0.02 | 0.33c (16.3%) | 0.25c (12.3%) | 0.07c (3.7%) | 0.06c (2.9%) | 0.14c (6.8%) | 0.14c (6.9%) |
| 0.05 | 0.77c (15.3%) | 0.57c (11.5%) | 0.17c (3.4%) | 0.14c (2.9%) | 0.33c (6.6%) | 0.33c (6.7%) |
| 0.10 | 1.38c (13.8%) | 1.02c (10.2%) | 0.31c (3.1%) | 0.27c (2.7%) | 0.63c (6.3%) | 0.63c (6.3%) |
| 0.25 | 2.54c (10.1%) | 1.78c (7.1%) | 0.53c (2.1%) | 0.56c (2.2%) | 1.30c (5.2%) | 1.31c (5.3%) |
| 0.42 | 2.98c (7.1%) | 1.99c (4.7%) | 0.60c (1.4%) | 0.73c (1.7%) | 1.69c (4.0%) | 1.71c (4.1%) |
| 0.50 | 3.00c (6.0%) | 1.98c (4.0%) | 0.60c (1.2%) | 0.75c (1.5%) | 1.74c (3.5%) | 1.75c (3.5%) |
| 0.75 | 3.21c (4.3%) | 2.45c (3.3%) | 0.73c (1.0%) | 0.56c (0.8%) | 1.30c (1.7%) | 1.31c (1.8%) |
| 0.90 | 3.32c (3.7%) | 2.95c (3.3%) | 0.89c (1.0%) | 0.27c (0.3%) | 0.63c (0.7%) | 0.63c (0.7%) |
| 0.95 | 2.41c (2.5%) | 2.22c (2.3%) | 0.67c (0.7%) | 0.14c (0.2%) | 0.33c (0.3%) | 0.33c (0.4%) |

Three things follow from the table, all arithmetic and none of it a trading result:

- On Polymarket US a combo taker pays about 1.6 times the single-market fee at a 10c price and about 4.7 times at
  90c. The term added on 2026-12-17 only matters above about 70c: it is what makes a 90c combo cost 2.95c.
- A combo at a high price is the most expensive thing to take on the venue. A hedge built from a favourite-heavy
  combo pays 3.3% of the price in fee at 90c against 0.7% for a single market.
- A combo maker on Polymarket US pays about 0.4 to 0.5 of what a single-market taker pays, where a single-market
  maker pays nothing. Making combos is charged; making singles is not.

## Kalshi

The Kalshi API refused my fourth keyless call (HTTP 429, 62 seconds after the third) and I stopped. So the fee type
by series and the list of open collections are **not** re-read by me. They are in Mandel's note
`mandel/knowledge/adjacent/A51-web-sweep-kalshicombos.md` (read 2026-12-21) and are marked "A51" below.

1. **Definition and trading.** "Combos allow you to trade custom combinations of events in a single position. Each
   combo is a unique market with its own dedicated order book." Prices "are determined through a Request For Quote
   (RFQ) system"; "If no market participant responds to the RFQ with a quote, the combo order will not fill."
   Source: help.kalshi.com/en/articles/13823820-combos.
2. **RFQ mechanics.** Makers answer with a `yes_bid` and a `no_bid` for the full size; quotes are private to the
   requester and that maker. Combo markets are "High Volatility Markets": 3 s for the maker to confirm, then a 1 s
   timer, then "orders are entered into the book". A quote with both bids above $0.75 is rejected. Combo quotes
   step $0.001 between $0.01 and $0.99 and $0.0001 outside. Size goes in 0.01-contract steps or as a dollar target
   that includes the fee by default. A combo market must be created before it can be quoted; 5,000 new combos per
   user per rolling 7 days. Creating many RFQs that end unaccepted makes each new one cost more of the write
   budget. Source: docs.kalshi.com/getting_started/rfqs.md.
3. **Which legs can be combined.** Whatever a collection lists. The API rejects `conflicting_leg_outcomes`,
   `duplicated_legs` ("already guaranteed by one") and `invalid_market_combination`. Source: rfqs.md.
4. **Settlement.** $1.00 when every component resolves as needed, $0 otherwise, "no partial payout". A component
   that settles between $0 and $1 is handled by the combo's contract terms (A51 quotes the collection rule:
   "Scalar outcomes are multiplied (rounded down)"; I did not read that rule text). A player's injury does not
   cancel a combo. "Forgive 1" is a separate combo with its own price that still pays if exactly one component
   misses. A combo cannot be sold leg by leg; cashing out needs a live quote. Source: help page above.
5. **Fees.** Taker 0.07 x C x p x (1-p); the cross-category and multi-game combo series carry fee type
   `quadratic_with_combo_maker_fees` since 2026-08-20. Source: A51, not re-read by me.
6. **Public data.** `GET /markets/trades` carries combo prints with `yes_price_dollars`, `count_fp` and the taker's
   side. A combo's market object lists `mve_selected_legs` (event ticker, market ticker, side) and
   `allowed_leg_misses`. Source: my one snapshot, below.
7. **Rate limit from this box.** Three keyless calls passed at 62-second spacing (one trades page, two
   `/markets?tickers=` pages of 100 and 37 combos); the fourth returned 429. No retry was made.

### One tape snapshot (2026-12-21 22:45:04 to 22:45:07 UTC, the 1,000 most recent prints)

Descriptive only. One three-second slice of one evening; shares move from minute to minute (A51 saw 316 and 244
combo prints per 1,000 in two pulls an hour apart).

- 171 of 1,000 prints were combos, on 137 combo markets. 164 were taker-buys-YES, 7 taker-buys-NO.
- Combo print prices: quartiles 0.46c, 2.5c, 11.7c. The 171 prints were 124,978 contracts and $3,281 at the YES
  price.
- 135 of the 137 combos were in collection `KXMVECROSSCATEGORY-R`, 2 in the one-miss collection.
- Legs per combo: median 7, largest 89; 34% of combos had more than 10 legs.
- 94 of 137 combos had two or more legs on the same game; 45 were entirely on one game.
- 1,765 legs across 70 series. The largest: NBA player points 249, NBA game winner 202, NBA assists 113, college
  basketball game winner 110, NBA rebounds 100. No crypto, economics or politics leg. 86% of legs were YES.
- 23 of 137 combos showed a two-sided resting book of their own at read time; the rest showed 0 bid and 1.00 ask,
  which is what an RFQ-only market looks like between trades.

## Not checked

- No Polymarket US combo quote, RFQ or fill was seen. Everything about its combo pricing above is from documents.
- Kalshi's fee schedule PDF, the combo contract terms and the series fee types were not read by me.
- Whether a retail account may quote combos on either venue. Polymarket US documents the quoting calls under its
  Retail API ("Creates a quote using the authenticated Retail account"), which suggests yes; Kalshi's guide does
  not define who is an eligible maker (A51).
- Minimum combo size on either venue, as a number.
