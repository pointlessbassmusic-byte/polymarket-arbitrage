# optionsdesk: plan (written 2026-12-21, before any test data was read)

optionsdesk is a research child of Mandel. It looks for strategies in listed US stock and ETF options that stay
profitable when every leg is scored at the quoted bid or ask with fees. It places no orders and holds no keys.

## What already exists (read before planning)

- Mandel's registry holds about 420 option-related theories. Almost all the "supported" ones are model-priced
  (Black-Scholes at an implied-volatility index) or index-level variance premia. They say implied variance exceeds
  realised variance on SPY, GLD, TLT, USO and BTC. They do not say a retail-sized order collects that premium.
- T-568 (paper, forward): one put credit spread per underlying on GLD, TLT, USO. Its bid-side credit is a fraction of
  its mid credit.
- Guide, real quotes 2019-2026: SPY bull put spread +3.5% of max loss a month, t 1.92, n 92 (on a forward record);
  the same on DIA, XBI, KRE is positive at mids and negative at bid/ask (quoted cost 11%, 28%, 51% of the mid credit).
- The desk's supported non-option effects: weak-close rebound (SPY internal bar strength below 0.2, hold to next
  close), month-end bond flows, the calendar sleeve.

## Data that is free, and what each can and cannot show

| Source | What it has | What it cannot show |
|---|---|---|
| DoltHub `post-no-preference/options` (CC BY-SA 4.0, keyless) | End-of-day bid and ask per contract, about 1,500 US stocks plus SPDR ETFs, 2019-02 to now. Every trading day from 2025; Mon/Wed/Fri 2020-2023. 3-4 expiries about 11-66 days out, about 27 strikes each. | No intraday quotes, no sizes, no trades, no expiries under about 10 days. No QQQ, IWM, GLD, TLT, SLV, USO. A closing quote is usually wider than a midday quote, so costs here are an upper bound. One quote per day cannot show a fill inside the spread. |
| DoltHub `post-no-preference/earnings` | Earnings dates with before-open / after-close flag. | Dates are as the database holds them today; a date revised after the fact cannot be detected. |
| Alpaca option snapshots (indicative feed) | Current bid/ask for any listed contract, including GLD, TLT, USO, short-dated. | No quote history: only what we capture from now on. Indicative, 15-minute delayed, not the consolidated quote. |
| Alpaca option bars/trades | Trade prints since 2024-02. | Trades, not quotes: cannot score a spread at bid/ask. |
| Alpaca stock bars (consolidated, older than 15 minutes) | Daily and minute OHLC for signals. | - |

## The ten ideas, ranked

Rank weighs two things: prior evidence, and whether free data can test the idea at quotes now.

| # | Idea | Prior evidence | Testable at quotes now? | Action |
|---|---|---|---|---|
| 1 | Weak-close rebound expressed in SPY options (long call, or short put spread, one session) | Desk supports the stock effect; no option evidence | Yes, DoltHub daily chains 2025-2026 | **OD-001** |
| 2 | Defined-risk short volatility through earnings on the most liquid single names (short iron butterfly) | Published: implied earnings move exceeds realised on average in large names; no local evidence | Yes, DoltHub chains + earnings calendar, 2025-2026 | **OD-002** |
| 3 | Pre-earnings long straddle (implied volatility rises into the date; buy 5 sessions before, sell before the print) | Published (Gao, Xing, Zhang 2018): positive before costs | Yes, same pull as #2 | **OD-003** |
| 4 | T-568 quoted-cost map: for the T-568 spread on GLD/TLT/USO and other large ETFs, bid-side credit as a share of mid credit, taken midday | T-568's own bid-side column (negative so far) | Cross-section now via Alpaca snapshots in market hours; time series only by forward capture | next |
| 5 | Exit rules for the SPY put spread (take profit at 50% / leave at 21 days, versus hold to expiry) at quotes | Guide's SPY result t 1.92 for hold-to-expiry | Yes, DoltHub SPY 2019-2026 | next |
| 6 | Cash-secured puts and covered calls on liquid single names versus holding the stock | SPY versions inconclusive (T-54, T-55); Cboe PUT index supported (T-170) | Yes, DoltHub 2019-2026 | later |
| 7 | Cross-section: sell defined risk where implied minus historical volatility is highest, versus lowest | Index-level premium supported (T-48, T-50, T-63, T-64); cross-section untested | Yes, DoltHub chain + volatility_history | later |
| 8 | Term structure: calendar spreads when the front expiry is rich outside earnings | T-148/T-510 (index forward variance) supported at model level | Partly: 3-4 expiries per name, four quoted legs to pay | later |
| 9 | Skew: risk reversals that sell the rich put wing on sector SPDRs | T-228 (SKEW overstates tail) supported at index level | Yes, DoltHub SPDRs; low prior after Guide's sector result | later |
| 10 | Short-dated options (0-7 days) and month-end bond flows through TLT options | T-216, T-224 supported at model price only | No history of quotes anywhere free: forward capture from Alpaca snapshots only | capture design first |

