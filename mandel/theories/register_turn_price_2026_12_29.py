"""Register T-1166 (is the head start T-1165 found already in Kalshi's price?) and approve its job, before any price is met with a score."""
import hashlib
import json
from pathlib import Path

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

D = Path(__file__).parents[1] / "live" / "kalshi_jobs"
H = {f: hashlib.sha256((D / f).read_bytes()).hexdigest() for f in ("t1166_turn_price.py", "t1166_scores.json")}
T = {
    "id": "T-1166", "slug": "turn-model-against-the-price", "kind": "market-structure",
    "claim": "On Kalshi 15-minute BTC, ETH and SOL markets in 2026, after three or more same-way windows, the reversal side settles at least 1.5c above its first-minute mid in the third of runs T-1165's model ranks highest, and by at least 1.5c more than in the lowest third.",
    "origin": ["T-1165", "T-1130", "PS-039"],
    "trial": {
        "statistic": "mean of 100 x (won or not) less the reversal side's mid, cents, clustered by window start: the model's top third, and top less bottom",
        "null": "top less bottom at or below zero: the price already holds what the model knows",
        "procedure": f"mandel/live/kalshi_jobs/t1166_turn_price.py, sha256 {H['t1166_turn_price.py']}, on PS-039's stored prices; scores from t1166_scores.json, sha256 {H['t1166_scores.json']}, model and cuts frozen on bitcoin 2022 to 2025. No new request.",
        "data": "PS-039's stored results and first-minute prices, on the server: 16,112 windows, small and big runs by size, 2026-01 to 12-26.",
        "min_n": 2500,
        "pass": "top third at least 1.5c with t at least 2.24, top less bottom at least 1.5c with t at least 2.24, both halves of the top third above zero. Refuted when the difference plus 1.96 standard errors is below 1.5c. A buyer's row after the ask and the fee is printed and decides nothing.",
        "controls": "The prices were read before by size (T-1130: big runs 3.5c, small 0.9c), never by this score. After T-1165 was read, a descriptive cut showed that its whole gain is the move of the last minute before the open, which sets the strike's distance from spot and which anyone can see at the open; so the expected answer is that the price holds it.",
    },
    "experiments": [], "testable_now": False, "status": "blocked", "blocked_on": "the next server round (the job is built, tested and approved; it makes no request)",
    "results": [], "parent": "T-1165", "notes": "pre-registered 2026-12-29 before any price was met with a score. Prior 0.10.",
}

if __name__ == "__main__":
    raw = json.loads(REGISTRY.read_text())
    assert T["id"] not in {t["id"] for t in raw["theories"]}, "already registered"
    raw["theories"].append(T)
    save_registry(raw)
    L = Ledger()
    L.append("note.recorded", {"topic": "T-1165, descriptive cut after the read", "day": "2026-12-29", "theories": ["T-1165"], "text": "Top third less biggest third by size, five coins 2026: all inputs +2.13 points; without the last minute -0.88 (-2.13 to +0.42); without the last five minutes -0.93; the last minute alone +2.77. A window starts from the mean of the minute before it, so a late move is a head start visible at the open. Volume, trend, hour, day and volatility added nothing. No change to any bet follows."}, actor="mandel")
    print(L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
    row = L.append("note.recorded", {"topic": "job approved for the read-only Kalshi reader", "theories": ["T-1166"], "files": H, "text": "Makes no request. Reads PS-039's stored files and writes one summary. Needs ps035_job, ps039_job and ps039_sizes.json beside it."}, actor="mandel").seq
    root = Path(__file__).parents[2]
    with (root / "deploy/kalshi/approved_jobs.sha256").open("a") as f:
        f.write(f"# T-1166: is the head start already in the price? No request; reads PS-039's stored files. Ledger row {row}.\n" + "".join(f"{v}  {k}\n" for k, v in H.items()))
    p = root / "tests/test_deploy_kalshi.py"
    s = p.read_text()
    i = s.index('    "speed_prints.py": {')
    p.write_text(s[:i] + "".join(f'    "{k}": {{"{v}"}},\n' for k, v in H.items()) + s[i:])
    print("job", row)
