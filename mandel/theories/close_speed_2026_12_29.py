"""Record the one registered read of T-976, T-977 and T-982 (origin/kalshi/status f63b149), made after T-1187 had checked the formula. Run once."""
import json
import subprocess

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

SRC = "origin/kalshi/status f63b149, speed.json"

if __name__ == "__main__":
    j = json.loads(subprocess.run(["git", "show", "f63b149:speed.json"], capture_output=True, check=True).stdout)
    a, o, n = j["t976_last_minute"], j["t982_first_seconds"], j["t977_jumps"]
    assert (a["VERDICT"], o["VERDICT"], n["VERDICT"][:12]) == ("NOT SUPPORTED", "NOT SUPPORTED", "INCONCLUSIVE") and a["all"]["entries"] == 785
    raw = json.loads(REGISTRY.read_text())
    R = {t["id"]: t for t in raw["theories"]}
    assert R["T-1187"]["status"] == "supported"                           # the formula was checked first
    for i, s in (("T-976", "not_supported"), ("T-982", "not_supported"), ("T-977", "inconclusive")):
        assert R[i]["status"] == "blocked"
        R[i].update(status=s, blocked_on="", results=[SRC])
    save_registry(raw)
    L = Ledger()
    add = lambda t, v, stat, text: print(t, L.append("child.report", {"child": "server job", "tests": [t], "theories": [t], "verdict": v, "source": SRC, "judged": stat, "text": text}, actor="mandel").seq)
    pick = lambda x: {k: v for k, v in x.items() if k != "other_lags"}
    add("T-976", "not_supported", pick(a), "Buying in the last 50 seconds when our chance beat the price by the fee and 3c lost 3.3c a contract (785 entries, t -2.2), in both coins and both halves. T-1187 had just shown the formula itself is right on real settlements, so this is not a broken formula: where the two disagree, Kalshi's price is much the better (Brier 0.054 against 0.105, slope -0.26, below zero). Seeing the index two seconds late is not the reason either, as no delay lost as much.")
    add("T-982", "not_supported", pick(o), "Buying 2 to 30 seconds after the open when our chance beat the price by the fee and 2c lost 2.3c after a minute (6,984 entries, t -11.8), about the cost of trading; the gap says nothing about the next minute (slope -0.05, interval spans zero). The sweep asked for T-1183 to be read first as a guard against a false pass; this is a clear loss, so the guard is not needed. T-1183 stays registered.")
    add("T-977", "inconclusive", n, "Only 1 of 428 jumps had a trade between 10c and 90c on both sides of it, against 250 needed: a large move in the last half minute nearly always leaves the result settled. The question cannot be read this way on these two coins, and is not asked again.")
    print(L.append("theory.note", {"theories": ["T-1183", "T-1166"], "topic": "what T-982 says about them", "day": "2026-12-29", "text": "T-982 finds no slow opening price to buy, so a pass for either is less likely. Their claims, bars and priors stay as registered."}, actor="mandel").seq)
