"""Pre-register T-932, the quoted-cost check of the miners overnight trade (T-891/T-918), before any quote is fetched.
The user said "yes set up the miners spread check" on 2026-12-21; deploy/quotes/run.sh fetches the quotes on the box."""

import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="miners-overnight-quoted-cost", kind="market-structure", parent="T-891",
    claim="The miners overnight trade survives its quoted costs: (a) from 2024-01 to the last session fetched, the equal-weight GDX+GDXJ+SIL quoted half-spread, averaged over the last valid quote before the close and the first valid quote at or after 09:31 ET, is at most 3.0 bp per side; and (b) from 2018-01 on, the basket's nightly close-to-open log return (Yahoo prints, dividends added back as in T-891) minus that night's cost (half-spread of the prior close quote plus half-spread of the 09:31 quote, averaged over the three funds) has a positive mean with NW t >= 1.65.",
    trial=dict(statistic="(a) mean quoted half-spread in bp per side, equal-weight over GDX, GDXJ, SIL and over the close and 09:31 quotes, 2024-01 on; (b) mean nightly net = basket overnight log return - (close half-spread on t-1 + open half-spread on t), NW t with 5 lags, 2018-01 on; reported: the same net after beta x SPY's same-night return (T-891's betas), the per-fund spreads by year, the share of nights with no valid quote",
               null="(a) mean half-spread > 3.0 bp; (b) mean net <= 0 or NW t < 1.65",
               procedure="mandel.data.alpaca_quotes on the paper box (deploy/quotes/run.sh): per session, the first valid SIP quote (bid > 0, ask > bid) at or after 09:31:00 ET and the last valid quote before the calendar close, reduced to spread_bp = 1e4*(ask-bid)/mid; rows pushed to branch capture/quotes; nights missing either quote for a fund use the other two funds and are counted; Yahoo overnight returns from the archive as in T-891",
               data="Alpaca market-data v2 historical quotes, SIP feed (free plan, the paper account's keys on the box); Yahoo daily prints",
               min_n=1500,
               pass_="(a) and (b) both. A pass moves the miners trade to a paper arm and a one-share live criterion; a fail on (a) alone means the trade must be run in the auctions (MOC/MOO), where the quote spread is not paid, and is retested on auction fills; a fail on (b) parks the live path",
               controls="the quote spread is an upper bound on the cost of an auction order, which crosses at one price; the 09:31 quote is a minute after the opening cross, so (b) also moves the first minute into the overnight leg (T-920 measures that separately); locked and crossed quotes dropped; registered before any quote was fetched"),
    blocked="the user running deploy/quotes/run.sh on the paper box (said yes 2026-12-21); about an hour of reads, then the capture/quotes branch",
    why="T-891 and T-918 are the strongest new overnight results (about 6 bp a night raw at an assumed 2 bp a side); whether a retail account can keep them depends on the real quoted spread of three mid-liquidity ETFs at the close and the open, which no keyless source records.")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}, E["slug"]
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"],
                            "origin": [E["parent"], "T-918", "T-920", "user request 2026-12-21: miners spread check"],
                            "trial": trial, "experiments": [], "testable_now": False, "status": "blocked",
                            "blocked_on": E["blocked"], "results": [],
                            "notes": f"pre-registered 2026-12-21 before any quote was fetched: {E['why']}"})
    for t in reg["theories"]:
        if t["id"] == "T-920":
            t["blocked_on"] = "the user running deploy/quotes/run.sh on the paper box (said yes 2026-12-21; the paper account's keys serve the free SIP history)"
    Ledger().append("theory.preregistered", {"id": tid, "from": E["parent"], "hash": _hash(E["claim"], trial), "known_days": 0,
                                             "basis": "quote-cost-2026-12-21",
                                             "decision": "user said yes to the miners spread check 2026-12-21; reads only, paper keys, derived rows pushed"},
                    actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
