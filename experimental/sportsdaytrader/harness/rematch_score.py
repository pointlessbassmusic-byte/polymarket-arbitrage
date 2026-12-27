"""SDT-037 scorer: table tennis, back the favourite who lost to the same opponent earlier the same day.
  python3 rematch_score.py dev     development months (hist4, hist2, hist)
  python3 rematch_score.py slugs   the unread rematches of data/hist5, written to data/hist5r/matches.jsonl for hist_pull.py
  python3 rematch_score.py         the one read; refuses while the price pull is incomplete"""
import json
import sys
from collections import defaultdict

from common import DATA
from hist_score import at, fee, stats


def matches(dirs):
    R = {}
    for d in dirs:
        for line in (DATA / d / "matches.jsonl").open():
            m = json.loads(line)
            if m["sport"] == "tt" and " vs. " in (m["title"] or "") and m["start"] and m["fin"] and m["long"] is not None:
                R[m["slug"]] = {**m, "t": m["start"], "w": m["long"], "p": tuple(x.strip().lower() for x in m["title"].split(" vs. ", 1))}
    return sorted(R.values(), key=lambda r: (r["t"], r["slug"]))


def rematches(R):
    """(match, side of the player who lost the latest earlier meeting). Earlier = finished 2 minutes to 10 hours before this start, not a void."""
    seen = defaultdict(list)
    for r in R:
        k = frozenset(r["p"])
        M = [m for m in seen[k] if 120 <= r["t"] - m["fin"] < 36000 and m["w"] in (0.0, 1.0)]
        seen[k].append(r)
        if M:
            m = max(M, key=lambda m: m["fin"])
            yield r, 1 - r["p"].index(m["p"][0 if m["w"] == 1 else 1])


def bets(R, P):
    for r, j in rematches(R):
        h = [x for x in P.get(r["slug"], []) if x[1] and x[2] and 0 < x[1] + x[2] - 1 <= .05 + 1e-9]
        q = at(h, r["t"] - 120)
        if not q or r["fin"] - r["t"] < 300:
            continue
        for who, i in (("loser", j), ("winner", 1 - j)):
            a, o = q[1 + i], q[2 - i]
            y = r["w"] if i == 0 else 1 - r["w"]
            yield {"t": r["t"], "who": who, "fav": a + 1 - o > 1, "mid": y - (a + 1 - o) / 2, "net": y - a - fee(a), "a": a, "lg": r["lg"]}


def line(name, X):
    n, m, t, _ = stats(X)
    print(f"{name:44s} n {n:4d} {100*m:+6.2f}c t {t:+5.2f}")
    return n, m, t


def report(B):
    B = sorted(B, key=lambda b: b["t"])
    J = [b for b in B if b["who"] == "loser" and b["fav"]]
    n, m, t = line("JUDGED favourite who lost, ask and fee", [b["net"] for b in J])
    h = [line(f"  BAR half {i+1}", [b["net"] for b in X])[1] for i, X in enumerate((J[:n // 2], J[n // 2:]))]
    line("shown: same, against the mid", [b["mid"] for b in J])
    line("control: favourite who won, ask and fee", [b["net"] for b in B if b["who"] == "winner" and b["fav"]])
    line("control: underdog who lost, ask and fee", [b["net"] for b in B if b["who"] == "loser" and not b["fav"]])
    for nm, lo, hi in (("under 60c", 0, .6), ("60c and over", .6, 1)):
        line(f"shown: judged, {nm}", [b["net"] for b in J if lo <= b["a"] < hi])
    for g in sorted({b["lg"] for b in J}):
        line(f"shown: judged, {g}", [b["net"] for b in J if b["lg"] == g])
    v = "INCONCLUSIVE" if n < 150 else "PASS" if t >= 2 and min(h) > 0 else "FAIL" if m <= 0 else "ALIVE" if t >= 1 else "INCONCLUSIVE"
    print("by the registered bars:", v)


def prices(dirs):
    return {m["slug"]: m["h"] for d in dirs for m in map(json.loads, (DATA / d / "prices-tt.jsonl").open())}


if __name__ == "__main__":
    if sys.argv[1:] == ["dev"]:
        D = ("hist4", "hist2", "hist")
        report(list(bets(matches(D), prices(D))))
    else:
        R = matches(("hist5",))
        W = [r for r, _ in rematches(R)]
        if sys.argv[1:] == ["slugs"]:
            (DATA / "hist5r").mkdir(exist_ok=True)
            (DATA / "hist5r" / "matches.jsonl").write_text("".join(json.dumps({k: r[k] for k in ("sport", "lg", "slug", "start", "fin", "long", "title")}) + "\n" for r in W))
            sys.exit(f"{len(W)} rematches")
        P = prices(("hist5r",))
        if sum(r["slug"] in P for r in W) < .97 * len(W):
            sys.exit(f"pull incomplete: {sum(r['slug'] in P for r in W)} of {len(W)}")
        report(list(bets(R, P)))
