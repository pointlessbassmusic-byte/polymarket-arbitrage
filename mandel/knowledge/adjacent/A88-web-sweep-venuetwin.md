# The same coin streak bet on two venues: why one record is up and the other down (web sweep, venuetwin lane)

- **Authors / kind:** Choe and Ramdas; Waudby-Smith and Ramdas; Howard and co-authors; van Kervel; Degryse, De Winne, Gresse and Payne; Battalio; Albers and co-authors; Wu and co-authors; Gebele and Matthes; venue pages; and a count made in this lane from the desk's own committed reports.
- **Links:** https://arxiv.org/pdf/2110.00115 · https://arxiv.org/pdf/2010.09686.pdf · https://www.esma.europa.eu/sites/default/files/library/esma_wp_4_2020_hft_and_ghost_liquidity.pdf · https://pages.stern.nyu.edu/~jh4/SternMicroMtg/Old/SternMicroMtg2012/Accepted/WhatYouSee71.pdf · https://engineeringblog.yelp.com/2021/07/analyzing-experiments-with-changing-cohort-allocations.html · https://docs.polymarket.us/faqs/crypto-faqs.md
- **Coverage confidence:** 0.61 (14 of 23 cited sources opened in full; 3 as abstracts, 3 as search snippets, 3 not opened). For long papers "in full" means the whole text was fetched and the parts named below were read. Two long web papers were read only in their first 100,000 characters.
- **Date researched:** 2027-01-02. **How much was read:** venue pages complete, papers in part. No registered test was run. The counts below were read from the reports and are seen data.
- **Selected because:** the streak bets on bitcoin, ether and solana show 235 of 429 won on Kalshi and 129 of 272 on Polymarket US, and nobody had shown why.

## What it says

**The gap is a calendar gap.** The Kalshi count starts on 2026-12-23. The report of 2026-12-27 11:51 UTC shows Kalshi at 131 of 208 and the Polymarket US copy with no settled streak bet yet. Subtracting gives the record on the same dates.

| Block | Kalshi | Polymarket US |
|---|---|---|
| 12-23 to 12-27 11:51 UTC | 131 of 208 (63.0%) | none |
| 12-27 11:51 UTC to 01-02 00:46 UTC | 104 of 221 (47.1%) | 129 of 272 (47.4%) |
| Whole record | 235 of 429 (54.8%) | 129 of 272 (47.4%) |

On the same dates the two copies differ by 0.4 of a point, and Polymarket US is the higher one. (Checked again from the reports. The second row is not perfectly matched. Kalshi booked no new streak result after the report of 2027-01-01 11:15 UTC, when its orders were being refused for lack of cash. Up to that report the counts are 104 of 221, or 47.1%, and 118 of 243, or 48.6%. The last 29 Polymarket US bets, 11 won, have no Kalshi side.) The venue comparison has little left to explain. What needs explaining is the fall from 63% to 47% on Kalshi alone.

**This is a known trap.** It is a form of Simpson's paradox. A Yelp note shows a test with no true effect that looks like 0.277 against 0.201, only because one group saw more of the better season. Wu and co-authors (KDD 2022) say that ignoring time effects can make a comparison invalid. The cure is to compare inside each period.

**The first block may be luck.** All Kalshi streak bets, with those before the fresh start, give 253 of 469. That is 18 of 40, then 131 of 208, then 104 of 221. In a made-up simulation with a steady 53.9% and linked coins, the best stretch of 208 bets reached 131 wins in 11% of books. This is a scan statistic: the stretch was picked by where the count restarted. So the good days are uncommon but not proof of a better period.

**How likely was the gap?** A plain two-sample test gives a z of 1.9, which treats all 701 bets as separate. A simulation that follows the seen overlap gives a spread of 2.9 points, not 3.9, and a gap of 7.4 points in about 1% of replays. Shared windows cancel. So the overlap makes a gap this size rarer under equal copies, and the whole of it sits in the block that is not shared. These figures rest on a rebuilt and incomplete overlap.

