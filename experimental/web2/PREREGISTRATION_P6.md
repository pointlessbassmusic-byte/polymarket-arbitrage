# P6: new links and modeling methods not yet tested (written 2026-12-15, before scoring)

Registry checked first: no risk-parity sizing of the calendar rules, no change-point stop rule, no cross-sectional
variance-premium selection, no ETF-level overnight selection, no book-quality gate. Data: mandel/archive/data and the
cached Kalshi history (N1). Verdicts: ADOPT / REJECT / FORWARD as in P3.

G1. Risk-parity sizing of the five adopted calendar rules (P5's rules, years and walk-forward). Each rule's annual risk
= sd per observation x sqrt(observations a year), from the trailing 3 years; $100 split in proportion to 1 / risk.
ADOPT if its yearly mean / sd beats the equal split's and its mean dollars are at least 80% of the equal split's.

G2. Change-point stop rule. P3's selected instances (39). Over S3, CUSUM on z = (x - mean_is) / sd_is with drift 0.5,
alarm at 5 (lower side); after an alarm the rule is not traded for the rest of S3. Score: sum over instances of
(standardised S3 return earned) with the stop against always-on; 2,000 instance bootstraps of the difference. ADOPT if
the difference > 0 and its 5th percentile > 0; REJECT if <= 0; else FORWARD.

G3. Cross-sectional variance-premium selection. Entries every 21 sessions on common dates for VIX/SPY, VXN/QQQ,
RVX/IWM, GVZ/GLD, OVX/USO, VXTLT/TLT. At each entry with >= 12 prior entries per underlying, rank by the trailing 12
entries' mean premium / its sd; hold the top 3 against all 6 equally. Outcome: the next premium / the trailing sd.
ADOPT if the top-3 mean beats all-6 with paired t >= 2 across entries.

G4. ETF-level overnight selection. Each 1 January 2006-2025, rank the 18 P3 equity ETFs by trailing 5-year overnight
d (net 2 bp); hold the top 5 equally against fixed QQQ + IWM and all 18. Outcome: next year's mean overnight net bp.
ADOPT if top 5 beats both with paired t >= 2 across years.

G5. Book-quality gate. Kalshi N1 fires for non-G10 banks only (their individual fires have not been inspected; the
idea came from the G10 losses). Wide book: ask - bid >= 0.05 on the fire bar, or no bid. PASS if wide fires lose more
often, Fisher one-sided p < 0.05.

G6. Late entry, exploratory and tainted (the idea came from N3's description). Fed + G10: first bar in the final 48 h
with mid >= 0.90, bought at the ask. Description only; the forward version is added to recorder.py as a second column.
