# Program 4, batch 2 (written before batch 1 is scored and before any batch 2 score, 2026-12-21)

Registry check (same ledger and THEORIES.md): T-699 holds the last half hour in the sign of the prior close to 15:30 on
2023-11 to 2026-10 (not supported): 2.1 is its variation on the earlier sample. T-442 is the daily auction cycle (not
supported); program 1's 4.2/4.3 duplicated it. 2.2 looks inside the auction day, which neither did. T-935 found GLD's
night to the LBMA PM price much smaller than its night to the open: 2.3 tests the half hour in between directly.
T-333 (gap fade) and T-671 (abnormal volume, stock level) are the nearest to 2.4; neither conditions a gap on
pre-market volume. Nothing registered on the first hour predicting the rest of the day (T-427 and T-699 trade only
the last half hour).
Data: batch 1's bars, no new fetch. Auctions from Mandel's archive (treasury-auctions): nominal notes and bonds only
(no TIPS, no floating-rate notes), competitive close 13:00. Conventions: PROGRAM.md rule 6.

2.1 (variation of T-699, earlier sample) s = sign of the return from the prior 16:00 price to 15:30; trade =
    s x return from 15:30 to 16:00. A: SPY, 2016-01 to 2023-10, gross mean > 0, t >= 2. B: QQQ, t >= 1. C: IWM, t >= 1.
    Reported: net of 2 bp; 2023-11 to 2026-11. Family note: with 1.3 and 2.5 this is the third intraday-momentum test.
2.2 Supply is absorbed inside the auction day: TLT rises from 13:00 to 16:00 on days with a 10-, 20- or 30-year
    auction (original issues and reopenings; terms from 9-Year-8-Month up), against all other full sessions.
    A: TLT, 2016-2026, auction days minus other days > 0, t >= 2. B: IEF on 7- and 10-year auction days, t >= 1.
    C: the concession before the result: TLT from 09:30 to 13:00, auction days minus other days < 0, t <= -1.
    Reported: the first half hour after the result (13:00 to 13:30) alone.
2.3 GLD's opening print is rich: the return from the 09:30 open to 10:00 is negative. A: GLD, 2021-2026, mean < 0,
    t <= -2. B: GLD, 2016-2020, t <= -1. C: SLV, 2016-2026, t <= -1. Reported: SPY and TLT in the same half hour
    (placebos); GLD's night measured from the prior 16:00 price to 10:00 instead of to the open. Why it matters: the
    metals-overnight forward record (P2_forward) sells at the open; if the open print gives back in half an hour the
    gain may belong to whoever sells the opening auction, not to a holder of gold.
2.4 A gap on heavy pre-market volume continues; a gap on thin volume does not. g = 09:30 open over the prior 16:00
    price; v = the session's pre-market volume (bars before 09:30) ranked in its own trailing 250 sessions (high: top
    third, low: bottom third; the first 250 sessions are warm-up). Statistic: sign(g) x return from the 09:30 open to
    16:00. A: SPY, high minus low > 0, Welch t >= 2. B: IWM, t >= 1. C: TLT, t >= 1. Reported: each group's mean.
2.5 The first hour sets the day: sign(09:30 open to 10:30) x return from 10:30 to 15:30. A: SPY, 2016-2026, gross
    mean > 0, t >= 2. B: QQQ, t >= 1. C: TLT, t >= 1. Reported: net of 2 bp; GLD.

## After scoring (the registration above is unchanged)
One own-bar pass (2.2); it does not survive BH within the program.
- 2.1 Rest-of-day momentum, 2016-2023: SPY +1.4 bp (t +1.84), QQQ +2.0 (t +2.37), IWM +1.5 (t +1.88): just short on A.
  Net of 2 bp it is negative, and on 2023-11 to 2026-11 it reversed (-2.25 bp, t -2.88). Dead as a trade.
- 2.2 PASS on its own bar: on 10/20/30-year auction days TLT gains 6.4 bp more than on other days from 13:00 to 16:00
  (t +2.17, 338 auctions); IEF on 7/10-year days +2.4 bp (t +2.12); and TLT is 6.0 bp weaker from 09:30 to 13:00
  (t 2.16). p 0.015; not a BH survivor (10 tests then). Verdict: FORWARD (registered in ../forward/AUCTION.md).
- 2.3 GLD's open is not materially rich: 09:30 to 10:00 is -0.57 bp in 2021-2026 (t -0.76), -1.52 bp in 2016-2020
  (t -2.27), SLV -2.17 bp (t -2.14). GLD's night is +5.55 bp to the open and +4.54 bp to 10:00 (t +2.77): about four
  fifths of the gain is still there half an hour later. The metals-overnight record's open exit costs about 1 bp.
- 2.4 Pre-market volume does not sort gaps (SPY t -0.89; IWM the wrong way, t -1.73).
- 2.5 First hour does not set the day for SPY (t +0.92); QQQ +3.7 bp (t +2.27); TLT the other way.
