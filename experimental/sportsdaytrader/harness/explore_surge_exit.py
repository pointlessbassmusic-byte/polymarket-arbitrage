"""Development only: exits for the SDT-034 surge bet on every month read so far. Sells at the bid (1 - other ask) of the row after the trigger, fee both ways.   python3 explore_surge_exit.py"""
import json
from collections import defaultdict

from common import DATA
from explore_rise import FEE, stats
from hist_score import at

fee = lambda q: FEE * q * (1 - q)


def entries():
    seen = set()
    for d in ("hist5", "hist4", "hist", "hist2", "hist3"):
        p = DATA / d / "prices-tt.jsonl"
        for line in p.open() if p.exists() else ():
            m = json.loads(line)
            if m["slug"] in seen:
                continue
            seen.add(m["slug"])
            h = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= .05 + 1e-9]
            a = at(h, m["start"] - 120) if h else None
            if not a or a[1] == a[2]:
                continue
            L = a[1] < a[2]
            p0, y, o = (a[1], m["long"], 2) if L else (a[2], 1 - m["long"], 1)
            t = round(p0 * 1.5, 2)
            if not .05 <= p0 < .2:
                continue
            R = [r for r in h if r[0] > m["start"] - 120]
            i = next((i for i, r in enumerate(R) if 1 - r[o] >= t - 1e-9), None)
            if i is None or i + 1 >= len(R) or R[i + 1][0] - R[i][0] > 180 or not .05 <= R[i + 1][o] <= .95:
                continue
            q = R[i + 1][o]
            yield d, q, a[o], [1 - r[3 - o] for r in R[i + 2:]], 1 - y, [(r[0] - R[i + 1][0], r[o]) for r in R[i + 1:]]


def result(q, pre, B, v, up, dn):
    """Sell at the row after the bid first reaches `up` or falls to `dn`; otherwise hold."""
    for j, b in enumerate(B[:-1]):
        if up and b >= up or dn and b <= dn:
            s = max(0., B[j + 1])
            return s - fee(s) - q - fee(q)
    return v - q - fee(q)


if __name__ == "__main__":
    E = list(entries()); print(len(E), "bets")
    rules = {"hold to the end": lambda q, pre: (None, None), "sell at the pre-match price": lambda q, pre: (pre, None),
             "sell at 90c": lambda q, pre: (.9, None), "sell at 95c": lambda q, pre: (.95, None), "sell at +10c": lambda q, pre: (q + .1, None), "sell at +20c": lambda q, pre: (min(q + .2, .97), None),
             "stop at half the price": lambda q, pre: (None, q / 2), "stop at -20c": lambda q, pre: (None, q - .2), "stop at 10c": lambda q, pre: (None, .1),
             "+20c or half": lambda q, pre: (min(q + .2, .97), q / 2)}
    for k, f in rules.items():
        X, g = [], defaultdict(list)
        for d, q, pre, B, v, _ in E:
            x = result(q, pre, B, v, *f(q, pre)); X.append(x); g[d].append(x)
        n, m, t, _ = stats(X)
        print(f"{k:30s} net {100*m:+6.2f}c t {t:+5.2f} worst {100*min(X):+.0f}c | " + "  ".join(f"{d} {100*sum(x)/len(x):+.1f} ({len(x)})" for d, x in g.items()))
