"""SDT-034/039 bets, shown only, judges nothing: wins against what the price predicts, and the ask after entry against matched moments.
Reads the fresh books rt_paper.py already stores (a book counts if it was at most 3 s old), so no extra request goes to the venue.

  python3 surge_after.py
"""
import bisect
import json
import math
import random
from collections import defaultdict

from common import DATA

LAGS = (15, 30, 60, 120, 240)   # books are cached 30 s at the venue's edge, so 1 and 5 s cannot be seen
fee = lambda p: 0.0695 * p * (1 - p)


def bets(name: str) -> list[dict]:
    p = DATA / name / "ledger.jsonl"
    return [r for r in map(json.loads, p.open()) if r["event"] == "settle"] if p.exists() else []


def score(B: list[dict]) -> dict:
    """Break-even wins = sum of cost per share; the price alone predicts sum of asks. Chance = P(at least this many wins) if each wins at its cost."""
    P = [1.0]
    for c in [b["cost"] / b["shares"] for b in B]:
        P = [(P[k] if k < len(P) else 0) * (1 - c) + (P[k - 1] * c if k else 0) for k in range(len(P) + 1)]
    won = sum(b["value"] > .5 for b in B)
    M = defaultdict(list)
    for b in B:
        M[b["slug"]].append(b["pnl"])
    n, q = sum(b["shares"] for b in B), sum(b["pnl"] for b in B)
    m = q / len(B)
    s = math.sqrt(sum((sum(x) - m * len(x)) ** 2 for x in M.values()) * len(M) / max(1, len(M) - 1))
    return {"bets": len(B), "matches": len(M), "won": won, "at the ask": round(sum(b["price"] for b in B), 1), "break-even": round(sum(b["cost"] / b["shares"] for b in B), 1),
            "chance with no edge": round(sum(P[won:]), 3), "net c a share": round(100 * q / n, 2), "t by match": round(q / s, 2) if s else None}


def books(want: str = "tt") -> dict:
    """slug -> [(asof, bid, ask)] of fresh two-sided books."""
    T = defaultdict(list)
    with (DATA / "rt" / "ticks.jsonl").open() as f:
        for line in f:
            r = json.loads(line)
            if r["sport"] == want and r["bid"] and r["ask"] and 0 < r["ask"] - r["bid"] <= .05 + 1e-9 and r["t"] - r["asof"] <= 3:
                T[r["slug"]].append((r["asof"], r["bid"], r["ask"]))
    return T


def after(X: list, t: float, side: str) -> dict:
    """Mid of one side: change from the book at t to the first fresh book at least `lag` seconds later (and at most 40 s past it)."""
    a = [x[0] for x in X]
    mid = lambda x: (x[1] + x[2]) / 2 if side == "long" else 1 - (x[1] + x[2]) / 2
    ask = lambda x: x[2] if side == "long" else 1 - x[1]
    i = bisect.bisect_right(a, t + .05) - 1
    if i < 0:
        return {}
    out = {}
    for d in LAGS:
        j = bisect.bisect_left(a, a[i] + d)
        if j < len(a) and a[j] - a[i] <= d + 40:
            out[d] = mid(X[j]) - mid(X[i]), ask(X[j]) - ask(X[i])
    return out


if __name__ == "__main__":
    A, B = bets("surge"), bets("surge2")
    for nm, Z in (("SDT-034", A), ("SDT-039", B)):
        print(nm, score(Z))
    T = books()
    print("matches with books", len(T), "| seconds between fresh books, median",
          round(sorted(y[0] - x[0] for X in T.values() for x, y in zip(X, X[1:]))[sum(len(X) - 1 for X in T.values()) // 2], 1))
    own = {b["slug"] for b in A + B}
    pool = defaultdict(list)
    for s, X in T.items():
        if s not in own:
            for x in X:
                for side, k, w in (("long", x[2], x[2] - x[1]), ("short", 1 - x[1], x[2] - x[1])):
                    pool[round(k, 2), round(w, 2)].append((s, x[0], side))
    rnd, E, C = random.Random(1), defaultdict(list), defaultdict(list)
    for b in A + B:
        X = T.get(b["slug"], [])
        i = bisect.bisect_right([x[0] for x in X], b.get("t_in", b["t"]) + .05) - 1
        if i < 0:
            continue
        for d, v in after(X, X[i][0], b["side"]).items():
            E[d].append(v)
        Z = pool[round(b["price"], 2), round(X[i][2] - X[i][1], 2)]
        for s, t, side in rnd.sample(Z, min(50, len(Z))):
            for d, v in after(T[s], t, side).items():
                C[d].append(v)
    def f(Z, k):
        if len(Z) < 2:
            return None
        m = sum(z[k] for z in Z) / len(Z)
        e = math.sqrt(sum((z[k] - m) ** 2 for z in Z) / (len(Z) - 1) / len(Z))
        return len(Z), round(100 * m, 2), round(m / e, 2) if e else None
    for d in LAGS:
        print(f"{d:4d} s later (n, change in c, t)  mid: bets {f(E[d], 0)} matched {f(C[d], 0)}  ask: bets {f(E[d], 1)} matched {f(C[d], 1)}")
