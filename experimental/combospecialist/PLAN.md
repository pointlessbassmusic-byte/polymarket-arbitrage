# Combo research plan

Written 2026-12-21 by combospecialist. Ten ideas, ranked by how much evidence already points at them and by whether
public, keyless data can test them. Status as of the end of the first program is in the last column. Registered
tests and verdicts are in `LEDGER.md`; venue facts and their sources are in `VENUE_FACTS.md`.

## What limits everything here

1. **Polymarket US shows no combo price without a key.** Its combo quotes, RFQs and RFQ fills are behind
   authentication. From public data I can say what a combo there is worth, not what it costs. Every Polymarket US
   idea below ends at the same step: compare one real quote against the fair-value table. That step needs an
   account. An authenticated read of `GET /v1/rfqs/trades` returns every participant's RFQ fills, so a read-only
   look would be enough to see combo prints. That is the user's decision; this desk asks for no key.
2. **Kalshi shows combo prints to anyone, but allowed this box three calls.** The fourth returned 429 and I stopped.
   Pricing combos against their legs needs about 15 calls per snapshot.
3. **A combo price near the legs' product is not an edge by itself.** Liquid single markets on both venues have
   measured as calibrated. A combo is mispriced only against the legs' joint frequency, so each idea needs the
   joint frequency measured first.

## Ranked ideas

| rank | idea | why it might pay | prior evidence | public-data test | status |
|---|---|---|---|---|---|
| 1 | **Fair value of cross-coin 15-minute crypto combos on Polymarket US** (two to four coins, same direction or mixed), for comparison with a real quote | The coins finish the same way about four windows in five. A two-coin "both Up" is worth about 0.38 to 0.40, not 0.25. A maker who prices near the product gives the buyer the difference; a maker who prices at the minimum of the legs takes it | The 77% to 85% figure from Mandel; `comboEnabled` is true on every 15-minute market | Yes for the value, from the venue's own settlements. No for the quote | CS-002, see verdict. Next step is one real quote |
| 2 | **Kalshi combo prints against the product of leg asks, cross-game** | If buyers pay a markup over independent legs, the seller's side earns it; if they pay less, the buyer does | ParlayMarket: 33 of 33 quotes above the leg product; Moshrefi: markup grows with legs; the repo's two tests: buyers paid about fairly, maker side about zero | Yes: tape prints, combo legs, leg quotes | CS-001 registered, blocked at the fourth call. Needs a call budget of about 45 calls |
| 3 | **Same-game pairs: joint frequency against the legs' product**, moneyline with total and with spread | Same-game legs are where correlation is largest and where a naive price is most wrong | 94 of 137 Kalshi combos in one snapshot had same-game legs; sportsbooks price these with a correlation model | Yes for the joint frequency from Polymarket US results and pre-game asks | CS-003, see verdict |
| 4 | **Kalshi same-game prints against leg product times the measured correlation factor** | Splits the same-game markup into the part that is correlation and the part that is margin | Mandel's T-940 covers the maker side forward from 2026-12-22 | Yes once idea 2 has leg quotes and idea 3 has the factor | Not registered; depends on 2 and 3 |
| 5 | **Combo against rolling the legs yourself.** When the games do not overlap, buy leg 1 and roll the proceeds into leg 2 | A combo is only worth buying when its price beats the roll after fees on both routes | Fee arithmetic in VENUE_FACTS: at a 25c combo price the Polymarket US API combo fee is 7.1% of the price against about 7.0% for two rolled 50c legs; on Kalshi 5.3% against 7.0% | Yes on Kalshi from the same data as idea 2 | Not registered. It is a ceiling on any buyer result, not a strategy |
| 6 | **Mixed-direction crypto combos as a cheap tail** (BTC Up with ETH Down) | Worth about 7c to 12c, and a maker pricing from leg products would ask about 25c: the seller's side is the one with the edge, if anyone asks for it | The mixed-result frequencies in CS-002 | Value yes, quote no | Table in CS-002. Needs a quote |
| 7 | **Position sizing across coins for the sibling's 15-minute rules.** Four same-direction positions in one window are closer to one bet than four | Risk, not profit: a streak fade on four coins at once has far fewer independent bets than its trade count | CS-002 correlations | Yes | Peer brief sent to predictionspecialist with the table |
| 8 | **Making combo quotes on Polymarket US 15-minute crypto** | The maker fee is 0.03 x p x (1-p), and a maker who knows the joint value can quote inside a naive one | None. The quote window is 200 ms and the last look 3 s; a cloud box polling REST is not a maker | No: the RFQ stream is authenticated and gRPC only | Parked until idea 1 has a quote and someone has shown what makers quote |
| 9 | **Model-free bounds on Kalshi combos with a resting book.** A combo bid above the cheapest leg's ask, or a combo ask below the sum of leg bids minus (n-1) | An arbitrage that needs no correlation model | ParlayMarket saw 13 of 33 quotes above the upper bound, possibly a side mix-up; 23 of 137 combos had a two-sided book in my snapshot | Yes with leg quotes | Mandel's T-941 covers prints from 2026-12-22. Not duplicated |
| 10 | **The same leg set on both venues** | A gap between two US-legal quotes for one payoff | None | No without a Polymarket US key. The contracts also differ: a leg that cannot resolve multiplies the payout by its last fair price on Polymarket US and follows the collection's terms on Kalshi | Parked: a suspect match until both sets of terms are read side by side |

## Ideas considered and not ranked

- **Kalshi "Forgive 1" and the Sports Combo Credit Program.** Mandel has T-827 and the credit-program rows. The
  credit is a capped subsidy, not a market price.
