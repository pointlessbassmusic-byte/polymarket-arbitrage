"""Development (2026-10-23 to 12-21): tennis singles, is a long previous match (8 to 40 hours before) under-priced in the next one?
Load = games played in the previous match (a match tie-break counts as its points / 2). Back the fresher player two minutes before the start, at the
ask with the fee, and at the bid without (ignores whether it would fill). M1 = to 11-21, M2 = from 11-22. Every row is a variant."""
import json
import re
from collections import defaultdict

from common import DATA
from hist_score import at, fee, stats

CUT, N = 1795305600, [0]


def games(score):
    s = [(int(a), int(b)) for a, b in re.findall(r"(\d+)-(\d+)", score or "")]
    return sum((a + b) / 2 if max(a, b) >= 10 else a + b for a, b in s), len(s)


def load(dirs=("hist2", "hist")):
    out = []
    for d in dirs:
        P = {}
        for line in (DATA / d / "prices-tennis.jsonl").open():
            m = json.loads(line)
            P[m["slug"]] = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= .05 + 1e-9]
        for line in (DATA / d / "matches.jsonl").open():
            m = json.loads(line)
            if m["sport"] != "tennis" or " vs. " not in (m["title"] or "") or "/" in m["title"] or m["lg"].endswith("db") or not m["fin"]:
                continue
            a, b = (x.strip().lower() for x in m["title"].split(" vs. ", 1))
            h = P.get(m["slug"])
            out.append({"t": m["start"], "fin": m["fin"], "p": (a, b), "w": m["long"], "g": games(m["score"]), "score": m["score"], "h": h, "q": at(h, m["start"] - 120) if h else None})
    return sorted(out, key=lambda r: r["t"])


def show(name, X):
    N[0] += 1
    o = []
    for f in (lambda t: t < CUT, lambda t: t >= CUT):
        Z = [x for x in X if f(x[0])]
        l, a, b = (stats([x[i] for x in Z]) for i in (1, 2, 3))
        o.append(f"n{l[0]:5d} lean {100*l[1]:+5.2f} t{l[2]:+5.2f} ask {100*a[1]:+6.2f} t{a[2]:+5.2f} bid {100*b[1]:+6.2f}")
    print(f"{name:34s} " + " | ".join(o))


def rest(R, last):
    """Resting buy on the fresher (or, as the control, the more tired) player at the bid of T-m minutes, good until T-2, no fee, held to the end."""
    for mins in (90, 60, 20):
        for k in (4, 8):
            for who in ("fresher", "tired"):
                for thru in (0, .01):
                    X, seen = [], [0, 0]
                    for r in R:
                        a = at(r["h"], r["t"] - 60 * mins) if r["h"] else None
                        if not a or r["w"] is None:
                            continue
                        L = []
                        for p in r["p"]:
                            z = [m for m in last[p] if 8 * 3600 <= r["t"] - m["fin"] <= 40 * 3600 and m["g"][0]]
                            L.append(z[-1]["g"][0] if z else None)
                        if None in L or abs(L[0] - L[1]) < k:
                            continue
                        first = (L[0] < L[1]) == (who == "fresher")
                        px = 1 - a[2 if first else 1]
                        if not .05 <= px <= .95:
                            continue
                        seen[r["t"] >= CUT] += 1
                        if any(q[1 if first else 2] <= px - thru + 1e-9 for q in r["h"] if r["t"] - 60 * mins < q[0] <= r["t"] - 120):
                            X.append((r["t"], (r["w"] if first else 1 - r["w"]) - px))
                    N[0] += 1
                    o = []
                    for z in (False, True):
                        c, m, t, _ = stats([x for u, x in X if (u >= CUT) == z])
                        o.append(f"filled {c:4d} of {seen[z]:4d} {100*m:+6.2f}c t {t:+5.2f}")
                    print(f"rest T-{mins:<2d} {who:7s} {k}+ games {'through' if thru else 'touch  '} " + " | ".join(o))


if __name__ == "__main__":
    R, last, X = load(), defaultdict(list), defaultdict(list)
    for r in R:
        for p in r["p"]:
            last[p].append(r)
    for r in R:
        if not r["q"] or r["w"] is None:
            continue
        L = []
        for p in r["p"]:
            z = [m for m in last[p] if 8 * 3600 <= r["t"] - m["fin"] <= 40 * 3600 and m["g"][0]]
            L.append(z[-1] if z else None)
        if not all(L):
            continue
        g, s = [m["g"][0] for m in L], [m["g"][1] for m in L]

        def back(first):
            a, o = (r["q"][1], r["q"][2]) if first else (r["q"][2], r["q"][1])
            y = r["w"] if first else 1 - r["w"]
            return r["t"], y - (a + 1 - o) / 2, y - a - fee(a), y - (1 - o), a
        for k in (4, 8, 12):
            if abs(g[0] - g[1]) >= k:
                x = back(g[0] < g[1])
                X[f"fresher by {k}+ games"].append(x)
                X[f"  and {'favourite' if x[4] > .5 else 'underdog'}, {k}+"].append(x)
        if {min(s), max(s)} == {2, 3}:
            x = back(s[0] == 2)
            X["two sets v three sets"].append(x)
            X[f"  and {'favourite' if x[4] > .5 else 'underdog'}, two v three"].append(x)
    for k in sorted(X):
        show(k, X[k])
    rest(R, last)
    print("variants", N[0])
