# Readiness ladder for the ideas this branch found (2026-12-21; the user asked to progress promising ones to go-live)

Outcome first: nothing found here meets a bar for funded trading today. Five ideas are on forward records. This page
says what each needs, in order, and the earliest date each step can honestly be read. It changes no verdict and arms
nothing. Mandel's rule stands (GO-LIVE-2026-12-10): a live arm without a registered forward pass is an execution test
at minimum size, armed only by the user, with a stated maximum loss.

Stages
- S0 research: passed its own pre-registered bar in sample.
- S1 forward record: frozen rule, rows logged daily, read once at a fixed count.
- S2 execution-realistic paper: the same rule filled at prices one could really get (auction or quoted bid/ask),
  in Mandel's paper account or from recorded quotes.
- S3 execution test, minimum size, real money: measures fills, not profit. The user arms it; Mandel runs it.
- S4 sized: only after the S1 read passes and S3 shows the fills match the paper prices.

| idea | stage | evidence | what blocks the next stage | earliest honest date |
|---|---|---|---|---|
| FOMC-day pairs: T-858 basket (EFA-SPY, SLV-GLD, SPHB-SPLV, XLK-XLU) and XLY-XLP | S1 | each pair t +2.6 to +3.9 on decision days; holds after market beta; fresh pairs failed (T-862), so it is these pairs only | 8 events a year. S2 needs fills at the two closes (or at 14:00 if program 4's 1.1 passes) and the real spread on those days | S2 from the 2027-01-27 meeting; S1 reads at 16 meetings (XLY-XLP, about 2028-12) and 24 (T-858, about 2029-12) |
| Quarter-end skip of the bond month-end rule (T-859) | S1 | IEF last session 12.6 bp weaker at quarter ends, t -2.72; Mandel reproduced it | it removes trades from a rule already on paper (T-576), so S2 is a second column in that sleeve, at no cost | first forward quarter end 2026-12-31; read at 36 month-ends |
| Gold and silver overnight (T-860; P2_forward) | S1 | GLD t +2.89, SLV t +3.26 from 2016; nil in 2010-15; no volatility-matched placebo | the record sells at the opening print; Mandel's T-935 suggests the open may be rich. Program 4's 1.2 and 2.3 test this. If the open gives back, the rule must be re-registered on quoted prices | 2.3 this week; S1 read at 250 sessions (about 2027-12) |
| SPY bull put spread, 5%/10% out of the money, about 30 days (PUTSPREAD) | S1, already at real quotes | +3.5% of maximum loss a month, t +1.92, 92 months: short of the bar | 24 settled months; Mandel's paper account already holds put spreads (T-560, T-568), so S2 exists there | first entry 2027-01-04; read about 2029-01 |
| Book-quality gate and the near-certain Fed side | reported column | 6 fires, 0 losses; too few to tell | counts only grow with meetings | no date |

What shortens the wait (none of it lowers a bar)
1. Do S2 now instead of after S1: measure the real cost of each rule on past days with recorded quotes, and log future
   rows at quoted prices. A rule whose edge is smaller than its real spread can be parked years early.
2. Pool what is one idea: the FOMC pairs are one bet (five legs), read together.
3. Find more independent events for the same mechanism. Program 2 tried other central-bank days and other pairs; they
   failed, so this route is closed for the FOMC pairs.
4. Keep looking: a strategy that trades daily reaches a 250-row read in one year; one that trades 8 times a year
   needs three. Program 4 looks inside the day partly for this reason.

Proposals to Mandel (it decides; nothing here is run by this branch)
- Paper the five FOMC pairs at the closes from the 2027-01-27 meeting, market-on-close both days, equal dollar legs.
- Add a "skip at quarter end" shadow column to T-576 from 2026-12-31.

This branch never places an order, paper or live, and never holds a trading key.
