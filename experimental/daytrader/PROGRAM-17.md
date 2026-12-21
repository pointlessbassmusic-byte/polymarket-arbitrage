# daytrader program 17: the confirmed weak-close rule on other instruments (DT-19)

Written 2026-12-21, before any of these groups was computed.

## Why

The user asked to "expand our search" and to "refine/optimize previous ones", for frequent
trading. Program 15 confirmed one rule on SPY, QQQ and IWM: buy the close of a day whose
IBS = (close - low) / (high - low) is below 0.30, sell at the first close with IBS above 0.5, at
most five sessions. It trades about 47 times a year per ETF. If the same rule, unchanged, works
on other liquid instruments, the number of trades and the capital it can use both rise. No knob
is searched here: the rule is fixed and each group is scored once.

## Data

Alpaca SIP daily bars, 2020-06-01 to 2026-12-18, split-adjusted, not dividend-adjusted (an
ex-dividend day inside a trade counts as a loss, so results are biased slightly down, most for
bond funds). One position per symbol at a time. A day's return is the mean over the symbols
entered that day. Survivorship: groups (a)-(d) and (f) are hand lists of funds that exist today;
(e) is point in time and includes names since delisted where Alpaca still serves them.

## Claims (six, Holm one-sided 0.05 across them)

- **DT-19a leveraged**: UPRO, TQQQ, TNA, entered and exited on the signal of SPY, QQQ, IWM. 4 bp.
- **DT-19b international equity**: EFA, EEM, EWJ, EWZ, FXI, EWG, EWU, EWC, EWA, INDA, EWT, EWY,
  VGK, MCHI. 4 bp.
- **DT-19c bonds and credit**: TLT, IEF, LQD, HYG, TIP, AGG, EMB, MUB. 4 bp.
- **DT-19d commodities and miners**: GLD, SLV, USO, UNG, DBC, GDX, XME, XOP. 4 bp.
- **DT-19e large stocks**: each day, the 100 non-ETF stocks with the highest median dollar volume
  over the prior 60 sessions (signal day excluded). 10 bp.
- **DT-19f US style and industry funds**: DIA, MDY, VTI, RSP, SMH, XBI, IBB, KRE, XRT, XHB, IYR,
  ITB, ARKK, XLC, XLRE. 4 bp.

**Supported** if net mean per entry day > 0 with Holm p < 0.05 (Newey-West t, 5 lags), at least
200 entry days, still positive at double cost, and more than half the group's symbols positive
(for (e): more than half of calendar years positive). For (a) also reported: the same dates on
the unlevered ETFs, and the worst trade. Otherwise **not supported**, or **inconclusive** when the
net mean is positive with raw one-sided p < 0.05 but Holm fails.

The period overlaps Program 15's out-of-sample window, so (a) and (f) are close relatives of a
known result and the report says so. Trial count rises by 6 to 1,119.
