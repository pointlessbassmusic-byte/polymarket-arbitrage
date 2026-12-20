# Is the ETF overnight premium a volatility or retail effect rather than an asset-class one? (web sweep, overnightvol)

- **Authors / kind:** literature and data-source survey around T-891 (gold miners beta-adjusted overnight minus an XLE+XLU+XLB placebo, supported 2026-12-19) and T-549 (QQQ/IWM overnight, supported). Lead sources: Lou, Polk and Skouras, "A tug of war: Overnight versus intraday expected returns" (JFE 2019); Liu, Zhang and Zhang, "A hidden cost of ETF investing: Retail demand shocks and limits to arbitrage" (JBF, in press 2026); Hendershott, Livdan and Rosch, "Asset pricing: A tale of night and day" (JFE 2020); Berkman, Koch, Tuttle and Zhang, "Paying attention" (JFQA 2012); Aboody, Even-Tov, Lehavy and Trueman (JFQA 2018); Bogousslavsky (JFE 2021) and Barardehi-Bogousslavsky-Muravyev (slides); Akbas, Boehmer, Jiang and Koch (JFE 2022); Muravyev and Ni (JFE 2020); Bondarenko and Muravyev (JFQA 2023); Eaton, Shkilko and Werner, "Nocturnal Trading" (AEA 2026 paper); Wang (JFQA 2026). Venue and data facts: Alpaca market data, FINRA daily short sale volume files, Blue Ocean ATS news. Plus a volatility-only look at Mandel's archive.
- **Links:** https://personal.lse.ac.uk/polk/research/TugOfWar.pdf · https://openresearch-repository.anu.edu.au/entities/publication/de73fe82-1ae3-48b4-b98f-8cfaf5107c6b · https://ideas.repec.org/a/eee/jfinec/v138y2020i3p635-662.html · https://ideas.repec.org/a/cup/jfinqa/v47y2012i04p715-741_00.html · https://anderson-review.ucla.edu/wp-content/uploads/2021/03/Aboody-et-al_overnight_returns_and_firmspecific_investor_sentiment_JFQA2018.pdf · https://www.aeaweb.org/conference/2026/program/paper/kRz7yE6Q · https://docs.alpaca.markets/docs/about-market-data-api · https://www.finra.org/finra-data/browse-catalog/short-sale-volume-data/daily-short-sale-volume-files
- **Coverage confidence:** 0.36 (8 of 22 cited sources opened in full: Lou-Polk-Skouras, Aboody et al., Eaton-Shkilko-Werner, the Barardehi-Bogousslavsky-Muravyev slide deck, two Alpaca documentation pages and two FINRA pages. 7 at abstract level, 4 from search snippets, 3 not opened.)
- **Date researched:** 2026-12-20. **How much was read:** the full text of Lou-Polk-Skouras (Tables 2 and the open-price footnote read closely); the Aboody et al. article text; the Eaton-Shkilko-Werner paper (abstract, introduction, sample and price-discovery sections); the BBM slides; abstracts of Liu-Zhang-Zhang, Hendershott-Livdan-Rosch, Berkman et al., Muravyev-Ni, Bondarenko-Muravyev and Zhao (arXiv); the first 42% of Wang (JFQA 2026). Not opened: the Berkman et al. working paper on the KU repository (403), the ETF Stream article on Liu-Zhang-Zhang (403), the ANU research portal page (403). The Liu-Zhang-Zhang numbers (4.2 bp a day, 0.93% a month, 0.30% a month in the low-demand low-constraint portfolio, Dec 2006 to Dec 2021) are from search snippets of that trade-press article only.
- **Selected because:** T-891 passed, but its own record says to hold it loosely. Its placebo is about half as volatile as the miners, and its opens are Yahoo first trades. The literature says overnight returns rise with idiosyncratic volatility, with retail attention and with hard-to-value names. If that is the whole story, T-891 is a volatility or retail effect wearing a metals label. This lane designs the tests that decide it.

