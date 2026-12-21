# Program 5 batch 5 (registered 2026-12-21, before any fetch): does the breakout survive a realistic fill?

The user asked to continue after batch 4, where the question left open was the fill. Batches 3-4 assumed a stop order
fills exactly at the range level. This batch reads one-minute bars and fills the order at prices a stop order could
actually get. It is the reopening test named in batch04.md. One page of timestamps was probed to size the pull; no
price was read.
Data: Alpaca one-minute SIP bars, regular session, 2016-01-04 to 2026-11-30, SLV and GLD (about 350 calls; announced
to Mandel; not committed). Full sessions and early closes as in rule 6, built from the minute bars: a session needs a
bar in 09:30-09:34 and one in 15:55-15:59.
Rule: range = highest high and lowest low of the minutes 09:30 to 09:59. From 10:00, the first minute whose high is
above the range high triggers a long, or whose low is below the range low triggers a short (if one minute does both,
the day is skipped and counted). Exit = close of the last minute bar of the session. First trigger only.
Fills:
- conservative: the worse of the range level and the trigger minute's CLOSE (for a long, the higher of the two).
- worst case: the trigger minute's HIGH for a long, LOW for a short.
Cost: 2 bp a round trip on top (1 bp a side for half the spread).
5.1 SLV. A: conservative fill, net of 2 bp, 2016-2026, mean > 0, t >= 2. B: worst-case fill, net of 2 bp, t >= 1.
    C: conservative fill, net, 2016-2020 only, t >= 1.
5.2 GLD, the same three parts.
Reported: the level-fill gross figure rebuilt from minute bars (to compare with batches 3-4), mean slippage of each
fill against the level in bp, longs and shorts apart, years one by one.
A fund that passes goes to a forward record under this exact rule with the conservative fill. A fund that fails stays
parked. Accounting as in batch 3.

## After scoring (2026-12-21)
Both fail, in the wrong direction. The breakout family stays parked and 4.1's pass is not recommended (note row
4.1-note in results.json; the original row is unchanged).
- 5.1 SLV: conservative fill net -4.31 bp a trade (t -2.12); worst-case fill -8.41 bp; 2016-2020 -4.40 bp.
- 5.2 GLD: conservative fill net -2.58 bp (t -2.48); worst-case -4.80 bp; 2016-2020 -1.43 bp.
Two things made the half-hour result look better than it is:
1. Slippage. A stop triggered in a minute fills, on average, 4.7 bp beyond the level on SLV and 2.4 bp on GLD at the
   minute's close (8.8 and 4.6 bp at the minute's extreme). That alone exceeds the gross gain.
2. Dropped whipsaw days. Batches 3-4 skipped days where one half-hour bar broke both sides (about 150 a fund). Those
   are the days a breakout trader loses on. With minute bars they are traded, and the gross gain at the level falls
   from +6.30 to +2.41 bp on SLV and from +4.09 to +1.79 bp on GLD (t 1.2 and 1.7).
Lesson for the method: a rule that skips ambiguous bars removes its own losing days. Coarse bars cannot test a stop
order; use bars fine enough to order the events, and fill at the next observable price, before calling a pass.