## Rules for every test here

1. Registered in `LEDGER.jsonl` (append-only; a verdict is a new row, never an edit) and committed before its data is pulled.
2. Fit and hold-out split by date; the hold-out is read once.
3. Scored at quotes: buy at the ask, sell at the bid, on entry and exit. Fees: USD 0.05 per contract per side for
   regulatory and clearing fees (commission-free broker, the paper box's broker); a second column at USD 0.65 more per
   contract per side. Mid result shown only as a comparison.
4. Trial count kept in the ledger; the pass bar is corrected for it.
5. A hold-out t above 5 against a liquid market is treated as a leak until the leak is found.

## Added 2026-12-21 at the user's request: buying cheap out-of-the-money options

The question: is the chance of a large gain worth the risk of the option expiring worthless, for calls on a
bitcoin-linked stock (MSTR) when bitcoin is at a local low, and for SPY calls and puts and VIX options?
Registered as **OD-004** (four trials, hold to expiry, bought at the ask). VIX options are parked: neither free
source quotes them. A current-day table of MSTR calls (price, break-even, what bitcoin move that needs) goes in the
report as information; it is not a test and not a recommendation.

## Update 2026-12-22

See `reports/REPORT-2026-12-22.md`. DoltHub can score hold-to-expiry structures only, so ideas 1-3 as first written
are blocked; ideas 5, 6, 7 and a hold-to-expiry form of idea 2 are the ones free history can test. Ideas 1, 4 and 10
need a forward capture of Alpaca snapshots.

## Update 2026-12-22 (after reading Guide's ideas5 batch 6)

- Guide already holds the SPY bull put spread at archived bid/ask, monthly and weekly (weekly 5%/10%: +4% of max loss
  a trade, t 2.44 with expiry-month clusters; the 10-day 2%/4% version fails; DIA, XBI, KRE negative). optionsdesk
  does not repeat SPY put-spread entry variants. Idea 5 (early exits) is also unscorable on DoltHub and moves to the
  forward capture.
- Guide's cost map is quoted spreads on fund shares, not on options. Idea 4 here (option quote width on QQQ, IWM,
  GLD, TLT, USO at midday, for the put-spread structure) is therefore still open and is the next registration.
- The second open question from Mandel, a put spread as a cheaper weak-close expression than shares, is OD-001,
  blocked on history; it can only be answered by forward capture.

## Update 2026-12-22 (Mandel's note after OD-009)

Across this desk's trials and Guide's, three- and four-leg structures lose 12-17% of the mid credit to the bid/ask and
the only survivor at quotes is a two-leg SPY spread. Rule for the next registrations: one- and two-leg structures on
the tightest underlyings first (SPY; QQQ and IWM once quotes exist for them, which today means the forward capture),
and each registration states that the quoted round-trip cost as a share of premium is reported before any payoff is read.