## What it says

- **Tug of war (Lou-Polk-Skouras, full).** CRSP-Compustat US stocks, 1993-2013, opens from TAQ's first 09:30-10:00 trades. The value-weight CRSP index earns 0.55% a month overnight (t 3.62) and 0.38% intraday (t 1.87). The low-minus-high idiosyncratic volatility decile (IVOL) earns -1.46% a month overnight (t -5.23) and +2.48% intraday (t 6.21). So high-IVOL stocks earn much more overnight than low-IVOL stocks. Low-minus-high beta earns -0.49% overnight (t -2.17) and +0.70% intraday (t 2.40). Low-minus-high turnover is -0.29% overnight (t -1.98). Momentum is entirely overnight (0.98%, t 3.84). A footnote says the results hold with the CRSP open, the TAQ first trade and the quote midpoint at the open. The midpoint numbers are "available upon request", not printed.
- **Night-time beta pricing (Hendershott-Livdan-Rosch, abstract).** Returns rise with beta overnight and fall with beta during the day. This holds for beta-sorted portfolios, single stocks, US and international samples, and industry portfolios. Treasury futures returns also differ between night and day. No numbers were visible.
- **ETF overnight premium (Liu-Zhang-Zhang, abstract plus snippets).** Close-to-close mid-quote returns split into a significantly positive overnight part and a negative intraday part. It holds across asset classes and time zones. The authors blame retail demand shocks and limited arbitrage, not risk, macro news or information asymmetry. Snippet numbers: 4.2 bp a day across US ETFs; the low-retail-demand, low-arbitrage-constraint portfolio shows only 0.30% a month. Mid-quotes matter: they remove the bid-ask bounce from a first-trade open.
- **Retail buying at the open (Berkman et al., abstract).** Overnight gains reverse during the day. The driver is an opening price that is high relative to intraday prices. It is concentrated in stocks that recently drew retail attention, is stronger in hard-to-value and costly-to-arbitrage stocks, and is larger when retail sentiment is high. The implicit cost often exceeds the effective half spread.
- **Overnight persistence and sentiment (Aboody et al., full).** July 1992 to Dec 2013. The top-minus-bottom decile of week-w overnight return earns 1.76 points more overnight in week w+1. The persistence is stronger for the most volatile, smallest, youngest and least profitable quartiles, by 0.69 to 1.6 points. It is 2.36 points for the lowest institutional ownership quartile against 1.07 for the highest. High-December-overnight stocks underperform by 7.4 points over the next year.
- **End-of-day arbitrage exit (Bogousslavsky, JFE 2021, snippet).** Margin is higher overnight and lending fees are charged on overnight positions, so arbitrageurs cut mispriced positions before the close. A mispricing factor earns positive returns during the day and does badly at the end of the day, more so in the second half of 1985-2015.
- **Quote-based opens (BBM slides, full).** Barardehi, Bogousslavsky and Muravyev use CRSP opens, plus ISSM/TAQ quote midpoints 15 minutes after the open (09:45) for 1985-2015 as a robustness check. That is the academic precedent for a quote-based open.
- **Overnight momentum tug of war (Akbas et al., snippet).** Stocks with frequent positive overnight returns followed by daytime reversals earn higher future returns. A Chinese replication finds no such prediction. Mandel already failed this rule on the S&P 500 (T-661).
- **Option prices and the night (Muravyev-Ni, abstract).** Delta-hedged S&P 500 index option returns average about -0.7% a day. Close-to-open averages about -1% a day and open-to-close about +0.3%. Their reading: option prices ignore that stock volatility is much higher intraday than overnight.
- **Futures clock (Bondarenko-Muravyev, abstract).** In E-mini futures nearly all of the average market return comes in four hours around the European open, Sharpe 1.6. VIX futures rise overnight and fall around the European open.
- **Nocturnal trading (Eaton-Shkilko-Werner, full).** Trading 20:00-04:00 ET grew from near nothing in late 2022. It is mostly retail, about 80% from Asia-Pacific, and almost all on Blue Ocean (BOATS) in Jan-May 2024. Top names include 3x leveraged ETFs such as SOXL, TQQQ and SQQQ. Nocturnal price discovery is about 24% for macro ETFs. Korean brokerages, a large source of BOATS volume, left after a service interruption in Q3 2024 and did not return until November 2025. News snippets date the interruption to 5 August 2024, when BOATS cancelled trades between 01:45 and 03:06 ET.
- **Cross-firm tug of war (Wang, JFQA 2026, first 42% read).** July 1992 to Dec 2021. Peer overnight returns predict focal overnight returns (+1.40% a month) that fully reverse intraday (-1.43%). Peer overnight returns predict retail attention and retail net buying.

