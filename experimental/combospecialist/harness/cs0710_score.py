"""Scores CS-007 (player points) and CS-010 (half winners). usage: cs0710_score.py cs007|cs010 fit|holdout"""
import collections, glob, json, math, os, statistics, sys
sys.path.insert(0, os.path.dirname(__file__))
from cs003_score import cell, pval
from copula import both
from check_quote import solve_r
D = os.path.join(os.path.dirname(__file__), "..", "data")
P7 = [("1 fav star Yes + fav wins", +1), ("2 fav star Yes + game Over", +1), ("3 fav star Yes + fav second Yes", 0),
      ("4 fav star Yes + dog star Yes", +1), ("5 fav star Yes + fav team total Over", +1), ("6 dog star Yes + dog wins", +1)]
P10 = [("1 fav wins + fav wins 2nd half", +1), ("2 dog wins + dog wins 2nd half", +1), ("3 fav wins + fav wins 1st half", +1),
       ("4 dog wins + dog wins 1st half", +1), ("5 fav wins 1st half + dog wins 2nd half", 0)]

def won(o):
    if not o or o.get("status") != "MARKET_STATUS_RESOLVED" or not o.get("outcomePrices"): return None
    op = json.loads(o["outcomePrices"]); return (op[0] == "1") if set(op) == {"0", "1"} else None

def base(tag):
    b = {}
    for l in open(os.path.join(D, "cs003", f"games_{tag}.jsonl")):
        r = json.loads(l)
        if r["league"] == "nba" and r.get("ml") and r.get("ml_q") and r.get("total_q"): b[r["slug"]] = r
    for f in glob.glob(os.path.join(D, "cs004", f"games_{tag}_*.jsonl")):
        for l in open(f):
            x = json.loads(l)
            if x["slug"] in b: b[x["slug"]]["x4"] = x
    return b

def game(g):
    q = g["ml_q"]; ml, to = won(g["ml"]), won(g["total"])
    if ml is None or to is None or q["long_ask"] == q["short_ask"]: return None
    fl = q["long_ask"] > q["short_ask"]
    return dict(date=g["start"][:10], fl=fl, fav_w=ml if fl else not ml, a_fav=max(q["long_ask"], q["short_ask"]),
                a_dog=min(q["long_ask"], q["short_ask"]), over=to, a_over=g["total_q"]["long_ask"])

def rows7(tag):
    b = base(tag); seen = {}; rows = collections.defaultdict(list); drop = collections.Counter()
    for f in sorted(glob.glob(os.path.join(D, "cs007", f"games_{tag}_*.jsonl"))):
        for l in open(f):
            x = json.loads(l); seen.setdefault(x["slug"], x)
    for slug, x in seen.items():
        g = game(b[slug]) if slug in b else None
        if g is None: drop["game legs unusable"] += 1; continue
        t = x["teams"]
        if len(t) != 2: drop["no team codes"] += 1; continue
        fav, dog = (t[0], t[1]) if g["fl"] else (t[1], t[0])
        def pl(team, i):
            ps = x["players"].get(team, [])
            if len(ps) <= i or not ps[i]["m"] or not ps[i]["q"]: return None
            w = won(ps[i]["m"]); return None if w is None else (w, ps[i]["q"]["long_ask"], (ps[i]["q"]["long_ask"] + 1 - ps[i]["q"]["short_ask"]) / 2)
        fs, f2, ds = pl(fav, 0), pl(fav, 1), pl(dog, 0)
        x4 = b[slug].get("x4") or {}; i = 0 if g["fl"] else 1
        tt, ttq = x4.get(f"tt{i}"), x4.get(f"tt{i}_q"); ttw = won(tt) if tt and ttq else None
        def add(p, y1, y2, a1, a2, mid): rows[p].append({"date": g["date"], "legs": {p: (y1, y2, a1, a2)}, "mid": mid})
        if fs:
            add(P7[0][0], fs[0], g["fav_w"], fs[1], g["a_fav"], fs[2]); add(P7[1][0], fs[0], g["over"], fs[1], g["a_over"], fs[2])
            if f2: add(P7[2][0], fs[0], f2[0], fs[1], f2[1], fs[2])
            if ds: add(P7[3][0], fs[0], ds[0], fs[1], ds[1], fs[2])
            if ttw is not None: add(P7[4][0], fs[0], ttw, fs[1], ttq["long_ask"], fs[2])
        else: drop["favourite's star leg missing or unresolved"] += 1
        if ds: add(P7[5][0], ds[0], not g["fav_w"], ds[1], g["a_dog"], ds[2])
        else: drop["underdog's star leg missing or unresolved"] += 1
    return rows, drop, len(seen)

