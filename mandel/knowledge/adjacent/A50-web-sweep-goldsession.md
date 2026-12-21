# Where on the clock does the miners overnight drift come from? (web sweep, goldsession)

- **Authors / kind:** literature, venue and data-source survey around T-891 and T-918 (miners beta-adjusted overnight beats a volatility-matched placebo by +11.6 bp a night, NW t 3.48, 2018-2026). Lead sources: Donati and Jung, "Gold Price Dynamics Around the Clock" (CBS MSc thesis, 2019); Hauptfleisch, Putnins and Lucey, "Who sets the price of gold? London or New York" (JFutM 2016); Blose, Gondhalekar and Kort (JEF 2018); Lucey and O'Connor, "Are gold bugs coherent?" (AEL 2017); Levy and Lieberman (JBF 2013). Venue facts: the IBA LBMA Gold and Silver Price methodology and 2026 holiday calendar, the SPDR Gold Shares fund page and its NAV and premium files, the iShares Silver Trust page, CME settlement timing. Plus a NAV timing check on Mandel's archive.
- **Links:** https://research-api.cbs.dk/ws/portalfiles/portal/59803241/651553_Thesis_Contract_13383.pdf · https://opus.lib.uts.edu.au/bitstream/10453/41414/4/GoldILS%20JFutMkt%20Forthcoming.pdf · https://www.ice.com/publicdocs/LBMA_Gold_Price_and_LBMA_Silver_Price_Calculation_Methodology.pdf · https://www.ice.com/publicdocs/Gold_Holiday_Calendar_2026.pdf · https://www.ssga.com/us/en/intermediary/etfs/spdr-gold-shares-gld · https://www.ssga.com/library-content/products/fund-data/etfs/us/navhist-us-en-gld.xlsx
- **Coverage confidence:** 0.44 (8 of 18 cited sources opened in full: the CBS thesis, Hauptfleisch et al., the IBA methodology, the IBA 2026 holiday calendar, the SSGA GLD page, the GLD NAV history file, the GLD premium history file and the iShares SLV page. 4 at abstract level, 3 from search snippets, 4 not opened.)
- **Date researched:** 2026-12-21. **How much was read:** the CBS thesis chapters on the 24-hour return curve, daylight saving, year-by-year East/West/fix returns and the strategy definitions; the Hauptfleisch et al. abstract, introduction, intraday results and determinants regression; the full IBA methodology and calendar; the GLD page and both GLD xlsx files (parsed). Abstracts only: BGK 2018, Lucey-O'Connor, Levy-Lieberman. Snippets only: CME settlement window, the ASX gold index, Lucey-Tully 2006. Not opened: the BGK full text on Springer (login redirect), the SPDR historical-data page (404), Batten et al. 2017 (host not reachable), the ap Gwilym et al. gold stocks paper (403). The CME settlements page timed out.
- **Selected because:** T-918 says the miners night is not a generic volatility effect, and its gold-trend secondary (miners minus 1.6 x GLD overnight, +2.2 bp, t 1.28) says most of it rides on gold's own night. The open question is where in the 24 hours gold earns it, and whether the measured night is the metal or the ETF opening print. This lane designs keyless tests that split it by clock.

## What it says

