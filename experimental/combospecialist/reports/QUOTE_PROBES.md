# Quote probes: which slips to read off the app, and what each one tells us

Written 2026-12-22. Combo prices on Polymarket US cannot be read without an account, so every real price this desk
has came from a slip the user built in the app without buying it. Three slips so far (LEDGER.md, "Observed quotes").
This page lists the slips worth reading next. Each takes under a minute and costs nothing: build it, note the leg
percentages and the payout, clear it.

The payout the app shows already includes its fee. Cost per $1 of payout = 1 / payout.

## Kept in testing: three shapes with a measured fair value, where a buyer's result depends only on the quote

| # | slip | when | fair payout before fee | a minimum-size test only at |
|---|---|---|---|---|
| 1 | BTC Up + ETH Up (or both Down), 15-minute | in the first minute of a window, legs near 50% | about 2.4x | 2.55x or more |
| 2 | first-half Over + game Over, NBA, main lines | before tip-off | about 2.4x to 2.6x | about 3.1x or more |
| 3 | favourite to win + favourite's team total Over, NBA | before tip-off | about 2.5x to 2.7x | about 3.2x or more |

Seen so far: shape 1 once, at 2.83x with legs at 39% and 42% (fair for those legs was about 3.1x before fee, so no
trade). Shapes 2 and 3 never. Rule set in advance: a shape is proposed to the user for a minimum-size test only
after it clears its last column on two separate days. One quote is one quote.

For legs away from 50%, `python3 harness/check_quote.py` gives the same judgement from the leg percentages.

## New probes: each answers one question about how the maker prices

| # | slip | question it answers | reading |
|---|---|---|---|
| 4 | BTC Up + ETH Up + SOL Up + XRP Up, first minute of a window | does the maker handle four correlated legs as well as two? | fair is about 0.31, a payout near 3.2x before fee. 3.6x or more would be a buyer's price; 2.9x or less means four legs are marked up more than two |
| 5 | first-half Under + game Over, NBA | does the maker price negative correlation? | fair is about 0.11, a payout near 9x. A payout near 4x (the leg product) means the maker ignores it and a buyer overpays more than double |
| 6 | favourite to win + game Over, NBA | the maker's markup where there is no correlation at all | fair equals the leg product. Whatever the payout falls short of 1 / (leg 1 x leg 2) is pure markup plus fee |
| 7 | two favourites to win in two different NBA games | markup on a cross-game pair, again with no correlation | as probe 6 |
| 8 | the same slip as any above, built twice a few minutes apart | how much the quote moves on its own | tells us how stale a screenshot is |

Probes 6 and 7 matter most for the selling ideas: they measure the maker's margin directly, which is the most a
resting sell order inside the maker's price could earn.

## Probe 10: a coin's first 5 minutes with its 15 minutes (measured, CS-014)

In the first seconds of a 15-minute window, pair "BTC Up or Down 5m: Up" with "BTC Up or Down 15m: Up" (the 5-minute
window that starts at the same time). Both legs should show near 50%.

- fair value 0.35, a payout of 2.86x before fee;
- a payout of 3.1x or more would be a buyer's price (cost at or under 0.32);
- a payout near 4x would mean the maker multiplies the legs and ignores that one window sits inside the other.

Payout needed for a closer look (fair payout before fee in brackets), by the leg prices shown. Use mid prices: about
half a cent under each percentage the app shows. Valid only in the first half minute or so of the window.

| 5-minute leg | 15m at 45% | 15m at 50% | 15m at 55% |
|---|---|---|---|
| 45% | 3.69x (3.32x) | 3.40x (3.09x) | 3.17x (2.90x) |
| 50% | 3.40x (3.09x) | 3.12x (2.86x) | 2.91x (2.67x) |
| 55% | 3.17x (2.90x) | 2.91x (2.67x) | 2.69x (2.49x) |

Both markets carried the venue's combo flag for BTC and ETH on 2026-12-25; whether the app accepts the pair is untested.

The same reading holds for the other three coins. If the app refuses to combine the two, that is an answer too.

## Probe 9: the four-corner check (needs no model at all)

Take two matches or games that have not started, each a two-way market (A or B, C or D). Build the four combos one
after another, as quickly as possible: A+C, A+D, B+C, B+D. Exactly one of the four must win, so buying all four
with stakes in proportion to 1 / payout returns $1 for certain. Add up 1 / payout over the four:

- above 1.00 (expected: about 1.10 to 1.15, since the app fee alone is 10% to 15% of a combo price): that excess is the whole cost of combos on that pair, fee and margin
  together, with no estimate from this desk in it;
- below 1.00: a locked-in profit before any model. That would be a leak to find first (a stale leg, a rounding
  artefact, a quote that would not fill), and only then a trade.

Added after a slip on a 9% longshot came out about 5% under the product of the displayed leg mids. Whole-cent leg
displays cannot tell 8% from 9%, so that reading could not be trusted; this check does not depend on the legs.

## What a slip does not tell us

- It is the price to buy. The app shows no price to sell a combo you do not hold.
- It is one maker's answer at one moment and for a small size. A larger order may be quoted worse.
- The leg percentages on the slip are asking prices. On thin markets (half winners, for example) they can sit far
  above the true chance: one market's three outcomes summed to 129%.
