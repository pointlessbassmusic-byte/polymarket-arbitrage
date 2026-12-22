# daytrader program 21: the weak-close rule on earlier, unseen years (DT-23)

Written 2026-12-22, before any 2016-2020 bar of these funds was fetched.

## Why

Program 17 scored the confirmed rule on three groups that came out positive on 2020-06 to
2026-12: US style and industry funds (supported), leveraged funds and commodity/miner funds
(both inconclusive at Holm p 0.052). Those years overlap the ones the rule was confirmed on.
The same tickers for 2016-01-04 to 2020-05-29 have never been read here, so they are an
independent test of each group. Nothing is tuned.

## Test

Alpaca SIP daily bars, split-adjusted, no dividends, 2016-01-04 to 2020-05-29. Rule, groups,
tickers, costs (4 bp) and scoring code exactly as Program 17 (DT-19a, d, f); the leveraged funds
again use the SPY, QQQ, IWM signal. Three claims, Holm one-sided 0.05:

- **DT-23a** leveraged (UPRO, TQQQ, TNA)
- **DT-23d** commodities and miners (GLD, SLV, USO, UNG, DBC, GDX, XME, XOP)
- **DT-23f** US style and industry funds (the 15 of DT-19f; XLC only from its 2018 listing)

**Supported** if net mean per entry day > 0 with Holm p < 0.05, at least 200 entry days,
positive at double cost and more than half the symbols positive; **inconclusive** if net mean
> 0 with raw p < 0.05 only; otherwise **not supported**. A group supported here and positive in
Program 17 is called confirmed on two periods. Survivorship: funds that exist today.
Trial count rises by 3 to 1,163.
