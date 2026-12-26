"""Development, second look at the one lead of explore_inverse.py: table tennis, the real-time model buys an underdog under 30c; buy the
favourite at its ask at the next book read after the signal and hold. Same data, so nothing here is confirmation. Every row is a variant."""
import json
from bisect import bisect_right
from collections import defaultdict

from common import DATA
from explore_inverse import fee
from hist_score import stats


def load():
    out = {}
    for line in (DATA / "tt_pre2/matches.jsonl").open():
        r = json.loads(line)
        if r.get("px") is not None:
            out[r["slug"]] = r["px"]
    E = []
    for x in (DATA / "rt/ledger.jsonl").open():
        r = json.loads(x)
        if r["sport"] == "tt" and r["event"] == "enter":
            E.append(r)
        elif r["event"] == "settle":
            out[r["slug"]] = r["value"] if r["side"] == "long" else 1 - r["value"]
    out |= {k: v for k, v in json.loads((DATA / "explore/outcomes.json").read_text()).items() if k not in out}
    want, T = {e["slug"] for e in E}, defaultdict(list)
    for x in (DATA / "rt/ticks.jsonl").open():
        i = x.find('"slug": "') + 9
        if x[i:x.find('"', i)] in want:
            r = json.loads(x)
            if r.get("bid") and r.get("ask"):
                T[r["slug"]].append((r["t"], r["bid"], r["ask"], r.get("bsz") or 0, r.get("asz") or 0))
    return E, T, out


def bets(E, T, out, lo, hi, wait, anyfirst=True, size=0):
    seen = set()
    for e in E:
        s, L = e["slug"], e["side"] == "long"
        if s in seen or not lo <= e["price"] < hi:
            if not anyfirst:
                seen.add(s)
            continue
        i = bisect_right(T[s], (e["t"] + 1 + wait, 9)) - (0 if wait else 1)
        if not 0 <= i < len(T[s]) or T[s][i][0] - e["t"] > 180:
            continue
        _, b, a, bs, as_ = T[s][i]
        px, sz = (1 - b, bs) if L else (a, as_)
        if sz < size or not .02 < px < .98:
            continue
        seen.add(s)
        if s in out:
            v = 1 - out[s] if L else out[s]
            yield e["t"], v - px - fee(px), px


if __name__ == "__main__":
    E, T, out = load()
    print("matches with no result", len({e["slug"] for e in E} - set(out)))
    def show(nm, X):
        X = sorted(X); h = len(X) // 2
        s = lambda Y: stats([x[1] for x in Y])
        a, b, c = s(X), s(X[:h]), s(X[h:])
        print(f"{nm:46s} n {a[0]:5d} {100*a[1]:+6.2f}c t {a[2]:+5.2f}  halves {100*b[1]:+6.2f} {100*c[1]:+6.2f}  mean price {sum(x[2] for x in X)/len(X):.3f}")
    show("as found: first entry of the match, same book", bets(E, T, out, 0, .3, 0, False))
    show("first entry under 30c, same book", bets(E, T, out, 0, .3, 0))
    show("first entry under 30c, next book", bets(E, T, out, 0, .3, 1))
    show("  and 10 shares at that price", bets(E, T, out, 0, .3, 1, True, 10))
    show("  a book at least 30 s later", bets(E, T, out, 0, .3, 30, True, 10))
    for lo, hi in ((0, .1), (.1, .15), (.15, .2), (.2, .25), (.25, .3), (.3, .35), (.35, .4)):
        show(f"  model side {lo:.2f}-{hi:.2f}, next book", bets(E, T, out, lo, hi, 1, True, 10))
