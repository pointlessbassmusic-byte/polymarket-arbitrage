"""SDT-038: the SDT-034 rule, unchanged, on table-tennis matches of 2026-07-01 to 09-22, without the 718 read for SDT-037.   python3 surge_summer.py"""
import json
import statistics
import sys
from datetime import datetime, timezone

from common import DATA
from explore_rise import stats
from hist_score import at
from surge_score import bets, firsts


def load(d="hist5", skip="hist5r"):
    """(start, (prices before the start, rows after it, payout)), as explore_target.load, minus the matches already read."""
    old = {json.loads(x)["slug"] for x in (DATA / skip / "prices-tt.jsonl").open()} if skip else set()
    for line in (DATA / d / "prices-tt.jsonl").open():
        m = json.loads(line)
        h = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= 0.05 + 1e-9]
        a = at(h, m["start"] - 120) if h else None
        if m["slug"] not in old and a and a[1] != a[2]:
            yield m["start"], (a, [r for r in h if r[0] > m["start"] - 120], m["long"])


def show(name, X):
    n, m, t, _ = stats([x[1] for x in X])
    print(f"{name:40s} n {n:4d} net {100*m:+6.2f}c t {t:+5.2f} mean paid {sum(x[2] for x in X)/max(1,n):.3f}")


if __name__ == "__main__":
    a = sys.argv[1:]
    listed = sum(json.loads(x)["sport"] == "tt" for x in (DATA / (a[0] if a else "hist5") / "matches.jsonl").open())
    R = sorted(load(a[0], None) if a else load(), key=lambda r: r[0])
    print(len(R), "usable matches of", listed, "listed")
    run = lambda f, *k: [(t, *b) for t, r in R for b in f([r], *k)]
    X = run(bets, .05, .2, 1.5)
    show("JUDGED longshot 5-20c, x1.5", X)
    mid = statistics.median(x[0] for x in X)
    show("  first half", [x for x in X if x[0] < mid]); show("  second half", [x for x in X if x[0] >= mid])
    for k in sorted({datetime.fromtimestamp(x[0], timezone.utc).strftime("%Y-%m") for x in X}):
        show("  " + k, [x for x in X if datetime.fromtimestamp(x[0], timezone.utc).strftime("%Y-%m") == k])
    show("control: same favourites, first price", run(firsts, .05, .2))
    show("shown x1.25", run(bets, .05, .2, 1.25)); show("shown x2", run(bets, .05, .2, 2)); show("shown longshot 20-30c, x1.5", run(bets, .2, .3, 1.5))
