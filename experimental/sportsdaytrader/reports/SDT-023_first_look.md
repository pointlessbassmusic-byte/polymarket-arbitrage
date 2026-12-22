# SDT-023 first look (development data, no verdict)

2026-12-22, the same 32 recorded matches as SDT-022, one entry a match, identical entries under every exit,
prices 30 s or more after each trigger, $0.50 a position. `python3 harness/exit_structures.py [since]`.

| structure | limit fills (14): total, avg loss, worst, drawdown | market fills (22): total, avg loss, worst, drawdown |
|---|---|---|
| S0 current, once | -0.74, 0.47, -0.55, 1.58 | -0.44, 0.34, -0.55, 1.83 |
| S1 half stop, out for good | -0.12, 0.34, -0.38, 1.18 | +0.14, 0.27, -0.38, 1.43 |
| S2 10c stop, out for good | -0.34, 0.25, -0.55, 1.00 | -0.39, 0.20, -0.55, 1.31 |
| S3 10c stop, then switch | -1.06, 0.35, -0.62, 1.64 | -1.55, 0.30, -0.64, 1.98 |
| S4 trailing 10c | -0.74, 0.16, -0.55, 0.88 | -0.82, 0.14, -0.55, 1.10 |
| S5 bank half at +10c | -0.97, 0.40, -0.55, 1.41 | -1.37, 0.35, -0.55, 1.91 |
| S6 hold to end | -0.43, 0.49, -0.55, 1.52 | -1.68, 0.46, -0.55, 2.02 |

S1 meets the registered adoption bar in both fill models (largest loss down 31%, mean not lower). S2 meets it
on drawdown (down 37% and 28%). The switch leg alone lost in both (-0.72 on 6, -1.16 on 8).

This is a risk result. S1's mean is -0.017 and +0.013 per dollar (t -0.1, +0.1): break-even at best, and it is
the best of 12 exits tried on the same matches. The verdict is for matches recorded after registration.
