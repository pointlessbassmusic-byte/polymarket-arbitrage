"""SDT-025 (salvage roll) and the exploratory large-gap look on UTR matches. No orders, no keys."""
from __future__ import annotations

import json
import sys
from collections import defaultdict

import exit_structures as X
from common import DATA
from entry_gap import clv
from exit_rules import prep, settlements
from live_paper import fee


def sell(r, side):
    return None if not X.two(r) else r["bid"] if side == 1 else 1 - r["ask"]


def s1(v, won, e):
    """(net value per share, exit time, stopped) under the S1 exit."""
    side, paid, n0 = e
    for i in range(n0 + 1, len(v)):
        b, f = sell(v[i], side), v[i].get("f")
        if b is None:
            continue
        fv = None if f is None else f if side == 1 else 1 - f
        stop = b <= paid / 2
        if stop or (v[i]["ask"] - v[i]["bid"] <= .03 + 1e-9 and fv is not None and b - fee(b) >= fv):
            n = X.later(v, i)
            if n is not None:
                x = sell(v[n], side)
                return x - fee(x), v[n]["t"], stop
    if won is None:
        x = (v[-1]["bid"] or 0.0) if side == 1 else (1 - v[-1]["ask"] if v[-1]["ask"] is not None else 0.0)
        return x - fee(x), v[-1]["t"], False
    return (won if side == 1 else 1 - won), v[-1]["t"], False


def winners(P, M, t, skip):
    """Open positions in profit at time t, best first: (gain, slug, ask now, position)."""
    out = []
    for s, (e, val, tx, _) in P.items():
        v = M[s]
        if s == skip or v[e[2]]["t"] >= t or tx <= t + 30:
            continue
        n = next((k for k, r in enumerate(v) if r["t"] >= t + 30 and X.two(r)), None)
        if n is None or v[n]["t"] > t + 150 or v[n]["t"] >= tx:
            continue
        b = sell(v[n], e[0])
        if b - fee(b) > e[1] + fee(e[1]):
            out.append((b / e[1], s, v[n]["ask"] if e[0] == 1 else 1 - v[n]["bid"], val))
    return sorted(out, reverse=True)


def main() -> None:
    A, U, since = defaultdict(list), defaultdict(list), int(sys.argv[1]) if len(sys.argv) > 1 else 0
    for l in (DATA / "paper" / "ticks.jsonl").open():
        r = json.loads(l)
        (U if r["lg"].startswith("utr") else A)[r["slug"]].append(r)
    won = settlements(min(v[0]["t"] for v in list(A.values()) + list(U.values())))
    M = {s: prep(v) for s, v in A.items() if v[0]["t"] >= since}
    X.EDGE = .03
    P = {s: (e, *s1(v, won.get(s), e)) for s, v in M.items() if (e := X.first_entry(v, "market"))}
    X.EDGE = .06
    big = [(M[s][e[2]]["t"], s, e) for s, v in M.items() if (e := X.first_entry(v, "market"))]
    rate = lambda val, a: (val - a - fee(a)) / (a + fee(a))
    W, N, saved = [], [], 0.0
    stops = sorted((tx, s, e, val) for s, (e, val, tx, st) in P.items() if st)
    for t, s, e, val in stops:
        cash = .5 / e[1] * val
        saved += cash
        w = winners(P, M, t, s)
        if w and 0 < w[0][2] < 1:
            W.append((cash, rate(w[0][3], w[0][2]), w[0][1]))
        c = sorted(b for b in big if b[1] != s and t < b[0] <= t + 900)
        if c:
            N.append((cash, rate(s1(M[c[0][1]], won.get(c[0][1]), c[0][2])[0], c[0][2][1]), c[0][1]))
    W0 = [rate(w[3], w[2]) for s, (e, *_r) in P.items() for w in winners(P, M, M[s][e[2]]["t"], s) if 0 < w[2] < 1]
    print(f"positions {len(P)}, stops {len(stops)}, money recovered ${saved:.2f} of ${.5 * len(stops):.2f} staked")
    for name, xs in (("W into open winner", W), ("N into new 6c+ signal", N)):
        print(f"  {name:<24} moves {len(xs)}  " + (f"return per $ {sum(x[1] for x in xs) / len(xs):+.3f}  dollars {sum(x[0] * x[1] for x in xs):+.2f}  each {[(round(x[0], 2), round(x[1], 2)) for x in xs]}" if xs else ""))
    print(f"  W0 adding to any winner  n {len(W0)}  " + (f"return per $ {sum(W0) / len(W0):+.3f}, up {sum(x > 0 for x in W0)}" if W0 else ""))
    for label, G in (("tour matches (SDT-024)", M), ("UTR matches (exploratory)", {s: prep(v) for s, v in U.items() if v[0]["t"] >= since})):
        print(f"{label}: {len(G)} matches")
        for gap in (.03, .06, .10):
            for mode in ("limit", "market"):
                X.EDGE = gap
                E = sorted(((e, s) for s, v in G.items() if (e := X.first_entry(v, mode))), key=lambda x: G[x[1]][x[0][2]]["t"])
                X.line(f"{100 * gap:.0f}c {mode}", [X.run(G[s], won.get(s), e, 1)[0] for e, s in E])
                c = [x for e, s in E if (x := clv(G[s], e)) is not None]
                if c:
                    print(f"      price 5 min later {100 * sum(c) / len(c):+.1f}c on {len(c)}")


if __name__ == "__main__":
    main()
