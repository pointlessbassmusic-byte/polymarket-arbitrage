# Batch 10 (written before scoring, 2026-12-16 07:15 UTC)

Registry check (harness names and claim text): FOMC-day drift (T-341) tested single assets (SPY, QQQ, IWM, TLT, GLD,
BTC) against other days, not long-short pairs; the announcement-day premium (T-343) tested SPY and TLT on CPI, payroll
and FOMC days, not SPHB minus SPLV or SLV minus GLD. Idea 2.5 is batch 2's registration, scored now as it said.

10.1 Fresh pair for 9.3's risk-on reading: SPHB minus SPLV (high beta minus low volatility), close to close on FOMC
     decision days against other days, 2011-2026, Welch t. Own bar t >= 2.
10.2 Fresh pair, XLK minus XLU on FOMC days, 1999-2026, Welch t. Own bar t >= 2.
10.3 Separates the stories: SLV minus GLD on CPI and payroll release days (risk events without the Fed), against
     days with no CPI, payroll or FOMC event, 2006-2026, Welch t. Own bar t >= 2. A pass supports an announcement
     risk premium in silver; a fail with 9.3 standing points to something Fed-specific.
10.4 SPHB minus SPLV on CPI and payroll release days, same design as 10.3, 2011-2026. Own bar t >= 2.
2.5  (batch 2, registered 2026-12-15) Book gate on Kalshi CPI (KXCPI, KXCPICORE) and payrolls (PAYROLLS): per event,
     the first market whose ask reaches >= 0.90 on a bar within D-168h..D-1h, bought at the ask plus taker fee. Wide
     book: ask - bid >= 0.05 on that bar, or no bid. Bar: wide fires lose more often, Fisher one-sided p < 0.05. Per
     the amendment, every event whose markets are all downloaded (the download finished: all of them).
     Correction before scoring (07:20 UTC): batch 2's registered trigger is the MID reaching >= 0.90 (bought at the
     ask). That is what is scored. An ask-based trigger, as in kalshi_cb.fires(), is reported only as description.

All p-values join the program's BH table (q 0.10). Then SUMMARY.md closes the program.

## After scoring (the registration above is unchanged)
10.1 SPHB-SPLV on FOMC days +35.8 bp, t +2.83 PASS; 10.2 XLK-XLU +31.9 bp, t +3.37 PASS; 10.3 SLV-GLD on CPI/payroll
days t +0.11 fail; 10.4 SPHB-SPLV on CPI/payroll days t +0.44 fail; 2.5 wide lost 2/26, narrow 2/84, Fisher p 0.24 fail
(ask-trigger description: 3/27 vs 3/84, p 0.15). 50 p-values; BH keeps 11.
Check (batch10_robustness.json, description only): the four FOMC pair passes (8.3, 9.3, 10.1, 10.2) all stay
positive after removing each pair's beta to SPY (t +2.99, +2.32, +3.14, +2.30) and are stronger from 2016 on. Since
none appears on CPI or payroll days, this is a Fed-specific risk-on rotation. The pairs overlap; verdict FORWARD as one
basket. See SUMMARY.md.
