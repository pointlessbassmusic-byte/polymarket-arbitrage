"""Pre-registration OD-010 (user question 2026-12-22: what if we focus on far out-of-the-money options). Written before any
0.10- or 0.05-delta row was scored. Already seen: OD-004 and OD-005 results at 0.20 delta on the same entry dates."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger
from register_2026_12_21 import COMMON

R = dict(id="OD-010", title="Buying far out-of-the-money options (0.10 and 0.05 delta), about 45 days, held to expiry, at the ask",
  claim="Buying an option whose delta is about 0.10 or about 0.05 at its quoted ask and holding it to expiry returns more than its "
        "cost on average.",
  sample="the entry dates, expiry rule and settlement of OD-004 and OD-005, unchanged. SPY calls and puts from Mandel's archive "
         "2020-01 to 2026-10. Bitcoin-linked calls: MSTR 2020-01 to 2021-09 as the fit, MARA and COIN 2024-06 to 2026-10 as the "
         "hold-out (the only split this coverage allows).",
  procedure="Contract: the delta closest to the target (0.10 or 0.05; negative for puts) in the chosen expiry. If the closest listed "
            "delta is outside half to one-and-a-half times the target, the entry is excluded and counted: the thin grid does not "
            "always list a strike that far out. The ask must be positive; a zero bid is allowed, since the trade only buys. "
            "r = (100 x (payoff - ask) - 0.05) / (100 x ask). Six trials: SPY call 0.10, SPY call 0.05, SPY put 0.10, SPY put 0.05, "
            "bitcoin-linked call 0.10, bitcoin-linked call 0.05.",
  statistic="mean r and its t (months as the unit for the pooled MARA/COIN set); share finishing in the money; mean r without the "
            "best entry; mean ask in USD",
  split="SPY: fit 2020-2023, hold-out 2024-2026. Bitcoin-linked: as stated above. Hold-outs read once",
  null="hold-out mean r <= 0, or t < 2.85, or fit mean r <= 0", pass_bar="all three parts rejected, per trial",
  comparison="the same at the mid; half-spread as a share of the mid",
  family="far out-of-the-money: 6 trials; desk total 21 planned; bar t >= 2.85 (one-sided p about 0.0022, under 0.05/21)",
  limits="a 0.05-delta option pays in roughly one month in twenty, so 30 to 50 months hold only one to three paying months and the "
         "average is decided by them: this sample cannot confirm a positive edge and can only weakly reject one. Hold to expiry "
         "only. " + COMMON["limits"])
if __name__ == "__main__":
    print(ledger.append("registration", {**COMMON, **R})["hash"], R["id"])
    print(ledger.append("trial_count", {"planned": 21, "run": 13, "note": "OD-010 registered before its scoring"})["hash"])
