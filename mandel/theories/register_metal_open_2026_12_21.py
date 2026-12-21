"""Pre-register the gold/silver quote-open night (after T-934 said 'metal night' and T-935 put most of the metals drift in
GLD's opening print), before GLD and SLV quotes are fetched by deploy/quotes/run.sh."""

import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="gld-slv-overnight-quote-open", kind="market-structure", parent="T-935",
    claim="From 2018-01 to the last session fetched, the equal-weight GLD+SLV night measured to the 09:31:00 ET NBBO midpoint (log(mid_0931 / Yahoo close_{t-1}) with dividends none and the sponsor fee added back) has a positive mean with NW t >= 2.0 and keeps at least half of the same nights' Yahoo close-to-first-trade mean.",
    trial=dict(statistic="mean nightly log(mid_0931_t / close_{t-1}) + fee accrual (GLD 0.40%, SLV 0.50% a year by calendar day), equal-weight GLD+SLV, NW t (5 lags); ratio to the same nights' close-to-open mean; reported per fund, by half (2018-2022, 2023 on), and 09:30:30 mid as a sensitivity",
               null="mean <= 0, or NW t < 2.0, or ratio < 0.5",
               procedure="mandel.data.alpaca_quotes rows (open_mid_bp against the official close, open_lag_s, spreads) from branch capture/quotes; nights missing a fund's quote use the other and are counted; locked or crossed quotes dropped",
               data="Alpaca market-data v2 historical quotes, SIP feed (the paper account's keys on the box); Yahoo daily prints",
               min_n=1500,
               pass_="mean > 0 with NW t >= 2.0 and ratio >= 0.5. A pass makes GLD/SLV the vehicle for the metals night (cheaper than the three miners ETFs, T-932); a fail with a positive first-trade night says the metals drift is the opening print and parks the metals overnight live path",
               controls="registered before any GLD or SLV quote is fetched; T-934's frozen betas and T-935's NAV night are the reasons, not inputs; the 09:31 mid is a minute after the opening cross"),
    blocked="the user running deploy/quotes/run.sh on the paper box (said yes 2026-12-21; GLD and SLV added to its symbols 2026-12-21 before the run)",
    why="T-934 (X-12b41e8f) attributes the miners night to GLD/SLV; T-935 (X-acea46b7) finds the GLD NAV night only +1.65 bp (t 0.87) against +4.79 bp close-to-open, so the open print carries most of it.")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}, E["slug"]
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"],
                            "origin": [E["parent"], "T-934", "T-920", "T-932"],
                            "trial": trial, "experiments": [], "testable_now": False, "status": "blocked",
                            "blocked_on": E["blocked"], "results": [],
                            "notes": f"pre-registered 2026-12-21 before any GLD/SLV quote was fetched: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "from": E["parent"], "hash": _hash(E["claim"], trial), "known_days": 0,
                                             "basis": "metal-night-2026-12-21",
                                             "decision": "rides the spread check the user said yes to on 2026-12-21; reads only"},
                    actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
