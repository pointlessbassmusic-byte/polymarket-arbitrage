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

## Update, 2026-12-21 (later the same day)
- FOMC-day pairs: Mandel registered and built the five-pair paper arm (T-958; market-on-close the day before and the
  day of each decision; XLY-XLP as its own column). It waits on a second paper account. Stage S2 from the 2027-01-27
  meeting once that account exists. Program 4's 1.1 adds: on 2016-2026 history the gain is earned before the 14:00
  statement (+20.7 bp, t +2.26), not after, so the close-to-close entry is the right one.
- Quarter-end skip: Mandel's tracker reports T-576 with and without quarter-end month-ends from 2026-12-31 (shadow
  column; T-859 reads it). Stage S2.
- Gold overnight: Mandel's T-955 passed at quotes (GLD close to the 09:31 midpoint +5.4 bp, t 3.3) and its paper arm
  T-957 is live on the box from today's close (1 share GLD, close to next open). Stage S2. Program 4's 2.3 agrees: the
  opening print is about 1 bp rich, not the whole gain.
- New on the ladder at S1: long-bond auction days inside the session (forward/AUCTION.md): short TLT 09:30 to 13:00,
  long 13:00 to 16:00, +11.5 bp gross a day in sample (t +3.25, 338 days). About 34 events a year; read at 68.
- Being checked, not yet on the ladder: gold and silver after hours (16:00 to about 20:00). Trade prints show +3.6 and
  +7.0 bp a night at t 8; batch 5 tests it at quoted bid and ask. It would trade every night.

## Update, 2026-12-22 (program 5)
- New at S1: the SPY put spread entered every week (forward/PUTSPREAD_W.md, amendment A1). Marginal pass: t 2.44 as
  registered, 1.9 to 2.7 across reasonable versions of the rule, weak in 2019-2022. It shares one exposure with the monthly
  record and Mandel's T-560 and T-568 arms, so count it as one bet. First entry the week of 2027-01-04; 104 settled entries
  about 2029-02. That read has about a one in four chance of passing even if the effect is real, so it will probably
  not open S4 by itself.
- Near miss with a free read: gold nights into long-bond auction days (forward/AUCTION_GOLD.md, 68 nights, about two years).
- Taken off the list: opening-range breakouts (lose at one-minute fills), price-level orders, put spreads on other funds.
- Nothing moved to S3. Nothing here is ready for money.

2026-12-23: both SPY put-spread records are record-only, with settlement at a model price. A pass does not clear them for orders: a
closing and assignment rule, or a version on XSP, must be registered first (forward/PUTSPREAD_W.md, amendment A2).

2026-12-27: program 6 added nothing to this ladder. The candidates are unchanged.

## Update, 2026-12-28 (municipal closed-end funds; Mandel's T-1077 and T-1132)
- Stage S1: Mandel's forward record starts with the 2026-12-31 picks; read at 12 months.
- What a holder kept with a price-only stand-in rule, 2016 to 2026 (ideas8/batch01.md): +4.7% a year net with a worst fall of 24%, against +1.8% for plain municipal bonds, +2.4% for T-bills and +14.8% for SPY. It fits a bond
  holding, not a growth account.
- Before any money: the 12-month read, compared with MUB and T-bills as well as with the average fund.
