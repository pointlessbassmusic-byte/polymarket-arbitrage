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

## After scoring (the registration above is unchanged)
1.1 PASS: XLY beats XLP by 30.4 bp on FOMC days (t +3.86, 221 meetings); survives BH in program 2 and jointly with
program 1 (55 p-values, 12 kept). Check (batch01_robustness.json, description only): beta to SPY 0.48; beta-hedged
+20.5 bp (t +3.10); 2016 on +26.7 bp (t +2.20), beta-hedged t +3.25; without days of 150 bp or more, +11.7 bp (t +2.22),
so big days carry part of it. Correlation with the T-858 basket on FOMC days 0.36: partly a separate leg.
Verdict for intake: FORWARD, as a candidate fifth leg of T-858 (Mandel's call).
1.2 (IJR-SPY, t +1.25), 1.3 (day before, t +0.43), 1.4 (day after, t -0.97) and 1.5 (minutes days, t +0.71) fail.
The rotation lives on the decision day itself: not the day before, not reversed after, and not on minutes days.