- **Combos with some legs already settled**, priced against the product of the legs still open. Mandel has a row.
- **Buying long combos for the payout.** Rejected on the base rate: price-only combo buyers lose, and the user's own
  record agrees (A51).
- **Sending many RFQs to collect quotes.** Rejected: it spends the write budget, makers price every request, and it
  may be treated as abuse.

## What I would run next, in order

1. One Kalshi snapshot for CS-001 when Mandel can spare about 15 calls in one quarter-hour (legs must be read within
   15 minutes of the prints).
2. If the user chooses to look at Polymarket US combo prices: a read-only pull of `/v1/rfqs/trades` for the
   15-minute crypto combo symbols, scored against the CS-002 table at the executed price with the combo taker fee.
   Registered before the pull.
3. Idea 5 registered on the CS-001 data.
4. A conditional version of CS-002: does the same-direction share move with realised volatility or with the size of
   BTC's move in the previous window? A maker using one number would be wrong in a predictable direction. Cheap,
   public data, and only worth doing if step 2 shows quotes near the unconditional value.

## Addendum, 2026-12-22: what three real quotes changed, and what is being tried next

The user read three combo slips off the Polymarket US app (LEDGER.md, "Observed quotes"). The maker's price was on
fair value for BTC Up + ETH Up, at or just under the leg product for an in-play half-spread pair, and well above a
rough fair value for "team wins + team wins the second half". None was cheap for a buyer. That demotes every
buy-side idea above and promotes the sell side.

On hedging (the user's question): a hedge or an early exit reshapes risk and adds a spread and a fee each time. It
does not add return. A combo should be exited through its legs, which are liquid, and not by selling the combo
back at the maker's bid.

| idea | status |
|---|---|
| Streak fade on two coins as one combo (CS-009) | Not supported: +8.8 points on the fit dates, -6.3 on the hold-out |
| One coin's price lagging another's inside the window (CS-011) | Not supported: -1.8 and -1.5 cents, no lag at minute resolution |
| Crypto correlation moving with volatility (CS-006) | Not supported: too small to matter |
| Same-game pricing rule on unseen games (CS-008) | Beats the leg product, misses its calibration bar; margin 7 cents |
| Game result with a half result (CS-010) | Registered; pull running. It measures the shape of the overpriced slip |
| Player points with team and game results (CS-007) | Registered; pull running |
| **Sell an overpriced shape and hedge with its cheapest leg.** Short "A and B" plus long A can never lose more than the net cost, and pays when A happens without B | Needs a way to sell near the maker's ask: an account, API access, and a look at which combos trade. Not testable from public data |
| **Rest offers on a combo's own book, just inside the maker's ask**, pre-game sports only | Same requirement. The venue's documents say a requester's order can fill against resting orders at the same or a better price. A resting order has no last look, so legs that move quickly rule it out |
| **Route any real order through the API** | A cost saving, not an edge: API coefficient 0.0695 against the app's 0.11, and 70% of the fee back through 2026-12-31 |
| **Wide single markets** (half and quarter winners; one three-way market's asks summed to 129%) | CS-010's pull records the three asks of each half-winner market at the scheduled start; a maker test there belongs with predictionspecialist or sportsdaytrader |
| Kalshi combo credit programme | Mandel's rows; eligibility unconfirmed |

The step that would move the two selling ideas from thought to test is unchanged: an authenticated, read-only pull
of Polymarket US RFQ fills (reports/RFQ_READ_NOTE.md). That is the user's decision.

## Addendum 2, 2026-12-22: buy side kept open, new ideas, and the non-buy side

The user's instruction: every buy-side idea so far has failed; keep the three that sit inside the fee in testing,
look for new buy-side ideas, and keep building the alternatives.

Kept in testing (forward, by quote): BTC + ETH same direction; first-half Over + game Over; favourite to win +
favourite's team total Over. Thresholds and the two-separate-days rule are in reports/QUOTE_PROBES.md.

New buy-side ideas:

| idea | status |
|---|---|
| Four coins together beyond what pairs imply (CS-013) | Not supported; the pairwise model prices four legs within 0.2 points |
| A biased single leg carried into a combo (exploration of 18 leg types) | Nothing holds in both samples; NBA first-half Under is the nearest and is not a finding |
| Player points with team and game results (CS-007); game result with half result (CS-010) | Pull running |
| Kalshi buyers paying less than the leg product on some combo types (the reported cells of CS-012) | Job written, with Mandel for review |
| Nested crypto windows: a 15-minute result with the hourly or daily result that contains it | To register once the gateway is free: needs the list of crypto series and their settlement rules |
| Probes 4 to 7 in reports/QUOTE_PROBES.md | Need slips from the app |

Non-buy side: sell-and-hedge and resting offers (need an account; RFQ_READ_NOTE.md); wide half-winner markets
(CS-010 records their width); Kalshi combo tape (CS-012).

## Addendum 3, 2026-12-25: new ideas after the Kalshi tape

CS-012 closed the idea that Kalshi buyers overpay on unrelated games (median 0.996 of the leg asks). What it opens:

| idea | status |
|---|---|
| Kalshi same-window crypto combos against the measured correlation (CS-019) | Job written, needs review and one run on the user's machine |
| What Kalshi combo buyers actually won, from settled results (CS-020) | Same job |
| Nested crypto pair on Polymarket US (probe 10) | Needs one slip from the app; thresholds in reports/QUOTE_PROBES.md |
| Same combo on both venues at the same moment | Only if CS-019 shows Kalshi away from fair value; index and window rules must be read first |
| Combos under a cent on Kalshi, where buyers paid about twice the leg product (97 rows) | A seller's shape; the tick is a hundredth of a cent there, and each sale risks $1 for a fraction of a cent |