**Settlement cannot be the cause.** Polymarket US says its 15-minute bitcoin market is a simple mean of the 60 index values in the minute before each end, last instant left out, ties to Up. Its trimmed mean is for one-touch markets only. Kalshi's help page describes the same comparison of two one-minute averages. In-house, 24 of 24 bitcoin windows settled on the same number. For a random walk, moving the average by one second would flip about 0.2% of windows, which is less than one bet in 272. The Polymarket page covers bitcoin only. The in-house match did not cover ether or solana.

**Fills do differ.** Each report lists the last 25 orders of each bot. Joining 203 reports rebuilds 125 Kalshi and 204 Polymarket US streak fills since 12-27, out of 221 and 274 or so. This is a partial matched-pair ledger.

| Kalshi order | Polymarket US order | Coin windows seen |
|---|---|---|
| filled | filled | 95 |
| not listed in any report | filled | 75 |
| filled | rested, not filled | 20 |
| rested, not filled | filled | 11 |
| refused for crossing | filled | 13 |
| refused for funds | filled | 10 |
| filled | refused | 8 |

"Not listed" mostly means the line was lost between reports, because the Kalshi bot trades more markets. Outcomes by cell were not looked at. In the 95 pairs the side always agreed. Kalshi's price was 1.2c higher on average and 1c at the median, and its order came a median 6 seconds later.

**Is a fill on one venue only a bad sign?** The stock papers point the other way. Battalio's testimony gives the argument. If the price falls, equal bids on all venues fill and all lose. If it rises, the venue that takers prefer fills and the other is left behind. So a fill on both is the worse sign. The venue takers visit last keeps the losers and misses the winners. Van Kervel's 2012 draft finds that trades on active venues are followed by cancels of more than 53% of the trade size on rival venues within a second. Degryse and co-authors call these copies ghost liquidity: about 19 shares are cancelled elsewhere for every 100 filled. Duplicate orders left standing face higher adverse selection in his model. Albers and co-authors see the same on one venue: orders whose next five seconds are bad are very likely to fill.

**How long until a gap means something?** The arithmetic is for 80% power at the usual 5% level.

| Question | Needed |
|---|---|
| Win share, gap of 7.4 points, separate windows | about 730 bets on each side |
| Win share, gap of 2 points | 9,800 bets on each side |
| 60-second mark, gap of 2c between two sets of windows | about 280 windows in each set |
| Price paid on the same window, gap of 1c | about 120 pairs |

The last two use spreads printed or rebuilt from the reports (8.4c a window for Kalshi marks, 3.9c for the price difference). Where both copies filled, the win share says nothing at all, since both win or both lose. Only the price paid can differ. Discordant pairs, in the sense of McNemar, can arise here only through fills.

**Looking every day is allowed if the rule is built for it.** Waudby-Smith and Ramdas give sequences for bounded values that hold at every look and need only a constant mean given the past. Choe and Ramdas do the same for the difference of two score streams. In their baseball example the verdict took about 10,000 of 25,165 games to settle. A preprint finds that continuous looking costs 1.84 to 2.32 times the fixed sample.

## Evidence quality

**Rating: mixed.** The date split is exact arithmetic on the desk's own counts, and it was made once. The sequential methods are proven. The fill argument comes from stock markets of 2014 and earlier, and no source tests it on prediction markets. The simulations here use made-up windows. The matched rows are incomplete.

## What Mandel adopts

- `twin-coin-copies-same-dates-no-gap-forward`: count both copies from one start second, and only in windows where both had cash to trade. Old rows are seen and stay out.
- `streak-turn-share-before-after-polymarket-start`: runs now. Did the whole market turn less after 12-27, or only our fills?
- `two-copy-skip-shrink-stop-confidence-sequence`: the one stopping rule, checked on harder made-up replays first. Runs now.
- `both-filled-kalshi-copy-pays-more-forward`: the matched ledger, printed by the desk. Price paid is the sharpest comparison.
- `cancel-twin-bid-after-first-venue-fill`: a shadow rule that can only cancel.

Dropped on checking:

- Marks of both-filled against one-only windows. The cell is known only after the price has moved, so the gap is partly built in. The cancel test asks the same thing in the right time order.
- The best stretch of 208 bets, and the spread of a staggered gap. Both answers were already seen in this lane's own simulation, and neither changes a bet.
- The flip share of other averaging rules. T-979 and the 24 of 24 match already answer it.
- Refused for cash against refused for crossing. The cash refusals come in one block of dates, which is the very trap this note is about, and T-1227 covers crossing.

