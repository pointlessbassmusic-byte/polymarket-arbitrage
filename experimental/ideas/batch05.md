# Batch 5 (written before scoring, 2026-12-15 15:30 UTC)

Registry check (harness names and theory text, by keyword, as the batch 4 correction requires): no theory on momentum
bear states, month-end FX hedge rebalancing, issuance and the month-end bond rally, the dollar before FOMC, or bonds
the day before CPI. fact_net_issuance is about company share issuance, not Treasury supply. The X ideas still wait for
the CPI/payrolls download (event ~100 of 120).

5.1 Momentum crashes in bear markets (Daniel & Moskowitz 2016; a gate for any momentum rule). Ken French daily Mom
    and market (Mkt-RF + RF), compounded to months, 1927-2026. Bear month = the market's cumulative return over the
    previous 24 months is negative. Mom in bear months minus other months, Welch t. Own bar t <= -2 (lower tail).
    Most of the sample is the paper's own; the 1990-2026 half is reported as description.
5.2 Month-end FX hedge rebalancing (Melvin & Prins 2015). Each month 2001-2026: S = SPY minus EFA return from the
    previous month's last close to the close 4 sessions before month end. Y = mean over G10 currencies of the log change
    in USD per unit (FRED noon rates) from that day to the month's last FX day (positive = dollar weaker).
    Thesis: foreign holders of US stocks sell more dollars forward after US stocks outperform. OLS of Y on S, HC1 t on
    the slope. Own bar t >= 2.
5.3 Treasury issuance and the month-end bond rally (new thesis for the adopted IEF month-end rule: the index
    duration extension grows with new long supply). Each month 2002-2026: nominal 10-, 20- and 30-year family
    auctions (new and reopened, TIPS excluded) summed by issue month; z = amount / mean of the previous 12 months - 1.
    IEF last-session return on z, HC1 t. Own bar slope t >= 2.
5.4 The dollar before FOMC (Lucca & Moench's pre-FOMC drift moved to FX). Scheduled decision days 1999-2026. Y = mean
    G10 log change in USD per unit from the noon rate the day before to the noon rate on the decision day (before the
    2 pm statement). Against all other FX days, Welch t. Own bar t >= 2 (dollar weaker).
5.5 Bonds the day before CPI (new thesis: an inflation-risk premium is charged into the release and relieved by it).
    TLT close-to-close return on the session before each CPI release day (2002-2026) against all other sessions,
    Welch t. Own bar t <= -2 (lower tail: bonds sold ahead of the risk).

All p-values join the program's Benjamini-Hochberg table (q 0.10). Recommend only if own bar AND BH survive.
Passes get a description-only check of halves and clustering before any verdict for intake.
