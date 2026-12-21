# SDT-005 Intra-event coherence: do related books ever leave a locked gap with size?

Registered 2026-12-21, before any order book for this test was read. Brief item 5. Books have no public
history on either venue, so this is a forward snapshot panel, not a backtest.

## Claim
Within one game, a set of asks that must pay at least $1 (or $2) can be bought for less after fees, with
size, for long enough that a polling reader could act.

## Venue and data
Main CLOB public books (`/books`, research read) for every open event in series NBA, NFL, NHL, EPL, La Liga,
Bundesliga, Serie A, Ligue 1 and UCL at each round. Fee per leg: the market's Gamma `feeSchedule.rate`
x p x (1-p). Polymarket US public books (`gateway.polymarket.us`, keyless) for the same leagues are scanned
with check C0 and C2-C4 where its listings allow, at 0.0695 x p x (1-p); US is the venue a trade would use.
Panel: 36 rounds, 5 minutes apart, starting when the harness first runs (about 07:30 UTC 2026-12-21). That
window is pre-game for the US leagues; in-play coverage needs a hosted recorder and is stated as a gap.

## Checks (each a package of best asks that pays >= $1, or >= $2 for C1b)
- C0 complement: ask(outcome 0) + ask(outcome 1) of one binary market.
- C1a soccer three-way: ask YES home + ask YES draw + ask YES away (pays exactly 1).
- C1b soccer three-way: ask NO home + ask NO draw + ask NO away (pays exactly 2).
- C2 spread ladder: same team, lines L1 easier than L2: ask YES(L1) + ask NO(L2) (pays 1, or 2 in between).
  Adjacent lines only.
- C3 totals ladder: ask OVER(lower line) + ask UNDER(next line up).
- C4 moneyline against spread: ask YES(team wins) + ask NO(team covers its minus line) for the smallest
  listed minus line of that team.
- C5 other complete negRisk game sets (exact margin, first to score), `negRiskAugmented` false: sum of YES asks.
Series and outright prices against the product of game prices (brief 5c) are NOT tested: the later games
are not listed yet, so the product is a model, not a package. Tennis outright overround is deferred with it.

## Definitions
- Net gap = payout floor - sum of best asks - sum of taker fees on each leg.
- Size = the smallest best-ask size across the legs, in shares.
- Tradable gap: net gap >= 0.002 and size >= 50 shares.
- Episode: consecutive rounds in which the same package is a tradable gap. Duration is known only to the
  5-minute round spacing.

## Statistics
Packages checked per round, by check and venue; the distribution of net gap (median, best); tradable gaps
per package-round; episodes, their sizes and durations.

## Null
No tradable gap persists across two rounds: the sets are kept coherent by market makers and by neg-risk
conversion, and what remains is thinner than the fee.

## Pass bar
At least 200 events and 24 completed rounds, and at least 20 episodes across at least 10 events that last
two or more consecutive rounds with median size >= 50 shares. Otherwise FAIL ("no tradable incoherence
pre-game"). A family of 7 checks x 2 venues is reported in full; nothing is selected from it.
A PASS is not a trade: the legs are not atomic, so it would go to Mandel as a legging-risk question.

## Controls and leak checks
- Each round's books are fetched in one pass per venue, and each package records its legs' fetch times; a
  gap whose legs were read more than 10 s apart is flagged and not counted.
- Ten packages with the largest net gap are printed with their legs so a wrong pairing (two different
  questions) can be seen by eye: a cross-market gap is a suspect match before it is an edge.

## Prior
Mine: 0.03. Result 11 found no box across venues; within a venue the same makers quote every line.
