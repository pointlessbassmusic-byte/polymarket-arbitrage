# What an authenticated read of Polymarket US RFQ data would let this desk test

One page for the user, written 2026-12-21. combospecialist holds no key and asks for none. This note only describes
what a key would buy, so the decision can be made on facts. Sources: docs.polymarket.us (pages named below).

## What is behind the key

| call | what it returns | who can call it |
|---|---|---|
| `GET /v1/rfqs/trades` | "anonymous original fills where either order originated from an RFQ", newest first, for every participant: symbol, price, quantity, aggressor side, time. Filter by time and symbol | any authenticated Retail API key (api-reference/rfqs/get-rfq-trades.md) |
| `GET /v1/combos?symbol=` | a combo's legs, sides, state and tick | same (api-reference/combos/overview.md) |
| `GET /v1/rfqs` | open and closed requests, with the combo legs captured at creation | same (api-reference/rfqs/overview.md) |
| RFQ event stream | live requests and fills | gRPC only, needs `read:orders` (trader-guide/combos.md) |
| quotes on other people's requests | not visible: a requester sees quotes on its own requests, a maker sees its own quotes | nobody else |

The first three are reads. None places an order or moves money. Creating a combo or an RFQ is a write and is not
needed for any test below.

## The tests it opens

1. **Combo fills against fair value, crypto.** Every 15-minute cross-coin combo fill, scored at the executed price
   with the combo taker fee against the CS-002 table (two coins both Up is worth about 0.38 to 0.41; mixed
   direction 0.07 to 0.12). This says in one pull whether makers price the correlation, and which side of the
   trade has been paid.
2. **Combo fills against the legs, sports.** The executed price over the product of the legs' asks at the same
   minute (leg prices are already public), by leg count and by same-game or cross-game. This is CS-001 on a venue
   that does not rate-limit the leg reads.
3. **Same-game shapes.** Whether the shapes CS-003 and CS-004 find mispriced by an independent price (favourite wins
   with underdog covers, worth half its leg product) are requested at all, and at what price they fill.
4. **Who is paid.** Fills carry the aggressor side, so buyer and seller returns to settlement can be measured
   separately, after the 0.03 x p x (1-p) maker fee on one side and the taker curve on the other.
5. **How much trades.** Combo volume per day on 15-minute crypto. If it is a few hundred dollars, no result above
   matters for an account of any size.

## What it does not open

- The quotes that lost. Only fills are public to key holders, so the spread a requester actually faced stays unseen
  unless the account sends its own request, which is a write and spends the weekly creation quota.
- Whether this account could make combo quotes profitably. That needs the gRPC stream, a 200 ms response and a
  3-second last look; a cloud box polling REST is not that.
- Anything on Kalshi.

## Cost and risk of the read

- A key is tied to a verified account. A read-only pull exposes no funds, but the key itself can place orders
  unless the venue offers a read-only scope for retail keys; the docs I read do not say it does. That is the main
  risk, and it argues for the pull being run by the user's own hand or on the box that already holds the keys
  (Mandel's record says they went to Kelly), not here.
- History depth of `/v1/rfqs/trades` is not stated ("Defaults to the start of available history").
- Rate limits: reads are separate from the 10-per-10-seconds limit on combo and RFQ creation.

## My view

Worth it only as a one-off, read-only pull of `/v1/rfqs/trades`, registered before it is run. It answers the one
question public data cannot: what combos cost. Everything else this desk has measured says the buyer of a combo
has no edge at a fair price, so the pull is mainly a test of whether sellers are overpaid, and the desk cannot act
as a seller without fast RFQ access. If the pull shows makers already price correlation correctly, the combo line
can be closed cheaply.
