"""Development: does the SIZE resting at the top of the last pre-match table-tennis book add to its price? Data: the SDT-020 recorder's last
quote before each match (22 Dec on). Search on matches before CUT (25 Dec), later ones shown as a check. Bid-heavy = more size bid than offered on
the player. 'lean' = result minus the mid; 'net' = buying the heavier side at its ask, fee paid. Every row is a variant."""
import json
import math
from explore_util import CUT, DATA, fee

SEEN = [json.loads(x) for x in (DATA / "tt_pre2" / "matches.jsonl").open()]


def rows():
    for m in SEEN:
        q = m.get("l")
        if not q or m.get("px") not in (0.0, 1.0) or not q.get("bid_sz") or not q.get("ask_sz"):
            continue
        if not 0 < q["ask"] - q["bid"] <= .05 + 1e-9 or not 0 <= m["pre_t"] - q["t"] <= 1200:
            continue
        yield m["start"], q["bid"], q["ask"], q["bid_sz"], q["ask_sz"], m["px"]


def stat(X):
    n = len(X)
    if n < 3:
        return n, 0.0, 0.0
    mu = sum(X) / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in X) / (n - 1))
    return n, mu, mu / (sd / math.sqrt(n)) if sd else 0.0


if __name__ == "__main__":
    R = list(rows())
    print("matches with a usable book", len(R), "of", len(SEEN))
    for name, sz in (("any size", 0), ("larger side 50+", 50), ("larger side 200+", 200)):
        for ratio in (1, 3, 10):
            txt = f"{name:17s} ratio {ratio:>2d}x"
            for part in (lambda s: s < CUT, lambda s: s >= CUT):
                lean, net = [], []
                for s, b, a, bs, as_, y in R:
                    if not part(s) or max(bs, as_) < sz or max(bs, as_) < ratio * min(bs, as_) or bs == as_:
                        continue
                    mid = (a + b) / 2
                    up = bs > as_
                    px = a if up else 1 - b
                    lean.append((y - mid) if up else (mid - y))
                    net.append((y if up else 1 - y) - px - fee(px))
                n, mu, t = stat(lean)
                _, k, tk = stat(net)
                txt += f" | n {n:4d} lean {100*mu:+6.2f}c t {t:+5.2f} net {100*k:+6.2f}c t {tk:+5.2f}"
            print(txt)
    print("\n200+ and 10x, split by what could go wrong")
    H = [(s, b, a, bs, as_, y) for s, b, a, bs, as_, y in R if max(bs, as_) >= 200 and max(bs, as_) >= 10 * min(bs, as_)]
    px = lambda r: r[2] if r[3] > r[4] else 1 - r[1]
    CUTS = {"all": lambda r: True, "thin side 5+ shares": lambda r: min(r[3], r[4]) >= 5, "thin side under 5": lambda r: min(r[3], r[4]) < 5,
            "heavy side is favourite": lambda r: px(r) > .5, "heavy side is underdog": lambda r: px(r) <= .5,
            "heavy on the first player": lambda r: r[3] > r[4], "heavy on the second": lambda r: r[3] < r[4],
            "spread 1-2c": lambda r: r[2] - r[1] <= .021, "spread 3-5c": lambda r: r[2] - r[1] > .021}
    for k, f in CUTS.items():
        X = [r for r in H if f(r)]
        won = lambda r: r[5] if r[3] > r[4] else 1 - r[5]
        n, l, t = stat([won(r) - (px(r) - (r[2] - r[1]) / 2) for r in X])
        _, g, tg = stat([won(r) - px(r) - fee(px(r)) for r in X])
        print(f"{k:27s} n {n:4d} lean {100*l:+6.2f}c t {t:+5.2f} net {100*g:+6.2f}c t {tg:+5.2f}")
