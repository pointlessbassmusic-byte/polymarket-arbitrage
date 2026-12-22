# Who wins and who loses in retail option trading: what published evidence says (2026-12-22)

Asked by the user: gather online evidence on out-of-the-money calls, puts, spreads and general strategies, and where
people are currently winning or losing. This is a reading of search results (papers, exchange reports, summaries).
Figures come from abstracts and secondary summaries; full papers were not read. No site was scraped past its search
listing.

## The pattern, stated once

Across every source found, the side that pays for options loses on average and the side that sells them wins on
average, and trading costs decide most of the rest.

| Finding | Source |
|---|---|
| Retail option purchases lose about 4% per trade on average; naked option sales (13% of retail trades) earn about 20% | Bogousslavsky and Muravyev, "An Anatomy of Retail Option Trading" |
| Same-day (0DTE) retail trades lose about 4.6% per trade; other trades about zero. Low prices mean large relative spreads | same paper |
| Within same-day trading, losses come from single-leg, premium-paying, high-volatility trades; multi-leg trades do better but still lose on average | Beckmeyer, Branger and Gayda (via summary) |
| Retail favours cheap short-dated options, pays about a 12.6% quoted spread and loses on average; about USD 2.1 billion lost Nov 2019 to Jun 2021 | Bryzgalova, Pavlova, Sikorskaya, Journal of Finance 2023 |
| Around earnings retail buyers lose 5-9%, and 10-14% on the most anticipated reports | de Silva, So, Smith, "Losing is Optional" |
| India's regulator, 2026: 97% of derivative traders mostly buy options and do worse; sellers were nearly the only group with a positive median return | SEBI study FY26 (via summary) |
| Out-of-the-money calls on individual stocks have negative average returns, more negative the further out; attributed to demand for lottery-like payoffs | stock-option studies 1996-2005 and later (via summaries) |
| Sorting stocks by historical minus implied volatility earned about 3.5% a month before costs; with real-time quotes and costs much of it disappears | Goyal and Saretto 2009 and later work |
| Index put-writing (Cboe PUT) held up better than call-writing (BXM) in the down months of 2026 and matched it in up months | Cboe Index Insights 2026 |
| 0DTE was a record 66% of S&P 500 index option volume in July 2026 | Cboe figure via summary |

## How this lines up with this desk's own tests

| Published | Measured here |
|---|---|
| Buyers of out-of-the-money options lose; further out is worse | OD-004, OD-005, OD-010, OD-011: same |
| Earnings buyers lose | OD-009 long side: -11% |
| Sellers win on average | Guide's two-leg SPY put spread passes at quotes; OD-012 tests the single-stock version on a fair sample |
| Costs decide: 12-17% quoted spreads | OD-009: four legs lose 12-17% of the credit; far strikes lose 15-25% |

## What follows for strategy building

1. Stop looking for an edge in buying out-of-the-money options as a rule. The evidence against it is broad and our
   own tests agree. A purchase only makes sense on top of a forecast that beats the market's odds.
2. Build on the seller's side, one or two legs, on liquid underlyings, with the loss capped: put spreads on SPY (on
   forward record), cash-secured puts or put spreads on a diversified set of stocks (OD-012), and the
   implied-versus-historical volatility sort as a way to choose which stocks to sell (next).
3. Selling options has a known failure mode: small steady gains and rare large losses. Any candidate has to show its
   worst month and be sized for it, and needs a forward paper record before live use.
4. Same-day options: the published evidence says buyers lose and gives no clear edge to small sellers after costs.
   The forward capture (OD-007) is the only way this desk can measure it.

## Sources

- An Anatomy of Retail Option Trading: https://www.lsu.edu/business/files/event-files/2025-finance-mardi-gras/retail_option_trading_v2.pdf
- Retail Trading in Options and the Rise of the Big Three Wholesalers: https://lbsresearch.london.edu/id/eprint/2827
- Losing is Optional: https://www.gsb.stanford.edu/faculty-research/publications/losing-optional-retail-option-trading-expected-announcement
- SEBI equity derivatives study FY26 (summary): https://www.corplawupdates.in/updates/sebi-equity-derivatives-retail-trader-study-fy26
- Options trading statistics 2026 (secondary, unverified): https://joincfu.com/blog/options-trading-statistics
- Sell lottery tickets (summary of a stock-option lottery study): https://www.cxoadvisory.com/equity-options/sell-lottery-tickets-for-their-fun-and-your-profit
- Out-of-the-money call returns (dissertation): https://www.ideals.illinois.edu/items/88719
- Goyal and Saretto working paper (Dallas Fed): https://www.dallasfed.org/-/media/documents/research/papers/2022/wp2214.pdf
- Cboe Index Insights, November 2026: https://www.cboe.com/insights/posts/index-insights-november-2026/
- Cboe Index Insights, September 2026: https://www.cboe.com/insights/posts/index-insights-september-2026
- S&P DJI, covered calls: https://www.spglobal.com/spdji/en/blog/article/indexing-modern-income-covered-calls-uncovered
- How profitable is retail options trading (summary): https://www.evidenceinvestor.com/post/how-profitable-is-retail-options-trading
