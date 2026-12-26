"""SDT-035, scored from the SDT-020 recorder's file. Shows only the count until the registered reads.   python3 imbalance_score.py"""
import json

from common import DATA
from explore_util import fee

T0, EARLY, FINAL = 1798321638, 400, 1000


def bet(m):
    """(price, middle, won) for a match that fits the rule, 'void' for one without a clean result, else None."""
    q = m.get("l")
    if not q or not q.get("bid_sz") or not q.get("ask_sz") or m["start"] <= T0:
        return None
    big, small = max(q["bid_sz"], q["ask_sz"]), min(q["bid_sz"], q["ask_sz"])
    if not 0 < q["ask"] - q["bid"] <= .05 + 1e-9 or not 0 <= m["pre_t"] - q["t"] <= 1200:
        return None
    if big < 200 or small < 1 or big < 10 * small:
        return None
    if m.get("px") not in (0.0, 1.0):
        return "void"
    first, mid = q["bid_sz"] > q["ask_sz"], (q["bid"] + q["ask"]) / 2
    return (q["ask"], mid, m["px"]) if first else (1 - q["bid"], 1 - mid, 1 - m["px"])


def main():
    from explore_rise import stats
    M = sorted((json.loads(x) for x in (DATA / "tt_pre2" / "matches.jsonl").open()), key=lambda m: m["start"])
    B = [b for b in map(bet, M) if b]
    X = [b for b in B if b != "void"]
    print(f"SDT-035: bets settled {len(X)} of {EARLY} (early stop) and {FINAL} (final), voids {len(B) - len(X)}")
    if len(X) >= EARLY:
        n, mu, t, _ = stats([w - mid for _, mid, w in X[:EARLY]])
        print(f"  early stop at {n}: lean {100*mu:+.2f}c t {t:+.2f} -> {'FAIL' if mu <= 0 else 'carry on'}")
    if len(X) >= FINAL:
        N = [w - p - fee(p) for p, _, w in X[:FINAL]]
        for name, part in (("all", N), ("first half", N[:FINAL // 2]), ("second half", N[FINAL // 2:])):
            n, mu, t, _ = stats(part)
            print(f"  final {name}: n {n} net {100*mu:+.2f}c t {t:+.2f}")


if __name__ == "__main__":
    main()
