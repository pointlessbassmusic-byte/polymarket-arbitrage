"""CS-002 score. usage: cs002_score.py fit|holdout  (holdout also loads the fit table for the stability check)"""
import collections, itertools, json, os, random, sys
sys.path.insert(0, os.path.dirname(__file__))
from fees import pmus_combo_taker
D = os.path.join(os.path.dirname(__file__), "..", "data", "cs002")
COINS = ["btc", "eth", "sol", "xrp", "doge"]

def load(tag):
    by = collections.defaultdict(dict); bad = 0; n = 0; unresolved = 0
    for l in open(os.path.join(D, f"results_{tag}.jsonl")):
        r = json.loads(l); coin = r["slug"].split("-")[0]
        if r["status"] != "MARKET_STATUS_RESOLVED" or r["beat"] is None or r["settle"] is None:
            unresolved += 1; continue
        up = float(r["settle"]) >= float(r["beat"]); op = json.loads(r["outcomePrices"]) if r["outcomePrices"] else None
        n += 1
        if op and (op[0] == "1") != up: bad += 1; up = (op[0] == "1")   # the resolved outcome governs
        by[r["start"]][coin] = up
    q = {}
    p = os.path.join(D, f"quotes_{tag}.jsonl")
    if os.path.exists(p):
        for l in open(p):
            r = json.loads(l)
            if r["q"]: q[(r["start"], r["slug"].split("-")[0])] = (r["q"]["longPrice"], r["q"]["shortPrice"])
    return by, q, n, bad, unresolved

def block_ci(windows, fn, B=1000, seed=7):
    days = collections.defaultdict(list)
    for s, v in windows: days[s[:10]].append(v)
    keys = sorted(days); rnd = random.Random(seed); out = []
    for _ in range(B):
        samp = [v for k in (rnd.choice(keys) for _ in keys) for v in days[k]]
        out.append(fn(samp))
    out.sort(); return out[int(0.025 * B)], out[int(0.975 * B)]

