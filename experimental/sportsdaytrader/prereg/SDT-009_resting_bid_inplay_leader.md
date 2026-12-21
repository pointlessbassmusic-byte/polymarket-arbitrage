# SDT-009 Resting bid on the in-play leader: get hit at 0.90 or more and hold to resolution

Registered 2026-12-21, before any tape of the test population was read. Follow-up to SDT-008, whose mirror
control showed that taker SELL prints at 0.90-0.97 in play gave up about 2c a share to whoever was bid. That
was found in SDT-008's data (games from 2026-09-01), so it is tested here on games that data did not include.

## Claim
A resting bid on a moneyline side at 0.90 or more in play, when hit, is filled below fair value: the share
held to resolution pays more than the bid. Makers pay no fee on the main CLOB.

## Venue and data
Main-CLOB tape (Data API v2). Population: every resolved moneyline in Gamma for NBA, NFL, NHL, EPL, La Liga,
Bundesliga, Serie A, Ligue 1 and Champions League with `gameStartTime` in [2026-03-01, 2026-09-01). None of
these was read by SDT-001 to SDT-008. Drops as in SDT-008 (no payout, no final stamp, final not later than
start + 45 min, tape walk short), all counted. If fewer than 500 games have a readable tape, the verdict is
BLOCKED and the test moves to a forward window from 2026-12-20, registered as a new row.

## Definitions (all fixed here)
- In play, tokens and bands exactly as SDT-008: [start + 30 min, final stamp - 120 s); both tokens of every
  book; B1 [0.90, 0.95), B2 [0.95, 0.97), B3 [0.97, 0.99), B4 [0.99, 0.995].
- Touch fill: the first taker SELL print of a token in play with price q in the band. The maker is assumed to
  own that bid and is long at q. One per token per band. This flatters queue position.
- Through fill (the honest one): the same first SELL print, counted only if another print of that token at a
  price strictly below q follows within 60 s (and before final - 120 s). Fill at q.
- Return per share: payout - q. No fee, no rebate credited, no exit.

## Family and statistic
4 bands x 2 fill rules, all sports pooled = 8 cells. Mean return in cents per share, standard error clustered
by game, one-sided Holm over the 8. Per-sport figures are reported, not judged.

## Null
Mean return <= 0.

## Pass bar (per cell)
n >= 300 fills in >= 200 games, mean > 0, Holm-adjusted p < 0.05, same sign in both date halves. Under the
minimum n: INCONCLUSIVE. A touch-fill cell that passes while its through-fill twin is negative is reported
as a queue-position artefact, not a pass. A pass is a candidate for a forward paper record of resting bids on
Polymarket US books; nothing more.

## Controls and leak checks
- Taker twin: first taker BUY print in the same bands, net of the market's fee (SDT-008's rule) on this
  population. If it is strongly positive too, suspect the payout mapping.
- Payout from the resolution only; five losses spot-checked against the score.
- Report fill print sizes; a result that rests on $10 prints has no capacity.

## Prior
Mine: 0.20 that a touch-fill cell passes, 0.08 for a through-fill cell. The SDT-008 mirror was -2.06c
(t -3.9) and -1.93c (t -4.8) for the seller, but it was one of many numbers in that table, the seller there
paid a fee the maker does not receive, and a maker is filled most often when the price is falling.