### Mandel's archive, volatility only (computed in this run)

- Overnight log-return SD, 2010-2017, from Yahoo opens: GDX 130 bp, GDXJ 156, SIL 139. The T-891 placebo: XLE 81, XLU 40, XLB 72. The placebo is roughly half as volatile overnight.
- Archived non-metal funds nearer the miners: USO 123, EEM 100, SPHB 94. TQQQ 189 and SQQQ 193 are leveraged. CPER 247 looks like a thin-fund open problem.
- ^GSPC overnight SD is 15 bp against SPY's 58 bp. Yahoo's index open is close to stale. Index series must never be used for overnight returns.
- No post-2018 overnight MEANS were computed in this run, so the tests below stay blind.

## Evidence quality

**Rating: mixed.** The volatility and beta links are rigorous for single stocks (Lou-Polk-Skouras read in full, HLR in the JFE), but all of that is pre-2014 and on stocks, not ETFs. The ETF-level retail claim is a 2026 journal paper read only at abstract level, with its numbers from trade press snippets. No source tests whether the ETF overnight premium scales with ETF volatility, or whether a metals fund beats a volatility-matched non-metal fund. The quote-midpoint robustness in Lou-Polk-Skouras is asserted, not shown. The Korean outage is a real event, but its exact return date is only "November 2025".

## What Mandel adopts

- **miners-overnight-vol-matched-placebo:** the decisive retest of T-891. Same statistic, but the placebo is three non-metal sector or thematic ETFs matched on 2010-2017 overnight volatility.
- **etf-overnight-gap-vs-prior-vol-xs:** a cross-sectional regression of each ETF's 2018-2026 overnight-minus-intraday gap on its 2010-2017 overnight SD, with a precious-metal dummy reported.
- **overnight-premium-quote-based-open-recheck:** T-891 and T-549 recomputed with the NBBO midpoint at 09:31 from Alpaca's SIP history (2016 on). Needs a free Alpaca data key.
- **sector-spdr-night-sml-post-2018:** the Hendershott-Livdan-Rosch night-time security market line on the nine original sector SPDRs, judged on 2018-2026.
- **letf-open-nav-residual-tqqq-sqqq:** does a 3x fund's opening print sit above three times its index fund's open? A pure wrapper test with no asset-class story.
- **etf-off-exchange-share-overnight-gap:** FINRA's daily off-exchange volume as a retail internalization proxy, as a monthly cross-sectional predictor of the overnight gap.
- **open-print-minus-0931-mid-xs:** how rich the official open is against the 09:31 NBBO mid, by ETF, and whether it rises with volatility.
- **gdx-wrapper-vs-constituent-overnight:** GDX's overnight return against an equal-weight basket of its large US-listed holdings on identical nights.
- **spy-option-overnight-theta-forward:** a forward, delta-hedged short SPY straddle held close to open only, the Muravyev-Ni sign split.
- **boats-outage-asian-retail-overnight:** a natural experiment. The 3x fund open residual during Aug 2024 to Nov 2025, when Korean brokers were absent from BOATS, against the months they were present.

## What Mandel holds loosely or rejects

