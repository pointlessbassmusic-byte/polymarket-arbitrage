# Preferred shares and baby bonds: ex-dividend days, call risk above par and index flows in a small retail market (web sweep, preferreds)

- **Authors / kind:** literature, rule and data survey of a market with no theory in the registry. Lead papers: Stickel (JFQA 1991), Chen (Financial Review 1996), Vetter and Wingender (1996), Longstaff (Journal of Business 1992), Bliss and Ronn (Atlanta Fed 1997). Rules: ICE and FTSE preferred index documents. Data: fund files of PFF and PSK re-computed here, the Nasdaq Trader directory, the SEC N-PORT data sets.
- **Links:** https://ideas.repec.org/a/cup/jfinqa/v26y1991i01p45-61_00.html · https://econpapers.repec.org/RePEc:bla:finrev:v:31:y:1996:i:1:p:197-207 · https://seekingalpha.com/attachments/download/32572 · https://www.ssga.com/library-content/products/fund-data/etfs/us/navhist-us-en-psk.xlsx · https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets
- **Coverage confidence:** 0.50 (20 of 40 cited sources opened in full; 13 as abstract or read in part; 6 from search extracts; 1 not opened).
- **Date researched:** 2026-12-28. **How much was read:** the index rules for PFF, both fund pages, three fund files and the directory were read whole. None of the academic papers was read in full: all eight are abstracts, one of them with its introduction. Seeking Alpha, Business Wire, Alpha Architect, S&P Global and the Harvard thesis page refused or came back empty and were left alone. Yahoo answered 429 to a plain request, so no price was read and no test was run.
- **Selected because:** preferred shares trade in 25 dollar units, mostly among individuals, in issues too small for large funds. Closed-end funds, the nearest retail market, gave three supported results here.

## What it says

### Short answer

- The evidence is thin and old. Nothing opened here shows a rule in preferreds that pays after costs.
- The best bet for a return is January in the funds. Two 1996 papers find it in preferred stock. T-1079 found it in a fund of closed-end funds.
- The most Mandel-like idea is the coupon reset. After its first floating date a fixed-to-floating issue pays a formula, and rate futures price its only unknown.
- **The yearly dollars are too small to matter.** On 500 dollars, a 0.75 point January is under 4 dollars a year. A 2 point gain on resets is 10 dollars. The value of this lane is knowledge and one clean record, not income.

### What the funds are now

- PFF holds 454 preferreds and similar shares worth about 10.6 billion dollars, plus three cash and other lines (24 December 2026). Its median position is 10.8 million dollars.
- It is no longer a pure 25 dollar fund. Lines priced from 40 to 200 dollars are 30.6% of it. Alphabet and Meta securities are 4.9% and 4.8%, the Strategy group 4.7%, Boeing 2.9%. Several are mandatory convertibles and move with shares.
- PSK holds 162 issues and excludes convertibles by its index name and rules. It is the cleaner fund, with PGX.
- Most 25 dollar issues are far below par. In PFF, lines priced under 25 dollars are 52% of the weight. Lines from 25.00 to 30.00 dollars are 6.6%, on 38 lines. Call risk above par is a small corner today.
- PFF was down about 6% in 2026 to 21 December. PSK was down 8.6% to 24 December. It is a loss year.

### Costs

- Median quoted spread over 30 days: PFF 0.04%, PSK 0.11%. For PGX a search extract gives an average of 0.09%.
- Single issues: 5 to 20 cents on 25 dollars is the lane's working range, or 0.2% to 0.8% a round trip. FINRA and an adviser note say volume is thin and spreads wide. No measured spread was found.
- A 6% issue pays 37.5 cents a quarter. A 10 cent spread takes more than a quarter of it. Dividend capture in single issues has to beat that.

### Ex-dividend days

- Stickel: straight preferreds gain on the ex-day. In illiquid issues volume does not rise, which he reads as individuals setting the price. In liquid issues the gain is closer to zero and volume jumps.
- Loomis (extract): drops got smaller after the 2017 tax act for issues held by companies. The most liquid issues are arbitraged.
- Hartzmark and Solomon: prices rise into the ex-day and fall back after it, in stocks. T-374 and T-1137 did not find a net gain.
- PFF goes ex on the first session of most months, so its ex-day is mixed with month-start flows. PGX went ex between the 18th and 24th in each of the last 20 months. PGX avoids the month start, but 19 of those 20 days are Mondays, and all 20 are the first session after option expiry. Its controls must be other such sessions.

### Call risk

