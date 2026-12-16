# Program 2, batch 1 (written before scoring, 2026-12-16 18:00 UTC)

Registry check: no theory tests sector or size pairs on FOMC days, the day before or after, or FOMC minutes days.
T-341 tested single assets on decision days; T-584 equity drift after surprises; T-343 SPY/TLT on announcement days.
Basket = equal-weight mean of T-858's four pairs (EFA-SPY, SLV-GLD, SPHB-SPLV, XLK-XLU) on days all four exist,
else the mean of those available (EFA-SPY and XLK-XLU go back furthest).

1.1 Fresh pair: XLY minus XLP (discretionary minus staples) on FOMC decision days vs other days, 1999-2026, Welch t.
    Own bar t >= 2.
1.2 Fresh pair: IJR minus SPY (small minus large) on FOMC decision days vs other days, 2001-2026, Welch t. Own bar t >= 2.
1.3 Timing: the basket on the session before the decision day vs other days, 1999-2026, Welch t. Own bar t >= 2.
1.4 Reversal: the basket on the session after the decision day vs other days, Welch t. Own bar t <= -2.
1.5 Fed-specific but not the decision: the basket on FOMC minutes release days (decision day + 21 calendar days,
    the Wednesday release; 2005-2026 when minutes moved to three weeks), vs other days, Welch t. Own bar t >= 2.
