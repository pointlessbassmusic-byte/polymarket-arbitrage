"""CS-006: same-direction share by prior BTC volatility tercile. Cuts from fit dates; hold-out scored with them."""
import collections, datetime as dt, itertools, json, math, os, sys
D = os.path.join(os.path.dirname(__file__), "..", "data", "cs002")
C = ["btc", "eth", "sol", "xrp"]

def load(tag):
    up = collections.defaultdict(dict); mv = {}
    for l in open(os.path.join(D, f"results_{tag}.jsonl")):
        r = json.loads(l); c = r["slug"].split("-")[0]
        if c not in C or r["status"] != "MARKET_STATUS_RESOLVED" or not r["outcomePrices"] or not r["beat"] or not r["settle"]: continue
        up[r["start"]][c] = json.loads(r["outcomePrices"])[0] == "1"
        if c == "btc": mv[r["start"]] = abs(math.log(float(r["settle"]) / float(r["beat"])))
    rows = []
    for s in sorted(up):
        t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        prev = [(t - dt.timedelta(minutes=15 * k)).strftime("%Y-%m-%dT%H:%M:%SZ") for k in (1, 2, 3, 4)]
        if not all(p in mv for p in prev): continue
        rows.append({"s": s, "d": s[:10], "h": t.hour, "v": sum(mv[p] for p in prev) / 4, "up": up[s]})
    return rows

def share(rows, sel, f=lambda a, b: a == b):
    out = []
    for r in rows:
        if not sel(r): continue
        for a, b in itertools.combinations(C, 2):
            if a in r["up"] and b in r["up"]: out.append((r["d"], 1.0 if f(r["up"][a], r["up"][b]) else 0.0))
    return out

def diff_t(hi, lo):
    mh = sum(v for _, v in hi) / len(hi); ml = sum(v for _, v in lo) / len(lo)
    def cvar(x, m):
        g = collections.defaultdict(float); c = collections.Counter()
        for d, v in x: g[d] += v - m; c[d] += 1
        G = len(g); return sum(v * v for v in g.values()) * G / (G - 1) / len(x) ** 2
    return mh, ml, mh - ml, (mh - ml) / math.sqrt(cvar(hi, mh) + cvar(lo, ml))

fit = load("fit"); vs = sorted(r["v"] for r in fit); c1, c2 = vs[len(vs) // 3], vs[2 * len(vs) // 3]
print(f"tercile cuts from the fit dates: mean absolute BTC move over the prior four windows below {100*c1:.3f}% / above {100*c2:.3f}%\n")
for tag in sys.argv[1:]:
    rows = fit if tag == "fit" else load(tag)
    lo = share(rows, lambda r: r["v"] <= c1); mid = share(rows, lambda r: c1 < r["v"] <= c2); hi = share(rows, lambda r: r["v"] > c2)
    mh, ml, d, t = diff_t(hi, lo)
    print(f"## {tag}: {len(rows)} windows. Same-direction share, pooled over six pairs: low volatility {ml:.4f} (n {len(lo)}), "
          f"middle {sum(v for _, v in mid)/len(mid):.4f}, high {mh:.4f} (n {len(hi)}); high minus low {d:+.4f}, day-clustered t {t:+.1f}")
    print("| pair | low | middle | high |\n|---|---|---|---|")
    for a, b in itertools.combinations(C, 2):
        f = lambda sel: (lambda x: sum(x) / len(x))([1.0 if r["up"][a] == r["up"][b] else 0.0 for r in rows if sel(r) and a in r["up"] and b in r["up"]])
        print(f"| {a}-{b} | {f(lambda r: r['v'] <= c1):.3f} | {f(lambda r: c1 < r['v'] <= c2):.3f} | {f(lambda r: r['v'] > c2):.3f} |")
    us = share(rows, lambda r: 13 <= r["h"] < 21); ot = share(rows, lambda r: not 13 <= r["h"] < 21)
    a_, b_, d2, t2 = diff_t(us, ot)
    print(f"by hour: 13-21 UTC {a_:.4f}, other hours {b_:.4f}, difference {d2:+.4f} (t {t2:+.1f})")
    uu = lambda sel: (lambda x: sum(v for _, v in x) / len(x))(share(rows, sel, lambda a, b: a and b))
    print(f"both-Up frequency by tercile: low {uu(lambda r: r['v'] <= c1):.4f}, middle {uu(lambda r: c1 < r['v'] <= c2):.4f}, high {uu(lambda r: r['v'] > c2):.4f}\n")
