"""Development (2026-10-23 to 12-21): the lag in explore_nextmatch.py used by a resting buy (no fee) in place of a taker. One minute after a
table-tennis player's match ends, rest at the bid of the player the result favours in the NEXT match; 'against' rests on the other player as the
control. Good until two minutes before the start. 'touch' = the ask comes down to our price (generous), 'through' = 1c lower. Held to the end."""
from explore_nextmatch import CUT, at, load, pairs, side, stats

if __name__ == "__main__":
    P, n_var = list(pairs(load())), 0
    for s in (0.0, .3, .5):
        for band, lo, hi in (("any price", .05, .95), ("favourite", .5, .95), ("underdog", .05, .5)):
            for who in ("with", "against"):
                for thru in (0, .01):
                    X, seen, done = [], [0, 0], set()
                    for p, n, i, j in P:
                        now, end = p["fin"] + 60, n["t"] - 120
                        q = at(n["h"], now) if now < end - 60 else None
                        if not q:
                            continue
                        sur = (p["w"] if i == 0 else 1 - p["w"]) - side(p["q"], i)[1]
                        k = j if (sur > 0) == (who == "with") else 1 - j
                        px = side(q, k)[2]
                        if abs(sur) < s or not lo <= px < hi or (n["t"], n["p"], k) in done:
                            continue
                        done.add((n["t"], n["p"], k))
                        seen[n["t"] >= CUT] += 1
                        if any(side(r, k)[0] <= px - thru + 1e-9 for r in n["h"] if now < r[0] <= end):
                            X.append((n["t"], (n["w"] if k == 0 else 1 - n["w"]) - px))
                    n_var += 1
                    o = []
                    for z in (0, 1):
                        c, m, t, _ = stats([x for u, x in X if (u >= CUT) == bool(z)])
                        o.append(f"filled {c:4d} of {seen[z]:5d} {100*m:+6.2f}c t {t:+5.2f}")
                    print(f"surprise {s:.1f} {band:9s} {who:7s} {'through' if thru else 'touch  '} " + " | ".join(o))
    print("variants", n_var)
