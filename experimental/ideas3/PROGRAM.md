# Ideas program 3: forced flows and new data (started 2026-12-21, the user's request)

Theme: start from a known cause of trading (someone forced to buy or sell, or a mechanical drain or supply of cash)
and from data the registry has never used. Also ideas unrelated to anything tested so far.
New keyless sources (each probed once, refusals honoured: SEC, EIA, GDELT, Nasdaq refused and are not retried):
- Treasury FiscalData API (api.fiscaldata.treasury.gov): every bill auction since 1979; the daily Treasury cash
  balance (Daily Treasury Statement) since 2005.
- FINRA daily short-sale volume files (cdn.finra.org), by symbol, ETFs included.
- Coinbase Exchange public candles (api.exchange.coinbase.com), hourly crypto.
Rules (programs 1-2 plus their lessons):
1. Three-part registration before any fetch or score: (A) main sample with its bar; (B) a held-out era or placebo;
   (C) a held-out asset. A test counts as a pass only if A meets its bar and B and C point the same way at t >= 1
   (or t <= -1 for a negative claim). Each part's p is recorded; BH uses part A's p.
2. Registry duplicate check on harness names AND claim text, on Mandel's current ledger.
3. Scorer asserts non-empty groups and finite p-values; scorer sample = registered sample.
4. Controls: volatility-matched placebos for any time-of-day effect; hedge out shared exposures (IEF duration, market
   beta) when the parent effect is known.
5. BH q 0.10 within program 3, and jointly with programs 1 and 2.
6. Research and paper only. Nothing is funded by this program.
