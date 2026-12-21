"""Pre-registrations OD-001..OD-003, written 2026-12-21 before any option price for these tests was read. What had been
looked at: the SHAPE of one SPY chain (expiries, strike count), twelve AAPL earnings dates, and five SPY daily bars."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger

COMMON = dict(
    data="DoltHub post-no-preference/options option_chain (end-of-day bid, ask, delta per contract; CC BY-SA 4.0); "
         "DoltHub post-no-preference/earnings earnings_calendar; Alpaca consolidated daily SPY bars (raw) for the session "
         "calendar and the signal",
    scoring="every leg bought at its quoted ask and sold at its quoted bid, at entry and at exit; USD 0.05 per contract "
            "per side for regulatory and clearing fees; a second column adds USD 0.65 per contract per side; the mid-to-mid "
            "result is shown as a comparison only and decides nothing",
    missing="an event with a missing chain, strike or a non-positive bid or ask on any leg at entry or exit is excluded and "
            "counted by reason, never filled from another day or source",
    split="fit = entries dated 2025; hold-out = entries dated 2026. The hold-out is read once, by the run that writes the verdict",
    family="optionsdesk first program: 5 planned trials (OD-001 A and B, OD-002 short and long, OD-003). Pass bar t >= 2.5 "
           "(one-sided p about 0.006, under 0.05/5). A hold-out t above 5 is treated as a leak and audited before any verdict",
    limits="end-of-day quotes only, no sizes, one-lot assumed fillable at the quote; closing quotes are wider than midday "
           "quotes so cost is an upper bound; 2025-2026 is one market regime; deltas are the database's own model deltas")

REG = [
 dict(id="OD-001", title="Weak-close rebound in SPY options, one session, at quotes",
      claim="On sessions where SPY's internal bar strength (close-low)/(high-low) is below 0.2, an option position opened "
            "at that close and closed at the next close makes money at quoted prices after fees, and makes more than the "
            "same position on other days.",
      sample="every SPY session t from 2025-01-02 to 2026-12-17 with a DoltHub SPY chain on t and on the next session",
      procedure="Entry expiry: the earliest expiration in day t's chain at least 7 calendar days after t+1. "
                "A (long call): the call whose delta is closest to 0.50; buy at t's ask, sell at t+1's bid. "
                "B (bull put credit spread): short the put whose delta is closest to -0.30, long the put with a lower strike "
                "whose delta is closest to -0.15; open at short bid minus long ask, close at short ask minus long bid. "
                "The fit picks A or B by the larger signal-day t; the hold-out is read for that one.",
      statistic="mean P&L in USD per contract (A) or per spread (B) on signal days, its t; Welch t of signal days against "
                "all other days",
      null="hold-out signal-day mean <= 0, or its t < 2.5, or Welch t < 2.0, or the chosen structure's fit mean <= 0",
      pass_bar="all four parts of the null rejected",
      comparison="mid-to-mid P&L; SPY close-to-close minus 2 bp on the same days; quoted round-trip cost per structure"),
 dict(id="OD-002", title="Iron butterfly through earnings on 30 liquid names, at quotes",
      claim="A defined-risk short-volatility position (short iron butterfly) opened at the last close before an earnings "
            "announcement and closed at the first close after it makes money at quoted prices after fees.",
      sample="earnings_calendar rows dated 2025-01-06 to 2026-12-11 with a before-open or after-close flag for AAPL MSFT "
             "NVDA AMZN GOOGL META TSLA AMD NFLX AVGO JPM BAC XOM WMT DIS INTC BA CRM ORCL COST HD UNH V MA PYPL MU QCOM "
             "CSCO C GS (list fixed here). Entry day E = the date itself if after close, the previous session if before "
             "open; exit day X = the session after E. Rows with any other flag are excluded and counted.",
      procedure="Expiry: the earliest expiration in E's chain at least 2 calendar days after X. Body strike K0: the call "
                "delta closest to 0.50 (put at the same strike). Wings: the call above K0 with delta closest to 0.20, the "
                "put below K0 with delta closest to -0.20. Short side: credit = body bids minus wing asks at E, debit to "
                "close = body asks minus wing bids at X, r = (100 x (credit - debit) - fees) / max loss, max loss = 100 x "
                "(wider wing - credit); an event with credit <= 0 or max loss <= 0 is excluded and counted. Long side "
                "(mirror): pay body asks minus wing bids at E, receive body bids minus wing asks at X, r = P&L / debit. "
                "The fit picks the side with the larger t; the hold-out is read for that one.",
      statistic="mean r; t computed across entry dates after averaging events that share an entry date",
      null="hold-out mean r <= 0, or date-clustered t < 2.5, or the chosen side's fit mean <= 0",
      pass_bar="all three parts of the null rejected",
      comparison="mid-to-mid r for both sides; quoted round-trip cost as a share of the mid credit"),
 dict(id="OD-003", title="Pre-earnings long straddle (run-up), at quotes",
      claim="An at-the-money straddle that spans an earnings date, bought 5 sessions before the last pre-announcement "
            "close and sold at that close (before the announcement), makes money at quoted prices after fees.",
      sample="the same events as OD-002. P = the session 5 sessions before E.",
      procedure="Expiry: the earliest expiration in P's chain at least 2 calendar days after X. Strike: call delta closest "
                "to 0.50 on P, put at the same strike. Buy both at P's asks, sell both at E's bids. "
                "r = (100 x (bids at E - asks at P) - fees) / (100 x asks at P). No selection step.",
      statistic="mean r; t across entry dates P after averaging events that share one",
      null="hold-out mean r <= 0, or date-clustered t < 2.5, or fit mean <= 0",
      pass_bar="all three parts of the null rejected",
      comparison="mid-to-mid r; quoted round-trip cost as a share of the premium"),
]

if __name__ == "__main__":
    have = {r["body"].get("id") for r in ledger.rows() if r["kind"] == "registration"}
    for r in REG:
        assert r["id"] not in have, r["id"]
        print(ledger.append("registration", {**r, **COMMON})["hash"], r["id"])
    print(ledger.append("trial_count", {"planned": 5, "run": 0, "note": "before any test data"})["hash"])
