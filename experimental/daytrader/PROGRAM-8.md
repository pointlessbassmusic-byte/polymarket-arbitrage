# daytrader program 8: holding a stock overnight through its earnings release (DT-10)

Pre-registered 2026-12-21. Program 4 used the same filings and bars, but only for the
open-to-close leg of events that gapped at least 2%; the close-to-open leg of all events (the
statistic here) has not been computed.

## Idea and mechanism

The earnings announcement premium (Beaver 1968; Frazzini and Lamont 2007; Barber, De George,
Lehavy and Trueman 2013): stocks earn a higher average return in the window that contains their
earnings release, as pay for bearing announcement risk and from attention-driven buying. For
releases made outside market hours the whole reaction is in one close-to-open gap. The trade is
in at the closing auction and out at the next opening auction. It is a different mechanism from
the post-earnings continuation tested in DT-6a and from the day/night sorts in DT-7.

## Data

- Events: SEC EDGAR 8-K Item 2.02 acceptance times (program 4's file, 4,217 stocks with events).
  Event session d = the first session whose open follows a release accepted after 16:00 ET of the
  previous session and before 09:25 ET of d. Releases during market hours are dropped.
- Prices: Alpaca SIP daily bars, split-adjusted, 2020-06 to 2026-12-18 (program 3's download).
- Universe: non-ETF stocks mapped to a CIK, previous close > $5 and 14-session mean volume
  >= 1,000,000 shares (program 4's filter). Gaps above 300% in absolute value are data errors.
- **Survivorship: today's names only** (current ticker-to-CIK map). Long-only overnight holds of
  survivors are biased upward by an unknown but small amount per night; labelled as such.
- **Look-ahead caveat:** the test knows the release date from the filing. In practice the date
  comes from the company's scheduled announcement, public days ahead. Unscheduled releases
  (mostly profit warnings) are in the sample and could not have been bought ahead; they are
  mostly bad news, so including them works against the claim. A pass would need a forward paper
  record from a calendar before anything else.

## Rule

For each event: buy at the close of d-1, sell at the open of d.
Trade return = open_d / close_{d-1} - 1. Daily return = equal-weight mean over that night's events.

## Costs and account

Market-on-close in, market-on-open out, cash account, long only. Cost **10 bp per round trip**
(program 4's figure), sensitivity **20 bp**.

## Claim DT-10a (one trial; cumulative daytrader N = 45)

Periods: in sample 2020-08-03..2023-12-29; **out of sample 2024-01-02..2026-12-18**.
Statistic: OOS per-night mean net of 10 bp (nights with at least one event), NW t with 5 lags.
Pass (all):
1. OOS net mean > 0 with t >= 2.0;
2. in-sample net mean > 0;
3. OOS mean exceeds the same-night mean gap of the universe's non-event stocks, paired t >= 2
   (is it the release, or just the night?);
4. OOS net mean > 0 separately on Nasdaq-listed and other-listed stocks (second universe);
5. at least 1,000 OOS events;
6. DSR at N = 45 >= 0.95 on the OOS nightly net series.
Supported if all hold; not supported if the OOS net mean <= 0 or t < 1; else inconclusive.

Reported, not trials: the per-event mean, median, hit rate, sd and worst event; the 20 bp case;
nights weighted by event count; after-close versus pre-open releases; by-year means; the
non-event control's own mean.
