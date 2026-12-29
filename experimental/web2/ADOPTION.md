# What should go into Mandel's original model

2026-12-15. For Mandel's intake. Every verdict comes from a test registered before it was scored (files
`PREREGISTRATION*.md`, commits 2dcc4e4, 88e0eda, 67ba211, f7617a8). Nothing here has edited Mandel's files, ledger or
registry. "Original" means Mandel's model as it stands on claude/mandel-genesis (mention-weighted web, per-theory
verdicts, `checkpoint_size` in the evidence graph).

## Adopt (proven on data the change was not fitted to, or a correctness fix)

| Change | Evidence | Proposed edit to the original |
|---|---|---|
| Discount in-sample evidence by k = 0.44 before it sets a weight or a size | P3 T1: an estimated discount predicts each rule's next third with 38% less error than the flat 0.31 (ratio 0.62, 95th pct 0.73) and far less than no discount; P4: one k for all rules is as good as one per family (ratio 0.91, 95th pct 1.03), so the single k | `checkpoint_size` multiplies the in-sample Sharpe by 0.44 before quarter Kelly; re-estimate k yearly with `experimental/web2/p3.py` |
| Combine in-sample and forward evidence with a prior whose strength scales with certainty (A1) | P3 T2: half the error of a fixed 30-observation prior (ratio 0.49, 95th pct 0.70) | out-of-sample tracking reads w = (n0 k d_is + n_fw d_fw) / (n0 + n_fw), n0 = max(30, 1 / (0.056 d_is)^2), instead of judging each rule on its forward window alone |
| Depth gate on prediction-market references | N1 on Kalshi: banks without a deep rate market lost 13 of 61 fires (21%) against 5 of 78 (6.4%) for Fed and G10, Fisher p 0.0095 | a reference-price link counts only when a deeper market prices the identical event; T-742's recorder stops counting non-G10 banks as members |
| Typed units in every pooled statistic | E3 pooled a variance ratio and a VIX change with returns and reported +0.31 where the typed answer is -0.74 | add a `unit_class` to each tracker in `oos_tracking.json`; pooling code refuses `descriptive` |
| Weigh links by measured information against the price, with the price as the hub | the original web's strongest positive "evidence" links are mention counts (89 mentions of prediction markets); none of its 1,740 links reaches a price or an outcome | `graph.py` keeps talk links as background and adds a price hub and measured links (v2.2's `graph_v22.json`) |

## Reject (tested and lost, or tied where a tie means the simpler original stays)

| Change | Evidence |
|---|---|
| Recency factor (weight a rule by its last ten years against its whole history) | P3 T3: predictions 50% worse (ratio 1.50) |
| Loss-rate bound as a funding gate for short-volatility rules | P3 T4: on 2026 test fires the original funded Polymarket Fed and ECB and made $3.15 over 10 fires; the gate funded nothing. Tiny sample; kept as a reported diagnostic only |
| Venue pooling (average Kalshi and Polymarket) | PV1: no Brier gain on 178 rows, 45 meetings |
| t >= 3 gate | F1: all six rules with first-half t < 3 stayed positive later |

## Decided by forward data only (built, recording, not proven)

| Part | What decides it |
|---|---|
| Family-specific discounts | P4 FORWARD; re-run when more rules have long histories |
| Benjamini-Hochberg check on recorded p | the one link it would drop that has forward data did well (12 obs); read after 60 forward observations per affected link |
| Replication factor, soil screen (E9) | forward scoring of new theories |
| Execution first (maker links need fills) | the $1 tests' first 200 fills (E7) |
| Independent recorder, forecast log, regime label | `recorder.py` must run daily; read with Shannon's 60-meeting read |
| Leak preflight | runs before every study; no predictive claim |

## The central-bank member

The Polymarket G10 backtest (57 fires, 0 losses) does not replicate on Kalshi: 78 Fed and G10 fires, 5 losses, -3.8%
a fire as registered; with a post-hoc midpoint trigger, 2 losses, -0.4% a fire. The forward record is 10 paid, 2 lost,
-12.5% a row. Recommendation: T-742 stays registered and its forward read stays as written (no verdict is edited);
Mandel adds a note row citing N1, and the map shows the member as information (the price a week out is usually
right), not as an edge.

