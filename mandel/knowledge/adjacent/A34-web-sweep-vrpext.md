# Variance risk premium extensions in defined-risk form: where else the premium is documented, whether it survives costs, and how to size it

- **Authors / kind:** Literature sweep of 11 candidate claims. Lead sources: Heston-Todorov (variance premia on 20 futures, 2006-2020), Prokopczuk-Symeonidis-Wese Simen (21 commodities, 1984-2011), Choi-Mueller-Vedolin (Review of Finance 2017, Treasury futures options), Mueller-Vedolin-Yen (FMG DP 699), Almeida-Freire-Hizmeri (0DTE asset pricing, 2025 draft), Doerries-Korn-Power (long-term VRP harvesting, 2021), Wysocki (arXiv 2025, put-write sizing), Van Tassel (NY Fed SR 867 and SR 953), Johnson (JFQA 2017), Huang et al. (vol-of-vol risk), a Cboe summary of Bondarenko (2019) and an Aalto thesis on sector ETF options.
- **Links:** https://afajof.org/management/viewp.php?n=41580 · https://centaur.reading.ac.uk/70494/1/Variance%20risk%20in%20Commodity%20Markets%20MArch%202017.pdf · https://wrap.warwick.ac.uk/id/eprint/94008/1/WRAP-bond-variance-risk-premiums-Mueller-2017.pdf · https://fmai.memberclicks.net/assets/docs/Derivatives2025/Almeida.pdf · https://arxiv.org/pdf/2508.16598v1
- **Coverage confidence:** 0.47 (9 of 19 cited sources opened in full; 6 at abstract level; 2 from search snippets; 2 refused with 403 and not opened).
- **Date researched:** 2026-12-15. **How much was read:** Full text via pdftotext for Heston-Todorov (Table 3 checked to the row), Prokopczuk et al. (Tables 1 and 2 checked), Choi-Mueller-Vedolin (introduction and robustness), Mueller-Vedolin-Yen, Almeida et al. (Table 6 checked), Doerries et al., Wysocki, the Aalto thesis and the Cboe post. Abstracts only for Van Tassel x2, Huang et al., the Johnson 2011 draft and the AQR summary. The Driessen-Maenhout-Vilkov CEPR copy and the O'Donovan-Yu SSRN page returned 403 and were not opened. Trolle-Schwartz did not resolve; its numbers are from a search snippet.
- **Selected because:** Mandel's VRP theories pass on SPX, BTC, gold, oil and Treasuries (T-48, T-49, T-50, T-63, T-64) and fail on Nasdaq, Russell and ETH (T-51, T-65, T-67). Its paper book sells put credit spreads on XSP, GLD, TLT and USO (T-560, T-568). The question is which other underlyings carry the premium in a form a small defined-risk account can hold, and whether the premium has decayed.

## What it says

