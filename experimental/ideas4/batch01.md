# Program 4, batch 1 (written before any fetch or score, 2026-12-21)

Registry check (harness names and claim text; ledger and THEORIES.md fetched today): Mandel has T-427 (half-hour
momentum, SPY 2023-11 to 2026-10, not supported), T-657 (the same on high-opening-volume days, not supported), T-428 and
T-664 (closing reversal into the next open, not supported), T-333 (gap fade, not supported), T-609 (month-end SPY/TLT,
daily). Nothing on the intraday timing of FOMC-day pairs, on which hours of the night carry the metals overnight return,
on month-end last-hour rebalancing, or on drift after a macro release's first reaction. 1.3 is a variation of T-427 on
an earlier sample that does not overlap Mandel's.
Data: 30-minute bars, all hours, 2016-01-04 to 2026-11-30, for SPY QQQ IWM TLT IEF GLD SLV XLY XLP EFA XLK XLU SPHB
SPLV. Calendars from Mandel's archive: fomc-meetings (scheduled decision days), macro-release-cpi,
macro-release-employment-situation (a release less than 20 days after the previous one is a revision and is dropped).
Conventions: PROGRAM.md rule 6. Stats: Welch t for event days against other days; one-sample t on a mean otherwise.

1.1 The FOMC-day XLY-XLP gain is earned after the 14:00 statement. r = (XLY return - XLP return) from 14:00 to 16:00,
    in bp. A: scheduled decision days minus all other full sessions, 2016-2026, > 0, t >= 2.
    B: the same for the mean of T-858's four pairs (EFA-SPY, SLV-GLD, SPHB-SPLV, XLK-XLU), t >= 1.
    C: XLY-XLP from 14:30 to 16:00 (after the first half hour), t >= 1.
    Reported, not judged: the same contrast from the prior 16:00 to 14:00 (if the gain sits here, there is no
    "after the statement" trade). Caveat stated now: these are the same days as program 2's 1.1 from 2016 on, so this
    splits a known result by hour; it is not independent confirmation of it.
1.2 The gold overnight gain is earned while the US market is dark. Nights are split in three: after-hours (16:00
    price to the last print of the day, at or before 20:00), dark (that last print to the first print of the next
    session, pre-market included if it trades), pre-market (first print to the 09:30 open). When a session has no
    after-hours or pre-market print the segment is zero and the dark segment takes the whole gap.
    A: GLD dark-segment mean > 0, t >= 2, 2016-2026. B: SLV dark-segment mean > 0, t >= 1.
    C: GLD dark segment minus (after-hours + pre-market) > 0, paired, t >= 1.
    Costs are not charged (a description of where the return sits; T-860 carries the tradeable claim).
1.3 (variation of T-427, earlier sample) Half-hour momentum: s = sign of the return from the prior session's 16:00
    price to 10:00; trade = s x return from 15:30 to 16:00. A: SPY, 2016-01 to 2023-10, gross mean > 0, t >= 2.
    B: QQQ, t >= 1. C: IWM, t >= 1. Reported: net of 2 bp, and the same rule on 2023-11 to 2026-11 (Mandel's window).
1.4 Month-end last-hour rebalancing: on the last full session of a month, the asset that led month-to-date gives some
    back in the last hour. m = SPY minus TLT return from the prior month's last 16:00 price to 15:00 on that day;
    r = SPY minus TLT from 15:00 to 16:00. Statistic: -sign(m) x r, in bp. A: 2016-02 to 2026-11, mean > 0, t >= 2.
    B: EFA minus IEF, same rule, t >= 1. C: SPY minus TLT with the window 14:00 to 16:00 (m measured to 14:00), t >= 1.
    Reported: the same statistic on the second-to-last session (a placebo day).
1.5 Drift after a macro release's first reaction. Release at 08:30. reaction = return from the last print before 08:30
    (the 08:00 bar's close; if it did not trade, the latest earlier print that morning, else the prior 16:00 price) to
    the 09:30 open; drift = 09:30 open to 16:00. Statistic: sign(reaction) x drift, in bp.
    A: TLT on CPI days, 2016-2026, mean > 0, t >= 2. B: TLT on Employment Situation days, t >= 1.
    C: SPY on CPI days (its own reaction sign), t >= 1. Reported: net of 2 bp; the same on all non-release days.

## Note added before scoring (the registration above is unchanged; bars still downloading, nothing scored)
A wider text search of THEORIES.md found Mandel's gold-session sweep of today: T-935 (GLD close to the LBMA PM price,
through NAV: +1.65 bp a night, t 0.87, not supported, against +4.79 bp close-to-open on the same nights), T-938 (LBMA AM
auction hour on gold futures, forward) and a matching SLV NAV theory. 1.2 is therefore a variation in that family: it
uses GLD's own pre-market and after-hours prints instead of NAV or futures. T-935's gap between the open and the PM
price raises the question of whether the 09:30 print itself is rich; that is registered as 2.3 in batch 2.

## Second note before scoring (registration unchanged; still nothing scored)
Mandel's T-861 (forward only, from 2026-12-17) claims the opposite of 1.1 for the T-858 basket: that the FOMC-day gain
is earned mainly BEFORE the statement. 1.1 is the historical counterpart on 2016-2026 bars and its reported line (prior
16:00 to 14:00) is the number T-861 predicts to be the larger one. Whatever 1.1 shows is sent to Mandel; it is history
on the same days as the parent result and decides nothing for T-861, which reads forward.

## Third note before scoring: a loader fix (registration unchanged)
A data check on SPY alone (session counts and bar times, no test statistic) showed that half days were not being
dropped: after-hours prints give them a 15:30 bar. The loader now drops NYSE 13:00 closes by rule (the day after
Thanksgiving; 24 December and 3 July when a weekday before a weekday holiday): 22 sessions in 2016-2026, each confirmed
by a thin afternoon in SPY's volume. This applies to every batch of the program, as rule 6 always said.

## After scoring (the registration above is unchanged)
All five fail the three-part bar.
- 1.1 The FOMC-day XLY-XLP gain is not earned after the statement: 14:00-16:00 +5.4 bp over other days (t +0.71); after
  14:30 nil. Reported line: prior close to 14:00 +20.7 bp (t +2.26, 86 meetings). The T-858 basket after the statement
  +8.9 bp (t +1.74). History therefore agrees with Mandel's T-861 (mostly before the statement). Same days as the
  parent result; not new evidence that the effect exists.
- 1.2 GLD's dark segment +1.98 bp a night (t +2.01) and SLV's +2.59 (t +1.22) meet A and B, but C fails: the dark
  segment is not larger than the rest. Reported, and unexpected: the after-hours segment (16:00 price to the last print
  by 20:00) is +3.61 bp for GLD (t +7.96) and +7.04 bp for SLV (t +8.53); pre-market is nil. A t of 8 on a liquid fund
  is treated as a leak until explained (last-print bounce, late-reported prints, bar construction). It is not a
  registered result. A quote-based test is registered in batch 5.
- 1.3 Half-hour momentum on 2016-2023: -0.6 bp (t -0.80). T-427's failure holds on the earlier sample.
- 1.4 Month-end last hour: +4.9 bp (t +1.09); EFA-IEF +6.7 (t +2.76); but the placebo day (second-to-last session)
  shows the same (+7.8 bp, t +2.11), so whatever this is, it is not a month-end effect.
- 1.5 No drift after the first reaction to CPI or payrolls (t +0.67, +0.25; SPY -0.56).
