# daytrader program 13: buying after insider purchase filings (DT-15)

Pre-registered 2026-12-21, before any insider filing was joined to prices. One quarter's file
(2024 Q1) was opened only to read its column names.

## Why this, and why first

The user asked to explore new information sources and to put first the ones most likely to
profit. Open-market purchases by officers and directors are the best-documented public signal
with a short-horizon reaction (Lakonishok and Lee 2001; Jeng, Metrick and Zeckhauser 2003;
Cohen, Malloy and Pomorski 2012): insiders buy with their own money only when they expect the
price to rise, the filing is public within two business days, and much of the first move comes
in the days after the filing. It uses information that no price-bar sort contains.

## Data

- SEC "Insider Transactions Data Sets" (Forms 3/4/5, quarterly bulk files, public), 2020 Q2 to
  the latest quarter published. Requests carry a generic client name only.
- An event is an (issuer, filing date) with at least one Form 4 non-derivative transaction coded
  **P** (open-market purchase), acquired, price > 0, reported by an officer or director (filings
  whose only relationship is 10% owner are dropped), with **total purchase value >= $100,000**
  across that issuer's filings of that date. Amended forms (4/A) are dropped.
- Prices: Alpaca SIP daily bars, split-adjusted, 2020-06 to 2026-12-18 (program 3's download),
  joined on the issuer's trading symbol. Stock filter on the entry day: previous close > $2 and
  20-session mean dollar volume >= $1,000,000. Moves above 300% are data errors.
- **Survivorship:** current symbols plus 6,052 recovered old ones; other delistings are missing,
  which flatters a long-only rule in small stocks. Labelled; a pass needs a forward paper record.
- **Timing:** the files give the filing date, not the time. Entry is at the open of the first
  session **after** the filing date, so the filing is always public before entry. Filings made
  after 17:30 carry the next day's date, so some entries are a day later than they need be.

## Rules

Entry: market-on-open on the first session after the filing date (day d).
**DT-15a:** exit at the close of d (a same-day trade).
**DT-15b:** exit at the close of d+2 (three sessions, inside the 72-hour window).
One trade per event; a day's return is the equal-weight mean over that day's events.

## Costs

Insider buying is concentrated in small stocks, so the cost is **30 bp per round trip**
(sensitivity 50 bp), three times the figure used for liquid stocks. Long only, cash account.

## Claims (2 trials, Holm one-sided 0.05; cumulative daytrader N = 1,050)

In sample: entries 2020-08-03..2023-12-29. **Out of sample: entries 2024-01-02 on.**
Statistic: OOS per-day mean net return, NW t with 5 lags.
Pass (all), for each claim separately:
1. OOS net mean > 0 and Holm-adjusted p < 0.05;
2. in-sample net mean > 0;
3. OOS excess over the same-day equal-weight mean of all stocks passing the filter, same hold,
   > 0 with t >= 2;
4. OOS net mean > 0 separately on Nasdaq-listed and other-listed stocks;
5. OOS net mean > 0 at 50 bp;
6. at least 300 OOS events.
Supported if all hold; not supported if the OOS net mean <= 0 or t < 1; else inconclusive.
DSR at N = 1,050 is reported; after the open scans it is not expected to clear 0.95, so a pass
here is a lead for a forward paper record, not a live candidate.

Reported, not trials: per-event mean, median, hit rate; by purchase size ($100k-$500k, $500k-$2M,
above); by number of insiders buying; by liquidity (above or below $20M a day); by year; the
overnight move from the filing date's close to the entry open (what is lost by waiting).