def table(tag):
    by, q, n, bad, unres = load(tag)
    print(f"## {tag}: {n} resolved coin-windows over {len(by)} window starts; {unres} unresolved or missing prices; "
          f"{bad} where settle>=beat disagreed with the resolved outcome (resolved outcome used)")
    print("coin up-rate: " + ", ".join(f"{c} {sum(v[c] for v in by.values() if c in v)/max(1,sum(1 for v in by.values() if c in v)):.4f} (n {sum(1 for v in by.values() if c in v)})" for c in COINS))
    res = {}
    print("\n| pair | n | same | 95% CI (day blocks) | both Up | both Down | Up/Down | Down/Up | product of Up rates |")
    print("|---|---|---|---|---|---|---|---|---|")
    for a, b in itertools.combinations(COINS, 2):
        w = [(s, (v[a], v[b])) for s, v in sorted(by.items()) if a in v and b in v]
        m = len(w)
        if not m: continue
        same = sum(x == y for _, (x, y) in w) / m
        uu = sum(x and y for _, (x, y) in w) / m; dd = sum((not x) and (not y) for _, (x, y) in w) / m
        ud = sum(x and not y for _, (x, y) in w) / m; du = sum((not x) and y for _, (x, y) in w) / m
        pa = sum(x for _, (x, y) in w) / m; pb = sum(y for _, (x, y) in w) / m
        lo, hi = block_ci(w, lambda s: sum(x == y for x, y in s) / len(s))
        res[f"{a}-{b}"] = {"n": m, "same": same, "uu": uu, "dd": dd, "ud": ud, "du": du}
        print(f"| {a}-{b} | {m} | {same:.4f} | {lo:.4f}-{hi:.4f} | {uu:.4f} | {dd:.4f} | {ud:.4f} | {du:.4f} | {pa*pb:.4f} |")
    print("\n| coins | n | all Up | product of Up rates | all Down | product of Down rates |")
    print("|---|---|---|---|---|---|")
    for k in (3, 4, 5):
        for cs in itertools.combinations(COINS, k):
            w = [v for v in by.values() if all(c in v for c in cs)]
            if not w: continue
            m = len(w); au = sum(all(v[c] for c in cs) for v in w) / m; ad = sum(not any(v[c] for c in cs) for v in w) / m
            pu = pd = 1.0
            for c in cs:
                r = sum(v[c] for v in w) / m; pu *= r; pd *= 1 - r
            res["+".join(cs)] = {"n": m, "all_up": au, "all_down": ad}
            if k == 5 or cs[0] == "btc" and k == 3 and cs[1] == "eth" or k == 4 and "doge" not in cs:
                print(f"| {'+'.join(cs)} | {m} | {au:.4f} | {pu:.4f} | {ad:.4f} | {pd:.4f} |")
    # hypothetical: combo bought at the product of opening leg asks
    print("\nHypothetical (not a quoted price): two-coin same-direction combo bought at the product of the two opening leg asks,")
    print("combo taker fee at the API coefficient 0.0695 with the 2026-12-17 term, no rebate. Per contract, dollars.\n")
    print("| pair | dir | n | mean leg-ask product | fee | win rate | EV per contract | t (day-clustered) | break-even price |")
    print("|---|---|---|---|---|---|---|---|---|")
    for a, b in itertools.combinations(COINS, 2):
        for dirn, idx in (("Up+Up", 0), ("Down+Down", 1)):
            obs = []
            for s, v in sorted(by.items()):
                if a in v and b in v and (s, a) in q and (s, b) in q:
                    price = q[(s, a)][idx] * q[(s, b)][idx]
                    win = (v[a] and v[b]) if idx == 0 else ((not v[a]) and (not v[b]))
                    obs.append((s[:10], price, pmus_combo_taker(price), 1.0 if win else 0.0))
            if len(obs) < 30: continue
            m = len(obs); ev = [w - p - f for _, p, f, w in obs]
            days = collections.defaultdict(list)
            for (d, *_), e in zip(obs, ev): days[d].append(e)
            dm = [sum(x) for x in days.values()]; G = len(dm); mean = sum(ev) / m
            var = sum((x - mean * len(days[k])) ** 2 for x, k in zip(dm, days)) * G / (G - 1) / m ** 2
            wr = sum(o[3] for o in obs) / m
            # break-even price x solves wr = x + fee(x)
            lo_, hi_ = 0.0, 1.0
            for _ in range(50):
                mid = (lo_ + hi_) / 2
                if mid + pmus_combo_taker(mid) < wr: lo_ = mid
                else: hi_ = mid
            print(f"| {a}-{b} | {dirn} | {m} | {sum(o[1] for o in obs)/m:.4f} | {sum(o[2] for o in obs)/m:.4f} | {wr:.4f} | {mean:+.4f} | {mean/var**0.5:+.1f} | {lo_:.4f} |")
    json.dump(res, open(os.path.join(D, f"table_{tag}.json"), "w"))
    return res

if __name__ == "__main__":
    tag = sys.argv[1]
    res = table(tag)
    if tag == "holdout":
        fit = json.load(open(os.path.join(D, "table_fit.json")))
        print("\n## Registered checks on the hold-out\n\n| pair | same (hold-out) | in 77-85%? | both Up fit | both Up hold-out | diff | within 2 pts? |\n|---|---|---|---|---|---|---|")
        a_ok = b_ok = a_six = a_new = 0
        for k, v in res.items():
            if "same" not in v: continue
            ina = 0.77 <= v["same"] <= 0.85; a_ok += ina
            if k not in fit:
                a_new += ina
                print(f"| {k} | {v['same']:.4f} | {'yes' if ina else 'no'} | no fit data | {v['uu']:.4f} | n/a | not judged |"); continue
            d = v["uu"] - fit[k]["uu"]; inb = abs(d) <= 0.02; b_ok += inb; a_six += ina
            print(f"| {k} | {v['same']:.4f} | {'yes' if ina else 'no'} | {fit[k]['uu']:.4f} | {v['uu']:.4f} | {d:+.4f} | {'yes' if inb else 'no'} |")
        print(f"\n(a) pairs inside 77-85%: {a_ok} of 10 (bar 8); of the six pairs with fit data {a_six} of 6 (amended bar 5); DOGE pairs {a_new} of 4.")
        print(f"(b) pairs within 2 points: {b_ok} of 10 (bar 9); the four DOGE pairs have no fit data, so {b_ok} of 6 (amended bar 6).")
