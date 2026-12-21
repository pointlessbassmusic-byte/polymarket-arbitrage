# Program 5 batch 2 (registered 2026-12-21, before any fetch): put spreads beyond SPY, at real bid and ask

Why: the only idea of programs 1-4 with a risk-premium reason to persist is the put premium (program 3's 4.2: SPY bull
put spread +3.5% of maximum loss a month at archived bid/ask, t 1.92). Mandel's paper arm T-568 sells put spreads on
GLD, TLT and USO at paper mids, and program 4's 4.3 showed mids mislead on wide quotes. This batch asks the direct
question at the price paid.
Registry check: T-131 (SPY put-write, daily closes), T-568 (GLD/TLT/USO spreads, paper mids, forward). No test of
QQQ, IWM, GLD or TLT spreads at archived bid/ask. 2.3 and 2.4 are real-price variations of T-568 and are marked so.

Data: DoltHub post-no-preference/options (public, keyless, CC BY-SA 4.0), one point query per snapshot date for
QQQ, IWM, GLD, TLT puts expiring on a Friday 18 to 49 days ahead with delta between -0.40 and -0.03. Snapshot dates:
the first and the mid-month SPY snapshot of each month (the 186 dates of program 4 batch 4). Settlement: the fund's
RAW (unadjusted) daily close on the expiration date, or the last close before it, from Alpaca daily bars
(adjustment=raw; not committed). Entries whose expiration is after 2026-11-30 are dropped.

Fill rule (rule 10): sell the short put at its BID, buy the long put at its ASK, on the snapshot's end-of-day quote;
hold to expiry; no commissions (reported with $0.65 a contract a side as a second figure). Quotes need bid > 0 and
ask > bid on both legs and a positive credit; otherwise the month is skipped and counted.
Spread: expiry nearest 30 days; short strike = delta nearest -0.25, long strike = delta nearest -0.10 (must be a lower
strike). credit = bid(short) - ask(long). max loss = width - credit.
return = (credit - max(0, Ks - S) + max(0, Kl - S)) / max loss, S = raw close at expiry.

2.1 QQQ. A: first-of-month entries, mean return > 0, t >= 2. B: mid-month entries, t >= 1.
    C: the wider pair (short -0.30, long -0.15), first-of-month, t >= 1.
2.2 IWM, the same three parts.
2.3 GLD, the same three parts (variation of T-568 at real prices).
2.4 TLT, the same three parts (variation of T-568 at real prices).
2.5 The four together: each month's return is the mean over the funds with a valid entry. A: first-of-month, t >= 2.
    B: mid-month, t >= 1. C: first-of-month, 2023-2026 only, t >= 1.
Reported, not judged: the same returns at mid prices; the quoted cost (mid credit minus bid/ask credit) as a share of
mid credit; win rate; worst month; months skipped; SPY's 4.2 figure for the same months.
Accounting: cash-secured to maximum loss, no interest on collateral credited (it would add the bill rate equally to
every month); early assignment ignored (the long put covers it); returns are per month on maximum loss, not
annualised.

## Amendment A1 (2026-12-21, before any option price was read)
The first two probe queries returned no rows: the DoltHub database does not carry QQQ, IWM, GLD or TLT. A count query
(symbols only, no prices) shows it carries SPY, DIA, XLK, XBI, KRE and large single stocks. The registration above
cannot be scored as written and is not scored. It is replaced, with every other rule unchanged, by:
2.1 DIA. 2.2 XBI (biotech). 2.3 KRE (regional banks). 2.4 withdrawn (no bond or gold fund is available; the T-568
question at real prices stays open). 2.5 the three together.
Single stocks are not used: picking today's largest companies would select past winners, which flatters put selling.
The Friday filter is dropped (the database holds few expirations a date); the expiry nearest 30 days inside 18 to 49
days is used. Settlement closes for DIA, XBI, KRE: Alpaca raw daily bars.

## After scoring (2026-12-21)
Fetch note: the download stopped once on HTTP 503 (a server error, not a refusal) at 101 of 186 dates and was resumed
after a pause; all 186 dates are present.
All four tests fail. Returns are per month on maximum loss, first-of-month entries, 2019-02 to 2026-10.
- 2.1 DIA: -0.4% (t -0.14, 92 months); mid-month +3% (t 1.06); wider pair -2%. At mids +0.8%. Quoted cost 11% of credit.
- 2.2 XBI: -2% (t -0.51, 87 months). At mids +3.4%. Quoted cost 28% of the mid credit.
- 2.3 KRE: -3% (t -0.63); only 35 of 93 months had a positive credit at bid/ask. At mids +4.8%. Quoted cost 51%.
- 2.5 Together: -1% (t -0.37, 93 months); 2019-2022 -4.6% a month, 2023-2026 +3% (t 0.87).
Win rates are 80 to 89% and the worst month is a full loss in every fund: the usual shape, with no premium left over.
Reading: the SPY result (program 3's 4.2, +3.5% a month at bid/ask, t 1.92) does not extend to these funds. On DIA,
whose quotes are tight, the spread earns nothing even at mids (+0.8%). On XBI and KRE the mid-price return is positive
and the bid/ask return is negative: the same mid-price illusion as program 4's 4.3. A paper arm marked at mids on
funds with wide option quotes (Mandel's T-568) will overstate what can be earned; its bid-side column is the number
to read. GLD, TLT and USO themselves could not be tested (no data).