- **The hat (CBS thesis, full).** COMEX GC 5-minute data, 3 Jan 2001 to 31 Dec 2018. Annualised cumulative return rises from 0% to 12.3% between 18:00 and 02:00 New York time, 8.7 points of it in Tokyo and Shanghai day sessions. It falls to 0.9% at 10:00, then rises to 8.3% by 17:00. When only London OTC trades, returns fall. When London closes, returns rise. So the New York afternoon, including the window after the 13:30 settle, is on the rising part of the curve.
- **Fix spikes (CBS).** Returns drop 3.7 annualised points within 30 minutes at the 05:30 fix and 4.2 points at the 10:00 fix (New York time). AM-fix returns are negative in 13 of 18 years, 9 significant at 10%. PM-fix returns are strong mainly in 2007-2011.
- **Stability (CBS).** The East leg (17:00 to 03:00) exceeds +10% a year in almost every year to 2010, then stays positive but insignificant except 2012, and negative in 2018. The West leg (03:00 to 17:00) is positive in 8 of 18 years. The rising Asian leg is the more robust half. Winter (standard time) close-to-close averages 17.8% a year against -5.2% in summer.
- **Tokyo open and daylight saving (CBS).** The curve jumps at 19:00 and 20:00 New York time. These are the Tokyo open in US winter and summer, because Japan keeps one clock. In standard time only the 19:00 jump appears. This is a ready DST shift test: a daylight-saving shift moves the open by an hour against New York.
- **Strategy returns (CBS).** Without costs, Long (11:00 to 02:00 New York time) 18.6% a year, Short (02:00 to 11:00) 10.0%, Combo 28.6%, Fix 7.6%, against Hold 8.6%. With costs all four active strategies underperform the market over the full sample; three are profitable in the second half. [Verifier correction: the draft had the Long window reversed and said 'first half' only.]
- **Settlement clock (CBS and CME snippet).** GC settles daily on the 13:29-13:30 ET Globex VWAP; terminal settlement uses 13:15-13:30. Globex is shut 17:00 to 18:00. NYSE closes at 16:00, so there is a 2.5-hour settle-to-close leg in which gold still trades but the futures settle is already fixed.
- **Price discovery (Hauptfleisch et al., full).** 1 Jan 1997 to 30 Nov 2014. London OTC has about 78.0% of gold turnover and COMEX 7.7%, yet COMEX leads on average. Before the late-2006 Globex upgrade, discovery followed daylight hours. After it, the shares are stable across the day and daylight no longer matters. The PM fix makes London quotes noisier for an hour.
- **Auctions (IBA methodology and calendar, full).** Gold auctions at 10:30 and 15:00 London, silver at 12:00. Rounds of 30 seconds, gold imbalance threshold normally 10,000 oz, silver 500,000 oz. There is no set publication time. No auctions on UK bank holidays: in 2026 Good Friday, Easter Monday, Early May, Spring and Summer Bank Holidays, Christmas and Boxing Day observed. Christmas Eve and New Year's Eve have the AM auction only (no PM auction). [Verifier correction: the draft said PM only; the IBA 2026 calendar marks the 15:00 auction 'No Auction' on both days. In the GLD NAV file, NAVs on UK bank holidays are the prior strike less the fee (e.g. 2026-04-06 NAV / 2026-04-02 NAV = 0.999956), so any NAV-based night must drop UK holidays and 24 and 31 December.]
- **GLD NAV (SSGA page and files, full).** GLD's NAV uses the LBMA Gold Price PM since 20 March 2015 and the London PM Fix before. The NAV history file is keyless: daily NAV per share and shares outstanding, 18 Nov 2004 to 18 Dec 2026, 5,596 numeric rows (verifier's parse). The premium file (4 PM mid against 4 PM indicative NAV) starts only in January 2025. In 2025, GLD closed at a premium on 78 days and at a discount on 170.
- **SLV (iShares page, full).** The reference benchmark is the LBMA Silver Price, and the page states that the Trust's silver is valued on the basis of each day's announced LBMA Silver Price (the clock time of the strike is not stated). [Verifier addition: the keyless "Data Download" file holds a Historical sheet with daily NAV per share and shares outstanding, 5,202 rows from 21 Apr 2006 to 18 Dec 2026.]
- **Gold leads miners (Lucey-O'Connor, abstract).** Wavelet models: little short-run relation between gold miners' stock prices and gold, some long-run relationships, gold appears to lead miners. [Verifier: the '17 years on the Gold Bugs index' detail is not in the abstract and was removed.]
- **Miners overnight (BGK 2018, abstract).** Overnight positive, day negative in COMEX front futures, the London Fix, gold miners, gold CEFs and ETFs. Read as gold priced too high at the open. Survives costs per the abstract. No numbers seen.
- **Home markets (Levy-Lieberman, abstract).** Country ETFs track NAV while their home markets trade and overreact to the S&P 500 while they are shut.

### Mandel's archive, computed in this run

- NAV timing check, 2023-11 to 2026-12, n 768 (verifier rerun on the same archive and SSGA file: slopes 0.746, 0.910, 0.971, correlations 0.820, 0.840, 0.720, n 759): regressing ln(GLD close / NAV) on GLD's hourly return from a bar open to the close gives slope 0.74 from 09:30, 0.91 from 10:30 and 0.97 from 11:30 (correlations 0.82, 0.84, 0.72). The NAV strike therefore sits near 10:00-10:30 ET, as the 15:00 London auction implies. So ln(NAV_t / close_t-1) is a keyless "nav night": gold from 16:00 to the PM auction, with no opening print in it. [Verifier: the window runs 30 minutes past the 09:30 open (90 in US-UK DST mismatch weeks), so it contains the pre-auction dip the CBS thesis reports and the 09:30 GLD bar the 2026-12-18 sweep already saw at -2.57 bp; it is not the same window as close-to-open, so a ratio between the two is descriptive only.]
- No post-2018 overnight means were computed. The tests below stay blind.

## Evidence quality

**Rating: mixed.** The clock facts are rigorous: venue rules, the IBA methodology and the sponsor's own NAV file. The intraday return pattern rests on one master's thesis read in full, whose own year-by-year table shows the pattern fading after 2010. The price-discovery paper is refereed and read in full, but it measures who leads, not where returns sit. The miners papers are abstracts only. Nothing post-2018 on the clock split exists outside Mandel's own data.

## What Mandel adopts

- **miners-night-gold-silver-attribution-oos-beta:** the formal metal attribution of the miners night (a gold-beta attribution with silver added). Out-of-sample gold, silver and SPY betas from 2010-2017 close-to-close; the residual is judged against a +-3 bp band.
- **gld-nav-night-vs-first-trade-open:** the keyless leak check on the first-trade open. Gold from the close to the PM auction, from the sponsor's NAV, back to 2004.
- **slv-nav-night-silver-auction:** the same for silver, whose 12:00 London auction is 07:00 ET, wholly inside the US night. Gated on a timing check (NAV history is keyless; see the SLV note above).
- **gold-settle-to-close-leg-per-hour:** the settle-to-close window as its own leg, per hour against the morning, with a miners residual secondary.
- **miners-gold-residual-overnight-catch-up:** does a miners shortfall against gold on day t predict a miners catch-up the next night?
- **asx-gold-session-miners-night-residual:** the ASX gold session as a home-market session inside the US night.
- **gld-close-premium-inav-overnight-reversal:** the sponsor's closing premium as a predictor of the next night.
- **uk-bank-holiday-nights-gold-overnight:** a natural experiment with London shut, predicted stronger, the mirror of the SGE-holiday candidate.
- **lbma-am-auction-hour-dip-dst-shift:** the AM auction hour inside the night, with its DST shift.
- **tokyo-open-gold-bar-dst-shift:** the Tokyo-open jump as a DST shift test.

## What Mandel holds loosely or rejects

- The CBS magnitudes. They are a thesis, pre-2019, and its own East leg is insignificant in most years after 2010.
- Any fix-spike trade. CBS expected it to fade and the 2015 IBA auction changed the mechanism. Only measurement candidates are kept.
- Yahoo daily GC=F as a 13:30 settle series. Its daily close timing was not confirmed, and the 2026-12-18 sweep found its "overnight" correlates only 0.31 with GLD's. Not used.
- The GLD premium file as a long history. It starts in 2025, so that test is short and partly forward.
- A Kalshi or ForecastEx gold ladder angle. A few basis points of drift sit far inside a strike width (already a 2026-12-18 report-only candidate). Not repeated.
- SGE data. Still blocked under T-894.

## Design implications

- Run the two attribution tests first. If the NAV night carries half or more of GLD's overnight and the miners residual is inside +-3 bp, the miners trade is a gold-night trade with extra leverage and costs. The cheaper vehicle then decides the sleeve (T-932 checks quoted costs).
- If the NAV night is near zero, the drift is in the opening print, and T-920's quote-based open becomes the priority.
- Silver needs its timing gate before any mean is computed.
- Hourly futures history starts 2024-07 on Yahoo and miners hourly only covers 730 days. Archive GC=F, SI=F, GDX, GDXJ and SIL 60m bars daily from now.
- Overnight family: 27 registered plus this lane's 10 makes 37. Funding uses BH at q 0.10 over 37; Holm within this lane.
- Both DST shift tests and the AM auction test have about 15 mismatch sessions a year. They are long forward records, not quick answers.
- The catch-up test is the only one with a trade attached that is not just the night itself. Its prior is low because Lucey-O'Connor find little short-run link.

## Sources used

- Donati and Jung, CBS MSc thesis 2019. https://research-api.cbs.dk/ws/portalfiles/portal/59803241/651553_Thesis_Contract_13383.pdf (full)
- Hauptfleisch, Putnins, Lucey, JFutM 36(6) 2016. https://opus.lib.uts.edu.au/bitstream/10453/41414/4/GoldILS%20JFutMkt%20Forthcoming.pdf (full)
- IBA LBMA Gold and Silver Price methodology. https://www.ice.com/publicdocs/LBMA_Gold_Price_and_LBMA_Silver_Price_Calculation_Methodology.pdf (full)
- IBA Gold holiday calendar 2026. https://www.ice.com/publicdocs/Gold_Holiday_Calendar_2026.pdf (full)
- SSGA GLD fund page. https://www.ssga.com/us/en/intermediary/etfs/spdr-gold-shares-gld (full)
- GLD NAV history. https://www.ssga.com/library-content/products/fund-data/etfs/us/navhist-us-en-gld.xlsx (full)
- GLD premium history. https://www.ssga.com/library-content/products/fund-data/etfs/us/pdhist-us-en-gld.xlsx (full)
- iShares Silver Trust page. https://www.ishares.com/us/products/239855/ishares-silver-trust-slv (full)
- Blose, Gondhalekar, Kort, JEF 42 (2018). https://ideas.repec.org/a/spr/jecfin/v42y2018i3d10.1007_s12197-017-9403-0.html (abstract); https://link.springer.com/10.1007/s12197-017-9403-0 (not opened, login redirect)
- Lucey and O'Connor, AEL 24 (2017). https://ideas.repec.org/a/taf/apeclt/v24y2017i2p90-94.html (abstract)
- Levy and Lieberman, JBF 37 (2013). https://ideas.repec.org/a/eee/jbfina/v37y2013i5p1412-1421.html (abstract)
- CME settlements. https://cmegroup.com/trading/about-settlements.html (snippet; page timed out)
- S&P/ASX All Ordinaries Gold index. https://www.marketindex.com.au/asx/xgd (snippet)
- Lucey and Tully, AFE 16 (2006). https://ideas.repec.org/a/taf/apfiec/v16y2006i4p319-333.html (snippet)
- SPDR Gold historical data page. https://www.spdrgoldshares.com/usa/historical-data (not opened, 404)
- Batten et al. 2017. https://reading-clone.eprints-hosting.org/79175/1/BattenLuceyMcGroartyPeatUrquhart2017.pdf (not opened, host unreachable)
- ap Gwilym, Clare, Seaton, Thomas. https://www.bayes.citystgeorges.ac.uk/__data/assets/pdf_file/0005/69935/Gold-Stocks%2C-the-Gold-Price-and-Market-Timing.pdf (not opened, 403)
- Mandel archive: daily-history-GLD, hourly-GLD (Yahoo), used for the NAV timing check only.
