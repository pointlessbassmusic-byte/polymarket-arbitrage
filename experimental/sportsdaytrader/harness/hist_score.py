"""SDT-028 arm 1 and SDT-029 on the venue's minute history (matches that started 2026-11-22 to 2026-12-21).

  python3 hist_score.py 28 | 29
"""
import json
import math
import sys
from collections import defaultdict

from common import DATA

fee = lambda p: 0.0695 * p * (1 - p)
MID = 1796601600 + 0                                          # 2026-12-07T00:00Z, half of the window


def rows(sport):
    for line in (DATA / "hist" / f"prices-{sport}.jsonl").open():
        m = json.loads(line)
        if not m["h"]:
            continue
        m["h"] = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= 0.05 + 1e-9]
        if m["h"]:
            yield m


def at(h, t):
    """Last kept row at or before t. Unchanged minutes were dropped, so this is the price then."""
    x = None
    for r in h:
        if r[0] > t:
            break
        x = r
    return x


def stats(X):
    n = len(X)
    if n < 2:
        return n, 0, 0, 1
    m = sum(X) / n
    se = math.sqrt(sum((x - m) ** 2 for x in X) / (n - 1) / n)
    t = m / se if se else 0
    return n, m, t, 0.5 * math.erfc(t / math.sqrt(2))


def line(name, X, p=None):
    """X: list of (start, return)."""
    n, m, t, _ = stats([x for _, x in X])
    a, b = stats([x for s, x in X if s < MID]), stats([x for s, x in X if s >= MID])
    print(f"{name:44s} n {n:5d}  {100*m:+6.2f}c  t {t:+5.2f}  halves {100*a[1]:+6.2f} ({a[0]}) {100*b[1]:+6.2f} ({b[0]})" + (f"  Holm p {p:.3f}" if p is not None else ""))


def holm(ps):
    o, out, run = sorted(range(len(ps)), key=lambda i: ps[i]), [0] * len(ps), 0
    for k, i in enumerate(o):
        run = max(run, min(1, (len(ps) - k) * ps[i]))
        out[i] = run
    return out


def collapse(M, hi, lo, back=False, lag=1, top=1.01):
    X = []
    for m in M:
        p = at(m["h"], m["start"])
        if not p or p[0] < m["start"] - 3 * 3600:
            continue
        pre = (p[1] + 1 - p[2]) / 2
        L = pre >= 0.5
        if not hi <= max(pre, 1 - pre) < top:
            continue
        s = next((r for r in m["h"] if r[0] > m["start"] and r[1 if L else 2] < lo), None)
        if not s:
            continue
        q = at(m["h"], s[0] + 60 * lag)
        long = L if back else not L
        a, w = (q[1], m["long"]) if long else (q[2], 1 - m["long"])
        if 0.04 <= a <= 0.96:
            X.append((m["start"], w - a - fee(a)))
    return X


def s28():
    M = list(rows("tt"))
    print("matches with prices", len(M))
    C = [(0.70, 0.45), (0.65, 0.45), (0.75, 0.45), (0.70, 0.35)]
    R = [collapse(M, *c) for c in C]
    for c, x, p in zip(C, R, holm([stats([v for _, v in x])[3] for x in R])):
        line(f"oppose, favourite {c[0]}+, under {c[1]}", x, p)
    line("  primary, filled on the signal row", collapse(M, .7, .45, lag=0))
    line("control: back the collapsed favourite", collapse(M, .7, .45, back=True))
    line("control: favourite only 0.55-0.65", collapse(M, .55, .45, top=.65))
    for lg in sorted({m["lg"] for m in M}):
        line("  " + lg, collapse([m for m in M if m["lg"] == lg], .7, .45))


def fav(M, wait, dog=False, lo=0.50, hi=0.90):
    X = []
    for m in M:
        if wait == 0:
            r = at(m["h"], m["start"])
        else:
            r = at(m["h"], m["start"] + wait)
            if r and r[0] < m["start"]:                       # nothing moved since before the start: still the current price
                r = r if m["end"] and m["end"] >= m["start"] + wait else None
        if not r or r[0] < m["start"] - 3 * 3600 or r[1] == r[2]:
            continue
        L = r[1] > r[2]
        a = r[1] if L else r[2]
        if not lo <= a < hi:
            continue
        w = m["long"] if L else 1 - m["long"]
        if dog:
            a, w = (r[2] if L else r[1]), 1 - w
        X.append((m["start"], w - a - fee(a)))
    return X


def s29():
    D = {s: list(rows(s)) for s in ("tennis", "tt")}
    C = [(s, w) for s in D for w in (0, 900)]
    R = [fav(D[s], w) for s, w in C]
    for (s, w), x, p in zip(C, R, holm([stats([v for _, v in x])[3] for x in R])):
        line(f"{s}, favourite, start{'+15 min' if w else ''}", x, p)
    for s, w in C:
        line(f"  shown: {s}, underdog, start{'+15 min' if w else ''}", fav(D[s], w, dog=True))
        for b in ((.5, .6), (.6, .7), (.7, .8), (.8, .9)):
            line(f"    favourite {b[0]}-{b[1]}", fav(D[s], w, lo=b[0], hi=b[1]))
    for lg in sorted({m["lg"] for m in D["tennis"]}):
        line("  tour " + lg, fav([m for m in D["tennis"] if m["lg"] == lg], 0))


if __name__ == "__main__":
    s28() if sys.argv[1] == "28" else s29()