- Any reading of T-891 as a metals effect before the vol-matched placebo runs. On the archive numbers above, a volatility story alone could produce it.
- The Liu-Zhang-Zhang magnitudes. They come from trade press snippets, not from the paper.
- Akbas-style overnight momentum at the ETF level. T-660 and T-661 failed on stocks, and a Chinese replication failed. No candidate is built on it.
- A lottery-ness sort across ETFs. With about 40 unlevered funds, MAX and skewness are nearly collinear with volatility. It is folded into the cross-sectional regression as a reported secondary, not its own test.
- Opening auction imbalance as a predictor. No keyless or archived source of historical ETF imbalance data was found. Nasdaq and NYSE imbalance feeds are paid. This stays a missing input, not a candidate.
- The Bondarenko-Muravyev futures window as a trade. SR917 already shows the equivalent 02:00-03:00 long losing after spreads, and T-659 was inconclusive.
- Zhao's leveraged-ETF closing rebalance paper. It is about Korean single-name products and the close, not the overnight split.

## Design implications

- Treat every overnight vehicle as one family: T-348, T-549, T-761, T-860, T-890 to T-895, plus T-333, T-562, T-563, T-566, T-573, T-660, T-661, T-663, T-664, T-671 and T-866. That is 21 registered tests. This lane adds 10, so 31. Any funding decision uses BH at q 0.10 over all 31, and Holm within this lane.
- Run the two decisive tests first. If the vol-matched placebo kills T-891 and the cross-sectional slope is positive, the premium is a volatility or retail effect, and the metals branch (T-860, T-890, T-893 to T-895) should be read as one more volatile fund family.
- Volatility matching must use only 2010-2017 data and a pool fixed before any post-2018 mean is seen.
- A quote-based open is the cheapest leak check. No keyless historical NBBO source exists. Alpaca's SIP history from 2016 needs a free key, and the Basic plan blocks only the latest 15 minutes. Getting a key is the user's call.
- The off-exchange share from FINRA covers dark pools and blocks as well as wholesaler retail flow. It is a noisy retail proxy, and the FINRA formatting guide that defines TotalVolume was not opened.
- Overnight beta from SPY is a poor risk control for miners (GDX 0.25). A volatility-matched placebo is the better control.

## Sources used

