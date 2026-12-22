"""Exploration, not a registered test: what did buying each single leg at its pre-game ask return, by sample?
Fee: single taker at the API coefficient. Every row printed counts as a trial in the ledger."""
import collections, glob, json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from fees import pmus_single_taker
D = os.path.join(os.path.dirname(__file__), "..", "data")
def won(o):
    if not o or o.get("status") != "MARKET_STATUS_RESOLVED": return None
    op = json.loads(o["outcomePrices"]); return (op[0] == "1") if set(op) == {"0", "1"} else None
def load(tag):
    legs = collections.defaultdict(list); x4 = {}
    for f in glob.glob(os.path.join(D, "cs004", f"games_{tag}_*.jsonl")):
        for l in open(f): x = json.loads(l); x4[x["slug"]] = x
    for l in open(os.path.join(D, "cs003", f"games_{tag}.jsonl")):
        g = json.loads(l)
        if not g.get("ml_q") or won(g.get("ml")) is None: continue
        lg, d = g["league"], g["start"][:10]; q = g["ml_q"]; w = won(g["ml"])
        if q["long_ask"] == q["short_ask"]: continue
        fl = q["long_ask"] > q["short_ask"]
        def add(name, y, ask):
            if ask and 0.02 < ask < 0.98: legs[(lg, name)].append((d, float(y), ask))
        add("favourite to win", w if fl else not w, max(q["long_ask"], q["short_ask"])); add("underdog to win", (not w) if fl else w, min(q["long_ask"], q["short_ask"]))
        for key, nm in (("total", "game total"), ("spread", "spread")):
            if g.get(key) and g.get(key + "_q") and won(g[key]) is not None:
                y = won(g[key]); qq = g[key + "_q"]
                if key == "total": add("game Over", y, qq["long_ask"]); add("game Under", not y, qq["short_ask"])
                else:
                    fav_long = qq["long_ask"] >= 0 and float(g[key]["line"]) < 0   # long side lays points
                    add("favourite covers" if (fav_long == fl or True) and False else "spread long side", y, qq["long_ask"]); add("spread short side", not y, qq["short_ask"])
        x = x4.get(g["slug"])
        if x:
            if x.get("fh") and x.get("fh_q") and won(x["fh"]) is not None:
                add("first-half Over", won(x["fh"]), x["fh_q"]["long_ask"]); add("first-half Under", not won(x["fh"]), x["fh_q"]["short_ask"])
            for i, nm in ((0 if fl else 1, "favourite"), (1 if fl else 0, "underdog")):
                t, tq = x.get(f"tt{i}"), x.get(f"tt{i}_q")
                if t and tq and won(t) is not None:
                    add(f"{nm} team total Over", won(t), tq["long_ask"]); add(f"{nm} team total Under", not won(t), tq["short_ask"])
    return legs
out = {t: load(t) for t in ("fit", "holdout")}
print("| league | leg | sample | games | won | mean ask | won minus ask | return per dollar after fee | t (by date) |\n|---|---|---|---|---|---|---|---|---|")
for key in sorted(out["fit"]):
    for t in ("fit", "holdout"):
        r = out[t].get(key, [])
        if len(r) < 30: continue
        n = len(r); ret = [(y - a - pmus_single_taker(a)) / (a + pmus_single_taker(a)) for _, y, a in r]; m = sum(ret) / n
        g = collections.defaultdict(float)
        for (d, _, _), v in zip(r, ret): g[d] += v - m
        G = len(g); se = math.sqrt(sum(v * v for v in g.values()) * G / (G - 1)) / n
        print(f"| {key[0]} | {key[1]} | {t} | {n} | {sum(y for _, y, _ in r)/n:.3f} | {sum(a for _, _, a in r)/n:.3f} | {sum(y - a for _, y, a in r)/n:+.3f} | {100*m:+.1f}% | {m/se:+.1f} |")