## Net effect on the paper-ready list

v2.2 keeps the same 20 ETF and index links as v2, re-weighted: Treasury month end (T-574), the BTC and SPY variance
premiums, the VIX futures roll, SPY vs TLT at month end lead; the overnight rules rank lower. No prediction-market
link is ready. A dollar comparison of v2 against v2.2 needs an allocation rule; that is the next registered test if
wanted.

## Dollars per $100 (P5, walk-forward 2008-2025, commit 5fc1fe6)

Five Alpaca-tradeable calendar rules (overnight QQQ and IWM, pre-holiday IWM, turn of month SPY, IEF month end), $100 split
each 1 January by weights computed only from earlier data.

| Weighting | Mean per year | Worst years | Mean / sd of yearly result |
|---|---|---|---|
| Original (v2) | $2.80 | -$9.89 (2008), -$11.13 (2022) | 0.51 |
| v2.2 | $2.89 | -$2.02 (2008), -$2.93 (2022) | 1.01 |
| Equal split | $4.62 | -$3.31 (2008), -$7.10 (2022) | 0.90 |

Verdict FORWARD: v2.2 earns $0.09 a year more than v2 per $100 (paired t 0.12, 8 of 18 years ahead). Its gain is risk:
bad-year losses 3 to 5 times smaller, return per unit of risk doubled, because it puts 51-67% in IEF month end. An equal
split earned the most. Recommendation: do not size by link weight yet; size equal across the adopted rules, or by v2.2
weights where drawdown matters more than return. The $100 here is idle on most days (each rule trades only on its own
days); the paper sleeves reuse cash across rules, so these figures understate dollars per $100 of a real sleeve.

## New links and modeling methods (P6, commit 722f33b)

| Candidate | Result | Verdict |
|---|---|---|
| Book-quality gate on prediction-market fires (new node) | non-G10 Kalshi fires with a wide book (ask - bid >= 0.05 or no bid) lost 10 of 29, narrow books 3 of 32; Fisher p 0.018. The idea came from G10 losses; non-G10 fires had not been inspected | **ADOPT**: a reference-price fire counts only with a two-sided book under 5 cents wide |
| Risk-parity sizing of the calendar rules | yearly mean / sd 1.31 (equal 0.90, v2.2 1.01), worst year -$1.26, but $2.28 a year per $100 against equal's $4.62 (bar: at least 80%) | REJECT on the bar; the best choice where drawdown matters more than return |
| Change-point (CUSUM) stop rule | stopped 31 of 39 rules and cut far more good return than bad | REJECT |
| Hold only the 3 richest variance premiums | +0.08 sd an entry over all six, t 1.69, 194 entries | FORWARD |
| Pick ETFs for the overnight rule by their past | worse than fixed QQQ + IWM | REJECT |
| Enter central-bank buckets only in the final 48 h | 62 fires, 1 loss, +0.2% a fire (exploratory, the idea came from N3) | FORWARD: recorder column `late_rule_fire` |

## Fifty-idea program, batch 4 (experimental/ideas/batch04.md; survives the program's BH table at q 0.10)

| Candidate | Result | Verdict |
|---|---|---|
| Quarter-end exception to the bond month-end rule (found on IEF in batch 3, tested on TLT, AGG, MBB) | quarter-end last session 12.0 bp weaker than other month ends, t -2.29; each fund weaker since 2014 too | **ADOPT**: skip the month-end bond rule in Mar, Jun, Sep, Dec |
| Treasury auction cycle (Lou, Yan & Zhang 2013), 10-year on IEF and 30-year on TLT | post minus pre +14.7 bp (t +2.47) and +32.0 bp (t +2.22); faded since 2014 (t +1.27 and +0.94, nominal auctions) | FORWARD (paper only) |