## What Mandel holds loosely or rejects

- Rejected: "Kalshi works and Polymarket US does not". On the same dates they match.
- Rejected: stopping the Polymarket US copy because its whole record is lower. That would punish a later start.
- Rejected: reading the match as comfort. At 47% won for about 50c paid, both copies have lost since 12-27. T-967 already failed on its own read.
- Rejected: moving money from one copy to the other.
- Not proposed: counting how often the venues settle apart. An earlier sweep dropped it as answered.
- Held loosely: the 1.2c dearer Kalshi price. It was seen before any rule was fixed.
- Held loosely: that both-filled is the bad cell. Battalio argues about venues with high and low fees, not about a cell of our own fills. On these books the order times and queues differ, and either sign is possible.

## Design implications

**The matched ledger.** One row per coin and window open, printed by the live desk from its own two stores. No bet changes.

- Key: coin, window open, side, streak length. The twin order on the other venue sits in the same row.
- For each venue: state (filled, rested and not filled, refused for crossing, refused for funds, other refusal, not tried), send time, answer time, first fill time, limit, average fill price, size, queue ahead.
- For both: Kalshi mid and Polymarket US mid at each send time and 60 seconds after each fill, and the settled side.
- Print: counts by cell, price difference on both-filled, mean mark by cell, each with an error clustered by window.
- Refusals for funds need their own column. They remove windows from the Kalshi record for a reason that has nothing to do with the market.

**The stopping rule, fixed in advance.** The unit is one copy's mean 60-second mark in one window.

1. Start both copies at the same second, on the day of registration.
2. A copy stops when the upper end of its own 98.75% one-sided sequence is below zero.
3. If the 97.5% sequence of the matched difference excludes zero, the weaker copy goes to half size.
4. Nothing is ever raised, and freed money is not moved.
5. A stop is final until a new registration. The dollar stops stay in force.

At a true loss of 2c a window, a fixed test needs about 140 windows and continuous looking about twice that. The Polymarket US copy had 164 streak windows in five and a half days, so that is roughly nine to ten days. A check with made-up bets of fixed mean and fat tails agrees: a copy losing 2c a window was stopped within 400 windows in 97% of replays at a spread of 8.4c and in 84% at 10.6c, and at 1c only in 36% and 21%. Harmless copies were stopped in about 1%.

Every report line that compares two venues should carry the same start date, or say that it does not.

## Sources used

- Opened in full, parts read: Choe and Ramdas (setup, Theorem 2, Corollary 1, figure 1); Waudby-Smith and Ramdas (abstract, setup); ESMA Working Paper 4/2020 (abstract, results); van Kervel 2012 (abstract, introduction, model); Battalio 2014 testimony (section on limit orders); Albers and co-authors (first 100,000 characters); paired evaluation preprint 2605.30315 (first 100,000 characters); Wu and co-authors KDD 2022 (abstract, introduction); Gebele and Matthes 2026 (abstract, overlap and price gap sections).
- Opened in full, whole page: Yelp engineering note; Polymarket US crypto FAQ; Polymarket US crypto schema; Polymarket US error handling (names no code for a crossing refusal); Kalshi crypto help page.
- Abstract only: Howard and co-authors (https://arxiv.org/abs/1810.08240); van Kervel 2015 (https://ideas.repec.org/a/oup/rfinst/v28y2015i7p2094-2127..html); PACE preprint (https://arxiv.org/abs/2606.08106).
- Search snippet only: Battalio, Corwin and Jennings 2016; Foucault and Menkveld 2008; Bartlett and O'Hara 2026.
- Not opened: a later paper on duplicated and cancelled liquidity in Management Science (the repository refused); van Kervel's thesis copy (refused); Battalio's 2017 seminar paper (gone).
- The venue index seconds of May and June 2026 were not found in the archive index. The stored index boundaries cover September to December 2026.
- In-house: T-967, T-978, T-979, T-983, T-995, T-1031, T-1032, T-1033, T-1046, T-1115, T-1129, T-1135, T-1202, T-1204, T-1205, T-1227, the PS-031 verdict, and the report history on the telemetry branch.
