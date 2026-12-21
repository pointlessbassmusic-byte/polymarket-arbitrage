"""CS-003 score. usage: cs003_score.py fit|holdout"""
import collections, json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from fees import pmus_combo_taker
D = os.path.join(os.path.dirname(__file__), "..", "data", "cs003")
PAIRS = ["1 fav wins + Over", "2 fav wins + Under", "3 dog wins + Over", "4 dog wins + Under",
         "5 fav wins + dog covers", "6 fav covers + Over"]

def load(tag):
    rows, drop = [], collections.Counter()
    for l in open(os.path.join(D, f"games_{tag}.jsonl")):
        r = json.loads(l)
        if not r.get("ml"): drop["not a game (no moneyline market)"] += 1; continue
        if not (r.get("ml_q") and r.get("spread_q") and r.get("total_q")): drop["no pre-game price on all three markets"] += 1; continue
        if any(r[k]["status"] != "MARKET_STATUS_RESOLVED" for k in ("ml", "spread", "total")): drop["not resolved"] += 1; continue
        def won(k):
            op = json.loads(r[k]["outcomePrices"]); return op[0] == "1" if set(op) == {"0", "1"} else None
        ml, sp, to = won("ml"), won("spread"), won("total")
        if None in (ml, sp, to): drop["a leg resolved at neither 0 nor 1"] += 1; continue
        if r["total"]["sides"][0] != "Over": drop["total long side is not Over"] += 1; continue
        q = r["ml_q"]
        if q["long_ask"] == q["short_ask"]: drop["no favourite (equal asks)"] += 1; continue
        favlong = q["long_ask"] > q["short_ask"]
        fav_w = ml if favlong else not ml
        fav_c = sp if favlong else not sp
        a_fav, a_dog = (q["long_ask"], q["short_ask"]) if favlong else (q["short_ask"], q["long_ask"])
        s = r["spread_q"]; a_fc, a_dc = (s["long_ask"], s["short_ask"]) if favlong else (s["short_ask"], s["long_ask"])
        t = r["total_q"]; a_o, a_u = t["long_ask"], t["short_ask"]
        chk = None
        try:
            A, B = (int(x) for x in r["score"].split("-")); line = float(r["spread"]["line"]); tl = float(r["total"]["line"])
            chk = ((A > B) == ml) and ((A - B + line > 0) == sp) and ((A + B > tl) == to)
        except Exception: pass
        legs = {PAIRS[0]: (fav_w, to, a_fav, a_o), PAIRS[1]: (fav_w, not to, a_fav, a_u),
                PAIRS[2]: (not fav_w, to, a_dog, a_o), PAIRS[3]: (not fav_w, not to, a_dog, a_u),
                PAIRS[4]: (fav_w, not fav_c, a_fav, a_dc), PAIRS[5]: (fav_c, to, a_fc, a_o)}
        rows.append({"league": r["league"], "date": r["start"][:10], "legs": legs, "chk": chk, "a_fav": a_fav,
                     "age": max(int(__import__("datetime").datetime.fromisoformat(r["start"].replace("Z", "+00:00")).timestamp()) - r[k]["ts"] for k in ("ml_q", "spread_q", "total_q"))})
    return rows, drop

def cell(rows, pair):
    n = len(rows); x1 = [float(r["legs"][pair][0]) for r in rows]; x2 = [float(r["legs"][pair][1]) for r in rows]
    x12 = [a * b for a, b in zip(x1, x2)]; f1, f2, J = sum(x1) / n, sum(x2) / n, sum(x12) / n
    Dv = J - f1 * f2
    def cse(vals):
        g = collections.defaultdict(float)
        for r, v in zip(rows, vals): g[r["date"]] += v
        G = len(g); return math.sqrt(sum(v * v for v in g.values()) * G / (G - 1)) / n
    se = cse([(c - J) - f2 * (a - f1) - f1 * (b - f2) for a, b, c in zip(x1, x2, x12)])
    price = [r["legs"][pair][2] * r["legs"][pair][3] for r in rows]
    ev = [c - p for c, p in zip(x12, price)]; evf = [e - pmus_combo_taker(p) for e, p in zip(ev, price)]
    m, mf = sum(ev) / n, sum(evf) / n
    return dict(n=n, f1=f1, f2=f2, J=J, D=Dv, se=se, z=Dv / se if se else 0, price=sum(price) / n, ev=m, evf=mf,
                evf_t=mf / cse([e - mf for e in evf]) if n > 2 else 0)

def pval(z): return math.erfc(abs(z) / math.sqrt(2))

def run(tag):
    rows, drop = load(tag)
    print(f"## {tag}: {len(rows)} games kept; dropped: {dict(drop)}")
    ck = collections.Counter(r["chk"] for r in rows)
    print(f"score cross-check of the three results: agree {ck[True]}, disagree {ck[False]}, no score {ck[None]}; "
          f"oldest pre-game price used: {max(r['age'] for r in rows)} s before the start; mean favourite ask {sum(r['a_fav'] for r in rows)/len(rows):.3f}")
    out = {}
    for lg in ("nba", "nfl"):
        rr = [r for r in rows if r["league"] == lg]
        if len(rr) < 5: continue
        for p in PAIRS: out[f"{lg} | {p}"] = cell(rr, p)
    ps = sorted((pval(c["z"]), k) for k, c in out.items()); m = len(ps); holm = {}; run_max = 0
    for i, (p, k) in enumerate(ps):
        run_max = max(run_max, min(1.0, p * (m - i))); holm[k] = run_max
    print("\n| league | pair | games | leg 1 freq | leg 2 freq | both | product | D = both - product | z | Holm p | mean ask product | both - ask product | after combo fee | t |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k, c in out.items():
        lg, p = k.split(" | ")
        print(f"| {lg} | {p} | {c['n']} | {c['f1']:.3f} | {c['f2']:.3f} | {c['J']:.3f} | {c['f1']*c['f2']:.3f} | {c['D']:+.3f} | {c['z']:+.2f} | {holm[k]:.3f} | {c['price']:.3f} | {c['ev']:+.3f} | {c['evf']:+.3f} | {c['evf_t']:+.2f} |")
        c["holm"] = holm[k]
    json.dump(out, open(os.path.join(D, f"table_{tag}.json"), "w"))
    if tag == "holdout":
        fit = json.load(open(os.path.join(D, "table_fit.json")))
        print("\n## Registered check\n\n| cell | fit D | fit Holm p | passes fit bar | hold-out D | same sign and >= 0.02 | verdict |\n|---|---|---|---|---|---|---|")
        for k, c in out.items():
            f = fit.get(k)
            if not f: continue
            fp = abs(f["D"]) >= 0.03 and f["holm"] < 0.05 and f["n"] >= 60
            hp = (c["D"] * f["D"] > 0) and abs(c["D"]) >= 0.02 and c["n"] >= 60
            print(f"| {k} | {f['D']:+.3f} | {f['holm']:.3f} | {'yes' if fp else 'no'} | {c['D']:+.3f} | {'yes' if hp else 'no'} | {'PASS' if fp and hp else 'no'} |")

if __name__ == "__main__":
    run(sys.argv[1])
