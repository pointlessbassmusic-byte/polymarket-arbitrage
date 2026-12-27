# Tender offers with odd-lot priority: a price edge that exists only for holders of fewer than 100 shares (web sweep, oddlot)

- **Authors / kind:** rule, filing and literature survey of a new market. Rule text: SEC Rule 13e-4. Papers: Lakonishok and Vermaelen 1990; Kadapakkam and Seth 1994; Gray 2005; Kadapakkam, Zhang and Yildirim 2021. Data: one public hobby study with its deal file, re-computed here. Facts: offer documents and results of 2022 to 2026.
- **Links:** https://www.law.cornell.edu/cfr/text/17/240.13e-4 · https://raw.githubusercontent.com/ArmaanF-dot/Trading-signals/main/reports/oddlot_study.md · https://ideas.repec.org/a/kap/rqfnac/v56y2021i4d10.1007_s11156-020-00935-4.html · https://docs.alpaca.markets/us/docs/voluntary-corporate-actions.md · https://www.sec.gov/Archives/edgar/data/0001613103/000162828026065823/mdt-amendedno4scheduleissu.htm
- **Coverage confidence:** 0.64 (27 of 42 cited sources opened in full; 8 at abstract level or read in part; 5 from search extracts; 2 not opened).
- **Date researched:** 2026-12-27. **How much was read:** pages were read through a page reader. The rule, the 1996 release, the Alpaca page, the public study and its file, and most results releases were read whole. The Yext, Wix and Lennar offer documents were read only in their first part. The three journal papers were read as abstracts. No filing index was downloaded.
- **Selected because:** the registry has no theory on tenders or odd lots. The right to be taken in full belongs only to holders of fewer than 100 shares. That size cap is a different reason for an edge than any measured here.

## What it says

### Short answer

- The edge looks real and is very small. On the public list it is about 2.2 offers a year. At a 30 dollar fee that is about 66 dollars each, or about 145 dollars a year.
- At Alpaca it is nothing. Alpaca charges 100 dollars per client for each voluntary action. The mean per offer is then minus 4 dollars.
- Split-offs pay more, about 700 to 1,300 dollars on 99 shares, about once a year lately. They need 9,000 to 26,000 dollars of stock and carry price risk for days.
- For a very small account the yearly dollars are too small to matter. The use of this lane is a clean forward record, not income.

### The rule

- An issuer tender stays open at least 20 business days, and 10 more after a change in price or size. Shares can be withdrawn while it is open.
- When too many shares come in, all holders are prorated. The rule lets the issuer first take all shares of holders of fewer than 100 who tender everything they own. The issuer may do this. It does not have to.
- One 2026 offer named odd lots and still prorated them. The clause must be read each time. One Canadian offer removed the priority midway.
- Shares bought after the announcement usually seem to qualify. The first parts of the Yext and Wix documents set no ownership date. An issuer making an odd-lot-only offer may set a record date. This is not proof for every offer.
- The holder must tender all shares. The count is over all accounts of one holder. The priority is one per holder.

### What the papers say

- 1962 to 1986: over 9% in under a week, buying just before expiry with a 3% gap. The sample was 221 offers and 109 passed the screen.
- 1981 to 1989, offers by dutch auction: 1.74% from buying after the news and selling just before expiry. Another 1.36% from buying just before expiry and tendering.
- 1999 to 2003, closed-end funds: 1.79% (t 1.68) on 22 offers.
- 2000 to 2015: the profit is reported gone, and for closed-end funds about 0.5%, not significant after costs. The authors link this to event-driven funds.
- None of the abstracts separates the holder who is never prorated. That is the gap this lane would fill.

### The public list, re-computed here

