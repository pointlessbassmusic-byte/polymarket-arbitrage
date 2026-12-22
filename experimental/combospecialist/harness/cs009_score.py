"""CS-009: double streak-fade signals priced with the CS-005 rule. Streaks from the venue's settled results."""
import collections, datetime as dt, itertools, json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from copula import both
from check_quote import CRYPTO_R
from fees import pmus_combo_taker
D = os.path.join(os.path.dirname(__file__), "..", "data", "cs002")
C = ["btc", "eth", "sol", "xrp"]

def load(tag):
    up = collections.defaultdict(dict); q = {}
    for t in ("fit", "holdout"):     # streaks may reach back across the split; results only, no prices
        for l in open(os.path.join(D, f"results_{t}.jsonl")):
            r = json.loads(l); c = r["slug"].split("-")[0]
            if c in C and r["status"] == "MARKET_STATUS_RESOLVED" and r["outcomePrices"]:
                up[r["start"]][c] = json.loads(r["outcomePrices"])[0] == "1"
    for l in open(os.path.join(D, f"quotes_{tag}.jsonl")):
        r = json.loads(l)
        if r["q"]: q[(r["start"], r["slug"].split("-")[0])] = (r["q"]["longPrice"], r["q"]["shortPrice"])
    return up, q

def call(up, s, c):
    """'up'/'down' call for coin c in window s, or None. Needs the three windows before s, all the same way."""
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00")); prev = []
    for k in (1, 2, 3):
        p = (t - dt.timedelta(minutes=15 * k)).strftime("%Y-%m-%dT%H:%M:%SZ")
        if c not in up.get(p, {}): return None
        prev.append(up[p][c])
    return None if len(set(prev)) > 1 else ("down" if prev[0] else "up")

def ct(rows, vals):
    n = len(vals); mean = sum(vals) / n; g = collections.defaultdict(float); c = collections.Counter()
    for r, v in zip(rows, vals): g[r["d"]] += v; c[r["d"]] += 1
    G = len(g)
    if G < 2: return mean, 0.0
    se = math.sqrt(sum((v - mean * c[k]) ** 2 for k, v in g.items()) * G / (G - 1)) / n
    return mean, mean / se if se else 0.0

for tag in sys.argv[1:]:
    up, q = load(tag); singles, doubles = [], []
    for s in sorted({k[0] for k in q}):
        calls = {c: call(up, s, c) for c in C if (s, c) in q and c in up[s]}
        for c, k in calls.items():
            if k:
                la, sa = q[(s, c)]; ask = la if k == "up" else sa; mid = (la + 1 - sa) / 2 if k == "up" else 1 - (la + 1 - sa) / 2
                singles.append({"d": s[:10], "y": float(up[s][c] == (k == "up")), "mid": mid, "ask": ask})
        for a, b in itertools.combinations(C, 2):
            if calls.get(a) and calls.get(a) == calls.get(b):
                k = calls[a]; m = []
                for c in (a, b):
                    la, sa = q[(s, c)]; mm = (la + 1 - sa) / 2; m.append(mm if k == "up" else 1 - mm)
                y = float(all(up[s][c] == (k == "up") for c in (a, b)))
                doubles.append({"d": s[:10], "y": y, "pred": both(m[0], m[1], CRYPTO_R[f"{a}-{b}"])})
    print(f"## {tag}: {len(singles)} single signals, {len(doubles)} double signals (pair observations) in the quote sample")
    if singles:
        m1, t1 = ct(singles, [r["y"] - r["mid"] for r in singles]); m2, t2 = ct(singles, [r["y"] - r["ask"] for r in singles])
        print(f"single coin: called side wins {sum(r['y'] for r in singles)/len(singles):.4f}; mean opening mid {sum(r['mid'] for r in singles)/len(singles):.4f}, ask {sum(r['ask'] for r in singles)/len(singles):.4f}; "
              f"win minus mid {m1:+.4f} (t {t1:+.1f}); win minus ask {m2:+.4f} (t {t2:+.1f})")
    if doubles:
        m, t = ct(doubles, [r["y"] - r["pred"] for r in doubles]); wr = sum(r["y"] for r in doubles) / len(doubles); pr = sum(r["pred"] for r in doubles) / len(doubles)
        print(f"double: both called sides win {wr:.4f}; rule price {pr:.4f}; win minus rule {m:+.4f} (day-clustered t {t:+.1f})")
        for name, th, reb in (("app fee 0.11", 0.11, 1.0), ("API fee 0.0695", 0.0695, 1.0), ("API fee with 70% rebate", 0.0695, 0.3)):
            ret = [(r["y"] - r["pred"] - reb * pmus_combo_taker(r["pred"], th)) / (r["pred"] + reb * pmus_combo_taker(r["pred"], th)) for r in doubles]
            mm, tt = ct(doubles, ret); print(f"  bought at the rule's price, {name}: return per dollar {100*mm:+.1f}% (t {tt:+.1f})")
    print()