- Most preferreds can be called at par, usually after five years. The buyer above the call price can lose the gap.
- PNC called 7.75% and 8.00% trust issues at 25 dollars on about 30 days' notice in June 2012, three weeks after a rule proposal. A special event clause can end a high coupon early.
- KeyCorp's notice of 13 November 2026 paid 25.3828 dollars on 15 December. The redemption sum includes the dividend.
- Longstaff: callable Treasuries were often priced as if the call had a negative value. Bliss and Ronn: that varies over time, underpriced bonds exist too, and the errors are well within the normal range of Treasuries without a call. No paper on negative yield to call in preferreds was found.

### Index rules

- PFF moved to its present index in steps of 10% from January to October 2019. A test of its flows must start in November 2019.
- The index changes only on the last calendar day of the month, on facts known three business days before the last business day. An issuer is capped at 4.75%.
- **Called issues are not forced sales.** The index holds them to the redemption and takes the cash. The popular story of forced selling on a call does not fit these rules. What is forced is the cap trim, the size floor (100 million dollars for a 25 dollar issue) and a delisting. Cap trims are small: the largest issuer stood at 4.91% against 4.75%, a cut of about 3%.
- No study of price effects from these flows was found.

### January

- Chen: January seasonality in all grades of preferred stock. Vetter and Wingender: the same in an index and in single issues.
- Parametric (extract): in January 2026 a preferred index returned 1.32% and its 25 dollar retail part 1.94%.
- The nearest measured effect has decayed. T-1073 is +2.18 points to 2019 and +0.19 for 2020 to 2026.

### The data, exactly

- **No keyless source gives a complete list of issues with par, coupon, call date and dividends, dead ones included.** Two free sources together come close.
- **Which issues existed:** the SEC N-PORT data sets, filings from October 2019. Each fund's filed holdings give CUSIP, title, shares and value. Value over shares is the price. Redeemed issues stay in old filings. Only quarter-end months are public.
- **Their terms:** the prospectus supplement of each issue on EDGAR. QuantumOnline has the same in tables and keeps pages of dead issues, but full pages need a free login. Its list of called issues is not complete and drops names after a year or more.
- **Living issues only:** the Nasdaq Trader directory of 27 December 2026 has 494 names with "pref" in them (383 and 111) and 166 more notes or debentures. The coupon is usually in the name, the call date is not. Part of these belong to closed-end funds, which the indices leave out.
- PSK's sponsor file has daily value and shares outstanding for 4,348 days since 16 September 2009.
- The old dated download of PFF holdings now returns a web page. Past daily holdings are not free. They must be saved from today.

## Evidence quality

**Rating: mixed.** The ex-day and January papers are peer reviewed but 30 or more years old, and only abstracts were read. Call mispricing rests on Treasury bonds. The reset idea and the index flow idea have no paper behind them. Rules, fund facts and data coverage come from primary files and are solid.

## What Mandel adopts

- **pref-etf-january-vs-trailing-mix:** PGX and PSK in January against their own bond and stock mix, 17 Januaries. Extends T-1079. Runs on free data.
- **pref-yearend-forward-record-2026:** paper only. Commit by 2026-12-30, enter at the close of 2026-12-31, leave at the close of 2027-01-29. No verdict before ten years.
- **pref-etf-peer-premium-reversal:** PSK rich or cheap to its value against its own norm, traded against PGX. Runs on free data.
- **pref-fixed-to-float-reset-vs-forward-curve:** the reference-price idea of this lane. Needs the issue panel. Its control is issues with a small step, since a large step only comes with rising rates.
- **pref-issue-panel-from-nport-audit:** build and judge the panel first. The SEC refused this machine in an earlier sweep, so access to the files comes first. All single-issue history depends on it. Coverage must be judged against an outside list, or it cannot fail.
- **pref-above-call-price-underperforms:** a rule for what not to hold. Needs the panel.
- **pref-fund-ex-day-abnormal-return:** the ex-dividend session of PGX, with PFF as the confounded twin. Runs on free data.
- **pref-issue-ex-day-drop-on-midpoints:** Stickel's result on quotes, with the claim that the trade itself loses.
- **pref-index-cap-trim-and-delete-reversal:** dropped by the verifier. Cap trims are about 3%, not 10%. Save the files anyway.
- **pref-fund-lockout-to-month-end-residual:** dropped by the verifier. PGX is rebuilt at month end too, so the difference cancels the effect.
- **pref-called-issue-yield-over-bills:** expected to close the idea. Judged in cents, since one cent over 30 days is about half a point a year.

## What Mandel holds loosely or rejects

