# Very wide books in small binary markets: does anyone earn the spread, and what does a wide quote say (web sweep, widebooks lane)

- **Authors / kind:** survey of market microstructure papers, prediction market papers, data cards and venue pages. Lead papers: Glosten and Milgrom (why spreads exist and when a market shuts); Barclay and Hendershott (thin hours); Bartlett and O'Hara (maker profit on Kalshi); Wyart et al. (spread against volatility); Whelan (Betfair makers).
- **Links:** https://www.edegan.com/pdfs/Glosten%20Milgrom%20(1985)%20-%20Bid%20Ask%20and%20Transaction%20Prices%20in%20a%20Specialist%20Market%20with%20Heterogeneously%20Informed%20Trades.pdf · https://faculty.haas.berkeley.edu/hender/After_Hours_Costs.pdf · https://conference.nber.org/conf_papers/f243677.pdf · https://arxiv.org/pdf/physics/0603084 · https://mpra.ub.uni-muenchen.de/126351/1/MPRA_paper_126351.pdf
- **Coverage confidence:** 0.88 (23 of 26 cited web sources opened in full; 1 at abstract level, 2 as search summaries).
- **Date researched:** 2026-12-27. **How much was read:** the papers were downloaded as full text. The abstracts and the passages used here were read, not cover to cover. Data cards and venue pages were read through a page-reading tool. Three pages refused and were left alone: the Copeland and Galai record, Kalshi's liquidity provider page, and the CFTC copies of two Polymarket US filings. Kyle 1985 was not opened. In the archive only book widths were counted. No outcome and no later price was read.
- **Selected because:** two results of the last day say the same thing. PS-016's bids in 19c books lost 6.36c a fill after a minute. T-1096's bids in wide tennis books lost 13c a match filled (table tennis: -1.4c, t -0.6, so no clear loss there).

## What it says

- **A spread is not a wage.** Glosten and Milgrom show that a positive spread is needed just to break even when some traders know more. With too many of them the spread gets so wide that the market shuts, and it stays shut until the news is out. They call this a market breakdown. A 19c book may be close to that.
- **In a binary market the spread cannot carry the risk.** Bartlett and O'Hara: a maker held to settlement needs a half-spread of at least the informed share times the distance to settlement. At 50c with 20% informed that is 10c a side. The Kalshi average is about 3c a side, enough for 6% informed. Kalshi makers do earn 1.91c a contract in single-name markets and 0.82c in broad ones. The money comes from people who overpay for YES, not from the spread.
- **Thin hours are wide because of information.** Barclay and Hendershott: after hours stocks trade less than a twentieth as often and spreads are three to four times wider. The authors put it down to adverse selection, with makers earning a normal profit. They also warn that a five-minute mark flatters the maker when prices keep drifting. Easley et al. find informed trades are less likely in busy stocks (abstract only).
- **But some width is only slow or idle quoting.** George, Kaul and Nimalendran put adverse selection at 8 to 13 percent of the quoted spread for small trades. Wyart et al. found a rent on the 2005 NYSE, where specialists faced little competition, and almost none on electronic markets. Large shows spreads also widen when patient traders do not yet know the order flow. So a wide spread is not proof of informed traders.
- **Wide can be a resting state.** Whelan's Betfair model has a thin-market equilibrium: few matches, so makers ask for more, so few matches. In his data pre-match makers earn about zero after commission on match odds, and about 2% on total goals. He also splits pre-match bets at the median spread (measured by traded volume): in the wide half both sides show bigger losses, makers too, most of all on longshots. That is the nearest thing in print to an answer to this lane's question, and it goes against the wide book.
- **Who keeps a wide spread is the fast one.** When US small stocks were forced to wider ticks, quoted spreads nearly doubled. Bartlett and McCrary find the gain decays within microseconds, so slower makers got little. Conrad and Wahal put the zero-profit point at 3 seconds for large stocks and 18 for small ones by 2015.
- **The first bid in an empty book has a winner's curse.** This is our reading of three papers. DeLise: fills come with adverse moves. Albers et al.: the easier the fill, the worse the result. Hollifield et al.: orders away from the quotes paid too little for the risk. No paper was found that measures the best bid in an empty binary book.
- **Theory of quoting.** Feil and Nendel: the best binary quotes are widest near 50c and widen again there just before settlement. Cetin and Lin: the spread grows with the perceived chance of an informed trader. Neither gives a number for a stale fair value.
- **No paper was found that reports maker results by spread width on Kalshi or Polymarket.** Whelan's Betfair split above is the only one found on any betting venue. One Kalshi study drops contracts with a final spread over 20c. So for these two venues the question looks open in print. Dubach gives widths only: about 400 bps near even and 1,818 bps under 10c.
- **How far does the price move while we wait.** Our arithmetic, for a driftless normal price at even odds: a 15-minute contract moves about 10c in its first minute (one standard deviation), a 5-minute one about 18c. PS-018 saw about 11c a minute. So in PS-016 the half-spread of 9.5c was worth about one minute's move, and the bids rested for two. That is the spread-to-move ratio. By this measure no spread in these books pays for a slow order. A 3c limit then works for another reason: a narrow book means live, competing quotes.
- **What PS-016 does and does not say.** Against the mid at placement all its orders made -1.68c (t -0.4), so the mid was fair on average. Filled orders ended 6.36c under the price paid. The book copies were 30 s apart, which makes fills look worse than they were.
- **A natural experiment is on disk.** In the archived 5-minute books, median width at second 30 was 1c for BTC, ETH and SOL, 2c for XRP, 9c for DOGE and BNB, and 16c for HYPE. All are same-payoff contracts with about the same variance at even odds. So the gap is not volatility. It is competition, hedging cost, or informed flow.
- **Wide books here are not dust.** The sizes at both best quotes were added to the archive on 2026-12-27 for T-1091. The verifier counted them at second 5 in books 5c or wider, reading no later price: of about 71,200 quotes, 99.2% show 200 contracts or more and only 44 show under 20. So the idea that a tiny quote makes the mid false has almost no cases in this data. Polymarket US history still has no size. US equity rules since 2010 ban the stub quote, one not meant to trade. No such public rule was found for these venues. Kalshi's paid liquidity providers do have a maximum spread, but it is confidential.

