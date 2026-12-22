"""CS-005 score: copula rule against product and min, on the hold-out. Correlations come from the fit table only."""
import collections, glob, itertools, json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from copula import both, r_from_same_share
D = os.path.join(os.path.dirname(__file__), "..", "data")
C = ["btc", "eth", "sol", "xrp"]
fit = json.load(open(os.path.join(D, "cs002", "table_fit.json")))
R = {(a, b): r_from_same_share(fit[f"{a}-{b}"]["same"]) for a, b in itertools.combinations(C, 2)}
print("correlations from the fit dates: " + ", ".join(f"{a}-{b} {r:.3f}" for (a, b), r in R.items()))

def load(tag):
    up = collections.defaultdict(dict); px = collections.defaultdict(dict)
    for l in open(os.path.join(D, "cs002", f"results_{tag}.jsonl")):
        r = json.loads(l)
        if r["status"] == "MARKET_STATUS_RESOLVED" and r["outcomePrices"]:
            up[r["start"]][r["slug"].split("-")[0]] = json.loads(r["outcomePrices"])[0] == "1"
    for f in glob.glob(os.path.join(D, "cs005", f"px_{tag}_*.jsonl")):
        for l in open(f):
            r = json.loads(l); px[r["start"]][r["slug"].split("-")[0]] = r["px"]
    obs = []
    for s in px:
        for a, b in itertools.combinations(C, 2):
            if a in px[s] and b in px[s] and a in up[s] and b in up[s]:
                for m in ("0", "5", "10"):
                    if m in px[s][a] and m in px[s][b]:
                        pa, pb = px[s][a][m], px[s][b][m]; r = R[(a, b)]
                        uu = both(pa, pb, r)
                        obs.append({"d": s[:10], "m": m, "pa": pa, "pb": pb, "uu": uu, "ud": pa - uu,
                                    "y_uu": float(up[s][a] and up[s][b]), "y_ud": float(up[s][a] and not up[s][b])})
    return obs

def ct(obs, vals):
    g = collections.defaultdict(float)
    for o, v in zip(obs, vals): g[o["d"]] += v
    n = len(vals); mean = sum(vals) / n; G = len(g)
    cnt = collections.Counter(o["d"] for o in obs)
    se = math.sqrt(sum((v - mean * cnt[k]) ** 2 for k, v in g.items()) * G / (G - 1)) / n
    return mean, mean / se if se else 0.0

def report(obs, label, key="uu", y="y_uu", naive=True):
    n = len(obs); srt = sorted(obs, key=lambda o: o[key]); out = []
    print(f"\n### {label}: {n} observations")
    print("| third of predictions | mean predicted | realised | gap |\n|---|---|---|---|")
    ok = True
    for i in range(3):
        part = srt[i * n // 3:(i + 1) * n // 3]
        p = sum(o[key] for o in part) / len(part); q = sum(o[y] for o in part) / len(part)
        ok &= abs(p - q) <= 0.03
        print(f"| {i + 1} | {p:.3f} | {q:.3f} | {p - q:+.3f} |")
    b = [(o[key] - o[y]) ** 2 for o in obs]
    print(f"Brier, rule: {sum(b) / n:.4f}")
    res = [ok]
    if naive:
        for name, f in (("product of the two mids", lambda o: o["pa"] * o["pb"]), ("smaller of the two mids", lambda o: min(o["pa"], o["pb"]))):
            bn = [(f(o) - o[y]) ** 2 for o in obs]
            mean, t = ct(obs, [x - z for x, z in zip(bn, b)])
            print(f"Brier, {name}: {sum(bn) / n:.4f}; naive minus rule {mean:+.4f}, clustered t {t:+.1f}; mean naive price {sum(f(o) for o in obs)/n:.3f} against realised {sum(o[y] for o in obs)/n:.3f}")
            res.append(t >= 2 and mean > 0)
    return res

tag = sys.argv[1]
obs = load(tag)
res = report(obs, f"{tag}, both Up, all three minutes pooled (the judged cell on the hold-out)")
print(f"\nregistered bar: thirds within 3 points {'yes' if res[0] else 'no'}; beats product {'yes' if res[1] else 'no'}; beats min {'yes' if res[2] else 'no'} -> {'PASS' if all(res) else 'FAIL'}")
for m in ("0", "5", "10"):
    report([o for o in obs if o["m"] == m], f"{tag}, both Up, minute {m}")
report(obs, f"{tag}, A Up and B Down, pooled", key="ud", y="y_ud", naive=False)
