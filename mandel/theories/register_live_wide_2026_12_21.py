"""Pre-register T-931, the opt-in LIVE extension of the calendar sleeve to IEF (T-576) and IWM (T-567), before any real
order in those symbols exists. The user asked for it on 2026-12-21 ("build the IWM and IEF live extension"); the code
places nothing until the user adds MANDEL_LIVE_WIDE=1 to /etc/mandel-live.env. Forward only."""

import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="live-extension-ief-month-end-iwm-pre-holiday", kind="underlying-strategy", parent="T-744",
    claim="On the live Alpaca account, from the first close after the user adds MANDEL_LIVE_WIDE=1, one share of IEF bought in the closing auction the session before the month's last session and sold in the next closing auction (T-576), and one share of IWM bought in the closing auction the session before a pre-holiday session and sold in the next closing auction (T-567), fill at the official closing prints: over the first 20 IEF and IWM auction fills, mean |fill - official close| <= 1.5 bp per side with the 95% upper bound <= 2.5 bp, and at least 95% of their auction orders fill.",
    trial=dict(statistic="(a) mean |fill - official closing print| per side in bp over every filled IEF and IWM order, with its 95% upper bound; (b) share of their auction orders filled; (c, reported only) realised P&L of the closed trips beside the same trips at the official prints, by symbol",
               null="(a) mean gap > 1.5 bp or upper bound > 2.5 bp; (b) fill share < 95%",
               procedure="mandel.live.runner --live with MANDEL_LIVE_WIDE=1: the close phase (15:40 ET, 'cls', shut 10 minutes before the calendar close) adds IEF and IWM targets from mandel.live.wide.monthend_target and prehol_target to the T-744 loop, after QQQM and SPYM; reconcile books fills and Yahoo's official prints; tracker.split_wide scores the IEF and IWM rows apart from T-744 (T-744's QQQM/SPYM statistic is untouched)",
               data="the live journal (live/journal branch), print.official rows (Yahoo chart, keyless)",
               min_n=20,
               pass_="(a) and (b) at 20 IEF/IWM fills: mean gap <= 1.5 bp, upper <= 2.5 bp, fill share >= 95%. (c) is not a pass criterion: about 12 month-end and 9 pre-holiday trips a year at one share are noise by construction; the return claims stay with T-576 and T-567 on paper",
               controls="one share per symbol whatever the account holds (about $95 IEF, $230-250 IWM, each held one night); never borrows, and cash goes to QQQM and SPYM first (the extension comes last in the loop); the same HALT (pooled realised plus unrealised loss over $40), KILL, clock-skew and resting-order guards as T-744; the opt-in line is the user's alone and the default is off; the paper wide sleeve's IEF and IWM legs continue unchanged on the paper account; known caveat recorded at registration: T-576's month-end excess has decayed toward 0 since 2024 and T-911 (bond month-end decay) is inconclusive, so this is an execution test, not a return bet"),
    blocked="T-744 armed and running, then the user adding MANDEL_LIVE_WIDE=1 to /etc/mandel-live.env, then 20 IEF/IWM auction fills (about a year)",
    why="the paper venue runs no auctions, so T-576's and T-567's fill criteria (<= 1.5 bp at 10 events) cannot be measured on paper; one-share live closing-auction orders measure them at a cost a total loss does not matter to.")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}, E["slug"]
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    assert tid == "T-931", tid                     # mandel.live.tracker names this id
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"],
                            "origin": [E["parent"], "T-576", "T-567", "user request 2026-12-21: IWM and IEF live extension"],
                            "trial": trial, "experiments": [], "testable_now": False, "status": "blocked",
                            "blocked_on": E["blocked"], "results": [],
                            "notes": f"pre-registered live execution test (parent {E['parent']}) on 2026-12-21 before any real IEF/IWM order: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "from": E["parent"], "hash": _hash(E["claim"], trial), "known_days": 0,
                                             "basis": "live-extension-2026-12-21",
                                             "decision": "built at the user's request 2026-12-21; off until the user adds MANDEL_LIVE_WIDE=1; Mandel sets no switch"},
                    actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