- The file has 239 offers with the priority, 172 of them Dutch auctions. Its report counts 231. It holds only issuers that still have a ticker.
- 57 had a lowest possible price at least 1% above the close after filing. Gross mean is 96 dollars, median 59.
- **By fee.** At 30 dollars: mean 66, t 3.6, 65% positive. At 100 dollars: mean minus 4, 28% positive. Since 2016 (26 offers): mean 62 (t 1.9) and median 10 at 30 dollars, mean minus 8 at 100.
- Only 15 of the 57 had a floor gap worth more than 100 dollars. 5 of them came since 2016.
- One offer in 2020 gave 792 dollars, more than a third of the total since 2016.
- **Verifier's re-check.** Two of the 57 (Seer and Gran Tierra) were still open and were booked at the floor. Two InvenTrust offers (2014 and 2018) came before its exchange listing in October 2021, so their entry prices were not exchange closes. Without these four, 53 offers have a mean of 68 dollars at a 30 dollar fee (t 3.6). If offers with no readable final price, or flagged as ended, are sold in the market, the mean is 47 (t 2.0). Since 2016 that version is 19 on 23 offers (t 0.4). The evidence for recent years is weak.
- **Verifier's fee check.** With a 100 dollar fee and an election only when the floor gap is worth more than 200 dollars, the rule fires 4 times in 26 years and nets about 53 dollars a year.
- **Dutch auctions in general.** Where the final price could be read, it was 3.6% above the entry close (135 auctions). Another 37 could not be read. If those are put at the floor the mean is 2.0%, and 1.2% since 2016. That is 19 dollars on 99 shares before any fee. This is a pessimistic bound, and it shows how much the missing rows matter.
- Three checks against results releases. WEX paid 154.00 against an entry close of 157.72. Wix paid 92.00 against 93.89. Arbutus paid 5.00, the low end, against 5.20. All three lost. The file had the Arbutus price as missing. PLAYSTUDIOS paid 5.50 against 4.93 and Yext 5.75 against 5.53. The results are from releases or extracts; the entry closes are from the file and were not checked.
- So the floor is what protects the trade. Inside the range the holder can lose.

### Split-offs

- Cases seen: 3M 2022, Johnson & Johnson 2023, Cummins 2024, Lennar 2025, Medtronic 2026. Other holders got 7.3%, 23.2%, 7.0%, 8.6% and 18.3% of what they tendered. Company releases for 3M, Lennar and Medtronic say odd lots were taken in full, and a holder reports the same for Cummins. Readers of the Johnson & Johnson post report mixed handling by brokers.
- The discount is 6 to 7%. Both of the last two ended at the upper limit, which takes part of it away.
- One retail holder reported 1,350, 4,819 and 891 dollars. The 4,819 came mostly from the subsidiary rising.
- The Lennar offer slipped by two weeks. The stock was held longer than planned.

### Closed-end funds

- Gray wrote that most funds in his sample exempted odd lots. For recent listed funds this was not confirmed.
- One fund with the clause today is unlisted and pays net asset value. There is no market discount to earn there.

### Practical matters

- **Alpaca.** Elections go by email. 100 dollars per client per action. Its own example shows 97 shares tendered at 53 dollars less the fee. An account without cash for the cost can be refused.
- **Paper account.** The paper page does not mention corporate actions. Treat a paper election as impossible until the broker says otherwise. A forward record can be a table and needs no account.
- **Other brokers.** Readers report fees of zero, 30 and 50 dollars. No fee schedule other than Alpaca's was opened.
- **Time.** The broker cutoff is earlier than the expiry. The purchase must settle first.
- **Errors.** Several readers were prorated because the odd-lot box was not passed on.
- **The offer can end.** Yext could stop if the market fell more than 10%. Optimum could stop for a creditor deal.
- **Tax.** The money can be treated as a sale or as a dividend. Withholding can apply to foreign issuers or holders. This is not tax advice.

## Evidence quality

**Rating: mixed.** The rule and the results releases are primary sources. The old papers are strong but describe large holders, and the newest says the profit is gone. The only odd-lot evidence is one unreviewed study on survivors, parsed by machine. Split-off dollars come from one person. The deal file flags seven offers as possibly ended (among them LTC Properties 2002, a floor-gap offer that lost 168 dollars after costs, and MGM 2020). Company filings show MGM, GAMCO and JMP Group all ended their offers in March 2020 when market or price conditions failed. JMP offered a fixed 3.25 dollars against a last close of 3.03 and had an odd-lot clause. It is not in the public file. So a floor is a floor only if the offer completes, and market falls end offers together. (Corrected by the verifier.)

## What Mandel adopts

