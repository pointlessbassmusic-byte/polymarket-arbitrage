"""CS-016: cross-coin same-direction shares on 5-minute windows against 15-minute windows."""
import collections, itertools, json, math, os
D = os.path.join(os.path.dirname(__file__), "..", "data"); C = ["btc", "eth", "sol", "xrp"]
def res(path):
    w = collections.defaultdict(dict)
    for l in open(path):
        r = json.loads(l)
        if r["status"] == "MARKET_STATUS_RESOLVED" and r["outcomePrices"] and set(json.loads(r["outcomePrices"])) == {"0", "1"}:
            p = r["slug"].split("-")
            if p[0] in C: w["-".join(p[3:])][p[0]] = json.loads(r["outcomePrices"])[0] == "1"
    return w
for tag in ("fit", "holdout"):
    w5 = res(os.path.join(D, "cs014", f"results_{tag}.jsonl")); w15 = res(os.path.join(D, "cs002", f"results_{tag}.jsonl"))
    if tag == "fit": w15 = {k: v for k, v in w15.items() if k >= "2026-10-22-1630z"}
    print(f"## {tag}: {len(w5)} five-minute windows, {len(w15)} fifteen-minute windows over the same dates\n\n| pair | 5-minute same way | 15-minute same way | difference | 5-minute latent correlation | 15-minute |\n|---|---|---|---|---|---|")
    low = 0
    for a, b in itertools.combinations(C, 2):
        s = []
        for w in (w5, w15):
            v = [x[a] == x[b] for x in w.values() if a in x and b in x]; s.append(sum(v) / len(v))
        low += s[0] <= s[1] - 0.02
        print(f"| {a.upper()}-{b.upper()} | {s[0]:.4f} | {s[1]:.4f} | {s[0]-s[1]:+.4f} | {math.cos(math.pi*(1-s[0])):.3f} | {math.cos(math.pi*(1-s[1])):.3f} |")
    all4 = [len(set(x.values())) == 1 for x in w5.values() if len(x) == 4]; all15 = [len(set(x.values())) == 1 for x in w15.values() if len(x) == 4]
    print(f"\npairs lower by 2 points or more: {low} of 6. All four the same way: 5-minute {sum(all4)/len(all4):.4f}, 15-minute {sum(all15)/len(all15):.4f}\n")