- **Overnight against day returns in preferred funds.** One blog finds it in a high-yield fund without costs. T-348 failed for SPY at its bar. A daily round trip at PFF's 0.04% spread costs about 10% a year. Not registered.
- **Forced selling after a call notice.** The index rules say otherwise.
- **Capturing the dividend of a floating issue managed to par, such as Strategy's STRC.** It closed at 89 dollars on 17 June 2026 against a 100 dollar aim. It is a credit bet with about 24 payments a year and no history. Not registered.
- **PFF as the class.** It is now partly a technology convertible fund.
- **Any single-issue result on last prints.** A close at the bid and the next at the ask makes 10 cents from nothing.
- **Any single-issue result on today's list.** Called issues ended at 25 dollars. Leaving them out hides the call loss of those bought above par and the gain of those bought below it. The sign of the bias differs by test.

## Design implications

- Test the funds first. They owned the issues that died, so survivorship is not a problem there.
- Hedge with a bank or financial fund as well as bonds. Financial companies are 51% of PFF.
- Add distributions back from the event list. Do not trust adjusted closes on ex-dividend sessions.
- Start saving two small files each day: PFF and PSK holdings. It costs nothing and cannot be done later.
- Family of fund tests in this lane: three (January, premium, ex-day). Correct for all three.
- If the January test fails and the panel audit fails, close the lane.

## Sources used

