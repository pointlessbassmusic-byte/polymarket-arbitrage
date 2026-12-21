# SDT-006 In-play latency on NHL goals and soccer goals and red cards

Registered 2026-12-21, before any tape or play list for this test was read (one NHL and one EPL summary were
opened as shape probes to learn the field names). Brief item 6. Same method as Result 27: every event,
no filter on what the price did next.

## Claim
A taker who reads ESPN's public feed and buys the side an event favours, L seconds after ESPN's stamp, earns
a positive markout net of the fee.

## Data
Main-CLOB tape (Data API v2, cursor walked back), ESPN summaries (keyless).
- NHL: the 60 highest-volume resolved moneylines with start in [2026-12-05, 2026-12-20). Event: every play
  flagged `scoringPlay` in periods 1-4 (shootouts excluded). Buy the scoring team's token.
- Soccer: every resolved three-way game in EPL, La Liga, Bundesliga, Serie A, Ligue 1 and UCL with start in
  [2026-11-21, 2026-12-20). Events from `keyEvents`: goals (`scoringPlay`, periods 1-2, own goals excluded
  because the credited team is ambiguous) and red cards (type text containing "Red Card").
  Goal: buy YES on the scoring team's win market. Red card: buy YES on the opponent's win market.
A game is dropped and counted if it does not match exactly one ESPN event (kickoff within 10 minutes and
both team names sharing a word), or its tape walk does not reach kickoff.

## Definitions
- Entry at lag L in {0, 5, 10, 20, 30} s: the first taker BUY print of the target token in
  [stamp + L, stamp + L + 60 s], at price q < 0.99. No such print: no trade at that lag.
- Markout: median print of the target token (other-token prints converted) in [fill + 60 s, fill + 180 s],
  at least 2 prints, minus q minus the market's own taker fee. Also reported: settlement minus q minus fee.
- Descriptive only: for events where the price ends 4c or more higher 2-5 minutes later, the time from the
  stamp to the first print halfway there (negative means the price moved before ESPN's stamp).

## Family and statistic
3 event classes x 5 lags = 15 cells. Mean markout in cents per share, clustered by game, one-sided Holm
over the 15.

## Null
Mean <= 0 at every lag a keyless reader can reach.

## Pass bar (per cell)
n >= 200 events in >= 40 games, mean > 0, Holm p < 0.05, both date halves positive. A pass at L < 10 s is
recorded as arena-speed information (ESPN's public feed is not that fast) and is not a candidate; a pass
at L >= 10 s goes to Mandel. Under the minimum n: INCONCLUSIVE.

## Leak checks
Every event is scored; the entry is a real print after the stamp; the markout window starts 60 s after the
fill. NHL and soccer moneylines carry a one-second matching delay, already inside a real print's price.

## Prior
Mine: 0.03 for any cell at L >= 10 s.
