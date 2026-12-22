# Program 5 batch 6 (registered 2026-12-21, before any fetch or score): frequency and combinations

The user approved three steps: a cost map, more frequent SPY put spreads, and a combined book. Two are measurements
(no pass or fail) and are specified here so nothing is chosen after seeing numbers. One is a test.

## M1 Cost map (measurement)
Quoted spread by fund and time of day, from Alpaca historical NBBO quotes (read-only; not committed; a summary table of
medians IS committed, as derived statistics).
Funds: SPY QQQ IWM TLT IEF GLD SLV XLY XLP USO. New York times: 08:00, 09:31, 10:00, 12:00, 15:00, 15:55, 16:30,
19:00. Days: the first full session of each month, 2024-06 to 2026-11 (30 days). One quote per cell: the last NBBO
quote in the 60 seconds before the time (10 minutes before, for 08:00, 16:30 and 19:00). Valid if bid > 0, ask > bid,
spread < 2% of mid. Output: median and mean spread in bp of mid and the share of valid cells, per fund and time.
2,400 calls at 50 a minute; announced to Mandel.
Use: from the next batch on, a test's cost is the measured half-spread at its fill time on each side, instead of a
flat 1 to 3 bp.

## 6.1 and 6.2 SPY put spreads entered every week (test)
Data: Mandel's archived SPY chain (dolt-chain-SPY, 1,232 quote dates, 2019-02 to 2026-10, bid and ask); settlement at
SPY's raw close on the expiration date (Alpaca raw daily bars). Fills: sell at the bid, buy at the ask, hold to expiry.
Registry check: program 3's 4.2 (monthly, +3.5% of maximum loss a month, t 1.92) and 5.4 (weekly cash-secured puts,
t 1.68) are the parents; T-131 at Mandel is daily closes. Both tests here are variations and are marked so.
Entry dates: the first quote date of each ISO week. Returns overlap, so every t is cluster-robust with clusters =
calendar month of the expiration. Return = (credit - max(0, Ks - S) + max(0, Kl - S)) / (width - credit); entries
with no positive credit or no valid pair are skipped and counted.
6.1 Monthly-length spreads entered weekly: expiry nearest 30 days (21 to 45), short strike nearest 5% below the
    entry-day raw close, long strike nearest 10% below (4.2's rule, unchanged).
    A: all weeks, mean > 0, t >= 2. B: only weeks that are NOT the first quote date of a month (the entries 4.2 did
    not use), t >= 1. C: expirations in 2023-2026, t >= 1.
6.2 Short spreads: expiry nearest 7 days (3 to 10), short strike nearest 2% below the close, long nearest 4% below.
    A: all weeks, t >= 2. B: expirations in 2023-2026, t >= 1. C: the wider pair 3% / 6%, all weeks, t >= 1.
Reported: return per week on capital held (spreads open at once x maximum loss), win rate, worst trade, skipped
counts, the same at mids, and $0.013 a share of entry commission.

## M2 Combined book (measurement)
Monthly returns, 2019-03 to 2026-09 where each exists, of the ideas now on forward record, each as registered:
(a) GLD and SLV close to next open, equal weight, net of 2 bp a night; (b) XLY minus XLP on FOMC decision days, close
to close, net of 4 bp; (c) long-bond auction days: short TLT 09:30 to 13:00, long 13:00 to 16:00, net of 4 bp;
(d) SPY bull put spread, monthly, on maximum loss (4.2); plus (e) SPY buy and hold as the benchmark, not a member.
Output: each sleeve's monthly mean, volatility and Sharpe; the correlation matrix; the Sharpe of the equal-risk
combination (each sleeve scaled to the same full-sample volatility); the worst month and worst 12 months.
Caveat written now: every sleeve was chosen because it looked good on this history, so the combined Sharpe is an
upper bound, not an estimate. The number that matters is the correlation matrix, which selection does not inflate
much. No sizing is derived from this.

## Amendment A1 to 6.2 (2026-12-21, before any return was computed or printed)
The scorer stopped on its own check: fewer than six entries have an expiry 3 to 10 days ahead. A count of archived
rows by weeks to expiry (no prices) shows the archive holds no expiry under 7 days; the shortest group is 7 to 13 days.
6.2 is changed to: expiry nearest 10 days inside 7 to 20 days. Strikes, parts and reporting are unchanged. Nothing was
recorded or printed for 6.1 either (the scorer prints only after all tests are recorded).

## After scoring 6.1 and 6.2, and M2 (2026-12-21; M1 follows when its download ends)
- 6.1 PASS: +4% of maximum loss a trade (t 2.44, 401 weekly entries, 93 expiry-month clusters); weeks the monthly test
  did not use +4% (t 2.42); 2023-2026 +4% (t 3.87). Win rate 93%, worst trade a full loss. At mids +3.96%; with
  commission +3.68%. About 3.9 spreads are open at once, so about +1.0% a week on capital held. Survives BH in
  program 5. It is the monthly premium measured more often, not new evidence of a second effect: the clusters, not the
  401 trades, carry the information. Forward record: experimental/forward/PUTSPREAD_W.md (first entry the week of
  2027-01-04; read at 104 settled entries).
- 6.2 fail: ~10-day 2%/4% spreads +2% a trade (t 0.87); 2023-2026 t 1.19; the 3%/6% pair t 2.04. Shorter and closer
  strikes earn less per unit of risk; no case for going shorter.
- M2 combined book (combined_book.json, 91 months, 2019-03 to 2026-09). Monthly Sharpe (annualised): metals overnight
  0.93, XLY-XLP on Fed days 0.65, auction days 0.70, monthly put spread 0.54; SPY buy and hold 0.99. Pairwise
  correlations between the four sleeves run from -0.10 to +0.10. Equal-risk combination: Sharpe 1.40, no negative
  12-month window, correlation with SPY 0.42 (the put spread's 0.39 carries most of it). The Sharpe is an upper bound
  by construction (each sleeve was chosen on this history). The finding that selection does not inflate much: the
  four are close to uncorrelated, so they are worth holding together if they hold up forward. No sizing is derived.

## M1 cost map, measured (2026-12-21): costmap.json
Median quoted spread, bp of mid (30 sessions, 2024-06 to 2026-11):
| fund | 08:00 | 09:31 | 10:00 | 12:00 | 15:00 | 15:55 | 16:30 | 19:00 |
|---|---|---|---|---|---|---|---|---|
| SPY | 0.7 | 0.3 | 0.9 | 0.2 | 0.2 | 0.2 | 0.5 | 0.7 |
| QQQ | 0.8 | 0.5 | 1.6 | 0.2 | 0.3 | 0.4 | 0.6 | 1.0 |
| IWM | 1.7 | 0.8 | 1.8 | 0.5 | 0.4 | 0.4 | 1.0 | 2.6 |
| TLT | 1.2 | 1.1 | 1.2 | 1.1 | 1.1 | 1.1 | 1.2 | 4.5 |
| IEF | 3.2 | 1.1 | 1.1 | 1.1 | 1.1 | 1.1 | 2.2 | 13.7 |
| GLD | 4.7 | 1.4 | 2.0 | 0.7 | 0.5 | 0.4 | 1.9 | 7.7 |
| SLV | 3.6 | 3.4 | 3.3 | 2.8 | 2.9 | 2.8 | 3.8 | 7.0 |
| XLY | 21.0 | 5.2 | 2.7 | 0.9 | 0.8 | 0.7 | 56.9 | 39.5 |
| XLP | 27.3 | 1.8 | 1.3 | 1.2 | 1.2 | 1.2 | 33.0 | 21.7 |
| USO | 4.0 | 2.5 | 5.3 | 1.5 | 1.4 | 1.4 | 4.1 | 9.3 |
Reading:
- The regular session from noon to the close costs 0.2 to 0.5 bp on SPY, QQQ, IWM and GLD, about 1.1 bp on TLT, IEF and
  XLP (a one-cent tick), and about 2.8 bp on SLV (a one-cent tick on a cheaper share). A round trip costs the full
  spread if both sides cross.
- Outside the session the sector funds are untradeable (20 to 57 bp, and a third or more of cells had no valid quote);
  GLD, SLV, IEF and USO are 2 to 12 times wider than midday.
- Caveat on the 10:00 column: the first session of a month is usually the day of a 10:00 economic release, so 10:00
  spreads here are wider than on a normal day. The day choice was fixed before the pull; it is left as it is.
- Earlier flat charges compared with this: 1 bp a side at the auctions was fair or generous for all but SLV; 3 bp a
  round trip inside the session was too high for SPY, QQQ and GLD and too low for SLV.
From the next batch, costs are charged per fund and time from this table: half the spread a side.

## Note added 2026-12-22: peer replication of 6.1 (verdict unchanged, nothing edited above)

The options-desk session rebuilt 6.1 on the same archive (its OD-014, branch claude/options-desk, commit c126a2f).
It found a similar mean (+3.35% of max loss a trade after USD 0.10 fees, 397 entries) but a weaker t of 1.89 using one mean per expiry month.

`check06.py` reruns my trades with stricter estimators. It records nothing.

| sample | trades | mean | registered t | one mean per expiry month | one mean per entry month | quarter clusters |
|---|---|---|---|---|---|---|
| 2019-2026 | 401 | +3.74% | 2.44 | 2.66 | 2.45 | 2.28 |
| 2019-2022 | 201 | +3.78% | 1.29 | 1.64 | 1.37 | 1.17 |
| 2023-2026 | 200 | +3.71% | 3.87 | 2.86 | 3.39 | 4.92 |

What this says:

- On my trade list the estimator is not the cause of the gap. One mean per expiry month gives t 2.66, not 1.89.
- The fee explains the lower mean (USD 0.10 on about USD 24 of risk is about 0.4 points). It does not explain the lower t.
- The rest of the gap is unexplained. It must come from which entries and strikes each build picks. Two honest builds of one rule disagree on whether t clears 2.
- Both builds agree that 2019-2022 alone is weak (t 1.2 to 1.6) and that 5 of the 6 full losses fall there. The pass leans on the calm years.

Consequence: treat 6.1 as a marginal pass, not a firm one. The forward record PUTSPREAD_W is unchanged: its bar (104 settled entries, clustered t of 2 or more) does not depend on this prior.
The options-desk also found no usable volatility-state filter (Welch t 0.2).

Follow-up, same day: the options-desk reconciled the gap (its commit 0336aba). Under my rules it reproduces 6.1 exactly (401 entries, +3.74%, t 2.66 on expiry-month means).
Its lower t came from choosing strikes before dropping invalid quotes and from keying on the snapshot date. Across reasonable rule sets the full-sample t runs from about 1.9 to 2.7. "Marginal pass" stands.

Second follow-up, same day: the options-desk corrected its diagnosis (its commit 2a7697b). Strike and quote-filter ordering change nothing.
The t gap comes from keying entries on quote date (mine) against snapshot date, and from dropping stale rows (mine) against whole stale-flagged dates. The range of 1.9 to 2.7 and "marginal pass" stand.
Its volatility split under my rules is descriptive only: higher-VIX entries earned more in both periods (Welch t 1.00 and 0.23), far from a pass.
