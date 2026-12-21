# daytrader program 14: buying after hours when an insider purchase is filed (DT-16)

Pre-registered 2026-12-21, before any filing acceptance time or after-hours quote was fetched.

## What is already known, and what is not

Program 13's diagnostic (seen for the whole sample, both periods): after a filing date with
officer or director purchases of at least $100,000, the stock gaps up 161 bp on average from that
day's close to the next open (median 102 bp, up 78% of the time). So the close-to-open move is
not in question and is **not** the claim. The open question is whether a retail account can get
in before it: buy in the after-hours session once the filing is public, at the quoted ask, and
sell at the next morning's bid. After-hours books in small stocks are thin and may reprice at
once. That is what this program measures.

## Data

- Events: program 13's (issuer, filing date) purchase events, with the accession numbers kept.
- Acceptance time: SEC EDGAR submissions JSON for the issuer (public; generic client name). The
  event's time T is the **latest** acceptance among its purchase filings that day.
- Quotes: Alpaca SIP NBBO (extended hours included), through the data proxy with dummy headers.
  Quote rows are licensed and stay out of git; only derived statistics are committed.
- Stock filter as program 13 (previous close > $2, 20-day dollar volume >= $1M).
- Survivorship: as program 13 (partial; flatters long-only small-stock rules). Labelled.

## Rules

**DT-16a (after hours):** T falls between 16:00:00 and 19:30:00 New York time on a session D.
Buy at the ask of the first valid NBBO quote at or after T + 2 minutes, if one prints within
15 minutes of that and its spread is at most 3% of the mid (otherwise no trade). Sell at the bid
of the first valid quote at or after 09:31:00 on the next session.
**DT-16b (regular hours):** T falls between 09:30:00 and 15:45:00 on a session D. Same entry
rule; sell at the bid at 09:31:00 on the next session (a hold under 24 hours).
Return = exit bid / entry ask - 1. Both spreads are in the prices; no other cost is charged
(commission-free broker; the SEC and TAF sell fees are under 0.5 bp).
Filings accepted before 09:30 or after 19:30 are counted and reported, not traded.

## Claims (2 trials, Holm one-sided 0.05; cumulative daytrader N = 1,052)

In sample: D from 2020-08-03 to 2023-12-29. **Out of sample: D from 2024-01-02 on.**
Statistic: OOS per-day mean trade return, NW t with 5 lags.
Pass (all), for each claim separately:
1. OOS mean > 0 and Holm-adjusted p < 0.05;
2. in-sample mean > 0;
3. OOS mean > 0 separately on Nasdaq-listed and other-listed stocks;
4. OOS mean > 0 among stocks trading at least $20M a day (where size is realistic);
5. at least 300 OOS trades;
6. OOS mean > 20 bp, a margin for the survivorship caveat and for fills worse than the quote.
Supported if all hold; not supported if the OOS mean <= 0 or t < 1; else inconclusive.

Reported, not trials: share of events with no qualifying quote (no trade possible); entry ask
relative to the 16:00 close (how much of the move is gone at entry); entry spread and ask size;
by liquidity, purchase size and number of insiders; by year; worst trades.
A pass is a lead for a forward paper record with real after-hours limit orders, since a quoted
ask of a few hundred shares is not a guaranteed fill. It is not a live candidate.