- **oddlot-selftender-floor-gap-net-dollars:** the main claim, on a list that includes delisted issuers. The 30 dollar fee decides.
- **splitoff-oddlot-99-share-net-dollars:** the largest dollars, few cases, scored against holding the parent.
- **oddlot-dutch-clearing-price-complete-list:** no floor protection, low prior, missing prices read by hand.
- **oddlot-tender-list-completeness-audit:** comes first. It blocks every historical verdict here.
- **oddlot-forward-paper-record-2027:** can start now, by hand. No verdict before 27 fired offers.
- **oddlot-election-fee-breakeven-gate:** the kill test. A 100 dollar fee should leave nothing.
- **listed-cef-tender-oddlot-priority-capture:** first count how many listed funds have the clause.
- **reverse-split-cashout-below-threshold-gap:** a mandatory action, so no election fee is expected. The size limit is the split threshold (fewer than 3,000 shares at Tile Shop), not 99 shares.
- Dropped by the verifier: splitoff-upper-limit-residual-premium (now a reported split of the split-off test), selftender-preexpiry-sale-no-election (too few offers to see a 1% effect, no odd-lot feature) and selftender-late-entry-3pct-gap-after-2015 (too few offers, now a column of the main test).

## What Mandel holds loosely or rejects

- Win rates of 93% or more. The list holds survivors, and the base case pays the floor when the outcome is unknown.
- A promoted backtest with 29 winners in 30 closed-end fund offers. It buys before the announcement of offers it already knows. Rejected.
- Using the 9% figure for anything after 2000.
- Splitting shares over accounts or persons to use the priority more than once. The offers count one holder once. Not proposed.
- Hedging the split-off by shorting the subsidiary. Borrow for one of them was about 55% a year.
- Trackers and blogs as a list. They keep the interesting offers.
- Offers of Canadian issuers and odd-lot bids elsewhere. Outside this lane.

## Design implications

- **List first.** Take every SC TO-I in the form index for a fixed period. Freeze and hash it. Read prices later. Keep offers that ended, were cut or lost the priority.
- **EDGAR access.** The SEC asks scripts to declare a contact. None was sent and none may be invented. The bulk index waits for a person to decide that. One filing at a time can be read with ordinary web tools, which is enough for the forward record.
- **Expected dollars.** Report dollars per offer at fees of 0, 30 and 100, offers per year, and dollars per year. A percent return hides how small this is.
- **Power.** The spread of outcomes is about 136 dollars an offer. A mean of 66 needs about 27 offers. That is about 12 years at the past rate. The forward record can find a disaster soon and prove the edge only late.
- **Fee rule.** Elect only if the floor gap times the shares is more than twice the election fee.
- **Yearly dollars.** A capacity-capped edge should be judged on yearly dollars against the work they take. This one is hours of reading for about a hundred dollars.
- Open now and therefore seen: Seer, 2.05 to 2.35 dollars, expiring 29 December 2026. It is not part of the forward sample.

## Sources used

