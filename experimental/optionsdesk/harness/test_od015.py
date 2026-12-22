"""Scorer check for OD-015 on synthetic months with hand-computed answers. Reads no real data."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_od015 as o

E, X = "2020-01-06", "2020-02-21"


def put(k, bid, ask, delta=-0.20):
    return [X, k, bid, ask, delta]


syms = [f"A{c}" for c in "ABCDEFGHI"]                       # nine stocks, ratios 1..9
j = {"vol": {s: [float(i + 1), 1.0] for i, s in enumerate(syms)}, "puts": {s: [put(90, 1.0, 1.1)] for s in syms}, "done": [], "failed": []}
j["vol"]["WIDE"] = [99.0, 1.0]; j["puts"]["WIDE"] = [put(90, 1.0, 1.5)]          # half-spread 20%: not eligible
j["vol"]["NOBID"] = [99.0, 1.0]; j["puts"]["NOBID"] = [put(90, 0.0, 0.1)]
j["vol"]["XLK"] = [99.0, 1.0]; j["puts"]["XLK"] = [put(90, 1.0, 1.1)]            # fund
j["puts"]["NOVOL"] = [put(90, 1.0, 1.1)]
assert sorted(e[0] for e in o.eligible(j, E)) == syms

raw = {s: {E: 100.0, X: 100.0} for s in syms}
raw["AI"][X] = 80.0                                          # richest: put finishes 10 in the money
raw["AA"][X] = 110.0                                         # cheapest: stock +10%
adj = {s: dict(v) for s, v in raw.items()}
raw["AE"][X], adj["AE"][E] = 50.0, 50.0; adj["AE"][X] = 50.0  # 2-for-1 split inside the hold
del raw["AF"][X]                                             # delisted
o.load = lambda: {E: j}
res, months = o.run("2020", "2023", raw, adj, set())
m = months[0]
win, loss = (100 * 1.0 - 0.05) / (100 * 89), (100 * (1.0 - 10) - 0.05) / (100 * 89)
close = lambda a, b: abs(a - b) < 1e-12
assert close(m["rich"]["r"], (win * 2 + loss) / 3), m["rich"]
assert close(m["rich"]["bench"], 0.20 * -0.20 * 100 / 89 / 3)
assert close(m["cheap"]["r"], win) and close(m["cheap"]["bench"], 0.20 * 0.10 * 100 / 89 / 3)
assert m["middle"]["n"] == 1 and res["skipped"] == {"split": 1, "no closing price (delisted or not traded)": 1}
o.load = lambda: {E: j, "2020-01-07": j}
r2, m2 = o.run("2020", "2023", raw, adj, {E})                # the dropped date is counted and not scored
assert r2["skipped"]["date dropped for a download hole"] == 1 and len(m2) <= 1
d = lambda *r: [["puts", *x] for x in r]
assert o.covered(d(("A", "M"), ("M", "["))) and not o.covered(d(("A", "L"), ("M", "["))) and o.covered(d(("A", "C"), ("B", "["), ("A", "B")))
print("all checks pass")
