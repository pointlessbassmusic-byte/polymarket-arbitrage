# Experimental predictive guide

2026-12-15. Research only: nothing here places an order, needs a key or changes a ledger row. Mandel takes
verdicts into the ledger at its weekly intake. Tests were pre-registered in `PREREGISTRATION.md` (commit
2008446) before any score was computed; scores are in `results/`, made by `tests/run_all.py`.

## 1. Outcome first

- Four pre-registered tests ran today on data already on disk. All four missed their bars. Two were near
  misses (E1, E2), one found a real effect that has faded (E4), and one says in-sample evidence earns no
  weight yet (E3).
- The forward records the brief listed as successes are, so far, mostly going the wrong way: the G10
  bucket rule is 10 paid and 2 lost, -12.5% a row; DraftKings vs Polymarket US at T-15 is -23.7c a trade on
  15 trades (t -2.46); NO on tennis longshots is -2.4c on 98. These samples are small and none is decided.
- The thesis survives in a narrower form: the answer is in public data only where a deeper market prices
  the same event before a thinner one does. Everywhere we have measured a model or an outside feed against
  a liquid price, the price already held it.

## 2. The thesis made testable

The user's claim: the outcome is fixed by causes, so the right prediction is already in the substrate if
we have the right inputs and the right weights between them.

Restated as claims data can settle:

1. **Causes vs public data.** The outcome is fixed by causes, but public data holds only part of them, and
   the market price already holds most of the public part. The question is not "is the answer in the
   substrate" but "which inputs, and which weights between them, carry information the price has not
   absorbed, and how much".
2. **Measurable form.** For an input set X and the price p, the edge is the drop in log-loss (or Brier) of
   a forecast built from (X, p) against p alone, scored out of sample at the price we would have paid.
   The thesis predicts that for some X this drop is above zero and stays there.
3. **Weights.** If the weights between inputs matter, a combination learned on one period should beat the
   price in the next. If they don't carry over, the weights we learn are fitted noise.

Where the record stands:

| Claim | Status | Evidence |
|---|---|---|
| Some public input beats the price | **Holds, narrowly** | One member: central-bank buckets at >= 0.90 led by fed-funds futures / OIS (backtest: 18 Fed meetings, G10 57 fires 0 losses). Forward record 12 rows, 2 losses, -12.5% a row: not confirmed. |
| Outside models and feeds beat the price | **Against** | Eight measured non-members: soccer book consensus, Cleveland Fed nowcast, Deribit vs BTC digitals, Kalshi hourly ladders, AAA gas, NWS weather, in-house Elo, in-play feeds (MLB, NFL, NBA). |
| A near miss becomes a member with more data | **Unproven** | DraftKings close at T-15: t 1.7 in backtest, forward -23.7c on 15 trades. Polymarket follows Kalshi (t 5.3) but the taker loses; the maker version has no fills yet. |
| Weights learned in one period carry to the next | **Unproven, leaning against** | E3: about 31% of in-sample edge carries out of sample, interval -55% to +116%. |
| The substrate predicts which theories will work | **Near miss** | E1: +0.039 bits a theory, interval just touching zero. Lowest-scored third: 0 of 52 supported. |

## 3. Candidate structures

The present map (`python3 -m mandel graph`, `state/tracker/evidence_graph.json`) has 107 nodes and 163
edges of five kinds: strategy reads signal, signal comes from stream, strategy trades on venue, strategy is
in account, strategy is exposed to factor. It has **no node for the market price**, no edge between two
signals, no edge between two venues, and no edge to an outcome. Each structure below adds one of those.

### A. Toroidal organism (five dimensions)

A torus is the shape of two cycles that both return. Every record we have lives on a clock that resets: a
session opens, a month turns, a meeting decides, a game starts, a contract settles.

1. **Phase** within the record's own cycle (0 = the reset: settlement, open, decision, first pitch).
2. **Information age**: time since the last new information reached the price.
3. **Regime**: telegraphed vs contested (Fed), calm vs stormy (volatility).
4. **Venue depth**: how deep the reference market is relative to the crowd it leads.
5. **Season**: the longer cycle the rule sits in (year, decade), which decides decay.

New connections it predicts:

- **Signal to signal coupling.** Two cycles meeting on one surface should interact. Test E4: does the
  overnight drift grow inside the turn-of-month window?
- **Phase alone does not separate; depth does.** Every member or near miss fires before its cycle resets
  (Fed a week before, T-15 before a game, month end, pre-holiday), but so do four non-members (soccer books
  an hour before kickoff, the Cleveland Fed nowcast before the CPI print, Deribit before the hour, Elo
  before the game). What the members share is dimension 4: the reference is a deeper market pricing the
  identical event. Proposed as E8 below.
