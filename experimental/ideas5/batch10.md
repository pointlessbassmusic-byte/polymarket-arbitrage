# Program 5 batch 10 (registered 2026-12-22, before scoring): event calendar scan with a split sample

Why: the ideas that have lasted are scheduled-event effects (Fed days, long-bond auctions). The user asked for more
frequent trades; more event types on the same template is the direct way. A scan is a search, so it is run as a
split sample with every step fixed here and no judgement in between. Data: the 30-minute bars on disk; calendars from
Mandel's archive (FOMC, CPI, jobs, GDP, Treasury auctions) and from rules (expiry dates, holidays).

Events (sessions between 2016-01-04 and 2026-11-30):
 E1 monthly option expiry (third Friday; the Thursday if that Friday is a holiday)
 E2 the Monday of expiry week (first session of that week)
 E3 VIX expiry (the Wednesday 30 days before the third Friday of the following month)
 E4 the session before an FOMC decision day   E5 the session after it
 E6 CPI day   E7 jobs-report day   E8 GDP release day (first estimate or any, as archived, >= 20 days apart)
 E9 the session before a market holiday   E10 the session after one
 E11 10/20/30-year auction days (for series other than TLT, which program 4 covered)
Series: SPY; TLT; GLD; XLY minus XLP; IWM minus SPY.   Windows: night (prior 16:00 to 09:30 open); day (09:30 to 16:00).
That is 11 x 5 x 2 = 110 cells, less E11 x TLT = 108.

Step 1 (discovery, 2016-2020 only): Welch t of event sessions against all other sessions, per cell. A cell is a
candidate if |t| >= 2. Expected by chance: about 5.
Step 2 (confirmation, 2021-2026): the candidate's sign must repeat with one-sided Welch t >= 2. This is part A and
gives the p-value. Part B is the discovery t itself (>= 2 by construction; recorded).
Step 3 (partner, 2016-2026, same sign, t >= 1) is part C. Partners: SPY -> QQQ; TLT -> IEF; GLD -> SLV;
XLY-XLP -> SPHB-SPLV; IWM-SPY -> XLK-XLU.
Every candidate from step 1 is recorded as a test (id 10.n in the order event, series, window), pass or fail. Cells
that are not candidates are counted, not recorded. BH within program 5 uses the confirmation p-values; the write-up
states the 108 cells scanned so the search is visible.
Costs: reported net of the cost map (auction fills, half the spread a side: SPY 0.3, TLT 1.1, GLD 0.9, pairs 2 to 3 bp
a round trip) beside each confirmed cell; the bar is on the gross event-minus-other difference.
A confirmed cell goes to Mandel's intake as a candidate for a forward record; none is traded on this evidence.