- Stickel 1991 (JFQA): straight preferreds earn positive abnormal returns on the ex-day; the gain sits in illiquid issues and is closer to zero in liquid ones, where volume jumps (abstract): https://ideas.repec.org/a/cup/jfinqa/v26y1991i01p45-61_00.html
- Loomis 2020 (Harvard bachelor's thesis): ex-day drops of preferreds shrank after the 2017 tax act; arbitrageurs capture ex-day returns in the most liquid issues. The page came back empty; only the search extract was read (snippet): https://dash.harvard.edu/entities/publication/a7bf06b4-606d-4688-84c8-618f70de0b67
- Chen 1996 (Financial Review): January seasonality in all grades of preferred stock (abstract): https://econpapers.repec.org/RePEc:bla:finrev:v:31:y:1996:i:1:p:197-207
- Vetter and Wingender 1996: positive January return in a preferred index and in single issues (abstract): https://researchworks.creighton.edu/esploro/outputs/journalArticle/The-January-Effect-in-Preferred-Stock/991005972534202656
- Parametric note on January 2026: index +1.32%, its 25 dollar retail part +1.94%. The PDF did not download; search extract only (snippet): https://parametricportfolio.com/-/media/files/insights-and-research/preferred-securities-market-insight/preferreds-post-positive-performance-in-january.pdf
- Trade commentary: beaten-down preferreds fell in December and bounced in January. Refused; search extract only (snippet): https://seekingalpha.com/article/4570064-preferreds-weekly-review-year-end-tax-losers-rally-hard
- Hartzmark and Solomon 2013: dividend buyers push prices up before the ex-day and they fall back after (abstract): https://econpapers.repec.org/RePEc:eee:jfinec:v:109:y:2013:i:3:p:640-660
- Longstaff 1992: callable Treasury bonds often priced as if the call were worth less than nothing; short-selling costs may let it persist (abstract): https://ideas.repec.org/a/ucp/jnlbus/v65y1992i4p571-92.html
- Bliss and Ronn 1997 (Atlanta Fed): such mispricing varies over time, underpriced bonds exist too, both in bonds far from the call price. Abstract and introduction decoded by the verifier (abstract): https://fraser.stlouisfed.org//docs/historical/frbatl/wp/frbatl_wp_1997-01.pdf
- Trade commentary on negative yield to call. Refused (403) (not opened): https://seekingalpha.com/article/4814724-preferred-investors-need-to-understand-negative-yield-to-call
- Commentary on a floating trust preferred more than 5 dollars above par and callable. Search extract only (snippet): https://seekingalpha.com/article/4828353-citigroup-capital-xiii-high-yield-comes-with-loss-if-called-still-rated-a-buy
- PNC release, June 2012: 7.75% and 8.00% trust preferreds called at 25 dollars on 30 days' notice after a rule proposal of 7 June 2012 (full): https://www.sec.gov/Archives/edgar/data/0000713676/000119312512287809/d374113dex991.htm
- KeyCorp release of 13 November 2026: redemption on 15 December at 25.3828125 dollars a depositary share, dividends included (full): https://finviz.com/news/422771/keycorp-provides-notice-of-redemption-of-series-e-preferred-stock
- ICE rules for PFF's index (PHGY) and its 2019 transition (full): https://seekingalpha.com/attachments/download/32572
- ICE Bond Index Methodologies: month-end rebalance, lock-out date, treatment of calls. Relevant parts read (abstract): https://www.ice.com/publicdocs/data/Bond_Index_Methodologies.pdf
- ICE rules for a sister preferred index: volume screen, size floor, lock-out date (full): https://www.ice.com/publicdocs/data/PFAN.pdf
- FTSE US Preferred Stock and Hybrids ground rules v1.9: monthly fixing date before month end, called issues held at the call price. Sections 5 and 6 read (abstract): https://www.lseg.com/content/dam/ftse-russell/en_us/documents/ground-rules/ftse-us-preferred-stock-and-hybrids-index-ground-rules.pdf
- PFF page: size, spread, distribution dates, index history (full): https://www.ishares.com/us/products/239826/ishares-preferred-and-income-securities-etf
- PFF holdings of 24 December 2026, re-computed here (full): https://www.ishares.com/us/products/239826/ishares-preferred-and-income-securities-etf/latest-holdings.csv
- PSK page: spread, rebalance rule, returns (full): https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-ice-preferred-securities-etf-psk
- PSK daily net asset value and shares outstanding, 4,348 days from 16 September 2009 (full): https://www.ssga.com/library-content/products/fund-data/etfs/us/navhist-us-en-psk.xlsx
- PSK daily holdings with CUSIP and share class ticker, no price or terms (full): https://www.ssga.com/library-content/products/fund-data/etfs/us/holdings-daily-us-en-psk.xlsx
- PGX ex-dates, 20 months to December 2026, 18th to 24th of the month (full): https://stockanalysis.com/etf/pgx/dividend
- PFF down about 6% in 2026 to 21 December; Fed upper bound 4.25% after two hikes (full): https://247wallst.com/investing/etf/2026/12/21/2-signals-that-will-determine-whether-pffs-income-holds-up-in-2027/
- Petajisto 2017: fund prices drift from value; peers remove stale pricing; band still about 100 bp; profits before costs (abstract): https://econpapers.repec.org/RePEc:taf:ufajxx:v:73:y:2017:i:1:p:24-54
- Quantpedia: high-yield fund HYG earned its return overnight, 2007 to 2024. No costs, figures only as images (full): https://quantpedia.com/overnight-reversal-effects-in-the-high-yield-market/
- SEC N-PORT data sets, October 2019 to September 2026, quarterly zips of 229 to 691 MB (full): https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets
- N-PORT readme: holdings table has CUSIP, title, balance, value, asset type; debt table has maturity and coupon. Relevant parts read (abstract): https://www.sec.gov/files/nport_readme.pdf
- Nasdaq Trader symbol directory, 27 December 2026: 383 NYSE-family names with 'pref' in them; living issues only (full): https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt
- Nasdaq half of the directory: 111 more preferred names (full): https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt
- QuantumOnline: list of called issues, not complete, kept a year or more (full): https://www.quantumonline.com/speciallists.cfm
- QuantumOnline: terms per issue; pages of dead issues kept; full pages need a free login (full): https://www.quantumonline.com/TipsOnUsingQOL.cfm
- FINRA on baby bonds: 25 dollar units, thin volume, wide spreads, usually callable after five to ten years (full): https://www.finra.org/investors/insights/baby-bonds-know-before-investing
- Sponsor guide: retail holds the 25 dollar market, institutions the 1,000 dollar market. Read in part (abstract): https://brandassets.principal.com/m/4005cf0a6c66ae7/original/Guide-to-Preferred-Securities.PDF
- Adviser note, October 2026: retail buyers of 25 dollar preferreds face wide spreads and call risk. Read in part (abstract): https://www.cefadvisors.com/Download/Preferreds_vs_Convertibles_Article.pdf
- Citizens release 2023: floating preferreds reset on CME Term SOFR plus 0.26161%. Refused; search extract only (snippet): https://www.businesswire.com/news/home/20230623910427/en/Citizens-Financial-Group-Inc.-Announces-Transition-of-U.S.-LIBOR-linked-Preferred-Stock-to-Term-SOFR-Replacement-Rate
- A hobby table of 13 floating and resetting preferreds with call dates and spreads; no author named (full): https://docs.google.com/spreadsheets/d/16V1kSIVmBxvpuD-VeLiHcRfajeZYcbfoCh1P2bemobY
- PGX average quoted spread 0.09%, undated. Search extract only (snippet): https://www.etfrc.com/PGX
- STRC closed at 89 dollars on 17 June 2026 against a 100 dollar aim; pays twice a month (full): https://www.theblock.co/news/markets/2026-06-17-strategys-strc-preferred-stock-closes-day-89-405160
- Friday and Peterson 1997: tax-loss selling is the likelier cause of the January effect in property trusts (abstract): https://ideas.repec.org/a/bla/jfnres/v20y1997i1p33-51.html
