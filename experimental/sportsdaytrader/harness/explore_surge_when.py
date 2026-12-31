"""Development only: does the SDT-034 surge bet depend on when it fires or how fast the surge was? And does a second surge in the same match pay?
Every month read so far, buy at the row after the trigger, fee in, held to the end.   python3 explore_surge_when.py"""
import json
from collections import defaultdict

from common import DATA
from explore_rise import FEE, stats
from hist_score import at

net = lambda v, q: v - q - FEE * q * (1 - q)


def matches():
    seen = set()
    for d in ("hist5", "hist4", "hist", "hist2", "hist3"):
        for line in (DATA / d / "prices-tt.jsonl").open():
            m = json.loads(line)
            if m["slug"] in seen:
                continue
            seen.add(m["slug"])
            h = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= .05 + 1e-9]
            a = at(h, m["start"] - 120) if h else None
            if not a or a[1] == a[2]:
                continue
            L = a[1] < a[2]
            p, y, o = (a[1], m["long"], 2) if L else (a[2], 1 - m["long"], 1)
            if .05 <= p < .2:
                yield d, m["start"], p, 1 - y, o, [r for r in h if r[0] > m["start"] - 120]


def fires(p, o, R):
    """Each surge: index of the trigger row; re-armed once the longshot's bid is back at or under its first price."""
    t, armed = round(p * 1.5, 2), True
    for i, r in enumerate(R[:-1]):
        b = 1 - r[o]
        if armed and b >= t - 1e-9:
            armed = False
            if R[i + 1][0] - r[0] <= 180 and .05 <= R[i + 1][o] <= .95:
                yield i
            else:
                yield None
        elif not armed and b <= p + 1e-9:
            armed = True


def show(name, X):
    n, m, t, _ = stats([x[1] for x in X]) if len(X) > 2 else (len(X), 0, 0, 0)
    g = defaultdict(list)
    for x in X:
        g[x[0]].append(x[1])
    print(f"{name:34s} n {n:4d} net {100*m:+6.2f}c t {t:+5.2f} | " + "  ".join(f"{d} {100*sum(v)/len(v):+.1f} ({len(v)})" for d, v in g.items()))


if __name__ == "__main__":
    first, again = [], []
    for d, start, p, v, o, R in matches():
        for k, i in enumerate(fires(p, o, R)):
            if i is None:
                continue
            q, now = R[i + 1][o], R[i][0]
            back = at(R[:i + 1], now - 180)
            jump = (1 - R[i][o]) - (1 - back[o]) if back else None
            (again if k else first).append((d, net(v, q), (now - start) / 60, jump, q, p))
    show("first surge, all", first)
    for lo, hi in ((-2, 5), (5, 10), (10, 20), (20, 200)):
        show(f"  fired {lo} to {hi} min after start", [x for x in first if lo <= x[2] < hi])
    for lo, hi in ((-1, .05), (.05, .1), (.1, .2), (.2, 1)):
        show(f"  rose {100*lo:.0f} to {100*hi:.0f}c in 3 min", [x for x in first if x[3] is not None and lo <= x[3] < hi])
    show("  no price 3 min earlier", [x for x in first if x[3] is None])
    for lo, hi in ((.05, .1), (.1, .15), (.15, .2)):
        show(f"  longshot was {100*lo:.0f} to {100*hi:.0f}c", [x for x in first if lo <= x[5] < hi])
    show("second and later surges", again)
