"""Pre-register the Kalshi leaderboard study before any account history is read (user request 2026-12-22)."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="kalshi-leaderboard-top50-persistence-and-style", kind="market-structure",
    claim="Accounts in the top 50 of Kalshi's 30-day profit leaderboard on 2026-12-22, in each of the crypto, commodities, finance and sports lists that the public endpoint serves, are profitable again over the following 30 days more often than chance: skill, not a 30-day draw.",
    trial=dict(statistic="judged: per list, the share of the 2026-12-22 top-50 accounts whose next-30-day profit is positive, read from the same public leaderboard and profile data on 2027-01-21, against 0.5 by a one-sided binomial test, Holm over the lists served; and the rank correlation between the two periods' profit. Descriptive, not judged: per account from whatever public history is visible on 2026-12-22, category and series mix, price band bought, time to close at entry, holding time, maker or taker where shown, order size, the share of profit from the three best trades, combo share, time of day, and clustering around scheduled releases",
               null="share positive <= 0.5 in every list",
               procedure=("Snapshot each list's top 50 on 2026-12-22 (nickname, rank, value) before any account history is read; anonymous accounts are kept in the snapshot and counted as unreadable if their next period cannot be seen. "
                          "Pull each account's visible public history at one call per 60 seconds or slower from one process; any 401, 403 or 429 ends the pull with no retry. Account names stay in a local-only bundle; reports use a salted hash. "
                          "The descriptive tables are built once from that pull. Each pattern shared by at least five of an account list's readable top 50 is written as a strategy hypothesis in the desk's own terms and registered separately before it is tested on public market data. "
                          "On 2027-01-21 the lists are read again once and the judged statistic computed; an account absent from the later top list is scored from its profile if visible, else counted as not positive"),
               data="Kalshi's public social leaderboard and profile endpoints (keyless website API); the venue's public market data for the follow-on tests",
               min_n=100,
               pass_="at least one list with share positive >= 0.65 and Holm-adjusted p < 0.05 over at least 100 scored accounts in all. A pass says winners persist; it does not make copying them a strategy (EDGE_VERDICT Result 18: copying informed wallets loses the fee at any delay)",
               controls="registered 2026-12-22 after one probe call that returned only nicknames, ranks and values, and before any account history was read; a top-50 list is a survivor sample, so every descriptive table is reported beside the profit concentration of the same accounts and nothing descriptive is called an edge; an account whose three best trades carry over half its profit is labelled draw-like; counting an unseen account as not positive biases against the claim; if the endpoint serves no per-account history the descriptive part is reported as not possible rather than inferred"),
    why="the user asked on 2026-12-22 to study Kalshi's 30-day leaderboards for crypto, commodities, finance and sports, to learn how winning accounts trade and build the desk's own strategies from it, not to copy them")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"], "origin": ["user-2026-12-22-kalshi-leaderboard"],
                            "trial": trial, "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [],
                            "notes": f"pre-registered 2026-12-22: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "hash": _hash(E["claim"], trial), "known_days": 0, "basis": "kalshi-leaderboard-2026-12-22", "family_cells": 4}, actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
