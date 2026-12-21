"""CS-004 score. usage: cs004_score.py fit|holdout"""
import collections, glob, json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from cs003_score import cell, pval
D = os.path.join(os.path.dirname(__file__), "..", "data")
PAIRS = [("1 first-half Over + game Over", +1), ("2 first-half Under + game Over", -1),
         ("3 fav wins + fav team total Over", +1), ("4 fav wins + dog team total Over", -1),
         ("5 game Over + fav team total Under", -1)]

def load(tag):
    base = {}
    for l in open(os.path.join(D, "cs003", f"games_{tag}.jsonl")):
        r = json.loads(l); base[r["slug"]] = r
    rows, drop = [], collections.Counter()
    for fpath in sorted(glob.glob(os.path.join(D, "cs004", f"games_{tag}_*.jsonl"))):
        for l in open(fpath):
            x = json.loads(l); g = base[x["slug"]]
            if not all(x.get(k) for k in ("fh", "fh_q", "tt0", "tt0_q", "tt1", "tt1_q")): drop["a market or its pre-game price is missing"] += 1; continue
            def won(o):
                op = json.loads(o["outcomePrices"]); return (op[0] == "1") if set(op) == {"0", "1"} and o["status"] == "MARKET_STATUS_RESOLVED" else None
            ml, to, fh, t0, t1 = won(g["ml"]), won(g["total"]), won(x["fh"]), won(x["tt0"]), won(x["tt1"])
            if None in (ml, to, fh, t0, t1): drop["a leg not resolved at 0 or 1"] += 1; continue
            q = g["ml_q"]
            if q["long_ask"] == q["short_ask"]: drop["no favourite"] += 1; continue
            fl = q["long_ask"] > q["short_ask"]
            fav_w = ml if fl else not ml; a_fav = q["long_ask"] if fl else q["short_ask"]
            ft, fq, dt_, dq = (t0, x["tt0_q"], t1, x["tt1_q"]) if fl else (t1, x["tt1_q"], t0, x["tt0_q"])
            A, B = (int(s) for s in g["score"].split("-"))
            chk = ((A > float(x["tt0"]["line"])) == t0) and ((B > float(x["tt1"]["line"])) == t1)
            tq, hq = g["total_q"], x["fh_q"]
            legs = {PAIRS[0][0]: (fh, to, hq["long_ask"], tq["long_ask"]), PAIRS[1][0]: (not fh, to, hq["short_ask"], tq["long_ask"]),
                    PAIRS[2][0]: (fav_w, ft, a_fav, fq["long_ask"]), PAIRS[3][0]: (fav_w, dt_, a_fav, dq["long_ask"]),
                    PAIRS[4][0]: (to, not ft, tq["long_ask"], fq["short_ask"])}
            rows.append({"date": g["start"][:10], "legs": legs, "chk": chk,
                         "mids": [(v["long_ask"] + 1 - v["short_ask"]) / 2 for v in (hq, fq, dq)]})
    return rows, drop

def run(tag):
    rows, drop = load(tag); n = len(rows)
    print(f"## {tag}: {n} NBA games kept; dropped: {dict(drop)}")
    ck = collections.Counter(r["chk"] for r in rows)
    m = [sum(r["mids"][i] for r in rows) / n for i in range(3)]
    far = sum(1 for r in rows for v in r["mids"][1:] if abs(v - 0.5) > 0.15) / (2 * n)
    print(f"team-total results against the final score: agree {ck[True]}, disagree {ck[False]}. Mean pre-game mid of the chosen line: "
          f"first-half total {m[0]:.3f}, favourite team total {m[1]:.3f}, underdog team total {m[2]:.3f}; "
          f"{100*far:.0f}% of team-total lines sit more than 15 cents from 0.50")
    out = {p: cell(rows, p) for p, _ in PAIRS}
    ps = sorted((pval(c["z"]), k) for k, c in out.items()); holm = {}; mx = 0
    for i, (p, k) in enumerate(ps):
        mx = max(mx, min(1.0, p * (len(ps) - i))); holm[k] = mx
    print("\n| pair | expected sign | games | leg 1 freq | leg 2 freq | both | product | D | z | Holm p | mean ask product | both - ask product | after combo fee | t |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for p, sgn in PAIRS:
        c = out[p]; c["holm"] = holm[p]; c["sign"] = sgn
        print(f"| {p} | {'+' if sgn > 0 else '-'} | {c['n']} | {c['f1']:.3f} | {c['f2']:.3f} | {c['J']:.3f} | {c['f1']*c['f2']:.3f} | {c['D']:+.3f} | {c['z']:+.2f} | {holm[p]:.4f} | {c['price']:.3f} | {c['ev']:+.3f} | {c['evf']:+.3f} | {c['evf_t']:+.2f} |")
    json.dump(out, open(os.path.join(D, "cs004", f"table_{tag}.json"), "w"))
    if tag == "holdout":
        fit = json.load(open(os.path.join(D, "cs004", "table_fit.json")))
        print("\n## Registered check\n\n| pair | fit D | fit Holm p | passes fit bar | hold-out D | same sign and >= 0.02 | verdict |\n|---|---|---|---|---|---|---|")
        for p, sgn in PAIRS:
            f, c = fit[p], out[p]
            fp = f["D"] * sgn >= 0.03 and f["holm"] < 0.05 and f["n"] >= 60
            hp = c["D"] * sgn >= 0.02 and c["n"] >= 60
            print(f"| {p} | {f['D']:+.3f} | {f['holm']:.4f} | {'yes' if fp else 'no'} | {c['D']:+.3f} | {'yes' if hp else 'no'} | {'PASS' if fp and hp else 'no'} |")

if __name__ == "__main__":
    run(sys.argv[1])
