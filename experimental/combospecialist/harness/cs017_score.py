"""CS-017: margin per fill for the price-posting side in NBA half-winner markets. usage: cs017_score.py fit|holdout"""
import collections, json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import cs0710_score as S
D = os.path.join(os.path.dirname(__file__), "..", "data")
def ct(v):
    n = len(v)
    if n < 3: return 0, 0, n
    m = sum(x for _, x in v) / n; g = collections.defaultdict(float)
    for d, x in v: g[d] += x - m
    G = len(g); se = math.sqrt(sum(x * x for x in g.values()) * G / (G - 1)) / n
    return m, m / se if se else 0, n
for tag in sys.argv[1:]:
    b = S.base(tag); sell = collections.defaultdict(list); buy = collections.defaultdict(list); wid = collections.defaultdict(list); tot = collections.Counter(); two = collections.Counter()
    for l in open(os.path.join(D, "cs010", f"games_{tag}.jsonl")):
        x = json.loads(l); g = S.game(b[x["slug"]]) if x["slug"] in b else None
        if g is None: continue
        t = x["teams"]; fav, dog = (t[0], t[1]) if g["fl"] else (t[1], t[0])
        for k in ("h1", "h2"):
            for m in x[k]:
                code = m["slug"].rsplit("-", 1)[1]; who = "favourite" if code == fav else "underdog" if code == dog else "tie"
                y = S.won(m); q = m.get("q")
                if y is None: continue
                tot[k] += 1
                if not q or q["long_ask"] >= 0.97 or 1 - q["short_ask"] <= 0.03: continue
                two[k] += 1; ask, bid = q["long_ask"], 1 - q["short_ask"]
                for key in ((k, "all"), (k, who)):
                    sell[key].append((g["date"], ask - float(y))); buy[key].append((g["date"], float(y) - bid)); wid[key].append(ask - bid)
    print(f"## {tag}\n\n| market | outcome | quotes | seller's margin at the ask | t | buyer's margin at the bid | t | mean width (ask - bid) |\n|---|---|---|---|---|---|---|---|")
    for k, nm in (("h2", "second-half winner"), ("h1", "first-half winner")):
        for who in ("all", "favourite", "underdog", "tie"):
            ms, ts, n = ct(sell[(k, who)]); mb, tb, _ = ct(buy[(k, who)])
            if n: print(f"| {nm} | {who} | {n} | {ms:+.3f} | {ts:+.1f} | {mb:+.3f} | {tb:+.1f} | {sum(wid[(k, who)])/n:.3f} |")
        print(f"| {nm} | share of resolved outcomes with a two-sided quote | {two[k]} of {tot[k]} | | | | | |")
    print()
