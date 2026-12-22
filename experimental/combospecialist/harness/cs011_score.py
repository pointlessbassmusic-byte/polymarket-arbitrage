"""CS-011: cross-coin lag inside the window, from the CS-005 minute mids."""
import collections, glob, itertools, json, math, os, sys
D = os.path.join(os.path.dirname(__file__), "..", "data")
C = ["btc", "eth", "sol", "xrp"]
def load(tag):
    up = collections.defaultdict(dict); px = collections.defaultdict(dict)
    for l in open(os.path.join(D, "cs002", f"results_{tag}.jsonl")):
        r = json.loads(l)
        if r["status"] == "MARKET_STATUS_RESOLVED" and r["outcomePrices"]:
            up[r["start"]][r["slug"].split("-")[0]] = json.loads(r["outcomePrices"])[0] == "1"
    for f in glob.glob(os.path.join(D, "cs005", f"px_{tag}_*.jsonl")):
        for l in open(f):
            r = json.loads(l); px[r["start"]][r["slug"].split("-")[0]] = r["px"]
    return up, px
def obs(up, px, thr, minutes=("5", "10"), leaders=C):
    out = []
    for s in px:
        for a, b in itertools.permutations(C, 2):
            if a not in leaders or a not in px[s] or b not in px[s] or b not in up[s]: continue
            for m in minutes:
                if m in px[s][a] and m in px[s][b]:
                    d = px[s][a][m] - px[s][b][m]
                    if d >= thr: out.append((s[:10], float(up[s][b]) - px[s][b][m]))
                    elif d <= -thr: out.append((s[:10], float(not up[s][b]) - (1 - px[s][b][m])))
    return out
def ct(o):
    n = len(o)
    if n < 2: return 0, 0, n
    mean = sum(v for _, v in o) / n; g = collections.defaultdict(float); c = collections.Counter()
    for d, v in o: g[d] += v; c[d] += 1
    G = len(g); se = math.sqrt(sum((v - mean * c[k]) ** 2 for k, v in g.items()) * G / (G - 1)) / n
    return mean, mean / se if se else 0, n
for tag in sys.argv[1:]:
    up, px = load(tag)
    m, t, n = ct(obs(up, px, 0.15)); print(f"## {tag}: threshold 0.15, minutes 5 and 10: n {n}, mean edge {m:+.4f}, day-clustered t {t:+.1f}")
    for lab, kw in (("threshold 0.10", dict(thr=0.10)), ("threshold 0.25", dict(thr=0.25)), ("minute 5 only", dict(thr=0.15, minutes=("5",))),
                    ("minute 10 only", dict(thr=0.15, minutes=("10",))), ("BTC as the leader only", dict(thr=0.15, leaders=["btc"]))):
        m, t, n = ct(obs(up, px, **kw)); print(f"  {lab}: n {n}, mean edge {m:+.4f}, t {t:+.1f}")
