# The overnight drift in precious metals: mechanism and fresh samples (web sweep, metalsnight)

- **Authors / kind:** literature and venue survey around T-860 (GLD+SLV close-to-next-open, forward). Lead sources: Donati and Jung, "Gold Price Dynamics Around the Clock" (CBS MSc thesis, 2019, supervisor Paul Whelan); Boyarchenko, Larsen and Whelan, "The Overnight Drift" (NY Fed SR917, rev. 2022); Blose and Gondhalekar (AEL 2014); Blose, Gondhalekar and Kort (JEF 2018); Lou, Polk and Skouras (JFE 2019); Liu, Zhang and Zhang (JBF 2026); Hauptfleisch, Putnins and Lucey (JFutM 2016); Iwatsubo, Watkins and Xu (Kobe DP 1715, 2017). Venue facts: SGE, LBMA/IBA, CME, SPDR Gold Trust. Plus a small recomputation on Mandel's own archive.
- **Links:** https://research-api.cbs.dk/ws/portalfiles/portal/59803241/651553_Thesis_Contract_13383.pdf · https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf · https://ideas.repec.org/a/taf/apeclt/v21y2014i18p1269-1272.html · https://ideas.repec.org/a/spr/jecfin/v42y2018i3d10.1007_s12197-017-9403-0.html · https://personal.lse.ac.uk/polk/research/TugOfWar.pdf · https://openresearch-repository.anu.edu.au/entities/publication/de73fe82-1ae3-48b4-b98f-8cfaf5107c6b
- **Coverage confidence:** 0.14 (3 of 21 cited sources opened in full: the CBS thesis, SR917 and a 2026 practitioner note. 6 at abstract level, 7 from search snippets, 5 not opened.)
- **Date researched:** 2026-12-18. **How much was read:** the CBS thesis findings, subsample and strategy sections; SR917 abstract and introduction; abstracts of Blose-Gondhalekar 2014, BGK 2018, Lou-Polk-Skouras, Liu-Zhang-Zhang, Hauptfleisch et al. and the Kobe paper. Not opened: the LBMA gold price page (verification wall), the CME contract-spec page (503), the GLD prospectus on SEC (403) and on the sponsor site (connection reset), CEPR DP14462 (403), Batten et al. 2017 (502), and an ETF Stream news article (403). Cliff-Cooper-Gulen and Kelly-Clark were seen only through summaries.
- **Selected because:** T-860 is a reproduced in-sample lead (GLD +3.9 bp per night, t 3.5; SLV +5.4 bp, t 2.5; TLT nothing). It was registered forward only. The literature says where in the 24-hour clock the drift should sit and why, so it gives fresh samples and mechanism tests that do not wait three years.

## What it says

- **Gold rises in Asian hours and falls in London hours (CBS thesis).** COMEX GC 5-minute data, 2001-2018. The 24-hour pattern is hat-shaped. Annualised cumulative return rises from 0% to 12.3% between 18:00 and 02:00 New York time. 8.7 points of that come during the Tokyo and Shanghai day sessions. It then falls to 0.9% by 10:00 and recovers to 8.3% by 17:00. The window 11:00-02:00 returns 18.6% a year and 02:00-11:00 returns -10%.
- **Fix spikes, mostly 2007-2012.** Returns drop 3.7 points at the 05:30 fix and 4.2 points at the 10:00 fix (New York time) within 30 minutes. In 2007-2012 the PM drop was 12.8% to 2.9%. In 2013-2018 the spikes were much smaller. The thesis expects the fixing strategy to stop working.
- **It is not stable.** The hat shape is absent in about half the single years. Average yearly Sharpe ratios pre-cost: Long 1.40, Short 0.69, Combo 1.61, Fix 0.96. With costs the strategies underperform the market.
- **The published gold overnight effect.** Blose and Gondhalekar (2014): COMEX front-month overnight returns are significantly positive and day returns negative, 1985-2012. GLD shows the same. The asymmetry "has weakened substantially". BGK (2018) report it also in the London fix, gold miners and gold closed-end funds and ETFs, and say it survives costs. No numbers were visible in the abstracts.
- **The equity drift sits at the European open (SR917).** E-mini returns are largest 02:00-03:00 ET, 1.48 bp per day. They are positive in 20 of 23 years and track the prior US close's order imbalance. Reversals after sell-offs are stronger than after rallies. When US and European DST are out of step, the drift moves to 04:00-05:00. A 02:00-03:00 long has Sharpe 1.1 before costs and -0.5 after spreads.
- **ETF retail demand (Liu-Zhang-Zhang, JBF 2026 issue; DOI 10.1016/j.jbankfin.2025.107621).** Decomposing close-to-close **mid-quote** returns, ETF overnight returns are significantly positive and intraday returns negative, ubiquitous across the ETFs studied, including ETFs holding assets in other time zones (the abstract does not name commodities explicitly; verifier correction). They attribute it to retail demand shocks and limited arbitrage. A news snippet gives Dec 2006 to Dec 2021 and 4.2 bp per day across US ETFs. That article was not opened.
- **Clienteles (Lou-Polk-Skouras).** Across 14 strategies, profits accrue entirely overnight or entirely intraday, often with opposite signs.
- **Where gold price discovery sits.** Hauptfleisch, Putnins and Lucey: New York futures lead on average, though they carry 7.7% of turnover against London spot's 78.0%. Iwatsubo et al.: the Tokyo session is dominated by liquidity trading for both gold and platinum, and Tokyo matters for platinum.
- **Clocks.** Shanghai Gold Exchange (SGE): night session 20:00-02:30 and day session 9:00-15:30 Beijing, no night session before public holidays (snippet). LBMA auctions: gold 10:30 and 15:00 London, silver 12:00, platinum and palladium 09:45 and 14:00 (snippet). CME Globex gold: 6:00 pm to 5:00 pm ET, Sunday to Friday, with a one-hour break. Settlement 13:29-13:30 ET (snippet). GLD's NAV values gold at the LBMA PM price (snippet).
- **Practitioner 2026.** A Forex.com note of 16 Nov 2026 counts gold in 2026 at +3.4% in Asia hours, -0.9% in Europe and -28.1% in US hours. The note is unaudited and its session cut-offs are its own.

