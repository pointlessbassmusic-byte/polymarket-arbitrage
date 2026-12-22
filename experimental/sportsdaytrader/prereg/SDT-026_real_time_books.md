# SDT-026 Real-time books: do the tennis and table-tennis rules earn anything when price and score are both current?

Registered 2026-12-22, before the engine's first request. User request of the same day: explain the gap between
paper and real prices and close it. Paper only; no order route exists in this repo.

## Why a new engine
The older books (SDT-007, 017, 018) read a live score but a quote from a public cache kept for up to 30 s. After a
point the model moves and the old quote does not, so the difference reads as an edge. It is mostly delay.

## What I had seen when writing this
Trades since 08:39 UTC re-priced at the first book newer than the signal (`harness/gap_split.py`):
tennis $50 book, 64 trades: paper +32.37, entry gap -22.30, exit gap -28.72, real -18.66. Table tennis, 155 trades:
paper +11.11, entry -8.94, exit -11.50, real -9.33. Keeping only trades still 3c cheap on the fresh book: tennis
-0.3% a dollar (n 25, t -0.01), table tennis -8.5% (n 85, t -1.09). So I expect this engine to close the gap by
losing the false profit, not by gaining a real one.

## Data
The older recorders' tick files only say which matches are live. For each, `/book` is asked for again only after its
cached copy has expired, then the score is read again. Public reads, normal client name, cache rules respected.

## Rule
A copy is usable if it was at most 3 s old when read, the decision comes within 3 s of its content time, and it is
newer than the score's last update. The model anchor is set only on a usable copy.
- Tennis: entry, filters and exit of SDT-007 with amendments 1 to 3 ($5 a bet, no 3 s recheck).
- Table tennis: entry, filters and the three exits of SDT-018 ($0.50 a bet, without the two-tick rule).
- Fill: the displayed price of that copy, whole shares, never more than its displayed size. An exit larger than the
  size sells in part. Fixed stake, no bank limit. Fee 0.11 p (1-p).
- Settlement at the venue's final 1 or 0.

## Statistics
Return per dollar for each entry (parts combined), clustered by match. Family of 4, Holm: each sport with its own
exits, and each sport held to settlement from the same entries.
Pessimistic bound, reported beside each: an entry counts only if the next book copy still shows the price paid or
cheaper; exits use the next copy's price.

## Bars, each sport on its own
- Pass: 100 entries in 40 or more matches, mean > 0 with t >= 2 and Holm p < 0.05, positive in both date halves,
  and mean > 0 on the pessimistic bound. A table-tennis pass is still suspect (brief rule 9).
- Kill: mean <= 0 at 100 entries.
- Below those counts: INCONCLUSIVE.

## Known weaknesses
A match is seen about once every 30 s, so fewer signals are caught than with a private feed. Network and order delay
of a second or so is not modelled, nor any delay the venue puts on in-play orders. A new point can be played before
the score feed shows it. The anchor assumes the first usable quote was right.

## Prior
Tennis 0.05; table tennis 0.02.
