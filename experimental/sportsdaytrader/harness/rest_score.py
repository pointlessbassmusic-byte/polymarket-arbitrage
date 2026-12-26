"""SDT-030 arm 1: the unread month (matches that started 2026-10-23 to 2026-11-21).   HIST=hist2 python3 rest_score.py"""
import json
import os

from common import DATA
from hist_score import at, holm, stats

HALF = 1794096000                                             # 2026-11-08T00:00Z


def rows(sport):
    for line in (DATA / os.environ.get("HIST", "hist2") / f"prices-{sport}.jsonl").open():
        m = json.loads(line)
        m["h"] = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= 0.05 + 1e-9]
        if m["h"]:
            yield m


def orders(M, stop=0):
    """stop: seconds before the scheduled start when the order is withdrawn and the last mid is read."""
    for m in M:
        t0 = m["start"] - 5400
        r, e = at(m["h"], t0), at(m["h"], m["start"] - stop)
        if not r or r[1] == r[2]:
            continue
        L = r[1] > r[2]
        a, o = (r[1], r[2]) if L else (r[2], r[1])
        px = round(1 - o, 4)
        if not 0.50 <= px <= 0.95:
            continue
        k = 1 if L else 2
        mid = (e[k] + 1 - e[3 - k]) / 2
        yield {"t": m["start"], "lg": m["lg"], "px": px, "v": m["long"] if L else 1 - m["long"], "mid": mid,
               "hit": any(t0 < q[0] <= m["start"] - stop and q[k] <= px + 1e-9 for q in m["h"])}


def line(name, X, p=None):
    n, m, t, _ = stats([x for _, x in X])
    a, b = stats([x for s, x in X if s < HALF]), stats([x for s, x in X if s >= HALF])
    print(f"{name:44s} n {n:5d} {100*m:+6.2f}c t {t:+5.2f}  halves {100*a[1]:+6.2f} ({a[0]}) {100*b[1]:+6.2f} ({b[0]})" + (f"  Holm p {p:.3f}" if p is not None else ""))


if __name__ == "__main__":
    R = {s: list(rows(s)) for s in ("tennis", "tt")}
    D = {s: list(orders(m for m in R[s] if m["long"] in (0.0, 1.0))) for s in R}
    V = {(s, k): list(orders(R[s], k)) for s in R for k in (0, 120)}
    A = {s: [(o["t"], o["v"] - o["px"]) for o in D[s]] for s in D}
    P = dict(zip(D, holm([stats([x for _, x in A[s]])[3] for s in D])))
    for s in D:
        line(f"{s} (a) every order filled", A[s], P[s])
        line(f"{s} (b) only orders the price fell to", [(o["t"], o["v"] - o["px"]) for o in D[s] if o["hit"]])
        line(f"{s} orders the price did not fall to", [(o["t"], o["v"] - o["px"]) for o in D[s] if not o["hit"]])
        line(f"{s} B: result minus last pre-start mid", [(o["t"], o["v"] - o["mid"]) for o in D[s]])
        for h, w in ((True, "hit"), (False, "not hit")):      # Mandel's check: does B hold for the orders that fill?
            line(f"{s} B, {w}", [(o["t"], o["v"] - o["mid"]) for o in D[s] if o["hit"] == h])
        line(f"{s} C: last mid minus order price, all", [(o["t"], o["mid"] - o["px"]) for o in D[s]])
        line(f"{s} C, orders the price fell to", [(o["t"], o["mid"] - o["px"]) for o in D[s] if o["hit"]])
        for lg in sorted({o["lg"] for o in D[s]}):
            line(f"   {lg} (a)", [(o["t"], o["v"] - o["px"]) for o in D[s] if o["lg"] == lg])
        print(f"   -- {s}, voids counted at what they paid: {sum(o['v'] not in (0.0, 1.0) for o in V[s, 0])} of {len(V[s, 0])} orders")
        for k in (0, 120):
            for nm, Z in (("all", V[s, k]), ("UTR", [o for o in V[s, k] if o["lg"] == "utr"]), ("without UTR", [o for o in V[s, k] if o["lg"] != "utr"])):
                if s == "tt" and nm != "all":
                    continue
                line(f"   T-{k // 60} {nm} (a) with voids", [(o["t"], o["v"] - o["px"]) for o in Z])
                line(f"   T-{k // 60} {nm} (b) with voids", [(o["t"], o["v"] - o["px"]) for o in Z if o["hit"]])
                line(f"   T-{k // 60} {nm} B with voids", [(o["t"], o["v"] - o["mid"]) for o in Z])
        for lg in sorted({o["lg"] for o in V[s, 0]}):
            line(f"   {lg} (a) with voids", [(o["t"], o["v"] - o["px"]) for o in V[s, 0] if o["lg"] == lg])
