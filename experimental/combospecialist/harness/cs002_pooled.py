"""After both samples are read: pooled fair-value table for four coins, sign correlation, effective number of bets."""
import collections, itertools, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from fees import pmus_combo_taker
D = os.path.join(os.path.dirname(__file__), "..", "data", "cs002")
C = ["btc", "eth", "sol", "xrp"]
by = collections.defaultdict(dict)
for tag in ("fit", "holdout"):
    for l in open(os.path.join(D, f"results_{tag}.jsonl")):
        r = json.loads(l); c = r["slug"].split("-")[0]
        if r["status"] == "MARKET_STATUS_RESOLVED" and r["outcomePrices"] and c in C:
            by[r["start"]][c] = json.loads(r["outcomePrices"])[0] == "1"
W = [v for v in by.values() if len(v) == 4]
n = len(W); print(f"pooled 2026-10-16 to 2026-12-20: {n} windows with all four coins resolved\n")
def be(j):
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        if m + pmus_combo_taker(m) < j: lo = m
        else: hi = m
    return lo
print("| legs | frequency (fair value) | product of leg frequencies | highest price a taker can pay and break even (API fee, no rebate) |\n|---|---|---|---|")
rho = []
for a, b in itertools.combinations(C, 2):
    same = sum(v[a] == v[b] for v in W) / n; rho.append(2 * same - 1)
    for name, f in ((f"{a} Up + {b} Up", lambda v: v[a] and v[b]), (f"{a} Down + {b} Down", lambda v: not v[a] and not v[b]),
                    (f"{a} Up + {b} Down", lambda v: v[a] and not v[b]), (f"{a} Down + {b} Up", lambda v: not v[a] and v[b])):
        j = sum(map(f, W)) / n
        pa = sum(v[a] for v in W) / n; pb = sum(v[b] for v in W) / n
        prod = (pa if "%s Up" % a in name else 1 - pa) * (pb if "%s Up" % b in name else 1 - pb)
        print(f"| {name} | {j:.3f} | {prod:.3f} | {be(j):.3f} |")
for k in (3, 4):
    for cs in itertools.combinations(C, k):
        for d, f in (("Up", lambda v: all(v[c] for c in cs)), ("Down", lambda v: not any(v[c] for c in cs))):
            j = sum(map(f, W)) / n; prod = 1.0
            for c in cs:
                p = sum(v[c] for v in W) / n; prod *= p if d == "Up" else 1 - p
            print(f"| {' + '.join(cs)} all {d} | {j:.3f} | {prod:.3f} | {be(j):.3f} |")
r = sum(rho) / len(rho)
print(f"\nsign correlation per pair (2 x same-share - 1): " + ", ".join(f"{a}-{b} {x:.2f}" for (a, b), x in zip(itertools.combinations(C, 2), rho)))
print(f"mean {r:.2f}; effective number of independent bets when the same side is held on k coins in one window: "
      + ", ".join(f"k={k}: {k / (1 + (k - 1) * r):.2f}" for k in (2, 3, 4)))
dist = collections.Counter(sum(v.values()) for v in W)
print("number of coins Up out of four: " + ", ".join(f"{k}: {dist[k]/n:.3f}" for k in range(5)))
