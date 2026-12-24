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