Correction (2026-12-15 15:20 UTC): the Treasury auction cycle row above duplicates two registered theories that already
failed (X-ef7cb82d, X-54b93ca1). Verdict changed from FORWARD to PARK, no paper fund. See ideas/batch04.md.

## Fifty-idea program, batch 5

| Candidate | Result | Verdict |
|---|---|---|
| Dollar weakens in the 24 h before the FOMC statement (pre-FOMC drift moved to FX) | +8.9 bp a meeting across 11 currencies, t +2.90 (1999-2026); both halves positive; half of it is 6 large days | FORWARD (paper only); trade route queued as X7 (Kalshi EUR/USD) |
| Momentum crashes after a negative 24-month market (Daniel & Moskowitz) | -1.50% a month, t -2.77, mostly the paper's own sample; 1990 on t -1.74 | PARK (known; a gate only if an equity momentum rule is adopted) |

## Fifty-idea program, batch 6 (first tests on new Kalshi markets)

| Candidate | Result | Verdict |
|---|---|---|
| Fed level ladder (KXFED) near-certain side 48 h before, with the book gate | 6 fires, 0 losses, +7.1% a dollar; loss-rate bound 0.27 against breakeven 0.075, so too few fires to tell | FORWARD (record forward), not ADOPT |
| S&P daily buckets: VIX1D model against the Kalshi book; NO on S&P tail buckets | the model loses to the book (t +0.45); tail NO lost 13.9% a dollar | REJECT both |

## Fifty-idea program, batch 7
All five rejected: pre-FOMC dollar on Kalshi EUR/USD buckets (-48.5% a dollar), month-end 10Y on Kalshi buckets
(-50.4%), quarter-start bond rebound, gold at quarter end, dollar into quarter end. 5.4c stays FORWARD on FX data, but
Kalshi's daily EUR/USD buckets are not a workable way to trade it.

## Fifty-idea program, batch 8

| Candidate | Result | Verdict |
|---|---|---|
| EFA minus SPY on FOMC decision days (the dollar channel of 5.4c in stocks) | +11.9 bp a meeting, t +2.74; both halves positive, holds without big days | FORWARD (paper), shares its thesis with 5.4c |
| Inverted Kalshi bucket bets on fresh days (sell off-centre EUR/USD and 10Y buckets) | -2.9% and -5.2% a dollar | REJECT: both sides of these buckets lose to the spread |
| Dollar after FOMC; dollar into CPI and payrolls | t -0.30, t +0.74 | REJECT |

## Fifty-idea program, batch 9

| Candidate | Result | Verdict |
|---|---|---|
| SLV minus GLD on FOMC decision days | +31.8 bp a meeting, t +3.08; both halves t > 2; holds without big days | FORWARD (paper) |
| Fresh-data checks of the pre-FOMC dollar thesis (1994-1998 FX; DBC minus SPY) | t -0.56 and t +0.19 | REJECT; 5.4c and 8.3 stay FORWARD but with weaker support |
| Buy S&P tail buckets on volatile days (reverse of 6.2, fresh days); quarter end in VNQ and XLU | -33.9% a dollar; t +1.08 (wrong sign) | REJECT |

## Fifty-idea program, batch 10 and close (see experimental/ideas/SUMMARY.md)

| Candidate | Result | Verdict |
|---|---|---|
| FOMC-day risk-on rotation basket: EFA-SPY, SLV-GLD, SPHB-SPLV, XLK-XLU on decision days | each t +2.7 to +3.4; holds after removing market beta; stronger since 2016; absent on CPI and payroll days | FORWARD (paper) as one basket |
| Book gate on Kalshi CPI and payrolls (2.5) | wide lost 2/26, narrow 2/84, p 0.24 | does not replicate at its bar; P6.G5 stays FORWARD |
| Final program list | ADOPT: 4.1 quarter-end bond exception. FORWARD: FOMC rotation basket, 5.4c, P6.G5, 6.3. PARK: 4.2, 4.3, 5.1 | |

