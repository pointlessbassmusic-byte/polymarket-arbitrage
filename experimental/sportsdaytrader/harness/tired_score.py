"""SDT-036 scorer: a resting buy on the fresher player in tennis singles. `python3 tired_score.py dev` re-reads the development months,
`python3 tired_score.py` scores the unread month (data/hist4) and refuses while its price pull is incomplete."""
import json
import sys
from collections import defaultdict

from common import DATA
from explore_tired import load
from hist_score import at, stats

MINS, GAMES = 90, 4


def orders(R):
    last = defaultdict(list)
    for r in R:
        for p in r["p"]:
            last[p].append(r)
    for r in R:
        if not r["h"] or r["w"] is None or r["fin"] - r["t"] < 1800:      # a start stamped after play began puts in-play prices in the window
            continue
        t0, L = r["t"] - 60 * MINS, []
        a = at(r["h"], t0)
        for p in r["p"]:
            z = [m for m in last[p] if m["fin"] <= t0 and 8 * 3600 <= r["t"] - m["fin"] <= 40 * 3600 and m["g"][0]]
            L.append(z[-1]["g"][0] if z else None)
        if not a or None in L or abs(L[0] - L[1]) < GAMES:
            continue
        for who in ("fresher", "tired"):
            first = (L[0] < L[1]) == (who == "fresher")
            px, me = 1 - a[2 if first else 1], 1 if first else 2
            if .05 <= px <= .95:
                low = min((q[me] for q in r["h"] if t0 < q[0] <= r["t"] - 120), default=9)
                yield {"t": r["t"], "who": who, "px": px, "pnl": (r["w"] if first else 1 - r["w"]) - px,
                       "touch": low <= px + 1e-9, "through": low <= px - .01 + 1e-9}


def line(name, X):
    n, m, t, _ = stats(X)
    print(f"{name:34s} n {n:5d} {100*m:+6.2f}c t {t:+5.2f}")
    return n, m, t


def report(O):
    G = {(w, f): [o["pnl"] for o in O if o["who"] == w and o[f]] for w in ("fresher", "tired") for f in ("touch", "through")}
    print("orders on the fresher player", sum(o["who"] == "fresher" for o in O))
    n, m, t = line("JUDGED fresher, touch", G["fresher", "touch"])
    _, m2, _ = line("BAR     fresher, 1c through", G["fresher", "through"])
    nt, mt, tt = line("control tired, touch", G["tired", "touch"])
    line("control tired, 1c through", G["tired", "through"])
    se = ((m / t) ** 2 + (mt / tt) ** 2) ** .5
    z = (m - mt) / se
    print(f"fresher minus tired {100*(m-mt):+.2f}c z {z:+.2f}")
    for nm, lo, hi in (("favourite", .5, 1), ("underdog", 0, .5)):
        line(f"shown: fresher, touch, {nm}", [o["pnl"] for o in O if o["who"] == "fresher" and o["touch"] and lo <= o["px"] < hi])
    v = "INCONCLUSIVE" if n < 250 else "PASS" if t >= 2 and m2 > 0 else "FAIL" if m <= 0 else "ALIVE" if z >= 1.645 else "INCONCLUSIVE"
    print("by the registered bars:", v)


if __name__ == "__main__":
    if sys.argv[1:] == ["dev"]:
        report(list(orders(load())))
    else:
        d = DATA / "hist4"
        want = {m["slug"] for m in map(json.loads, (d / "matches.jsonl").open()) if m["sport"] == "tennis" and m["start"] and m["long"] is not None}
        have = {json.loads(x)["slug"] for x in (d / "prices-tennis.jsonl").open()}
        if len(want & have) < .97 * len(want):
            sys.exit(f"pull incomplete: {len(want & have)} of {len(want)}")
        report(list(orders(load(("hist4",)))))
