"""Record the one registered read of T-1139, T-1140 and T-1142 from the server's summaries (origin/kalshi/status 17983da). Run once."""
import json
import subprocess

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

SRC = "origin/kalshi/status 17983da"
load = lambda f: json.loads(subprocess.run(["git", "show", f"17983da:{f}"], capture_output=True, check=True).stdout)

if __name__ == "__main__":
    a, b = load("t1139.json")["score"], load("t1140.json")
    assert a["VERDICT"] == "TOO FEW" and b["t1140"]["VERDICT"] == "PASS" and b["t1142"]["VERDICT"] == "NOT SUPPORTED"
    raw = json.loads(REGISTRY.read_text())
    R = {t["id"]: t for t in raw["theories"]}
    for i, s, f in (("T-1139", "inconclusive", "t1139.json"), ("T-1140", "supported", "t1140.json"), ("T-1142", "not_supported", "t1140.json")):
        assert R[i]["status"] == "blocked"
        R[i].update(status=s, blocked_on="", results=[f"{SRC}, {f}"])
    save_registry(raw)
    L = Ledger()
    add = lambda t, v, stat, text: print(t, L.append("child.report", {"child": "server job", "tests": [t], "theories": [t], "verdict": v, "source": f"{SRC}", "judged": stat, "text": text}, actor="mandel").seq)
    add("T-1139", "inconclusive", {k: a[k] for k in ("judged", "first_half", "second_half", "less_same_price_twins", "buy_at_the_ask_after_fee", "bid_every_order", "bid_filled_on_touch", "bid_filled_through", "by_coin")},
        "Formally too few: 3,389 signals of the 3,500 needed, and every price of the ten months is read, so the count cannot grow on this span. The number itself is no help to the arm: +0.17c against the mid (t 0.2), halves -2.49c and +1.12c, 0.69c worse than the same coin at the same price without a gap, -2.09c for a buyer at the ask after the fee (t -2.8), -2.59c for a bid that a later price went through (t -3.0). Speaks for BTC, ETH and SOL only; the arm's other coins are unread. Reported to the user as evidence against the arm in these three coins, as registered.")
    add("T-1140", "supported", {k: b["t1140"][k] for k in ("judged", "first_half", "second_half", "by_coin", "placebo_window_before")},
        "At minute 3 a coin's own move is worth 3.1c a unit beyond Kalshi's mid (t 5.8) and the peers' move 1.6c; the difference is 1.4c (t 2.35), positive in both halves (0.3c and 2.1c) and in all three coins. Holm with T-1139 on the same rows: p 0.019 times two is 0.038, still a pass. Not a trade: the spread and the taker fee are about 2c, so only large moves could pay. That is a new question with its own later data.")
    add("T-1142", "not_supported", b["t1142"], "Gaps where the coin stood still are not worse than gaps where it moved: +0.48c against -1.14c raw; the banded difference is +9.2c with an error of 18c and few matches. No skip rule follows.")
