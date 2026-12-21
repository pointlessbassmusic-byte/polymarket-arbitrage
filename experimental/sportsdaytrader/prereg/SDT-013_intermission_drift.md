# SDT-013 Intermission drift: fade the price move made while nobody is playing

Registered 2026-12-21, before any price around an intermission was read for this test. A minutes-scale idea:
during halftime (or an NHL intermission) no play happens, so a price move in the break is flow, not news,
and should give some of it back once play resumes.

## Claim
When a moneyline moves by 1c or more between the start and the end of an intermission, buying the side that
fell, just after play resumes, earns a positive 5-minute markout net of the taker fee.

## Venue and data
Main-CLOB tapes already cached for SDT-008 (start time to final; read there only for prints at 0.90+).
ESPN keyless summaries for the break stamps. Population: SDT-008's, NBA, NFL, NHL and six soccer
competitions, 2026-09-01 to 2026-12-19. A game is dropped and counted if it does not match one ESPN event or
has no usable break stamps.

## Definitions (all fixed here)
- Break: NBA and NFL, last play of period 2 (S) to first play of period 3 (R). NHL, the same after periods 1
  and 2 (two breaks a game). Soccer, the "Halftime" stamp (S) to "Start 2nd Half" (R). A break is used only
  if 480 s <= R - S <= 2,400 s.
- Series: for each binary book, the price of its first token; a print of the second token at p counts as
  1 - p. Soccer has three books a match.
- P_start: median series price of prints in [S, S + 90 s). P_end: median in [R - 90 s, R). Each needs at
  least 2 prints, and P_start must lie in [0.10, 0.90].
- Drift d = P_end - P_start. Fade token: the first token if d <= -threshold, the second if d >= threshold.
- Entry: the first taker BUY print of the fade token in [R, R + 60 s), at q. Fee: own rate x q x (1 - q).
  No such print: no trade.
- Markout: median price of the fade token's side (both tokens' prints mapped to it) in [R + 240 s, R + 360 s],
  minus q, minus the fee. Fewer than 2 prints there: missing. No exit cost is charged, which flatters it.

## Family and statistic
4 groups (NBA, NHL, soccer, all sports pooled including NFL) x 2 thresholds (1c, 2c) = 8 cells. Mean markout
in cents per share, standard error clustered by game, one-sided Holm over the 8.

## Null
Mean markout <= 0.

## Pass bar (per cell)
n >= 200 trades in >= 150 games, mean > 0, Holm-adjusted p < 0.05, same sign in both date halves. Under the
minimum n: INCONCLUSIVE. Because no exit cost is charged, a pass must also show a mean hold-to-resolution
return (payout - q - fee) that is not negative; otherwise it is reported as a markout that cannot be kept.

## Also reported, not judged
- Momentum twin: buy the side that rose, same entry and markout. If both pay, the method leaks.
- Hold-to-resolution return per cell; the gross markout before the fee; entry print sizes.
- How often a break has a drift of 1c or 2c at all (how frequent the trade would be).

## Leak checks
- P_end uses prints before R; the entry is at or after R; the markout window starts 240 s later.
- ESPN wallclock stamps can be off by tens of seconds (SDT-001: the final stamp trails by 24.5 s at the
  median). A late R puts real play inside the "break"; that weakens the claim, it does not help it.

## What I had already seen
SDT-003 scored 3c moves with no play behind them in 120 NBA and NFL games; some of those sat in breaks. It
found fading lost. No drift across a break has been measured.

## Prior
Mine: 0.05. SDT-003 says moves without a visible play are still information on this venue, and the fee at
0.5 is 1.25c against a drift of 1c to 2c.
