"""Development (2026-10-23 to 12-21): same-day rematches, load within a day, tennis doubles. Prices two minutes before the scheduled
start; only matches finished by then count; voids at what they paid. M1 = to 11-21, M2 = from 11-22."""
import json
from bisect import bisect_left
from collections import defaultdict

from common import DATA
from hist_score import at, fee, stats

CUT, N = 1795305600, [0]


def load(sport, dirs=("hist2", "hist")):
    R = []
    for d in dirs:
        for line in (DATA / d / f"prices-{sport}.jsonl").open():
            m = json.loads(line)
            if " vs. " not in (m["title"] or "") or m["long"] is None:
                continue
            h = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= .05 + 1e-9]
            a, b = (x.strip().lower() for x in m["title"].split(" vs. ", 1))
            R.append({"t": m["start"], "fin": m["fin"] or m["start"] + 5400, "a": a, "b": b, "w": m["long"], "q": at(h, m["start"] - 120), "lg": m["lg"]})
    return sorted(R, key=lambda r: r["t"])


def show(name, X):
    """X: (t, result, ask, mid, bid) of the side backed."""
    N[0] += 1
    o = []
    for f in (lambda t: t < CUT, lambda t: t >= CUT, lambda t: True):
        Z = [x for x in X if f(x[0])]
        n, m, t, _ = stats([x[1] - x[3] for x in Z])
        o.append(f"n{n:5d} lean {100*m:+5.2f} t{t:+5.2f} ask {100*stats([x[1]-x[2]-fee(x[2]) for x in Z])[1]:+6.2f} bid {100*stats([x[1]-x[4] for x in Z])[1]:+6.2f}")
    print(f"{name:40s} " + " | ".join(o))


def back(r, first):
    a, b = r["q"][1], r["q"][2]
    a, o, w = (a, b, r["w"]) if first else (b, a, 1 - r["w"])
    return (r["t"], w, a, (a + 1 - o) / 2, 1 - o)


def table():
    R = load("tt")
    H = defaultdict(list)
    for r in R:
        H[r["a"]].append((r["fin"], r["t"], r["b"], r["w"]))
        H[r["b"]].append((r["fin"], r["t"], r["a"], 1 - r["w"]))
    for h in H.values():
        h.sort()
    X = defaultdict(list)
    for r in R:
        if not r["q"]:
            continue
        now = r["t"] - 120

        def day(p):
            h = H[p]
            return [z for z in h[:bisect_left(h, (now,))] if z[1] > now - 14 * 3600]
        A, B = day(r["a"]), day(r["b"])
        met = [z for z in A if z[2] == r["b"] and z[3] in (0.0, 1.0)]
        if met:
            won = met[-1][3] == 1.0
            X["rematch: winner of the last meeting"].append(back(r, won))
            fav = r["q"][1] > r["q"][2]
            X["  ... and favourite now" if fav == won else "  ... and underdog now"].append(back(r, won))
            X["rematch: loser of the last meeting"].append(back(r, not won))
        d = len(A) - len(B)
        for k in (1, 2, 3):
            if abs(d) >= k:
                X[f"fewer matches today, by {k}+"].append(back(r, d < 0))
                X[f"more matches today, by {k}+"].append(back(r, d > 0))
        if A and B:
            g = (A[-1][0] - B[-1][0]) / 60                    # positive: the first player rested less
            for k in (15, 30, 60):
                if abs(g) >= k:
                    X[f"longer rest, by {k}+ min"].append(back(r, g < 0))
                    X[f"shorter rest, by {k}+ min"].append(back(r, g > 0))
        if bool(A) != bool(B):
            X["first match today v already played"].append(back(r, not A))
            X["already played v first match today"].append(back(r, bool(A)))
    for k, x in X.items():
        show(k, x)


def doubles():
    R = [r for r in load("tennis") if r["q"] and r["lg"] in ("atpdb", "wtadb")]
    itf = [r for r in load("tennis") if r["q"] and r["lg"] in ("itfme", "itfwo") and "/" in r["a"] + r["b"]]
    print("doubles", len(R), "ITF titles with a slash", len(itf))
    for nm, Z in (("atpdb+wtadb", R), ("ITF doubles", itf)):
        for lo, hi in ((.5, .97), (.5, .6), (.6, .7), (.7, .8), (.8, .97)):
            show(f"{nm} favourite {lo}-{hi}", [back(r, r["q"][1] > r["q"][2]) for r in Z if r["q"][1] != r["q"][2] and lo <= max(r["q"][1:]) < hi])
        show(f"{nm} underdog", [back(r, r["q"][1] < r["q"][2]) for r in Z if r["q"][1] != r["q"][2]])


if __name__ == "__main__":
    print("columns: 10-23..11-21 | 11-22..12-21 | both; cents a share")
    table()
    doubles()
    print("rows", N[0])
