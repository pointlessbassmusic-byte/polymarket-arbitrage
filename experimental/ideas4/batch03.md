# Program 4, batch 3 (written before batches 1 and 2 are scored and before any batch 3 score, 2026-12-21)

Purpose: this batch splits ideas that are already on paper or forward (Mandel's T-574/T-576 bond month end, T-549
overnight, T-59 turn of month) by time of day, because the user asked to progress promising ideas toward go-live and
the entry time decides the cost and the risk carried. Two further tests (3.3, 3.4) are new.
Registry check (same ledger and THEORIES.md): T-574 is daily (supported); T-908, T-911 to T-913 are daily variants.
T-549 is close-to-open (supported); nothing splits the night. T-59 and T-344/T-443 are daily; nothing splits the day.
T-341 (pre-FOMC drift) failed on 2016-2026 and is not retested. Nothing on a release reaction carried to sector pairs,
nor on the 15:00 Treasury futures settlement.
Data: batch 1's bars, no new fetch. Conventions: PROGRAM.md rule 6. Night segments as in 1.2.

3.1 (intraday split of T-574) The bond month-end gain is earned in the last hour. A: IEF from 15:00 to 16:00 on the
    last full session of each month minus all other full sessions, 2016-2026, > 0, t >= 2. B: TLT, t >= 1.
    C: IEF's month-end excess from 15:00 to 16:00 is larger than its excess from the prior 16:00 to 15:00, per
    month-end, paired (each window less that window's mean on other days), t >= 1.
    Reported: quarter-end month-ends against the others in the last hour (T-859's question at hourly resolution).
3.2 (split of T-549) The QQQ night gain is earned while the US market is dark. A: QQQ dark-segment mean > 0, t >= 2,
    2016-2026. B: IWM, t >= 1. C: QQQ dark segment minus (after-hours + pre-market) > 0, paired, t >= 1.
    Reported: SPY; each segment's mean.
3.3 A release's bond reaction carries into sector pairs: s = sign of TLT's reaction to the 08:30 release (as in
    1.5); statistic = s x (XLY minus XLP return, 09:30 open to 16:00), in bp. A: CPI days, 2016-2026, mean > 0, t >= 2.
    B: Employment Situation days, t >= 1. C: CPI days with SPHB minus SPLV, t >= 1. Reported: non-release days.
3.4 Price pressure into the 15:00 Treasury futures settlement reverses: slope of TLT's 15:00-15:30 return on its
    14:30-15:00 return is negative. A: TLT, 2016-2026, OLS slope < 0, t <= -2 (HC1). B: IEF, t <= -1.
    C: the same slope is more negative than the slope one hour earlier (14:00-14:30 on 13:30-14:00) by a pooled
    interaction term, t <= -1. Reported: SPY at the same clock times (placebo).
3.5 (split of T-59) The turn-of-month gain is earned overnight. Turn-of-month sessions: the last full session of a
    month and the first three of the next. A: SPY night return (prior 16:00 price to 09:30 open) into those sessions
    minus all other nights, 2016-2026, > 0, t >= 2. B: QQQ, t >= 1. C: SPY's night excess minus its day excess
    (09:30 open to 16:00, same sessions, each less its other-day mean), paired, t >= 1.