## Evidence quality

**Rating: mixed.** The theory is sound and several stock studies are peer reviewed. They disagree on how much of a wide spread is information. The step to short binary contracts is ours. The Kalshi and Betfair papers are recent working papers. Our own two results are small: 96 through fills in PS-016, and a clustered t of -3.84. T-1096 cannot see sellers who hit a bid without moving the ask.

## What Mandel adopts

- **pmus15-wide-book-kalshi-twin-tight-bid-paper:** bid in the wide US book only when Kalshi's tight twin says the bid is cheap. Paper, blocked on a paired record.
- **pmus15-wide-mid-vs-kalshi-twin-mid-by-width:** check that the tight twin knows more before trusting it. Shares the same record.
- **same-payoff-coins-extra-width-realized-spread:** HYPE against Bitcoin in the same window: is the extra width kept or handed back.
- **updown5-bid-result-by-width-at-placement:** the skip rule tested on old books, per order placed.
- **coin-bid-spread-cap-shadow-curve:** log the orders the 3c limit refuses. Without them the limit can never be judged.
- **bid-after-wide-book-narrows-vs-never-wide:** is it safe to wait for a wide book to close up and then bid.
- **racket-wide-us-book-tight-reference-bid-paper:** the tennis form of the first idea. Count first how often the other book is tight; low prior.

## What Mandel holds loosely or rejects

- Dropped on checking: tiny quotes in wide books (44 cases, see above).
- Dropped on checking: thin Kalshi coins against Bitcoin. The desk's own record (PS-029) shows HYPE, BNB and ZEC books at a median of 1c, mean 1.2c to 1.6c, in the first five minutes. There is no wide book to study, and an extra 1c a print cannot come from a spread that is not there. ADA had no windows.
- Dropped on checking: wide racket mids near even. At 30 minutes out, 709 of the 1,186 settled books 10c or wider are 30c or wider (tennis median 69c). Their mid is only the middle of an empty book. The 477 between 10c and 30c are too few to judge.
- Dropped on checking: pulling the bid when a tight book opens up. The record cannot say if the bids at our price were sold into or withdrawn, and the simple fill rule misses exactly the fills the pull is meant to avoid. T-1095 asks the same question with size.
- Held loosely: the 3c limit. It is sensible and untested. PS-016's median book was 19c wide and it reported no result by width.
- Held loosely: the reference inside the wide book. The mechanism is the one that worked for Fed buckets, but the same fast traders watch both venues.
- Rejected: bidding on both sides of a wide book set from its own mid. T-1096 did that.
- Rejected: reading the +19c on PS-016's untouched bids as money missed. Those are the orders nobody would sell to.
- Rejected: a limit scaled to volatility as a live rule now. In the first minutes any realistic ratio says do not rest at all.
- Rejected: taking the ask in a wide book. The cost is half the width plus the fee.
- Not proposed: quoting for liquidity rewards, and more tests of size imbalance in tight books. Earlier lanes hold them.

