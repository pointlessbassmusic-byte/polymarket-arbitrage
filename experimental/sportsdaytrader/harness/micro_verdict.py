"""SDT-017 registered statistics, first 100 entries.

Written after the 100th entry but before any of these statistics had been computed for this book.
Fills are re-priced at the first two-sided tick 30 s or more after the signal (registry seq 39), CLV is the mid five
minutes after that fill, less price and fee, per dollar staked (price plus fee). Fee 0.11 decides (seq 49).
H1 underdog (<= 0.35), H2 behind in the set, H3 first set against second (two-sided; no third set after
amendment 1), H4 lost the last two games. Holm over the five tests.

  python3 micro_verdict.py            deciding fee
  python3 fee_rescore.py run micro_verdict.py      0.0695
"""
import json
from collections import defaultdict
from math import erf, sqrt

from common import DATA
from exit_rules import settlements
from live_paper import fee
from verdict_books import after, clustered, ticks

N = 100
sf = lambda t: .5 * (1 - erf(t / sqrt(2)))


def contrast(xs):
    """xs: (value, in cell, match). Difference in means, cluster-robust t, and cell sizes."""
    a, b = [x for x in xs if x[1]], [x for x in xs if not x[1]]
    sizes = f"{len(a)} in {len({x[2] for x in a})} / {len(b)} in {len({x[2] for x in b})}"
    if len(a) < 2 or len(b) < 2:
        return None, None, sizes
    ma, mb, by = sum(x[0] for x in a) / len(a), sum(x[0] for x in b) / len(b), defaultdict(float)
    for v, c, s in xs:
        by[s] += (v - ma) / len(a) if c else -(v - mb) / len(b)
    g = len(by)
    return ma - mb, (ma - mb) / sqrt(sum(v * v for v in by.values()) * g / (g - 1)), sizes


def main():
    by, ts = ticks("paper")
    L = [json.loads(x) for x in (DATA / "micro" / "ledger.jsonl").open()]
    E = [r for r in L if r["event"] == "enter"][:N]
    won = settlements(min(v[0]["t"] for v in by.values()))
    print(f"SDT-017: {len(E)} entries in {len({e['slug'] for e in E})} matches")
    for name, lag in (("paper price", 0), ("re-priced 30 s", 30)):
        C, R = [], []
        for e in E:
            up, p, t = e["side"] == "long", e["price"], e["t"]
            if lag:
                q = after(by, ts, e["slug"], t + lag, 120)
                if q is None:
                    continue
                p, t = q["ask"] if up else 1 - q["bid"], q["t"]
            if not 0 < p < 1:
                continue
            c, q = p + fee(p), after(by, ts, e["slug"], t + 300)
            if q:
                m = (q["bid"] + q["ask"]) / 2
                C.append((((m if up else 1 - m) - c) / c, e))
            if e["slug"] in won:
                R.append((((won[e["slug"]] if up else 1 - won[e["slug"]]) - c) / c, e))
        clustered(f"CLV per $, {name}", [(v, e["slug"]) for v, e in C])
        clustered(f"settled per $, {name}", [(v, e["slug"]) for v, e in R])
    h = len(C) // 2
    clustered("   first half", [(v, e["slug"]) for v, e in C[:h]])
    clustered("   second half", [(v, e["slug"]) for v, e in C[h:]])
    T = [("overall", contrast_mean(C))]
    for lab, cell, keep in (("H1 underdog", lambda g: g["dog"], lambda g: True), ("H2 behind", lambda g: g["margin"] == "behind", lambda g: True),
                            ("H3 set 1 - set 2", lambda g: g["phase"] == "set1", lambda g: g["phase"] in ("set1", "set2")),
                            ("H4 lost last two", lambda g: g["lost2"], lambda g: True)):
        d, t, n = contrast([(v, cell(e["tags"]), e["slug"]) for v, e in C if keep(e["tags"])])
        print(f"  {lab:<20} difference {d if d is None else round(d, 4)}  t {t if t is None else round(t, 2)}  cells {n}")
        T.append((lab, None if t is None else (2 * sf(abs(t)) if lab.startswith("H3") else sf(t))))
    P, run = sorted((p, lab) for lab, p in T if p is not None), 0
    for i, (p, lab) in enumerate(P):
        run = max(run, min(1, p * (len(T) - i)))
        print(f"  Holm {lab:<20} p {p:.3f} -> {run:.3f}")


def contrast_mean(C):
    m, by = sum(v for v, _ in C) / len(C), defaultdict(float)
    for v, e in C:
        by[e["slug"]] += v - m
    g = len(by)
    return sf(m * len(C) / sqrt(sum(v * v for v in by.values()) * g / (g - 1)))


if __name__ == "__main__":
    main()
