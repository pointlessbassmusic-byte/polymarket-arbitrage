"""Development follow-up to explore_games.py: one rule, one set of weights over the whole period (2026-10-15 to 12-21). Buy at the ask whenever
price plus games-won rating shows any edge after the fee. Dropped before registration: +0.2c a share, so an unread month could not settle it."""

import explore_games as g
from explore_tired import load
from hist_score import fee, stats

K, NMIN = .1, 10


def cells(R, lo, hi):
    g.FIT0 = lo
    return [x for x in g.run(R, K, "games", NMIN) if x[0] < hi and .02 < (x[2] + x[3]) / 2 < .98]


def bets(D, b):
    out = []
    for t, d, bid, ask, y in D:
        f = g.sg(b[0] * g.lg((bid + ask) / 2) + b[1] * d)
        for a, q, w in ((ask, f, y), (1 - bid, 1 - f, 1 - y)):
            if q - a - fee(a) >= 0:
                out.append((a, w - a - fee(a), w - (a - (ask - bid) / 2)))
    return out


def report(D, b):
    (c, s), V = g.fit(D), bets(D, b)
    z = c[1] / s
    n, m, t, _ = stats([v[1] for v in V])
    print(f"matches {len(D)}  rating weight refitted here {c[1]:+.3f} z {z:+.2f}  price weight {c[0]:.3f}")
    print(f"buys at the ask, fee paid: n {n} {100*m:+.2f}c t {t:+.2f}")
    k, l, tl, _ = stats([v[2] for v in V])
    print(f"shown: same bets against the mid, no fee {100*l:+.2f}c t {tl:+.2f}")
    for nm, lo, hi in (("favourite", .5, 1), ("underdog", 0, .5)):
        q, r, u, _ = stats([v[1] for v in V if lo <= v[0] < hi])
        print(f"shown: {nm} n {q} {100*r:+.2f}c t {u:+.2f}")


if __name__ == "__main__":
    D = cells(load(("hist4", "hist2", "hist")), 1792022400, 9e9)
    b, _ = g.fit(D)
    print("coefficients", [round(x, 4) for x in b])
    report(D, b)