## Design implications

**1. How to tell payment from warning.** Three splits: age of the book (does it close up by itself), time left, and whether a second venue is tight. Payment means the extra width survives a 60-second mark in the same-payoff comparison and is not taken back at settlement. The second part matters: the mid of an idle wide book may not move even when the maker has been picked off, so its own mark flatters him. Warning means either mark takes it back.

**2. The number that matters is the break-even noise share.** If a good fill earns g and a bad fill loses b, the share of harmless sellers must be above b / (g + b). In a wide book g is large, so the share needed looks small. The trap is that harmless flow is what wide books lack. Report prints a window beside every result.

**3. What would justify another limit than 3c.** Log every refused order on paper, by width. With PS-016's noise, 12.6c a fill or about 16.3c after clustering, a 3c gap needs about 390 to 660 fills in each group for 80% power at t 2.5. A 5c gap needs about 140 to 240, a 6c gap about 100 to 165. A new cut is named on the first half and judged on the second. The first question is simpler: do the refused orders lose money on their own, per order placed. If they do, the limit earns its place whatever the narrow books do. Until then 3c stays. Loosening it needs the same proof and the user's decision.

**4. Judge per order placed.** Strict fills start as losses, so any skip or cancel looks good per fill. Use orders placed and a random-cancel control. The bound that fills every order contains the half-spread, so it favours wide books by construction: subtract the half-spread or do not judge on it. Counting public prints against the size ahead (T-1093's method) is better than either bound. A comparison group must be defined by what was known when the order went in: "never wide" may only mean "not wide so far".

**5. Do not touch the registered paper file.** Its text is fixed by hash. The refused orders go in a separate log and never count toward T-1068 or T-1069.

**6. One family.** The width tests on the 5-minute books share one Holm correction. The split at 2026-05-04 already fixed for that bundle stays.

**7. Limits on live use.** A result here may only skip, cancel or shrink a live order. The international book is a read-only reference. The two reference-price ideas are paper only.

## Sources used

- Bartlett and O'Hara: 41.6 million Kalshi trades. Break-even half-spread is the informed share times the distance to settlement; at 50c with 20% informed that is 10c, against about 3c observed. Makers earn 1.91c (single-name) and 0.82c (broad) a contract from YES overbetting, not from the spread https://conference.nber.org/conf_papers/f243677.pdf (full)
- Glosten and Milgrom 1985: a positive spread at zero expected profit; with many or well-informed insiders the spread gets so wide that the market shuts and stays shut until the information is out https://www.edegan.com/pdfs/Glosten%20Milgrom%20(1985)%20-%20Bid%20Ask%20and%20Transaction%20Prices%20in%20a%20Specialist%20Market%20with%20Heterogeneously%20Informed%20Trades.pdf (full)
- Barclay and Hendershott 2004: after hours, trading is under 1/20 as busy and spreads are three to four times wider; the authors attribute this to adverse selection, not dealer profit; 5-minute realized spreads overstate the profit in thin hours https://faculty.haas.berkeley.edu/hender/After_Hours_Costs.pdf (full)
- Wyart et al.: on electronic markets the spread is set by the impact of trades and by volatility per trade (R2 above 0.9), leaving makers marginal; on the 2005 NYSE, with specialists, spreads were wider than that, a rent https://arxiv.org/pdf/physics/0603084 (full)
- Large 2004: spreads also widen when patient traders do not know the order flow yet, so a wide spread is not by itself proof of informed trading https://www.nuff.ox.ac.uk/economics/papers/2004/W5/JLargeLimitOBFeb404.pdf (full)
- Malinova and Park 2009, theory: better informed traders trade first, which gives spreads that fall over the session https://www.economics.utoronto.ca/public/workingPapers/tecipa-365.pdf (full)
- Conrad and Wahal: maker profit after a trade decays to zero in 3 seconds (large stocks) and 18 seconds (small stocks) by 2015, from 96 and 128 seconds in 2000 https://conference.nber.org/conf_papers/f90128/f90128.pdf (full)
- Bartlett and McCrary on the tick size pilot: forced wider quotes in small stocks nearly doubled the quoted spread, but realized spreads decay within microseconds, so slower makers got little of it https://eml.berkeley.edu/~jmccrary/FINAL_SSRN.pdf (full)
- George, Kaul and Nimalendran: adverse selection is only 8 to 13 percent of the quoted spread for small trades; order processing is most of it. Evidence against reading every wide spread as a warning https://www.acsu.buffalo.edu/~keechung/MGF743/Readings/Estimation%20of%20the%20bid-ask%20spread%20and%20its%20component.pdf (full)
- Hollifield, Miller and Sandas: limit orders trade price against fill chance and picking-off risk; orders away from the quotes paid too little to justify themselves on the Stockholm exchange https://www.cis.upenn.edu/~mkearns/finread/hollifield-liquid2.pdf (full)
- DeLise: limit order fills coincide with adverse moves (theory and 10-year Treasury futures simulation) https://arxiv.org/pdf/2407.16527 (full)
- Albers et al.: live maker orders on a Bitcoin perpetual; the easier the fill, the worse the result after it https://arxiv.org/pdf/2502.18625 (full)
- Whelan on Betfair: a thin market can sit in an equilibrium of wide spreads and low match rates; pre-match makers earn about zero after commission in the match-odds bets, and takers lose; in the wide-spread half losses are bigger for both https://mpra.ub.uni-muenchen.de/126351/1/MPRA_paper_126351.pdf (full)
- Burgi, Deng and Whelan on Kalshi: the spread comes from people posting the price they would like; the study drops contracts whose final spread is over 20c https://mpra.ub.uni-muenchen.de/126350/1/MPRA_paper_126350.pdf (full)
- Dubach on Polymarket books: median quoted spread about 400 bps near 50c and 1,818 bps under 10c; trade direction from the public feed is right only about 59% of the time https://arxiv.org/pdf/2604.24366 (full)
- Xi, Moallemi, Pai and Wang: in a binary market the squared half-spread times trading activity scales the variance from informed trades; spread alone is a weak, non-monotone predictor of next-hour volatility https://arxiv.org/pdf/2607.08199 (full)
- Feil and Nendel, theory: optimal binary quotes are widest near 50c and, close to settlement, widen again there https://arxiv.org/pdf/2607.17991 (full)
- Cetin and Lin, theory: the spread rises with the perceived chance that an informed trader is present; not knowing whether one is present lowers it against knowing https://arxiv.org/pdf/2607.04221 (full)
- Young: Polymarket BTC 15-minute books are 1c wide at the median, 2c at the 95th percentile; quotes answer a large Binance move after a median 347 ms https://arxiv.org/html/2607.26245v1 (full)
- Data card: one-second best bid and ask, sizes at both, bid depth within 5c, seven coins, 24 March (BTC) or 5 April to 18 May 2026, CC0; no trades https://huggingface.co/datasets/kachoio/polymarket-5-minute-crypto-up-down-markets (full)
- Polymarket US fees: API takers 0.0695 x p x (1 - p), 70% rebated to 31 December 2026; no maker rebate under $10M a month https://docs.polymarket.us/fees.md (full)
- SEC 2010: a stub quote is priced so far from the market that it is not meant to trade; US equity makers must quote within set bands of the national best quotes https://www.sec.gov/news/press/2010/2010-216.htm (full)
- Easley, Kiefer, O'Hara and Paperman 1996: the chance that a trade is informed is lower in high-volume stocks, and it matters for spreads https://ideas.repec.org/a/bla/jfinan/v51y1996i4p1405-36.html (abstract)
- Copeland and Galai 1983: a quote is a free put and call given to informed traders; the spread rises with price level and variance and falls with activity, depth and competition. Page refused (403); search summary only https://cris.huji.ac.il/en/publications/information-effects-on-the-bidask-spread/ (snippet)
- Kalshi designated liquidity provider filing: two-sided quotes within a maximum spread and minimum size, with ranges in a confidential appendix. Known from a search summary; the file was not requested after another CFTC filing refused https://www.cftc.gov/filings/orgrules/rules10182634499.pdf (snippet)
- Data card: raw book and trade frames for seven coins from 2026-08-21, gated. https://huggingface.co/datasets/polydata5/polymarket-updown-5m-ws (full)
- Repository records read: PS-014, PS-016, PS-018, PS-022 to PS-024, PS-029, PS-031 to PS-037, T-1096 and its harness, T-902, T-851, T-882, T-1011, T-1068, T-1069, the maker test page, Result 15, and the restingside, followmaker, prematchrest and streakbooks files (the last two in part).
