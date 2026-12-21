# daytrader program 16: buying after activist stake filings, Schedule 13D (DT-18)

Pre-registered 2026-12-21. One quarterly index file was opened to check the form names and count
lines; no filing was joined to prices.

## Idea

An investor who crosses 5% of a company with intent to influence it must file Schedule 13D. The
announcement return is among the largest for any routine filing (Brav, Jiang, Partnoy and Thomas
2008; Klein and Zur 2009), and like insider forms these are often filed after the close. Second
on the list of new information sources, after insider purchases.

## Data

- SEC EDGAR quarterly form index, 2020 Q3 to 2026 Q4: rows of type "SC 13D" or "SCHEDULE 13D"
  (initial filings; amendments "/A" dropped). An event is a (company, filing date) where the
  company's CIK maps to a stock in the current SEC ticker list (the subject company; the filer
  is usually a fund without a ticker). A company's events within 60 days of an earlier one are
  dropped (the same campaign).
- Prices, filter (previous close > $2, 20-day dollar volume >= $1M) and survivorship as program 13.
  The ticker map is current, so this is survivor-only and many targets later taken over are missing.

## Rule and claim DT-18a (one trial; cumulative daytrader N = 1,113)

Buy at the open of the first session after the filing date, sell at the close two sessions later.
Cost 30 bp (50 bp sensitivity). In sample 2020-08-03..2023-12-29; out of sample 2024-01-02 on.
Statistic: OOS per-day mean net return, NW t with 5 lags.
Pass (all): OOS net mean > 0 with t >= 2; in-sample net mean > 0; OOS excess over the filtered
universe's same hold > 0 with t >= 2; OOS net > 0 at 50 bp; at least 200 OOS events.
Supported if all hold; not supported if OOS net <= 0 or t < 1; else inconclusive.

Reported, not a trial: the event-time profile (each night and day from four sessions before the
filing date to four after), to see whether, as with insider purchases, the move comes in the
night right after the filing. If it does, the after-hours entry is a separate registration.