### Mandel's archive, recomputed in this run

- GLD close-to-next-open, 2004-11 to 2026-12: +4.06 bp, t 3.62, n 5,516. Intraday -0.29 bp. By era: before 2010 +6.4 bp (t 2.4), 2010-2015 -0.1 bp (t 0.0), 2016-2020 +5.1 bp (t 2.7), 2021 on +5.3 bp (t 2.2).
- SLV: +5.26 bp, t 2.36. By era: +10.1, -1.3, +8.2 and +6.3 bp. So the flat 2010-2015 stretch is common to both.
- Mandel's daily GC-F "overnight" from Yahoo has a correlation of only 0.31 with GLD's overnight return on the same nights. 434 nights with moves over 1% carry 46% of its total. That series is not the same clock window and probably includes roll gaps. It must not be used as a futures overnight proxy.
- Verifier check (same run, raw Yahoo open/close, no screening): GLD pre-2010 +6.5 bp (t 2.6), 2010-2015 -0.4 bp (t -0.2), 2016-2020 +5.1 bp (t 2.7), 2021 on +5.2 bp (t 2.4); SLV 2010-2015 -0.8 bp. Same picture as above.
- **Disclosure (verifier):** while checking data availability the verifier computed raw gross close-to-next-open means for PPLT and PALL (Yahoo daily, 2010-01 to 2026-12): PPLT +0.8 bp (NW t 0.4; 2010-2017 -1.5 bp, 2018 on +2.8 bp); PALL +7.5 bp (t 2.9; 2010-2017 +7.0, 2018 on +8.1). The PGM in-sample test is therefore no longer blind; see the verify file. PALL is a thin ETF whose Yahoo "open" is a first trade, so part of this can be an ask-side opening print.
- Yahoo 60m GC=F history currently starts 2024-07-28 (about 600 sessions), not 2024-12. Its bars are stamped on the hour (open time), so a 09:30 ET futures price cannot be read from 60m bars.
- GLD hourly bars, 2023-11 to 2026-12: the 09:30 ET bar averages -2.57 bp (t -1.46). That bar holds the 15:00 London auction in most weeks. This is weak evidence only.

## Evidence quality

**Rating: mixed.** The gold overnight effect is in two refereed papers, but only their abstracts were read. The fullest source on mechanism is an unrefereed master's thesis, read in full, whose own year-by-year results show the pattern in about half the years. SR917 is rigorous but about equities. The ETF retail story is a 2026 journal paper read at abstract level. Mandel's own numbers reproduce the drift but show a six-year hole (2010-2015). That hole matters more than the full-sample t. All post-publication evidence on gold, other than Mandel's own data, is anecdotal.

## What Mandel adopts

