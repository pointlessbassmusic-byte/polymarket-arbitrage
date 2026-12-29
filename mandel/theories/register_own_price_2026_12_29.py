"""Register T-1169 (does a coin's own move pay at the ask on months T-1140 never read?) and approve its job, before any price is read."""
import hashlib
import json
from pathlib import Path

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

D = Path(__file__).parents[1] / "live" / "kalshi_jobs"
H = {f: hashlib.sha256((D / f).read_bytes()).hexdigest() for f in ("t1169_own_price.py", "t1169_moves.json")}
T = {
    "id": "T-1169", "slug": "own-move-at-the-ask-later-months", "kind": "underlying-strategy",
    "claim": "On Kalshi 15-minute BTC, ETH and SOL markets from 2026-10-28 to 12-26, at minute 3 and outside runs of three, buying at the ask the side that T-1140's frozen slopes say is worth more than the ask and the taker fee makes money after that fee.",
    "origin": ["T-1140", "T-1139"],
    "trial": {
        "statistic": "mean of 100 x (won) less the ask less the taker fee, cents a contract, one row a purchase; t the smaller of window and day clustering",
        "null": "mean at or below zero, or t below 2.0",
        "procedure": f"mandel/live/kalshi_jobs/t1169_own_price.py, sha256 {H['t1169_own_price.py']}; moves from t1169_moves.json, sha256 {H['t1169_moves.json']}. Slopes 0.03086 (own) and 0.01643 (peers) are T-1140's, fitted on January to October. Read once, when the status is complete.",
        "data": "Kalshi results (PS-039's list) and one-minute candles through the server's read-only reader; Coinbase one-minute candles.",
        "min_n": 400,
        "pass": "mean above zero with t at least 2.0, 400 purchases, both halves above zero. Fewer than 400: inconclusive. A pass earns a paper copy on the live book, not money.",
        "controls": "Other tests priced some of these weeks after runs of three; windows outside runs were read only for gaps and leans. The ask is that of the candle's close at the moment of the look, so the ask one minute later is printed too. Coinbase is not the settlement index. The January to October row is printed and proves nothing: the slopes come from it.",
    },
    "experiments": [], "testable_now": False, "status": "blocked", "blocked_on": "the next server round (the job is built, tested and approved)",
    "results": [], "parent": "T-1140", "notes": "pre-registered 2026-12-29 before any price of this rule was read. Prior 0.12: the spread and fee take about 2c and only moves of about a unit or more clear it.",
}

if __name__ == "__main__":
    raw = json.loads(REGISTRY.read_text())
    assert T["id"] not in {t["id"] for t in raw["theories"]}, "already registered"
    raw["theories"].append(T)
    save_registry(raw)
    L = Ledger()
    print(L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
    row = L.append("note.recorded", {"topic": "job approved for the read-only Kalshi reader", "theories": ["T-1169"], "files": H, "text": "GET only, about 600 calls, more if part of the span has passed the venue's cutoff; at most 9,500 a run. Needs ps035_job, ps039_job, t1139_gap_rule, t1140_own_move and t1140_moves.json beside it."}, actor="mandel").seq
    root = Path(__file__).parents[2]
    with (root / "deploy/kalshi/approved_jobs.sha256").open("a") as f:
        f.write(f"# T-1169: a coin's own move, bought at the ask on later months. GET only. Ledger row {row}.\n" + "".join(f"{v}  {k}\n" for k, v in H.items()))
    p = root / "tests/test_deploy_kalshi.py"
    s = p.read_text()
    i = s.index('    "speed_prints.py": {')
    p.write_text(s[:i] + "".join(f'    "{k}": {{"{v}"}},\n' for k, v in H.items()) + s[i:])
    print("job", row)
