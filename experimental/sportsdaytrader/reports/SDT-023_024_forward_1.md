# SDT-023 and SDT-024, first forward score (no verdict; bars need 100 entries)

2026-12-22 15:33 UTC. Matches first recorded after registration (54, of which 43 settled; the rest valued at
the last sell price). One entry a match, $0.50, every fill 30 s or more after its trigger.

| exit | limit fills, 25 entries: total, per $, t | market fills, 31 entries: total, per $, t |
|---|---|---|
| S0 current | -1.40, -0.112, -0.8 | -1.95, -0.126, -1.1 |
| S1 half stop, out | -0.87, -0.069, -0.5 | -1.34, -0.086, -0.9 |
| S2 10c stop, out | -1.31, -0.105, -0.9 | -2.21, -0.142, -1.7 |
| S3 10c stop, switch | -3.69, -0.295, -1.7 | -6.12, -0.395, -2.7 |
| S4 trailing 10c | -1.74, -0.139, -1.1 | -3.49, -0.225, -4.2 |
| S5 bank half | +3.03, +0.242, +1.2 | +3.23, +0.209, +1.4 |
| S6 hold to the end | +7.10, +0.568, +1.7 | +7.40, +0.477, +1.9 |

S6 is the only large positive, stays positive without its best trade (+4.71 / +5.00), and does not depend on
the fill model. Against it: it lost on the 22 development matches the same morning (-1.68 market, -0.43
limit), it is one of 7 exits (one-sided Holm is not met), it is one day, and closing-line value five minutes
after entry is about zero (SDT-024: -0.9c market, +0.8c re-checked), so the market did not come round to these
bets quickly. Treat as luck until the forward count says otherwise. S1 still loses less than S0. Switching
sides is the worst in both models. Entry gaps of 3c, 6c and 10c with the S1 exit are all near zero or negative.