- **Information age lowers a favourite's residual.** Test E2.

### B. Brain-like network

Neurons are inputs and rules. A connection's weight is the information it adds to the price, and it
strengthens only on out-of-sample confirmation. New connections:

- **The price becomes the hub.** Every input connects to the price it must beat. Its weight is the measured
  information beyond the price (the member, the near misses, the non-members).
- **Directed venue edges.** Kalshi -> Polymarket (t 5.3 in active sessions, none in quiet ones); fed funds
  futures -> central-bank buckets; DraftKings close -> Polymarket US.
- **Learning rate from the record.** Test E3 measures how much of an in-sample weight survives a season.

### C. Soil, seed, flower

Soil is the data a theory draws from. A seed is a theory with some proof. The flower is a supported
outcome. Light is the seed's position against its neighbours and against the market price: a theory
shaded by a deeper market (the price already knows) does not flower. New connections:

- **Soil to flower.** Does the data family a theory grows from predict whether it is supported? Test E1.
  Options-strategy theories have flowered at 22% (32 of 143 decided) against 8% for underlying strategies
  (15 of 189) and 0% for market-structure and flow.
- **Light from neighbours.** A seed's light is how far its price sits from a deeper market's. Test E5.

## 4. Tests and results

| Test | Structure | Data | Bar | Result | Verdict |
|---|---|---|---|---|---|
| E1 seed | soil / seed / flower | registry, 236 train, 157 test theories | mean bits > 0 and 95% low > 0 | +0.039 bits, [-0.002, +0.083]; bottom third 0 of 52 supported | FAIL (near) |
| E2 info age | torus | 519 central-bank favourite rows, 104 events | b < 0, t <= -2 | b -0.013, t -0.95 (>= 0.90 subset: t -1.86) | FAIL |
| E3 learning rate | brain | 20 out-of-sample trackers | beta - 1.645 SE > 0 | beta 0.31, 95% [-0.55, +1.16] | no weight yet |
| E4 coupling | torus | QQQ overnight, 1999-2026 | OOS diff > 0, p < 0.05, IS > 0 | IS +5.7 bp (p 0.02); OOS +1.2 bp (p 0.32). SPY: +5.2, +0.4 | FAIL (faded) |
| E5 light | soil / seed / flower | Shannon's recorder | Fisher p < 0.05 | read at 60 meetings | forward |
| E6 regime | torus | Hurst's BTC favourite log + DVOL | low-vol third t >= 2 | read 2027-02-11 | forward |
| E7 activity gate | brain | $1 maker fills | active half t >= 2 | read at 200 fills | forward |

What each result means:

- **E1.** The soil carries a little information about which theories flower, not enough to pass. The
  practical use is a screen, not a forecast: the third the model scored lowest produced no supported theory
  in 52. That is description, not a pass, and it should be registered as its own forward test before
  anyone uses it to skip work.
- **E2.** Older last prints do go with lower residuals, as the torus predicts, but the effect is small and
  inside the noise on 104 events.
- **E3.** A season of out-of-sample sessions keeps about a third of the in-sample edge on the point estimate.
  The interval is wide. The test had 74% power to see full carry-over and did not. So a brain-like network
  should start in-sample weights near a third and let only forward data raise them.
- **E4.** The coupling was real in 1999-2012 (+5.7 bp a night inside the window, p 0.02) and has mostly
  gone since 2013 (+1.2 bp, p 0.32). It is the anomaly-decay pattern the registry already records for single
  calendar rules. The torus found a real connection, but it is a past one. Do not add it to the sleeve.

## 5. Next tests (not yet pre-registered)

- **E8, depth ratio.** For each candidate reference, measure its depth (open interest or daily volume on
  the identical event) against the crowd venue's. Claim: a reference beats the price only when it is at
  least ten times deeper. Data: the edge verdicts already written (sportsbot EDGE_VERDICT, Mandel registry)
  plus keyless volume reads. The depth rule and the ratio's source must be fixed for every record before
  anyone counts. Eleven records exist; that is too few to pass on its own, so it is a screen for new
  candidates.
- **E9, the soil screen forward.** Freeze E1's model at today's coefficients. Score every theory registered
  from 2026-12-16. Claim: the bottom third flowers at under half the rate of the rest. Read at 60 decided.

## 6. Limits

- The Fed / G10 member was drawn after the fact. Only the forward record can confirm it, and that record is
  currently negative.
- E1 and E3 are tests of our own research process, not of a market. They say where to look, not what to
  trade.
- E4 used history Mandel has mined for each cycle alone. The split is mine, not a truly unseen period.
- E2 has about 100 events and few losses. A FAIL does not rule the dimension out.
