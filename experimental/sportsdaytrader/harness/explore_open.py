"""Development: early table-tennis quotes. Is the first tradable quote (or any quote hours out) wrong in a way ratings or drift can predict?
Outcome-free measure first: closing-line value = last pre-start mid minus the price paid. The SDT-020 cells (open favourite, drift bins) are not recomputed."""
import glob, gzip, json, math
from collections import defaultdict
from common import DATA
CUT = 1798156800
Q = defaultdict(list)
for f in sorted(glob.glob(str(DATA / "tt_pre2" / "quotes-*"))):
    for l in (gzip.open(f, "rt") if f.endswith("gz") else open(f)):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("bid") and r.get("ask") and r["bid"] < r["ask"]: Q[r["slug"]].append(r)
W = {}
for l in (DATA / "tt_pre2" / "matches.jsonl").open():
    m = json.loads(l)
    if m.get("px") in (0.0, 1.0): W[m["slug"]] = m
rows = sorted({r["id"]: r for r in map(json.loads, (DATA / "tt" / "results.jsonl").open())}.values(), key=lambda r: r["t"] or 0)
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x)); fee = lambda p: .0695 * p * (1 - p)
E, n, T = defaultdict(float), defaultdict(int), []
H = defaultdict(list)                                          # player -> (t, rating after) for point-in-time lookup
ids = {}
for r in rows:
    a, b = r["a"], r["b"]; ids[r["id"]] = (a, b); d = E[a] - E[b]
    x = y = 0
    for g in r["score"].split(","):
        u, v = g.strip().split("-"); x += int(u); y += int(v)
    s = sg(7 * lg(max(.05, min(.95, x / max(1, x + y))))); k = .15
    for p, z in ((a, k * (s - sg(d))), (b, -k * (s - sg(d)))):
        E[p] += z; n[p] += 1; H[p].append((r["t"] or 0, E[p], n[p]))
def rate(p, t):
    z = [h for h in H[p] if h[0] < t - 600]
    return z[-1][1:] if z else (0, 0)
def cl(X):
    if len(X) < 10: return "n%d --" % len(X)
    m = sum(X) / len(X); s = math.sqrt(sum((x - m) ** 2 for x in X) / (len(X) - 1) / len(X)); return f"n{len(X):5d} {100*m:+6.2f}c t{m/s:+.2f}"
data = []
for s, m in W.items():
    q = [r for r in Q.get(s, []) if r["t"] < m["start"] + 3600 and (not m.get("live_t") or r["t"] < m["live_t"] - 1)]
    if len(q) < 5 or m["id"] not in ids: continue
    last = q[-1]
    if last["ask"] - last["bid"] > .05: continue
    a, b = ids[m["id"]]
    for lo, hi in ((6, 24), (3, 6), (1, 3), (.25, 1)):
        c = [r for r in q if lo * 3600 <= m["start"] - r["t"] < hi * 3600]
        if not c: continue
        r = c[0]; (ea, na), (eb, nb) = rate(a, r["t"]), rate(b, r["t"])
        data.append((f"{lo}-{hi}h", s, m["start"], r["bid"], r["ask"], (last["bid"] + last["ask"]) / 2, m["px"], ea - eb if min(na, nb) >= 10 else None, m["lg"]))
print("joined", len({d[1] for d in data}))
for w in ("6-24h", "3-6h", "1-3h", "0.25-1h"):
    D = [d for d in data if d[0] == w]
    if not D: continue
    print(f"\n{w}: n {len(D)}  mean spread {sum(d[4]-d[3] for d in D)/len(D):.3f}  |move to close| {sum(abs(d[5]-(d[3]+d[4])/2) for d in D)/len(D):.3f}  tight(<=5c) {sum(d[4]-d[3]<=.05 for d in D)}")
    for lab, Z in (("dev", [d for d in D if d[2] < CUT]), ("chk", [d for d in D if d[2] >= CUT])):
        R = [d for d in Z if d[7] is not None]
        # slope of move-to-close on (rating prob - mid)
        X = [(sg(d[7]) - (d[3] + d[4]) / 2, d[5] - (d[3] + d[4]) / 2) for d in R]
        sxx = sum(x * x for x, _ in X); be = sum(x * y for x, y in X) / sxx; se = math.sqrt(sum((y - be * x) ** 2 for x, y in X) / (len(X) - 1) / sxx)
        print(f"  {lab} rated n{len(R)} slope of closing move on rating gap {be:+.3f} t{be/se:+.2f}")
        for th in (.03, .08, .15):
            C, P = [], []
            for d in R:
                p = sg(d[7])
                for ask, q, c, y in ((d[4], p, d[5], d[6]), (1 - d[3], 1 - p, 1 - d[5], 1 - d[6])):
                    if q - ask - fee(ask) >= th and .08 < ask < .92: C.append(c - ask - fee(ask)); P.append(y - ask - fee(ask))
            print(f"     rating edge>={th}: CLV net {cl(C)} | settled {cl(P)}")
        # mean reversion / longshot at that time, tight quotes
        for lo, hi in ((.05, .25), (.25, .5), (.5, .75), (.75, .95)):
            C, P = [], []
            for d in Z:
                if d[4] - d[3] > .05: continue
                for ask, c, y in ((d[4], d[5], d[6]), (1 - d[3], 1 - d[5], 1 - d[6])):
                    if lo <= ask < hi: C.append(c - ask - fee(ask)); P.append(y - ask - fee(ask))
            print(f"     tight, ask {lo}-{hi}: CLV {cl(C)} | settled {cl(P)}")