- **pgm-etf-overnight-drift:** PPLT and PALL, 2010-2026. The cleanest fresh sample: same rule, metals T-860 never used. Copper and TLT as placebos.
- **gold-miners-cef-overnight-post-2018:** GDX, GDXJ, SIL and PHYS after BGK's publication, net of SPY's overnight return.
- **gold-silver-asia-window-futures-long:** the CBS hat on CME futures. Long 18:00 to 02:00 ET, compared with 02:00 to 09:30 ET, on the hourly history after 2018 and forward.
- **gold-futures-vs-gld-same-window-overnight:** decides whether the drift is in the metal or in GLD's opening print. If futures over the identical window show nothing, T-860 is an ETF wrapper effect.
- **metals-overnight-after-weak-close-imbalance:** the SR917 inventory test in metals. Low prior; the equity reversal family failed.
- **sge-holiday-nights-metals-overnight:** a natural experiment. Lunar New Year and Golden Week nights, when Shanghai is shut, should show a smaller drift if Asian demand is the cause.
- **metals-overnight-era-regime-asia-demand:** an explanatory test of the 2010-2015 hole against Asian demand share. It cannot fund anything.
- **shanghai-premium-conditions-gold-overnight:** the Shanghai premium (the local premium of SGE gold over London) as a daily gauge of eastern physical buyers, tested on the next night.
- **gold-silver-wrapper-overnight-dispersion:** same-metal trusts compared. A wrapper gap that differs by trust points to retail flow, not the metal.
- **london-pm-fix-dst-shift-gld:** report-only. Does the open-hour dip move with the London fixing window in DST mismatch weeks?
- **kalshi-metals-ladder-overnight-centering:** report-only check that a 4 bp nightly drift is far inside a Kalshi ladder tick. Expected to fail.

## What Mandel holds loosely or rejects

- The CBS fixing strategy. Its profits came from 2007-2012, the alleged manipulation years. The authors expect it to stop. Only a report-only DST test is kept.
- The thesis Sharpe of 1.61. It is pre-cost, averaged over single years, and the authors say it underperforms after costs.
- The 2026 practitioner session counts. They conflict with each other across notes, and the cut-offs are not stated in a reproducible way.
- Any use of Mandel's daily GC-F open/close as an overnight series. It is a different window with roll gaps.
- A claim that the drift "works since 2016". Era splits were chosen after seeing the data. T-860 stays forward-only, and the 2010-2015 hole is a real warning.
- Weekend or weekday tilts. In this run the Tuesday-night GLD mean was +6.6 bp (t 3.0), but that is one of five cuts. No candidate is built on it.

## Design implications

- Start a rolling archive of Yahoo 60m bars for GC=F, SI=F, SLV and the metal ETFs now. Yahoo keeps about 730 days. The Asian-session split cannot be backfilled without paid data (CME DataMine or Databento).
- Store session boundaries in ET with DST, plus a US-UK DST mismatch flag. The London fix and SR917's natural experiment both need it.
- Build an SGE closure calendar from SGE notices. It feeds the holiday natural experiment and any future Asian-flow test.
- Any carrier stays US-legal: NYSE Arca ETFs via MOC/MOO auctions, or CME gold and silver futures through a US FCM. The international venues are price references only.
- Count every new overnight test in the calendar-sleeve family (T-348, T-549, T-761, T-860) for deflation. Most of these are trials of one idea.
- Charge costs in bp per side as T-549 does (1 bp, with 2 bp reported). A 4 bp gross drift does not survive a 2 bp-a-side round trip, so the net test is the binding one.

## Sources used

- Donati, Jung. Gold Price Dynamics Around the Clock. CBS MSc thesis, 2019. Full (findings, subsamples, strategies).
- Boyarchenko, Larsen, Whelan. The Overnight Drift. NY Fed SR917, rev. 2022. Full (abstract and introduction).
- Forex.com. Gold outlook: Asia buys the dip, US hammers the rip. 16 Nov 2026. Full.
- Blose, Gondhalekar. Overnight gold returns. AEL 2014. Abstract.
- Blose, Gondhalekar, Kort. Overnight versus day returns in gold and gold related assets. JEF 2018. Abstract.
- Lou, Polk, Skouras. A tug of war. JFE 2019. Abstract.
- Liu, Zhang, Zhang. A hidden cost of ETF investing. JBF 2026. Abstract.
- Hauptfleisch, Putnins, Lucey. Who sets the price of gold? JFutM 2016. Abstract and introduction.
- Iwatsubo, Watkins, Xu. Intraday seasonality: platinum and gold futures. Kobe DP 1715, 2017. Abstract.
- Cliff, Cooper, Gulen. Like night and day. SSRN 2008. Snippet.
- Kelly, Clark. Returns in trading versus non-trading hours. J Asset Mgmt 2011. Snippet.
- SGE trading hours and contract list. Snippet.
- SGE Detailed Rules on Benchmark Price. Snippet.
- LBMA daily auction prices summary. Snippet.
- CME gold futures fact card and 2026 settlement filing. Snippet.
- SPDR Gold Trust prospectus (424B3). Snippet (SEC 403).
- LBMA Gold Price page. Not opened (verification wall).
- CME gold contract specs page. Not opened (503).
- CEPR DP14462. Not opened (403).
- Batten et al. 2017, intraday periodicity in precious metals. Not opened (502).
- ETF Stream article on Liu-Zhang-Zhang. Not opened (403).