Note (2026-12-16, Mandel's discovery sweep): a futures-implied central-bank probability is a two-outcome mean and says
nothing about non-modal buckets; designs that price non-modal buckets on it are rejected at intake. Checked: no test
in this program used such a reference (all Kalshi central-bank tests scored against Kalshi's own book).

## Intake outcome (Mandel, 2026-12-16)
Mandel reproduced the FOMC pairs and the quarter-end bond effect on its own archive. Registered forward only:
T-858 (equal-weight basket of EFA-SPY, SLV-GLD, SPHB-SPLV, XLK-XLU on FOMC decision days; read at 24 decision days or
2029-12-31) and T-859 (quarter-end skip of the bond month-end rule; read at 36 month-ends). Not registered: 5.4c (fresh
checks failed). P6.G5 and 6.3: reported column in Shannon's record. Parked: 4.2, 4.3, 5.1. Note from the reproduction:
EFA-SPY was t 0.99 before 2016, so that pair carries less weight than the other three.

## Ideas program 2, batch 1 (experimental/ideas2)

| Candidate | Result | Verdict |
|---|---|---|
| XLY minus XLP on FOMC decision days | +30.4 bp, t +3.86; beta-hedged t +3.10; 2016 on t +2.20 | FORWARD: candidate fifth leg of T-858 |
| The rotation the day before, the day after, on minutes days; IJR-SPY | t +0.43, -0.97, +0.71, +1.25 | REJECT: the effect is the decision day only |

Program 2, batch 2: all five rejected (rotation by SEP meeting, on other central banks' days, by Kalshi pre-meeting
uncertainty, by VIX level, on cut days). The T-858 rotation does not grow with any of these; it is a plain Fed
decision-day effect. 2.3's strong opposite sign came from one broken Kalshi book (see ideas2/batch02.md).

Program 2, batch 3:

| Candidate | Result | Verdict |
|---|---|---|
| Breakeven rise leads DBC over SPY next month | slope +6.3% per point, t +3.30; 2016 on t +1.55; without 2008-09 t +2.22 | FORWARD (paper), monthly sign rule |
| Industry and sector momentum, curve leading XLF, Polymarket sports favourites | t +1.57, +0.30, +0.02, n = 7 | REJECT |

Program 2, batch 4: breakeven rise also leads USO over SPY (t +2.55) but that is mostly the same bet as 3.4 (correlation
0.80) and leans on 2008-2009 (t +1.54 without): PARK. Energy stocks (XLE) and gold show nothing, so 3.4 stays FORWARD
with weak fresh-asset support. Kalshi CPI longshots are priced about right (t -0.04); payroll favourites never passed
the book gate.

Program 2, batch 5 (fresh data): the FOMC rotation is absent in 1994-1998 (tech-utilities t +0.88, discretionary-
staples t +0.23, BAB t -0.27, 40 meetings); BAB's FOMC-day loss holds from 1999 (t -2.82 overall). T-858 should be read
as a post-1999 effect. The breakeven signal (3.4) reversed in its 2003-2005 fresh window (t -1.38): 3.4 moves from
FORWARD to PARK.

Program 2, batch 6: quality (RMW) loses on FOMC days from 1999 (t -2.73; 1994-98 t +0.29): support for the T-858 theme,
not a separate rule (PARK). Press-conference meetings and the post-2011 era do not enlarge the rotation; GDP days and
XLY-XLP on CPI/payroll days show nothing, so XLY-XLP stays a Fed-specific FORWARD candidate.

Program 2, batch 7: all five rejected (dispersion-timed sector momentum, implied or realised; BTC and GLD drift on CPI
days; USO on EIA Wednesdays). Two rows were rescored after a code bug (7.1c, 7.2c).

Program 2, batch 8 (variations of Mandel's supported theories):

| Candidate | Result | Verdict |
|---|---|---|
| IBS < 0.2 reversal on sector SPDRs (T-332 variation) | +9.6 bp next day, t +3.23; mostly SPY's own signal; sector-only t +1.97; 2013 on t +1.76 | PARK (overlaps T-332) |
| OVX/VIX and VXTLT/VIX ratio reversion (T-514 variations) | t -5.42 and -4.69, both halves hold | PARK: no approved venue; use as a regime feature |
| IBS reversal on TLT and GLD | t +1.21, +0.34 | REJECT: equity-only effect |

Program 2, batch 9 (variations of Mandel's theories on new assets):

| Candidate | Result | Verdict |
|---|---|---|
| GLD overnight minus intraday (T-549 variation) | +4.3 bp a day, t +2.89; 2016 on t +3.10; overnight-only hold +2.4 bp a day net of 2 bp, t +2.19 | FORWARD (paper): GLD close to next open |
| Sector SPDRs overnight minus intraday | t +2.88 overall, but 2013 on t +0.86 | PARK (faded) |
| Halloween, pre-holiday on sectors; EFA vs AGG rebalancing | t +1.68, +1.85, -1.88 | REJECT (right direction, below the bar) |

## Program 2 close (see experimental/ideas2/SUMMARY.md)

| Candidate | Result | Verdict |
|---|---|---|
| Precious-metals overnight: GLD + SLV, close to next open | GLD t +2.89, SLV t +3.26, both stronger since 2016; net of 2 bp, t +2.19 and +2.32; absent in TLT, USO, EFA | FORWARD (paper) as one rule |
| IBIT overnight | t +2.02 on 681 days; second half t +0.76 | PARK |
| Program 2 final list | FORWARD: XLY-XLP on FOMC days (candidate T-858 leg); GLD + SLV overnight. PARK: 3.4, 4.1, 5.3, 6.4, 8.1, 8.4, 8.5, 9.1, 10.4 | |

Forward record for program 2's candidates (experimental/forward/p2_forward.py, frozen 2026-12-17, append-only, reads
Mandel's archive read-only): metals_overnight (GLD + SLV close to next open, net of 2 bp; read at 250 sessions) and
fomc_xly_xlp (XLY minus XLP on FOMC decision days; read at 16 decision days). Runs in the daily recorder task.

Note from Mandel's sweep (2026-12-18), recorded as received:
- Metals overnight (registered by Mandel as T-860) has a six-year hole: GLD close-to-next-open t 2.46 (2004-09), -0.19
  (2010-15), 3.33 (2016-26); SLV the same shape. COMEX GC open/close is not GLD's overnight window (correlation 0.31).
  Further overnight vehicles count in one family with T-348, T-549, T-761, T-860. The forward record here continues
  unchanged; read it with that hole in mind.
- T-858's fresh-asset test (T-862: IWM-SPY, HYG-IEF, FXA-FXY, CPER-GLD) failed (+9.4 bp, t 1.40; -6.0 bp after 2016):
  T-858 is specific to its own pairs. This matches program 2's mapping (5.1, 5.2, 9.2-type fresh checks failed).
- Kalshi ladders: no maker tail-selling structure until Mandel's pooled two-sided PIT width test decides direction.
  Nothing here runs one (8.1/8.2 were taker NO buys, both rejected).

Note from Mandel's sweep (2026-12-19), recorded as received, with what it means here:
- Bond-ETF month-end ideas must be judged on the IEF-hedged residual; BND/AGG/MBB are not fresh assets for T-574/T-859.
  Program 1's 4.1 used raw TLT, AGG and MBB returns, so its "out of sample" claim was weaker than stated: those funds
  share IEF's duration. T-859 rests on Mandel's own reproduction (IEF t -2.83, TLT -2.92), not on 4.1's fresh-asset claim.
- Kalshi candles are stamped at the period end. All Kalshi tests here used hourly candles with end_period_ts as the bar
  end (entry = last bar ending at or before the decision time), which matches this convention; no daily candles were used.
- Mandel's miners overnight pass (GDX+GDXJ+SIL, +7.8 bp, t 2.54) is in the same family as the metals overnight record;
  no new test is added here.

Note from Mandel's sweep (2026-12-20): overnight screens need placebos matched on pre-period volatility, and gaps in
simple returns (log gaps add a variance term). Program 2's GLD/SLV/IBIT/sector overnight tests used simple returns
(open / previous close, dividend-adjusted, minus 1) but had no volatility-matched placebo; silver's larger gap than
gold's (10.1) may partly be volatility. Mandel counts the overnight family at 31 tests with BH q 0.10 across it. The
frozen GLD + SLV forward record continues unchanged.

Ideas program 3 (forced flows, new data), batch 1: all five rejected: Treasury bill supply, TGA builds, ETF short-volume
ratio, the bitcoin ETF fixing hour, tax-payment days. Several point the other way (TGA builds, tax days, ETF short volume
all followed by slightly higher prices). New keyless data in experimental/ideas3/data: Treasury FiscalData bills since
1979 and the daily cash balance since 2005, FINRA ETF short volume 2022-2026, Coinbase hourly BTC/ETH.

Program 3, batch 2: all five rejected (reversed ETF short volume on 2019-21, crypto funding-settlement hours, CME bitcoin
weekend gap fill, bill-auction concessions, withheld taxes as a payroll nowcast). Bill-auction concessions came closest
(SPY t -1.63, QQQ t -1.80) but reversed in 1994-2007.

Program 3, batch 3: all five rejected (quad-witching Monday reversal, Treasury net-cash days, oil roll window, gold
festival season, crypto volume-shock reversal). Crypto volume shocks continued in every part (t +1.2 to +1.7); a fresh
continuation test on SOL and BTC 2016-18 is queued.

Program 3, batch 4: all five below their bars. Notable: the real-quote SPY bull put spread (the first real-price test of
T-131) earned +3.5% of maximum loss a month at real bid/ask (t +1.92, 92 months): right direction and size, not yet
significant. Treasury 10y-2y slope trends rather than reverts (t +2.52 and +2.69 in two eras): queued for a fresh test.
Crypto volume-shock continuation is positive in six parts but never t >= 2.

Note from Mandel's sweep (2026-12-21): any Kalshi combo-quoter idea must first pass the RFQ access check and the scalar
settlement control; the Sports Combo Credit Program is a promotion, not an edge. Nothing in this session tests combos.

Forward records, 2026-12-21: (1) new SPY bull put spread record at real quotes (experimental/forward/PUTSPREAD.md,
registered before any entry; first entry January 2027; read at 24 settled months), the forward test of program 3's 4.2 /
Mandel's T-131. (2) The program 2 record (metals overnight, FOMC XLY-XLP) now reads Alpaca daily bars (SIP, adjusted)
with Mandel's archive as fallback; first two metals rows logged (Dec 17, Dec 18). Data: the user's Alpaca PAPER
market-data keys, stored as network secrets for data.alpaca.markets only; no trading endpoint is ever called.

Program 3, batch 5 (first stock-level tests, Alpaca data): all five below the three-part bar. S&P additions jump +410 bp
on the announcement (2021-2026, t 6.5; only +28 bp in 2016-2020) but the tradeable drift after the jump is not
significant (+73 bp, t 1.12): no rule without foreknowledge. Removed stocks do not rebound; deleted-minus-added over a
year is nil. Weekly SPY puts at real bids +14.8 bp a week (t 1.68), consistent with the put spread but under the bar.
Slope momentum fails on its fresh era (1977-89).

## Program 3 close (experimental/ideas3/SUMMARY.md)
30 tests under a three-part bar (main sample, held-out era or placebo, held-out asset or variant): none passed; nothing
for adoption. On forward record from it: the SPY bull put spread at real quotes (PUTSPREAD.md; +3.5% of max loss a month
at archived bid/ask, t 1.92). Batch 6: 52-week-high momentum, low volatility, the MAX effect (stock level), the iron
condor and put-write vs buy-write all fail; the last one failed through a design flaw (collateral interest omitted), so
it says nothing against T-170.

## 2026-12-21: program 4 and Mandel's replies
- Mandel accepted both readiness proposals: a quarter-end shadow column on T-576 from 2026-12-31 (T-859 reads it) and a
  five-pair FOMC paper arm (T-958, built, waiting on a second paper account).
- Mandel's T-955 passed at quotes (GLD close to 09:31 mid +5.4 bp, t 3.3); paper arm T-957 live from 2026-12-21.
- Forward-evidence update of link weights runs nightly (PREREGISTRATION_FW.md with amendment A1); first effect
  (T-559, t -0.13 over 21 exit days) moved four links by about 0.0001.
- Program 4 batches 1-3 (ideas4/): FORWARD 2.2 (auction days, forward/AUCTION.md); DESCRIPTION 3.2 (QQQ dark-hours
  night), 1.1 (FOMC pairs earn before the statement), 3.1 (bond month-end earns before 15:00), 3.5 (turn of month
  earns in the day session), 2.3 (GLD open about 1 bp rich). Everything else REJECT.
- Shared Alpaca limit: bulk pulls are announced to Mandel first and paced at about 90 calls a minute.

## 2026-12-21 (later): batch 5 and the close of program 4
- Mandel accepted a 14:00 mark column on its five-pair Fed-day paper arm (T-958), in place before 2027-01-27, and added
  a bid-side reporting caveat to its T-568 put-spread arm from program 4's 4.3 finding. It noted 6.3.
- Batch 5 scored: the gold and silver after-hours gain is real at NBBO mids (GLD +4.0, SLV +4.9, IAU +4.2 bp, 2021-2026)
  and loses 2.5 to 6.3 bp when the spread is crossed. No new forward record. It supports holding to the next open
  (Mandel's T-955 and T-957) and argues against any evening exit. Sent to Mandel.
- Program 4 closed: experimental/ideas4/SUMMARY.md.

## 2026-12-22: program 5 closed (experimental/ideas5/SUMMARY.md)
- 44 tests. Nothing for adoption. 6.1 (SPY put spread entered weekly) is a marginal pass on forward record
  (forward/PUTSPREAD_W.md, amendment A1). 4.1 (SLV breakout) passed on half-hour bars and failed on one-minute fills: the code
  still flags it, and it is not recommended.
- Last test, 8.1: selling earnings straddles on 28 large stocks loses 44 bp of strike at the bid (t -1.82), about zero at mids.
- Link weights and verdicts on the page are unchanged.

## 2026-12-23: handoff merged; a cap on the prior tested
- Mandel merged the three missing ADOPT items (its commit ac5958d, full suite passing by its report). Handoff: experimental/handoff/.
- P7 (a data-estimated cap on the prior's strength, asked for by Mandel): FORWARD, not adopted (ratio 0.953, 95th pct 1.013).
  Known weakness that remains: posterior_edge reacts very slowly when a rule turns bad. Mandel's ceiling (the smaller of it and the
  forward mean from 30 observations) covers sizing.

## 2026-12-27: program 6 closed (experimental/ideas6/SUMMARY.md)
- 28 tests on closed-end funds, slow income funds, slow rules on a century of industries, and company events. Nothing for adoption, no new forward record.
- 1.2 and 4.4 are flagged by the code and are not recommended. 7.1 was run by Mandel with a frozen script and failed.

## 2026-12-27: program 7 closed (experimental/ideas7/SUMMARY.md)
- 10 tests on analyst forecasts, rank and earnings surprises (DoltHub earnings tables). None passed; nothing for adoption, no forward record.
- Batch 3 (same day): company financial statements, 7 tests, none passed. Program 7 total 17.

## 2026-12-29: E9, the soil screen, read once: FAIL
- 62 forward theories decided of 383 scored. The lowest third by the frozen model was supported 5 times of 20 (25%), the rest 17 of 42 (40%). The registered claim was under half the rate. One-sided Fisher p 0.18, AUC 0.56; the middle
  third did best (10 of 20), so the score does not rank ideas.
- Consequence: the screen gives no weight and must not be used to skip or favour a theory. The record is closed (forward/E9_VERDICT.json); no further scoring.
