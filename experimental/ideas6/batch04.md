# Batch 4: trying to break the closed-end fund reversal (registered 2026-12-24, after batches 1 and 3, before any new data)

Tests 1.1 and 1.2 are reused with two things not yet looked at: prices that a bounce cannot fake, and funds not used before.
Average prices. Alpaca's daily bar gives the day's volume-weighted average price (vw). Average prices mix buys and sells, so a close stuck
on the bid does not enter. vw is raw; it is scaled by adjusted close / raw close of the same day. Signals still use closes.
Fresh funds. funds_fresh.py: closed-end funds not in funds.py. Same classes, eligibility, costs and amendment A1. Minimum 10
eligible funds a class (fewer names). The same weeks as before, so this is fresh in names and not in time.

4.1 One-month hold after three months (rule 1.2), old funds, average prices: enter at the vw of t+1, exit at the vw of the session after
    the next signal. A: losers minus class, 2021-2026, net of the full quoted spread a round trip. B: same, 2016-2020.
    C: the same entered and exited one session later (t+2), all years, net.
4.2 Rule 1.2 on fresh funds. A: losers minus winners, all years, vw prices. B: losers minus class, vw, net, all years.
    C: losers minus class, vw, net, 2021-2026.
4.3 One-week reversal (rule 1.1) with a buffer to cut trading: enter a fund when it is in the bottom fifth, keep it until it leaves the bottom
    half. Old funds, vw prices. A: held funds minus class, 2021-2026, net. B: 2016-2020, net. C: fresh funds, all years, net.
4.4 One-week reversal at average prices, gross, to measure the bounce. A: losers minus class, old funds, 2021-2026. B: 2016-2020.
    C: fresh funds, all years. A pass here means the effect is real, not that it pays: it is description only.
The buffer in 4.3 was chosen after seeing that 1.1 dies on turnover; one setting, no search.
Decision rule: if 4.1 and 4.2 both pass, the monthly rule gets a frozen forward record. If either fails, 1.2 stays a paper note.
Reported: per class; the average and median spread; and how the result changes with the share of the spread paid (0, half, full).

## After scoring (2026-12-24)
The decision rule says no: 4.1 and 4.2 both fail, so the monthly rule (1.2) gets no forward record.
- 4.1 Average prices: 2021-26 +34.0 bp a month net (t 3.00), 2016-20 only +6.0 (t 0.44). Not a bounce, but not stable either.
- 4.2 Fresh funds: losers minus class +3.5 bp net (t 0.19), -9.6 since 2021. The pass does not carry over to other funds. Fresh funds are smaller
  and cost more (median spreads 28 to 38 bp against 16 to 19), and even before costs the gain is +17.1 (t 0.92).
- 4.3 Weekly with a buffer: old funds +4.0 (t 2.05) and +3.4 (t 1.08) net, fresh funds -2.5 (t -0.78). Fails.
- 4.4 The one-week reversal itself is real: +15.2, +16.4 and, on fresh funds, +15.3 bp a week gross at average prices (t 6.4, 4.4, 4.3). A
  full spread is 16 to 38 bp. The market maker earns this premium; crossing the spread hands it back. Description only.
