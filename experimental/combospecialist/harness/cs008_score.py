"""CS-008: copula rule for six NBA same-game shapes, correlations from fit frequencies, scored game by game."""
import collections, glob, json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from copula import both
from check_quote import NBA_FIT, solve_r
D = os.path.join(os.path.dirname(__file__), "..", "data")
R = {k: solve_r(*v) for k, v in NBA_FIT.items()}
print("correlations solved from the fit frequencies: " + ", ".join(f"{k} {r:+.2f}" for k, r in R.items()))

def mid(q): return (q["long_ask"] + 1 - q["short_ask"]) / 2
def won(o): return json.loads(o["outcomePrices"])[0] == "1"

def load(tag):
    base = {}
    for l in open(os.path.join(D, "cs003", f"games_{tag}.jsonl")):
        r = json.loads(l); base[r["slug"]] = r
    obs = []
    for f in sorted(glob.glob(os.path.join(D, "cs004", f"games_{tag}_*.jsonl"))):
        for l in open(f):
            x = json.loads(l); g = base[x["slug"]]
            if not (g.get("spread_q") and all(x.get(k) for k in ("fh_q", "tt0_q", "tt1_q"))): continue
            m_ml, m_sp, m_to, m_fh = mid(g["ml_q"]), mid(g["spread_q"]), mid(g["total_q"]), mid(x["fh_q"])
            if g["ml_q"]["long_ask"] == g["ml_q"]["short_ask"]: continue
            fl = g["ml_q"]["long_ask"] > g["ml_q"]["short_ask"]
            ml, sp, to, fh = won(g["ml"]), won(g["spread"]), won(g["total"]), won(x["fh"])
            pf = m_ml if fl else 1 - m_ml; fav_w = ml if fl else not ml
            p_dc = 1 - m_sp if fl else m_sp; dog_c = (not sp) if fl else sp
            ft, fq, dtt, dq = (x["tt0"], x["tt0_q"], x["tt1"], x["tt1_q"]) if fl else (x["tt1"], x["tt1_q"], x["tt0"], x["tt0_q"])
            legs = {"fh_over+game_over": (m_fh, m_to, fh and to), "fh_under+game_over": (1 - m_fh, m_to, (not fh) and to),
                    "fav_win+fav_tt_over": (pf, mid(fq), fav_w and won(ft)), "fav_win+dog_tt_over": (pf, mid(dq), fav_w and won(dtt)),
                    "game_over+fav_tt_under": (m_to, 1 - mid(fq), to and not won(ft)), "fav_win+dog_covers": (pf, p_dc, fav_w and dog_c)}
            for k, (p1, p2, y) in legs.items():
                obs.append({"d": g["start"][:10], "shape": k, "pred": both(p1, p2, R[k]), "prod": p1 * p2, "y": float(y)})
    return obs

for tag in sys.argv[1:]:
    obs = load(tag); n = len(obs); srt = sorted(obs, key=lambda o: o["pred"])
    print(f"\n## {tag}: {n} game-shape observations ({n // 6} games)\n\n| third of predictions | mean predicted | realised | gap |\n|---|---|---|---|")
    ok = True
    for i in range(3):
        part = srt[i * n // 3:(i + 1) * n // 3]; p = sum(o["pred"] for o in part) / len(part); q = sum(o["y"] for o in part) / len(part)
        ok &= abs(p - q) <= 0.04; print(f"| {i + 1} | {p:.3f} | {q:.3f} | {p - q:+.3f} |")
    b = [(o["pred"] - o["y"]) ** 2 for o in obs]; bp = [(o["prod"] - o["y"]) ** 2 for o in obs]
    g = collections.defaultdict(float); c = collections.Counter(); diff = [x - z for x, z in zip(bp, b)]; mean = sum(diff) / n
    for o, v in zip(obs, diff): g[o["d"]] += v - mean; c[o["d"]] += 1
    G = len(g); t = mean / (math.sqrt(sum(v * v for v in g.values()) * G / (G - 1)) / n)
    print(f"\nBrier: rule {sum(b)/n:.4f}, product of mids {sum(bp)/n:.4f}; product minus rule {mean:+.4f}, date-clustered t {t:+.1f}")
    print(f"registered bar: thirds within 4 points {'yes' if ok else 'no'}; beats product with t >= 2 {'yes' if t >= 2 else 'no'} -> {'PASS' if ok and t >= 2 else 'FAIL'}")
    print("\n| shape | mean predicted | realised | mean product of mids |\n|---|---|---|---|")
    for k in R:
        part = [o for o in obs if o["shape"] == k]
        print(f"| {k} | {sum(o['pred'] for o in part)/len(part):.3f} | {sum(o['y'] for o in part)/len(part):.3f} | {sum(o['prod'] for o in part)/len(part):.3f} |")
