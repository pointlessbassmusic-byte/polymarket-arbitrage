# SDT-024 first look (development data, no verdict)

2026-12-22, 33 recorded matches, one entry a match, S1 exit, $0.50. `python3 harness/entry_gap.py [since]`.

| entry | n | total | per $ | closing-line value at 5 min |
|---|---|---|---|---|
| 3c, limit fill | 14 | -0.12 | -0.017 | +0.8c |
| 6c, limit fill | 4 | +0.29 | +0.144 | -8.4c |
| 3c, always filled | 22 | -0.03 | -0.003 | +0.6c (21) |
| 6c, always filled | 8 | -0.00 | -0.001 | -8.2c (7) |
| R: 3c, still 3c at the fill tick | 14 | +0.07 | +0.011 | +1.7c |

10c occurred once. Bigger gaps are rare and the price moved further against them, which fits the registered
worry that a large gap means the model is missing something. R is the least bad and is indistinguishable
from zero (t 0.1).
