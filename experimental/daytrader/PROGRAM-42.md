# daytrader program 42: shorting forward splits from the open of split day (DT-42)

Written 2026-12-27, after Program 41's in-sample table and before any 2024-2026 return after a
forward split was read (the data check on Program 41 printed forward splits for 2020-2023 only).

## Why

In Program 41, buying at the open of a forward split's first session and selling two sessions
later lost 299 bp a day-group against SPY in 2020-08 to 2023 (t -5.17, 80 events, median event
-140 bp after 20 bp of cost). These are mostly liquid, higher-priced companies that can usually
be borrowed. The mirror is worth one test: small buyers push the open up, then it fades.

## Claim DT-42 (one trial)

Events and data as Program 41's forward splits, dropping any event where the vendor's adjustment
factor differs from the split ratio by more than 2%. Short at the open of E, buy SPY against it,
cover both at the close of E+2. Cost 30 bp per round trip (20 bp trading, 10 bp borrow).

**Supported** if, for E from 2024-01-02, the per-day mean net return > 0 with NW t >= 2
(unrounded), the median event is positive, the mean is positive at 60 bp, positive without its
three best events, and positive among stocks trading at least $20M a day. Reported: years, worst
event, events a year, and the split between the first day and the rest.
Trial count rises by 1 to 1,349.