- Rule 13e-4: 20 business days minimum, 10 after a price or size change, withdrawal while open, all shares of holders of fewer than 100 may be taken before proration if they tender all they own, prompt payment, no issuer purchases for 10 business days after (full): https://www.law.cornell.edu/cfr/text/17/240.13e-4
- 1996 SEC release on odd-lot-only offers (h)(5): a record date is permitted, not required; without one, people who get their holding before or during the offer can take part. It does not discuss (f)(3)(i) (full): https://www.sec.gov/files/rules/final/34-38068.txt
- EDGAR access page: at most 10 requests a second, automated clients declare a name and contact in the User-Agent, daily and full index files by form type (full): https://www.sec.gov/os/accessing-edgar-data
- Public hobby study: 231 odd-lot-priority issuer tenders 2001-2026 with a live ticker, 57 with the lowest possible price 1% or more above the entry close, mean 89 dollars a deal at a 6 dollar cost (full): https://raw.githubusercontent.com/ArmaanF-dot/Trading-signals/main/reports/oddlot_study.md
- The deal file behind that study, 239 rows, terms read from filings by pattern matching; re-computed in this run (full): https://raw.githubusercontent.com/ArmaanF-dot/Trading-signals/main/data/oddlot/offers.csv
- Alpaca voluntary corporate actions: email election, 100 dollars per client per action, examples with 97 MNST shares tendered and 99 CMI shares exchanged (full): https://docs.alpaca.markets/us/docs/voluntary-corporate-actions.md
- Alpaca paper trading: no dividends, no regulatory fees; corporate actions are not mentioned (full): https://docs.alpaca.markets/us/docs/paper-trading.md
- Alpaca mandatory corporate actions: splits, mergers, liquidations are processed without an election (full): https://docs.alpaca.markets/docs/mandatory-corporate-actions
- Gray 2005: 22 closed-end fund self-tenders 1999-2003, +1.79% (t 1.68); says most gave odd lots an exemption from proration; re-reads the three older papers. First chapter and the results of the second read (abstract): https://mpra.ub.uni-muenchen.de/8584/1/MPRA_paper_8584.pdf
- Lakonishok and Vermaelen 1990: buying before expiry and tendering earned over 9% in under a week (abstract): https://ideas.repec.org/a/bla/jfinan/v45y1990i2p455-77.html
- Kadapakkam and Seth 1994: Dutch auctions, 1.74% from buying after announcement and selling just before expiry, 1.36% from buying just before expiry and tendering (abstract): https://ideas.repec.org/a/bla/jfinan/v49y1994i1p291-306.html
- Kadapakkam, Zhang and Yildirim 2021: the tendering profit is gone in 2000-2015; closed-end funds about 0.5%, not significant after costs (abstract): https://ideas.repec.org/a/kap/rqfnac/v56y2021i4d10.1007_s11156-020-00935-4.html
- Publisher page of the same paper (503) (not opened): https://link.springer.com/article/10.1007/s11156-020-00935-4
- Peyer and Vermaelen 2009: 8.6% on tenders bought 6 days before expiry at a 3% gap, 84% positive (search extract; the file was too large to open) (snippet): https://tevgeniou.github.io/EquityRiskFactors/bibliography/BuybacksPV.pdf
- Peterson and Peterson 1993: after controls, no difference in premium between Dutch and fixed-price offers (snippet): https://onlinelibrary.wiley.com/doi/10.1111/j.1475-6803.1993.tb00125.x
- WEX final results: 154.00 dollars, proration 99.55%, odd lots in full (full): https://www.sec.gov/Archives/edgar/data/1309108/000114036125011326/ny20044175x10_ex-a5e.htm
- Wix final results: 92.00 dollars, all 17,577,250 tendered shares taken (full): https://www.sec.gov/Archives/edgar/data/1576789/000117891326001986/exhibit_99a-5d.htm
- Wix offer to purchase: 80 to 92 dollars, last close 83.78, odd-lot priority, conditions, tax withholding. First part read (abstract): https://www.sec.gov/Archives/edgar/data/1576789/000117891326000759/exhibit_99a-1a.htm
- Yext offer to purchase: 5.75 to 6.50 dollars, last price 4.91, odd-lot terms, right to end the offer. First part read (abstract): https://investors.yext.com/sec-filings/all-sec-filings/content/0001104659-26-012359/tm265607d1_ex99-a1a.htm
- Yext final results: 5.75 dollars (the floor), odd lots in full, proration 38.5%. Page refused, read as a search extract (snippet): https://www.businesswire.com/news/home/20260320379296/en/Yext-Inc.-Announces-Final-Results-of-Modified-Dutch-Auction-Tender-Offer
- Arbutus final results: 5.00 dollars, the low end of 5.00 to 5.75; 55.6% taken up; odd lots exempt (full): https://www.stocktitan.net/news/ABUS/arbutus-announces-final-results-of-its-us-230-million-modified-dutch-qhmbay460cw5.html
- PLAYSTUDIOS letter to clients: 4.30 to 5.50 dollars, odd lots counted over all accounts of a holder (full): https://www.sec.gov/Archives/edgar/data/0001823878/000207709626000313/ea031178201ex99a1v.htm
- PLAYSTUDIOS final results: 5.50 dollars, no proration (search extract) (snippet): https://www.sec.gov/Archives/edgar/data/0001823878/000182387826000085/myps-12142026xexa5iii.htm
- Seer letter to clients: 2.05 to 2.35 dollars, odd-lot priority, expires 29 December 2026 (full): https://www.sec.gov/Archives/edgar/data/0001726445/000119312526480850/d76776dex99a1e.htm
- A 2026 issuer tender that names odd lots but does not exempt them; final price 2.85, proration about 70.1% (full): https://newmoonspecialsituations.substack.com/p/inve-a-20-million-tender-with-no
- Optimum fixed-price tender at 2.50 against 1.16 in the market; 99 shares gross about 132.66 dollars; could be ended by a creditor deal; preliminary result about 47.1% proration (full): https://rodalzmann.substack.com/p/a-22x-spread-in-a-telecom-train-wreck
- Medtronic final results: 757,890 odd-lot shares taken in full, others 18.289133% (full): https://www.sec.gov/Archives/edgar/data/0001613103/000162828026065823/mdt-amendedno4scheduleissu.htm
- Medtronic final ratio set at the upper limit of 4.5939 (full): https://www.sec.gov/Archives/edgar/data/0001613103/000162828026065402/a425-finalexchangeratio108.htm
- Blog arithmetic on the Medtronic offer: 99 shares cost about 9,268 dollars, capped spread about 694 dollars; borrow for Atmus about 55% a year (full): https://rodalzmann.substack.com/p/no-cap-currently-capped-by-three
- Lennar final results: 778,625 odd-lot shares taken in full, others 8.604228% (full): https://investors.lennar.com/press-releases/2025/11-26-2025-130116812
- Lennar prospectus: 6% discount, upper limit 4.1367, averaging over three days. First part read; the odd-lot and tax sections were not reached (abstract): https://www.sec.gov/Archives/edgar/data/2017206/000119312525288314/d58139d424b3.htm
- One retail holder: 12,107 dollars in, 890.54 dollars net; the offer slipped from early to late November; one broker charged 30 dollars (full): https://www.mymoneyblog.com/lennar-millrose-properties-odd-lot-tender.html
- One retail holder: 26,320 dollars in, 4,819.44 dollars net, most of it from Atmus rising; proration 6.99% (full): https://www.mymoneyblog.com/cummins-atmus-filtration-odd-lot-tender-exchange-offer.html
- One retail holder: about 1,350 dollars on 99 shares; ratio 8.0324; readers report brokers that failed to pass the odd-lot election on; one paid 50 dollars (full): https://www.mymoneyblog.com/johnson-and-johnson-kenvue-odd-lot-arbitrage-deal.html
- 3M and Neogen final results: ratio 6.7713, odd lots in full, others 7.346065% (full): https://news.3m.com/2022-09-06-3M-Announces-Final-Proration-Factor-of-7-346065-Percent-for-Shares-Tendered-in-Split-Off-Exchange-Offer
- Priority Income Fund (unlisted): 158 odd-lot shares bought first, others 17.93%, price 2.97 equal to net asset value (full): https://www.sec.gov/Archives/edgar/data/0001554625/000155462526000036/a20261117-prisxscheduletoa.htm
- Tile Shop: 1-for-3,000 reverse split on 15 December 2025, holders of fewer than 3,000 shares paid 6.60 dollars (full): https://www.sec.gov/Archives/edgar/data/1552800/000114036125046671/ef20061940_8k.htm
- A tracker site, first page of ten: offers with last close and limits. Tile Shop 6.35 against 6.60; an odd-lot preference removed at Frontera. First page read (abstract): https://oddlotarbitrage.com/tender-offer-tracker/
- A newsletter page: offers open in December 2026, warning that brokers sometimes fail to send the election (full): https://specialsitsdigest.com/odd-lot-tender-offers/
- A promoted backtest of 30 closed-end fund tenders with 96.7% winners. Offers were known in advance and entry is before announcement. Not used (full): https://github.com/KorroAi/oddly/blob/main/PAPER.md
- Interactive Brokers corporate action page (403) (not opened): https://www.interactivebrokers.com/en/trading/corp-action-instructions.php
- NFJ closed-end fund tender: 25% of shares at 99% of net asset value, proration 80.67%; odd-lot treatment not seen. Page refused (snippet): https://seekingalpha.com/article/4955612-nfjs-tender-offer-results
- MGM Resorts, amendment ending its 2020 tender offer (full): https://www.sec.gov/Archives/edgar/data/789570/000119312520071838/d859020dsctoia.htm
- GAMCO, release ending its 2020 Dutch auction, no shares bought (full): https://www.sec.gov/Archives/edgar/data/1060349/000106034920000005/ex991031820.htm
- JMP Group, amendment ending its 3.25 dollar offer on 19 March 2020 (full): https://www.sec.gov/Archives/edgar/data/1302350/000143774920005696/jmpllc20200319_sctoia.htm
- JMP Group, offer terms, last close 3.03 and odd-lot clause (snippet): https://www.sec.gov/Archives/edgar/data/1302350/000143774920003301/ex_172736.htm
- InvenTrust 2021 annual report, listing on 12 October 2021 (snippet): https://www.sec.gov/Archives/edgar/data/1307748/000130774822000021/ivtp-20211231.htm
- Tile Shop 2025 annual report, about 32.2 million dollars paid, bank and broker holders included (snippet): https://www.sec.gov/Archives/edgar/data/1552800/000155280026000006/c800-20251231x10k.htm
- Public list figures at fees of 0, 30 and 100 dollars were computed in this run from the study table and file.
- Registry entries read: T-380, T-395, T-449, T-504, T-524, T-734, T-735, T-738, T-1082.
