"""CS-014: a 15-minute result with the 5-minute results inside it. usage: cs014_score.py fit|holdout"""
import collections, datetime as dt, json, math, os, sys
D = os.path.join(os.path.dirname(__file__), "..", "data"); C = ["btc", "eth", "sol", "xrp"]
def res(path):
    out = {}
    for l in open(path):
        r = json.loads(l)
        if r["status"] == "MARKET_STATUS_RESOLVED" and r["outcomePrices"] and set(json.loads(r["outcomePrices"])) == {"0", "1"}:
            p = r["slug"].split("-"); out[(p[0], "-".join(p[3:]))] = json.loads(r["outcomePrices"])[0] == "1"
    return out
def key(t): return t.strftime("%Y-%m-%d-%H%Mz")
def ct(v):
    n = len(v); m = sum(x for _, x in v) / n; g = collections.defaultdict(float)
    for d, x in v: g[d] += x - m
    G = len(g); return m, math.sqrt(sum(x * x for x in g.values()) * G / (G - 1)) / n, n
for tag in sys.argv[1:]:
    r5, r15 = res(os.path.join(D, "cs014", f"results_{tag}.jsonl")), res(os.path.join(D, "cs002", f"results_{tag}.jsonl"))
    same = collections.defaultdict(list); up = collections.defaultdict(list); cross = collections.defaultdict(list); first = None
    for (c, k), y15 in r15.items():
        if c not in C: continue
        t = dt.datetime.strptime(k, "%Y-%m-%d-%H%Mz"); ys = [r5.get((c, key(t + dt.timedelta(minutes=5 * i)))) for i in range(3)]
        if None in ys: continue
        first = min(first, k) if first else k
        for i, y in enumerate(ys):
            same[(c, i + 1)].append((k[:10], float(y == y15))); same[("all", i + 1)].append((k[:10], float(y == y15)))
            up[i + 1].append((k[:10], float(y and y15)))
        for o in C:
            if o != c and r5.get((o, k)) is not None: cross[(o, c)].append((k[:10], float(r5[(o, k)] == y15)))
    print(f"## {tag}: first 15-minute window with all three 5-minute results: {first}; model same-way share 0.696 (both Up 0.348)")
    for i in (1, 2, 3):
        m, se, n = ct(same[("all", i)]); mu, _, _ = ct(up[i])
        print(f"5-minute window {i} with its 15-minute window, four coins pooled: same way {m:.4f} (day-clustered se {se:.4f}, n {n}); both Up {mu:.4f}; gap to model {m-0.696:+.4f}")
        print("   by coin: " + ", ".join(f"{c.upper()} {ct(same[(c, i)])[0]:.3f}" for c in C))
    print("first 5-minute window of one coin with the 15-minute window of another, same way: " + ", ".join(f"{a.upper()}>{b.upper()} {ct(v)[0]:.3f}" for (a, b), v in sorted(cross.items())))
    print()