- Lou, Polk, Skouras, JFE 134 (2019) 192-213. https://personal.lse.ac.uk/polk/research/TugOfWar.pdf (full)
- Liu, Zhang, Zhang, JBF 107621. https://openresearch-repository.anu.edu.au/entities/publication/de73fe82-1ae3-48b4-b98f-8cfaf5107c6b (abstract)
- ETF Stream article on Liu-Zhang-Zhang. https://www.etfstream.com/articles/hidden-costs-for-investors-in-us-etfs-revealed-in-new-study (not opened, 403; numbers from search snippet)
- ANU research portal page. https://researchportalplus.anu.edu.au/en/publications/a-hidden-cost-of-etf-investing-retail-demand-shocks-and-limits-to/ (not opened, 403)
- Hendershott, Livdan, Rosch, JFE 138 (2020). https://ideas.repec.org/a/eee/jfinec/v138y2020i3p635-662.html (abstract)
- Berkman, Koch, Tuttle, Zhang, JFQA 47 (2012). https://ideas.repec.org/a/cup/jfinqa/v47y2012i04p715-741_00.html (abstract); KU working paper https://kuscholarworks.ku.edu/bitstream/1808/10965/1/Koch_Paying%20Attention.pdf (not opened, 403)
- Aboody, Even-Tov, Lehavy, Trueman, JFQA 53 (2018). https://anderson-review.ucla.edu/wp-content/uploads/2021/03/Aboody-et-al_overnight_returns_and_firmspecific_investor_sentiment_JFQA2018.pdf (full)
- Bogousslavsky, JFE 141 (2021). https://ideas.repec.org/a/eee/jfinec/v141y2021i1p172-194.html (snippet)
- Barardehi, Bogousslavsky, Muravyev slides. https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2022/09/Bogousslavsky.pdf (full)
- Akbas, Boehmer, Jiang, Koch, JFE 145 (2022). https://econpapers.repec.org/RePEc:eee:jfinec:v:145:y:2022:i:3:p:850-875 (snippet)
- Muravyev, Ni, JFE 136 (2020). https://ideas.repec.org/a/eee/jfinec/v136y2020i1p219-238.html (abstract)
- Bondarenko, Muravyev, JFQA 58 (2023). https://ideas.repec.org/a/cup/jfinqa/v58y2023i3p939-967_1.html (abstract)
- Eaton, Shkilko, Werner, "Nocturnal Trading" (Dec 2025). https://www.aeaweb.org/conference/2026/program/paper/kRz7yE6Q (full)
- Blue Ocean 5 Aug 2024 interruption. https://www.marketsmedia.com/blue-ocean-ats-resumes-after-cancelling-trades (snippet)
- Wang, JFQA 61 (2026). https://www.cambridge.org/core/product/EB6BE5A096753108881E1514E54035DF/core-reader (abstract; first 42% of text read)
- Zhao, arXiv 2608.03703. https://arxiv.org/abs/2608.03703 (abstract)
- Alpaca market data overview. https://docs.alpaca.markets/docs/about-market-data-api (full)
- Alpaca historical stock data. https://docs.alpaca.markets/docs/historical-stock-data-1 (full)
- FINRA daily short sale volume files. https://www.finra.org/finra-data/browse-catalog/short-sale-volume-data/daily-short-sale-volume-files (full)
- FINRA OTC transparency. https://www.finra.org/filing-reporting/otc-transparency (full)
- Mandel archive: daily-history bundles (Yahoo OHLC), 2010-2017 overnight SDs only.

## Verifier notes (adversarial pass, 2026-12-20)

- Re-opened in full: the Lou-Polk-Skouras Table 2 rows and footnote 8 (figures confirmed; the IVOL sort uses *idiosyncratic* volatility against Carhart, not total volatility), and the Eaton-Shkilko-Werner PDF (Korean brokerages left after the Q3 2024 interruption and "did not return to BOATS until November 2025"; the Samsung Securities partnership dates to 8 Feb 2022). Abstracts re-read on RePEc: Hendershott-Livdan-Rosch, Muravyev-Ni (−0.7%/day hedged, −1% close-to-open, +0.3% open-to-close), Berkman et al. FINRA page: the earliest Consolidated NMS file is 1 Aug 2018 (confirmed). Alpaca: Basic plan, history since 2016, limited only for the latest 15 minutes, for both equities and options (confirmed).
- Evidence the lane missed: T-663's second member (S&P 500 high-minus-low trailing-60-day IVOL deciles, 2018-2026) had an overnight-minus-intraday spread of +4.04 bp/day, NW t 0.64 against its 2 bp bar (about t 1.3 against 0). That is a weak post-2018 sign that the stock IVOL link survives, not a confirmation.
- Corrections to the designs: (1) a gap measured in log returns rises with volatility on its own (Jensen term: each leg loses half its variance, and intraday variance is larger), so the cross-section must use simple returns; (2) the night SML on nine sector SPDRs is close to a restatement of T-348/T-549, since a daily cross-sectional slope on beta roughly tracks that session's market return, so it is dropped; (3) the off-exchange share test is dropped (for ETFs, FINRA TRF volume is mostly blocks and dark pools, and the FINRA off-exchange family has no supported member); (4) the open-minus-09:31-mid cross-section is folded into the quote-based-open recheck; (5) the BOATS outage becomes a split that the LETF residual test reports but does not judge. The lane therefore adds 6 tests, not 10, and the overnight family is 27, not 31.
- The miners placebo pool drops USO, a futures-roll product whose contango drag lands in the NAV and has nothing to do with the night. A gold-trend secondary is added: the miners' excess over beta x GLD's overnight return.
