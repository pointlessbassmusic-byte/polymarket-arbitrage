"""Register T-1096..T-1099, new pre-match rules for tennis and table tennis. Run once, before any outcome is read by them."""
import json
from pathlib import Path

from mandel.ledger import Ledger

P = Path(__file__).with_name("registry.json")
SEEN = " The matches were used before by T-992, T-993, T-996 and T-997 for other questions; the number of matches each trait covers was counted beforehand, no result by trait was read. A pass is repeated on the sports desk's unread months before any paper arm. Rule fixed in advance, one cell, nothing selected."
BAR = "n >= 150, mean above zero with t >= 2.5 (the harder of clustering by hour and by day) and above zero in both periods; a mean at or below zero is not_supported; anything else inconclusive"
DATA = "pmus-rackets-minute-2026-12-22 (44 days, 2026-09-15 to 2026-12-21, split 2026-11-11), pmus-tennis-results-2026-12-22 for loads only"


def th(i, slug, claim, proc, prior, h, blocked=""):
    return {"id": i, "slug": slug, "kind": "sports", "claim": claim, "origin": ["user request 2026-12-26: try new tennis and table tennis strategies"],
            "trial": {"statistic": "mean cents a share (T-1096: a match with a fill), net of the fee, voids at what they paid", "null": "mean <= 0", "procedure": proc + SEEN, "data": DATA, "min_n": 150, "pass": BAR,
                      "controls": f"Reported beside it: the result against the mid without costs, and both periods. Nothing here touches a live or paper size. Prior {prior}."},
            "experiments": [h], "testable_now": True, "status": "untested", "blocked_on": blocked, "results": [], "parent": "T-992", "notes": "pre-registered 2026-12-26"}


ASK = " Buy at the ask on the last two-sided quote at least 2 minutes before the listed start, spread 3c or less, price 5c to 95c, fee 0.0695 x p x (1-p), hold to the end."
T = [
    th("T-1096", "rackets-quote-both-sides-of-wide-books", "On Polymarket US tennis or table tennis, bidding on both players before the start when the book is at least 5c wide earns more than zero per match filled.",
       "In the 30 minutes before the start, at the first minute with the two asks summing to 1.05 or more and a mid of 10c to 90c, bid 2c under the mid on both sides, rounded down. No fee. A side counts as filled only if its ask later comes to the bid, up to 2 minutes before the start. Whatever filled is held to the end. Each sport judged; with two sports a pass needs t >= 2.8.", 0.10, "b38_two_sided"),
    th("T-1097", "tennis-tired-player", "On Polymarket US tennis singles, a player who played three sets in the previous 30 hours is priced too high against one who did not.",
       "Tired means a finished match of three sets or more that was scheduled 4 to 30 hours earlier. When exactly one player is tired, take the other." + ASK, 0.08, "b38_tired"),
    th("T-1098", "tennis-class-drop", "On Polymarket US tennis singles, a player who has been playing at a higher level is priced too low against one who has not.",
       "Levels: ATP and WTA 2, ITF 1, UTR 0. When one player has three or more finished matches above the level of this event in 90 days and the other has none, take the first." + ASK, 0.08, "b38_class_drop"),
    th("T-1099", "tennis-back-from-a-break", "On Polymarket US tennis singles, a player back from four weeks or more without a match is priced too high against an active one.",
       "When one player's last finished match on the venue was 28 days ago or more and the other's 10 days ago or less, take the active one. Both need a match on record since 2026-07." + ASK, 0.08, "b38_layoff"),
]
if __name__ == "__main__":
    raw = json.loads(P.read_text())
    rows = raw if isinstance(raw, list) else raw["theories"]
    have = {t["id"] for t in rows}
    assert not have & {t["id"] for t in T}, "already registered"
    rows.extend(T)
    P.write_text(json.dumps(raw, indent=1, ensure_ascii=False) + "\n")
    L = Ledger()
    for t in T:
        print(L.append("theory.registered", {"theory": t["id"], "claim": t["claim"], "procedure": t["trial"]["procedure"], "pass": t["trial"]["pass"]}, actor="mandel").seq)