- **Variance premia across 20 futures (Heston-Todorov, 2006-2020).** Hedged VIX^2 option portfolios lose money for the long side on almost every asset. Annualised Sharpe of the long side: 10-year Treasury note -2.97 (mean -25.8%/month), 30-year -1.41, soybeans -1.95, corn -1.71, coffee -1.57, live cattle -1.52, copper -1.41, wheat -1.30, Japanese yen -0.98, natural gas -0.80. The S&P 500 is only -0.23 (mean -11.9%/month) because March 2020 returned above 2000% on the long side; before that month it was -22.9% (Sharpe -0.86). Only the Swiss franc is positive (the 2015 peg break). Implied variance predicts variance-portfolio returns but not futures returns.
- **Commodity variance swaps (Prokopczuk et al., 1984-2011).** 60-day synthetic variance swap payoffs are negative in most markets. Natural gas is the largest: -8.985 variance points (t -5.95), larger after 2001 (-11.308, t -5.04). Corn -1.577 (t -5.11), crude -2.791 (t -3.80), gold -0.864 (t -3.22), live cattle -1.390 (t -9.85). Soybeans (-0.324, t -0.72) and wheat (-0.032, t -0.08) show nothing, and cotton is positive. Variance risk is not spanned by futures returns.
- **Treasury futures options (Choi-Mueller-Vedolin).** Shorting a 1-month Treasury variance swap earns about 20% a month (10-year: 27.6%, t 12.71) with an annual Sharpe just below two. A delta-hedged ATM straddle earns about half (10-year Sharpe about 1.05). After bid-ask (buy at ask, sell at bid), average returns fall by around 3% (up to one third) and annualised Sharpe ratios of the variance swaps stay between 1.1 and 2.4 (sample June 1990 to May 2012). [Verifier: corrected; the research JSON's 'about 1 after bid-ask' understates the paper.] Mueller-Vedolin-Yen (1983-2010) add that bond variance premia spike in crises and predict bond and stock returns.
- **0DTE options (Almeida et al., 2012-01 to 2025-03).** 0DTE straddles and delta-hedged calls have negative average returns, so the premium exists, but much of it is compensation for upside moves. Writing the ATM delta-hedged 0DTE call has a per-trade Sharpe of -0.010 to -0.042 after crossing the spread (Table 6, 2012-01 to 2025-03). A mispricing rule (stochastic-dominance violations) earns 0.10 to 0.16 net over the full 2012-2025 sample (Table 6); the paper says the profit is concentrated before 2022 and dissipates once daily expiries arrived. [Verifier: corrected; Table 6 is full-sample, not 'up to 2022'.]
- **Long-term harvesting (Doerries et al., SPX 1996-2020).** Leverage choice drives the difference between variance strategies more than payoff shape. At equal gamma exposure, the delta-hedged put, delta-hedged call and variance swap are the better profiles. Butterfly and condor designs at maximum exposure carry far more risk. Variance strategies earned premia across the whole sample, unlike equity factors after 2008, and recovered quickly from crashes.
- **Sizing (Wysocki, SPXW 0-5 DTE).** A hybrid of Kelly and VIX-regime scaling balanced return and drawdown best. In-sample 2018-2023, out-of-sample only 2024, a calm year. One author.
- **Put-write record (Cboe on Bondarenko, 1986-2018).** VIX averaged 19.3% against 15.1% realised (1990-2018). PUT had 9.95% volatility against 14.93% for the S&P 500, but skewness of -2.09 against -0.81. These are Cboe-sponsored, gross numbers with back-filled history.
- **Single stocks and the correlation premium (snippets only).** Driessen-Maenhout-Vilkov: individual variance risk is not priced on average, so the index premium is mostly a correlation risk premium, and their correlation trade does not survive realistic frictions. O'Donovan-Yu: 17 of 24 gross-significant equity-option sorts, none profitable after costs.
- **Term structure (Johnson; Van Tassel SR 867).** The VIX term slope predicts variance swap, VIX futures and straddle returns (Johnson, abstract). Term premia predict variance swap and VIX futures returns, and VIX futures are about 0.50% cheap to model prices (Van Tassel, 1996-2020).
- **VIX futures bounds (Van Tassel SR 953).** VIX futures deviate from their SPX-option-implied upper bounds, the gap widens under stress and predicts VIX futures returns. Abstract only.
- **Vol of vol (Huang et al.).** Delta-hedged index and VIX option returns are negative and more negative with more exposure to volatility and vol-of-vol. VIX and VVIX predict lower delta-hedged payoffs.
- **Sector ETF options (Aalto thesis, 2015-2024).** Sector implied vols overreact to sector-specific shocks and underreact to VIX and market moves. No level comparison of sector and index premia.

## Evidence quality

**Rating: mixed.** The cross-asset core is rigorous: two independent academic samples agree on Treasuries, natural gas and corn, with t-statistics from 5 to 13. But every sample ends by 2020 or earlier, none uses ETF options a small account can trade, and the two disagree on soybeans and wheat. The decay, sizing and VIX-bound evidence is thinner: one-author working papers, abstracts, a 1-year out-of-sample period and a Cboe-sponsored summary. Single-stock and correlation-premium claims rest on snippets because the primary copies refused.

## What Mandel adopts

- **tlt-two-sided-vrp-call-spread:** Treasury variance is rich on both tails, so test the TLT call-side spread against the put side Mandel already runs (extends T-64, T-568).
- **variance-risk-premium-eem-vxeem:** the T-48 harness on VXEEM vs EEM, 2011-2026. The archive already holds both series.
- **sector-etf-vrp-below-spy-dolthub:** the correlation risk premium predicts sector premia below SPY's. A pass says do not add sector ETFs to the put-spread book.
- **single-stock-vrp-ex-earnings-vxapl:** single-stock variance premium split by whether the window holds an 8-K Item 2.02 release, on VXAPL, VXGOG and VXAZN. Complements blocked T-623.
- **putwrite-premium-post-2020-decay-cboe:** PUT, WPUT and CNDR Sharpe before 2020 vs 2021-2026, with the era split fixed now.
- **vix-scaled-max-loss-budget-sizing-xsp:** crash-survival sizing: a max-loss budget scaled by 20/VIX vs a constant budget, on the T-131 engine.
- **vix-slope-gates-cross-asset-put-spreads:** the Johnson slope as a gate on GLD, TLT and USO spreads. Low prior because T-159 failed on SPX.
- **ung-natgas-put-spread-paper-forward:** natural gas has the largest commodity premium in variance points in Prokopczuk et al., but not in Heston-Todorov, where its hedged VIX^2 Sharpe (-0.80, mean -14.1%/month) is weaker than corn, soybeans, wheat, coffee, copper and live cattle [verifier correction]; forward paper spreads on UNG with the T-568 runner.
- **zn-futures-option-short-variance-forward:** the deepest documented premium (10-year note), on CME futures options, forward only.
- **grain-futures-option-vrp-forward:** corn, soybeans and wheat, forward only, because the two samples disagree.
- **vix-futures-option-bound-deviation-forward:** VIX futures vs the SPX-strip bound, as a recorder.

## What Mandel holds loosely or rejects

- **0DTE premium selling: rejected.** T-529 (VIX1D premium) already failed, and Almeida et al. show the plain short delta-hedged 0DTE call loses after crossing the spread. The mispricing rule stopped paying after 2022. No new 0DTE candidate.
- **Russell and Nasdaq extensions:** T-51 and T-65 failed; RVX and VXN are not re-proposed. T-741 (Russell recon window) stays where it is.
- **VVIX and vol-of-vol trades:** Huang et al. support a vol-of-vol premium, but T-243, T-536 and T-654 did not deliver one Mandel could use. Kept as a concept, not a candidate.
- **FX VRP through currency ETFs:** Heston-Todorov find weak FX premia (pound, Australian dollar insignificant; yen strong), EVZ ended in 2025 and T-717/T-724 are blocked on data. FXE and FXY options are thin. Not proposed.
- **Equal-vega cross-asset basket:** T-245 found no Sharpe gain over SPX alone. Heston-Todorov's weak SPX number depends on one month; it does not overturn T-245.
- **Correlation and dispersion trades:** Driessen-Maenhout-Vilkov (snippet) say the correlation premium cannot be captured after frictions, matching T-250 and T-538.
- **Single-stock premium selling as a sleeve:** O'Donovan-Yu (snippet) say no equity-option sort survives costs. The single-stock test is diagnostic, not a trade.
- **Published sizing rules as alpha:** Wysocki's out-of-sample year was calm. Sizing is judged on drawdown, never on mean.

## Design implications

- One VRP harness for every underlying with a Cboe vol index (VXEEM, VXAPL, VXGOG, VXAZN added), reporting the gap, the ratio and a model-priced defined-risk spread, so each new underlying is one trial in a shared family count.
- Report both tails. Bond and natural gas premia are not put-side premia; the harness should price call and put spreads.
- Futures-option premia (Treasuries, grains, natural gas) are larger in the literature but their history is paid (CVOL via DataMine). Treat them as forward-only records needing an FCM paper account.
- Sizing is a separate layer from signal: a max-loss budget per position, scaled by the vol level and capped, judged on CAGR over max drawdown and on a hypothetical -20% gap stress.
- Every VRP verdict reports pre-2020, 2020 and post-2020 separately, because one month moves the S&P answer by half.

## Sources used

- Heston and Todorov, Exploring the Variance Risk Premium Across Assets (full): https://afajof.org/management/viewp.php?n=41580
- Prokopczuk, Symeonidis and Wese Simen, Variance Risk in Commodity Markets (full): https://centaur.reading.ac.uk/70494/1/Variance%20risk%20in%20Commodity%20Markets%20MArch%202017.pdf
- Choi, Mueller and Vedolin, Bond Variance Risk Premiums, accepted version (full): https://wrap.warwick.ac.uk/id/eprint/94008/1/WRAP-bond-variance-risk-premiums-Mueller-2017.pdf
- Mueller, Vedolin and Yen, Bond Variance Risk Premia, FMG DP 699 (full): https://www.fmg.ac.uk/sites/default/files/publications/DP699.pdf
- Almeida, Freire and Hizmeri, 0DTE Asset Pricing (full): https://fmai.memberclicks.net/assets/docs/Derivatives2025/Almeida.pdf
- Doerries, Korn and Power, How to Harvest Variance Risk Premiums for the Long-term Investor (full): https://www.fernuni-hagen.de/bwlbuf/docs/how_to_harvest_variance_risk_premiums_for_the_long-term_investor_.pdf
- Wysocki, Sizing the Risk (full): https://arxiv.org/pdf/2508.16598v1
- Cboe, summary of Bondarenko (2019) (full): https://www.cboe.com/insights/posts/white-paper-shows-volatility-risk-premium-facilitated-higher-risk-adjusted-returns-for-put-index
- Kajander, sector SPDR ETF options thesis (full): https://aaltodoc.aalto.fi/server/api/core/bitstreams/c58d299a-4e6a-4d63-8fe5-f33195678a78/content
- Van Tassel, Equity Volatility Term Premia, SR 867 (abstract): https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr867.pdf
- Van Tassel, The Law of One Price in Equity Volatility Markets, SR 953 (abstract): https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr953.pdf
- Huang, Schlag, Shaliastovich and Thimme, Volatility-of-Volatility Risk (abstract): https://publikationen.ub.uni-frankfurt.de/files/46676/SSRN-id3183610.pdf
- Johnson, Equity Risk Premia and the VIX Term Structure, 2011 draft (abstract): https://www.bauer.uh.edu/departments/finance/documents/seminars/Johnson_020712.pdf
- Johnson, Risk Premia and the VIX Term Structure, JFQA 2017 (snippet): https://ideas.repec.org/a/cup/jfinqa/v52y2017i06p2461-2490_00.html
- Ang, Israelov, Sullivan and Tummala, Understanding the Volatility Risk Premium, AQR (abstract): https://www.aqr.com/Insights/Research/White-Papers/Understanding-the-Volatility-Risk-Premium?aqrPDF=1
- Trolle and Schwartz, Variance Risk Premia in Energy Commodities (snippet): https://infoscience.epfl.ch/record/148475
- CME CVOL index pages (snippet): https://www.cmegroup.com/market-data/cme-group-benchmark-administration/cme-group-volatility-indexes.html
- Driessen, Maenhout and Vilkov, CEPR DP8268 (not opened, 403; snippet only): https://repec.cepr.org/repec/cpr/ceprdp/DP8268.pdf
- O'Donovan and Yu, A Transaction Cost Perspective on Option Anomalies (not opened, 403; snippet only): https://papers.ssrn.com/abstract=4806038