def rows10(tag):
    b = base(tag); rows = collections.defaultdict(list); drop = collections.Counter(); sums = {"h1": [], "h2": []}; n = 0; extra = []
    for l in open(os.path.join(D, "cs010", f"games_{tag}.jsonl")):
        x = json.loads(l); n += 1
        g = game(b[x["slug"]]) if x["slug"] in b else None
        if g is None: drop["game legs unusable"] += 1; continue
        t = x["teams"]; fav, dog = (t[0], t[1]) if g["fl"] else (t[1], t[0]); H = {}
        for k in ("h1", "h2"):
            ms = {m["slug"].rsplit("-", 1)[1]: m for m in x[k]}
            if not all(c in ms for c in (fav, dog, "draw")): drop[f"{k} market not listed"] += 1; continue
            if any(won(ms[c]) is None for c in (fav, dog, "draw")): drop[f"{k} not resolved at 0 or 1"] += 1; continue
            if any(not ms[c]["q"] for c in (fav, dog, "draw")): drop[f"{k} has no pre-game price"] += 1; continue
            s = sum(ms[c]["q"]["long_ask"] for c in (fav, dog, "draw")); sums[k].append(s)
            H[k] = dict(fav=won(ms[fav]), dog=won(ms[dog]), a_fav=ms[fav]["q"]["long_ask"], a_dog=ms[dog]["q"]["long_ask"], s=s)
        def add(p, y1, y2, a1, a2, s): rows[p].append({"date": g["date"], "legs": {p: (y1, y2, a1, a2)}, "s": s})
        if "h2" in H:
            h = H["h2"]; add(P10[0][0], g["fav_w"], h["fav"], g["a_fav"], h["a_fav"], h["s"]); add(P10[1][0], not g["fav_w"], h["dog"], g["a_dog"], h["a_dog"], h["s"])
        if "h1" in H:
            h = H["h1"]; add(P10[2][0], g["fav_w"], h["fav"], g["a_fav"], h["a_fav"], h["s"]); add(P10[3][0], not g["fav_w"], h["dog"], g["a_dog"], h["a_dog"], h["s"])
        if "h1" in H and "h2" in H: add(P10[4][0], H["h1"]["fav"], H["h2"]["dog"], H["h1"]["a_fav"], H["h2"]["a_dog"], max(H["h1"]["s"], H["h2"]["s"]))
    return rows, drop, n, sums

def run(test, tag):
    PAIRS = P7 if test == "cs007" else P10
    if test == "cs007": rows, drop, n = rows7(tag); sums = None
    else: rows, drop, n, sums = rows10(tag)
    print(f"## {test.upper()} {tag}: {n} NBA games pulled; dropped: {dict(drop)}")
    if sums:
        for k, nm in (("h1", "first-half"), ("h2", "second-half")):
            v = sums[k]
            if v: print(f"{nm} winner market, sum of the three asks at the scheduled start: median {statistics.median(v):.2f}, "
                        f"{100*sum(1 for s in v if s <= 1.10)/len(v):.0f}% of games at 1.10 or under, {100*sum(1 for s in v if s >= 1.50)/len(v):.0f}% at 1.50 or over ({len(v)} games)")
    out = {p: cell(rows[p], p) for p, _ in PAIRS if len(rows[p]) > 2}
    ps = sorted((pval(c["z"]), k) for k, c in out.items()); mx = 0
    for i, (p, k) in enumerate(ps):
        mx = max(mx, min(1.0, p * (len(PAIRS) - i))); out[k]["holm"] = mx
    print("\n| pair | expected sign | games | leg 1 freq | leg 2 freq | both | product | D | z | Holm p | latent r | both at r 0.707 | mean ask product | both - ask product | after combo fee | t |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for p, sgn in PAIRS:
        if p not in out: print(f"| {p} | | {len(rows[p])} | too few |"); continue
        c = out[p]; c["sign"] = sgn; r = solve_r(c["f1"], c["f2"], c["J"]) if 0 < c["J"] < min(c["f1"], c["f2"]) else float("nan")
        print(f"| {p} | {'+' if sgn > 0 else 'either' if sgn == 0 else '-'} | {c['n']} | {c['f1']:.3f} | {c['f2']:.3f} | {c['J']:.3f} | {c['f1']*c['f2']:.3f} | {c['D']:+.3f} | {c['z']:+.2f} | {c['holm']:.4f} | {r:+.2f} | {both(c['f1'], c['f2'], 0.707):.3f} | {c['price']:.3f} | {c['ev']:+.3f} | {c['evf']:+.3f} | {c['evf_t']:+.2f} |")
    if test == "cs007":
        m = [r["mid"] for r in rows[P7[0][0]]]
        if m: print(f"\nFavourite star's chosen line: mean pre-game mid {sum(m)/len(m):.3f}; {100*sum(1 for v in m if abs(v-0.5) > 0.15)/len(m):.0f}% sit more than 15 cents from 0.50")
    else:
        for p, _ in PAIRS[:2]:
            tight = [r for r in rows[p] if r["s"] <= 1.15]
            if len(tight) > 5:
                c = cell(tight, p); print(f"\n{p}, only games where the three asks sum to 1.15 or under ({c['n']} games): both {c['J']:.3f}, ask product {c['price']:.3f}, copula at r 0.707 on the leg frequencies {both(c['f1'], c['f2'], 0.707):.3f}")
    os.makedirs(os.path.join(D, test), exist_ok=True)
    json.dump(out, open(os.path.join(D, test, f"table_{tag}.json"), "w"))
    if tag == "holdout":
        fit = json.load(open(os.path.join(D, test, "table_fit.json")))
        print("\n## Registered check\n\n| pair | fit D | fit Holm p | passes fit bar | hold-out D | same sign and >= 0.02 | verdict |\n|---|---|---|---|---|---|---|")
        for p, sgn in PAIRS:
            if p not in fit or p not in out: print(f"| {p} | too few games | | | | | not judged |"); continue
            f, c = fit[p], out[p]; s = sgn or (1 if f["D"] > 0 else -1)
            fp = f["D"] * s >= 0.03 and f["holm"] < 0.05 and f["n"] >= 60; hp = c["D"] * s >= 0.02 and c["n"] >= 60
            print(f"| {p} | {f['D']:+.3f} | {f['holm']:.4f} | {'yes' if fp else 'no'} | {c['D']:+.3f} | {'yes' if hp else 'no'} | {'PASS' if fp and hp else 'no'} |")

if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
