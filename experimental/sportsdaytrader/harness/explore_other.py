"""Development screen of the other winner markets (HIST=other). Search week 1, check week 2. Fractional payouts count as paid."""
import json
from collections import Counter, defaultdict

from common import DATA
from explore_hist import sides
from hist_score import at, fee, stats

HALF, N = 1797292800, [0]                                     # 2026-12-15T00:00Z


def group(lg):
    if lg.startswith("ebattles"):
        return "ebasketball" if lg.startswith("ebattlesebb") else "esoccer"
    if lg in ("cs2", "lol", "dota2", "valorant", "cod", "r6", "ow", "rl", "btla"):
        return "esports"
    if lg in ("nba", "cbb", "wcbb", "nfl", "cfb", "nhl", "ahl"):
        return "us majors and college"
    if lg in ("pdcdarts", "modus", "pdc"):
        return "darts"
    return None


def show(name, X):
    N[0] += 1
    a, b = stats([x for s, x in X if s < HALF]), stats([x for s, x in X if s >= HALF])
    if a[0] + b[0] < 40:
        return
    flag = " <<<" if a[2] > 1 and b[2] > 1 else ""
    print(f"{name:54s} wk1 n{a[0]:5d} {100*a[1]:+6.2f}c t{a[2]:+5.2f} | wk2 n{b[0]:5d} {100*b[1]:+6.2f}c t{b[2]:+5.2f}{flag}")


def main():
    G = defaultdict(list)
    for line in (DATA / "other" / "prices.jsonl").open():
        m = json.loads(line)
        m["raw"] = m["h"]
        m["h"] = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= 0.06 + 1e-9]
        g = group(m["lg"]) or ("soccer leagues" if m["kind"] == "DRAWABLE_OUTCOME" else "other leagues, two-way")
        G[g].append(m)
    for g, M in sorted(G.items(), key=lambda x: -len(x[1])):
        S = [(m, at(m["h"], m["start"])) for m in M]
        ok = [(m, r) for m, r in S if r]
        print(f"\n===== {g}: markets {len(M)}, priced at the start {len(ok)}, mean spread {100 * sum(r[1] + r[2] - 1 for _, r in ok) / max(1, len(ok)):.1f}c, "
              f"fractional payouts {sum(m['long'] not in (0.0, 1.0) for m in M)}, leagues {dict(Counter(m['lg'] for m in M).most_common(6))}")
        pay = lambda m, L: m["long"] if L else 1 - m["long"]
        for lo, hi in ((.03, .15), (.15, .3), (.3, .45), (.45, .55), (.55, .7), (.7, .85), (.85, .97)):
            for nm, f in (("buy at the ask", lambda a, o, m, L: pay(m, L) - a - fee(a)), ("rest at the bid, all filled", lambda a, o, m, L: pay(m, L) - (1 - o))):
                show(f"start, price {lo}-{hi}, {nm}", [(m["start"], f(a, o, m, L)) for m, r in ok for a, o, L in sides(r) if lo <= a < hi])
        if any(m["kind"] == "DRAWABLE_OUTCOME" for m in M):
            for nm, w in (("draw", True), ("team", False)):
                d = [(m, r) for m, r in ok if ("draw" in (m["q"] or "").lower() or "draw" in m["slug"]) == w]
                show(f"start, {nm} yes at the ask", [(m["start"], m["long"] - r[1] - fee(r[1])) for m, r in d])
                show(f"start, {nm} no at the ask", [(m["start"], 1 - m["long"] - r[2] - fee(r[2])) for m, r in d])
            E = defaultdict(list)
            for m, r in ok:
                E[m["ev"]].append((m, r))
            T = [v for v in E.values() if len(v) == 3]
            if T:
                y = [sum(r[1] + fee(r[1]) for _, r in v) for v in T]
                n = [sum(r[2] + fee(r[2]) for _, r in v) for v in T]
                print(f"three-way sets {len(T)}: buy all yes costs {sum(y)/len(y):.3f} (min {min(y):.3f}, under 1: {sum(x < 1 for x in y)}); buy all no costs {sum(n)/len(n):.3f} for 2 (min {min(n):.3f}, under 2: {sum(x < 2 for x in n)})")
        for mv in (.05, .10):
            F, K = [], []
            for m, r in ok:
                q = at(m["h"], m["start"] - 3600)
                if not q or abs(d := (r[1] - r[2] - q[1] + q[2]) / 2) < mv:
                    continue
                for a, o, L in sides(r):
                    if .04 < a < .96:
                        (F if (d > 0) == bool(L) else K).append((m["start"], pay(m, L) - a - fee(a)))
            show(f"follow a {mv} move of the last hour", F)
            show(f"fade a {mv} move of the last hour", K)
        for lv in (.1, .3, .7, .9):
            X = []
            for m, r0 in ok:
                for k in (1, 2):
                    up = lv > .5
                    hit = lambda q: q[k] >= lv if up else q[k] <= lv
                    if hit(r0):
                        continue
                    s = next((q for q in m["h"] if q[0] > m["start"] and hit(q)), None)
                    if s and .03 < (a := at(m["h"], s[0] + 60)[k]) < .98:
                        X.append((m["start"], pay(m, k == 1) - a - fee(a)))
            show(f"in play, first touch of {lv}, buy a minute later", X)
        for J in (.10, .25):
            F, K = [], []
            for m, _ in ok:
                hit = None
                for q in m["h"]:
                    if q[0] > m["start"] and (p := at(m["h"], q[0] - 120)) and abs(d := (q[1] - q[2] - p[1] + p[2]) / 2) >= J:
                        hit = (q[0], d > 0)
                        break
                if hit:
                    for a, o, L in sides(at(m["h"], hit[0] + 60)):
                        if .05 < a < .95:
                            (F if bool(L) == hit[1] else K).append((m["start"], pay(m, L) - a - fee(a)))
            show(f"in play, follow a {J} jump, held", F)
            show(f"in play, fade a {J} jump, held", K)
    print("\nvariants", N[0])


if __name__ == "__main__":
    main()
