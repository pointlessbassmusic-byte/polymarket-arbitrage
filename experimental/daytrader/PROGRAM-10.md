# daytrader program 10: the tested signals at 48 and 72 hour holds (DT-12)

Pre-registered 2026-12-21, before any multi-day return was computed for these signals.

## Why

The user, 2026-12-21: "Also look at 48-72 hour windows and see if any strategies would become
useful with wider trading window." A longer hold pays the same round-trip cost once, so a signal
whose effect lasts more than a day can clear a cost it could not clear in one day. This program
re-runs the signals already tested here with holds of 2 and 3 sessions (stocks, ETFs) or 48 and
72 hours (coins). Each signal-and-horizon pair is one trial.

## The ten trials

All use the data, universes, filters and costs of the program that first tested the signal.

| Id | Signal (first tested in) | Entry | Exit | Cost |
|---|---|---|---|---|
| DT-12a | ETF weak close, IBS < 0.2 (P1, P2) | close of d | close of d+2 | 2 bp |
| DT-12b | same | close of d | close of d+3 | 2 bp |
| DT-12c | stock one-day losers, bottom decile (P9) | open of d | open of d+2 | 10 bp |
| DT-12d | same | open of d | open of d+3 | 10 bp |
| DT-12e | earnings gap up >= 2% (P4), long only | open of d | close of d+1 | 10 bp |
| DT-12f | same | open of d | close of d+2 | 10 bp |
| DT-12g | coins, top 3 by previous-day return (P7) | 00:00 UTC d | 48 h later | 30 bp |
| DT-12h | same | 00:00 UTC d | 72 h later | 30 bp |
| DT-12i | coins, bottom 3 by previous-day return (P7) | 00:00 UTC d | 48 h later | 30 bp |
| DT-12j | same | 00:00 UTC d | 72 h later | 30 bp |

Details:
- **ETF weak close:** SPY, QQQ, IWM from Mandel's archive, 2001-04-09 to 2026-12-14; each ETF
  that closes with IBS < 0.2 is bought at that close; the day's return is the mean over flagged
  ETFs of the total return (adjusted close) to the exit. In sample to 2017-12-29, out of sample
  2018-01-02 on. Control: the same hold started on all other days. Second universe: the nine
  sector SPDRs on days when SPY, QQQ and IWM all flag (DT-2's signal), at 4 bp. Already seen for
  this signal: the next day's day session (DT-1a), and since 2018 the next night and the one-day
  close-to-close return (DT-4). Mandel's paper sleeve T-559 uses an IBS signal on SPYM, so a pass
  here is not a new arm without Mandel's call.
- **Stock losers:** program 9's rule with the exit moved; a new cohort enters every day.
- **Earnings gap up:** program 4's events with gap >= +2%; control: non-earnings gaps >= +2%.
  Shorting is out (cash account), so the gap-down side is reported only.
- **Coins:** program 7's universe and signal; each day's three coins are a cohort held 48 or 72
  hours; cost 30 bp per cohort (no credit for names that would have stayed).
- Cohorts overlap in time, so the daily series is autocorrelated; the t statistic is Newey-West
  with 5 lags. With h overlapping cohorts the capital per cohort is 1/h, so the report also gives
  net bp per day of hold.
- Survivorship as stated in each source program (none for ETFs; partial for stocks; today's
  names for earnings and coins).

## Claims (10 trials, Holm one-sided 0.05; cumulative daytrader N = 56)

Out-of-sample periods as in the source programs (2018-01-02 on for ETFs; 2024-01 on for the rest).
Statistic for each: OOS mean cohort return net of one round-trip cost, NW t with 5 lags.
Pass (all), for each trial separately:
1. OOS net mean > 0 and Holm-adjusted p < 0.05;
2. in-sample net mean > 0;
3. OOS excess over the control (ETFs: other days; stocks and coins: the equal-weight universe
   over the same hold; earnings: non-earnings gaps) > 0 with t >= 2;
4. second universe OOS net mean > 0 (ETFs: at least 2 of 3 ETFs, and the sector basket; stocks and
   earnings: Nasdaq-listed and other-listed separately; coins: larger and smaller volume halves);
5. DSR at N = 56 >= 0.95 on the OOS net series.
Supported if all hold; not supported if the OOS net mean <= 0 or t < 1; else inconclusive.

Reported, not trials: gross means, the higher-cost case, net bp per day of hold next to the
one-day version, by-year means, worst cohort.
