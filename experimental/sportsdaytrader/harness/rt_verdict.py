"""SDT-026 registered statistics, first 100 entries of each sport. Written before either sport reached 100.

Return per dollar for each entry (part exits combined), fee 0.0695 rounded to the cent per order (registry seq 50),
0.11 beside it; clustered by match. Four tests, one-sided Holm: each sport with its own exits and held to settlement.
Pessimistic bound: an entry counts only if the next book copy still shows the price paid or cheaper; exits are then
taken at the next copy's price. An entry with no next copy is left out of the bound and counted.

  python3 rt_verdict.py
"""
import json
from collections import defaultdict
from math import erf, sqrt

from common import DATA
from fee_rescore import A, B, cost
from fresh_book import gross
from live_paper import bbo

N = 100


def rows(name):
    p = DATA / "rt" / name
    return [json.loads(x) for x in p.open()] if p.exists() else []


def stat(xs):
    """(n, matches, mean, cluster-robust t) of [(value, match)]."""
    n, by = len(xs), defaultdict(float)
    if n < 2:
        return n, n, float("nan"), float("nan")
    m = sum(x for x, _ in xs) / n
    for x, s in xs:
        by[s] += x - m
    g = len(by)
    se = sqrt(sum(v * v for v in by.values()) * g / max(g - 1, 1)) / n
    return n, g, m, m / se if se else float("nan")


def ret(buy, n, parts, coef):
    """parts: (shares, price, settled)."""
    paid = n * buy + cost(buy, n, coef)
    got = sum(k * p - (0 if s else cost(p, k, coef)) for k, p, s in parts)
    return (got - paid) / paid


def main():
    L, nxt = rows("ledger.jsonl"), {(r["slug"], r["t"]): r for r in rows("next.jsonl")}
    final, tests = {}, {}
    for sport in ("tennis", "tt"):
        E, open_ = [], {}
        for r in L:
            if r["sport"] != sport or r["event"] == "missed":
                continue
            if r["event"] == "enter":
                open_[r["slug"]] = {"e": r, "x": []}
                E.append(open_[r["slug"]])
            else:
                open_[r["slug"]]["x"].append(r)
        E = E[:N]
        done = [k for k in E if sum(x["shares"] for x in k["x"]) == k["e"]["shares"]]
        print(f"\n{sport}: {len(E)} entries of {N}, {len(done)} closed")
        if len(done) < 2:
            continue
        S = {c: [] for c in (A, B)}
        hold, bound, none, moved = [], [], 0, 0
        for k in done:
            e, s = k["e"], k["e"]["slug"]
            parts = [(x["shares"], x["value"] if x["event"] == "settle" else gross(x["value"]), x["event"] == "settle") for x in k["x"]]
            for c in S:
                S[c].append((ret(e["price"], e["shares"], parts, c), s))
            if s not in final:
                try:
                    final[s] = bbo(s)["settle"]
                except Exception:  # noqa: BLE001
                    final[s] = None
            if final[s] in (0.0, 1.0):
                w = final[s] if e["side"] == "long" else 1 - final[s]
                hold.append((ret(e["price"], e["shares"], [(e["shares"], w, True)], B), s))
            q = nxt.get((s, e["t"]))
            own = lambda r, buy: (r["ask"] if buy else r["bid"]) if e["side"] == "long" else (None if r["bid" if buy else "ask"] is None else 1 - r["bid" if buy else "ask"])
            ask = own(q, True) if q else None
            if q is None:
                none += 1
            elif ask is None or ask > e["price"] + 1e-9:
                moved += 1
            else:
                px, ok = [], True
                for x, (n, p, st) in zip(k["x"], parts):
                    y = None if st else nxt.get((s, x["t"]))
                    ok &= st or y is not None
                    px.append((n, p if st else (own(y, False) or 0) if y else 0, st))
                if ok:
                    bound.append((ret(e["price"], e["shares"], px, B), s))
                else:
                    none += 1
        line = lambda name, xs: print("  %-34s n %3d in %3d  mean %+.4f  t %+.2f" % (name, *stat(xs)))
        line("own exits, fee 0.0695", S[B])
        line("own exits, fee 0.11", S[A])
        h = len(S[B]) // 2
        line("  first half", S[B][:h])
        line("  second half", S[B][h:])
        line("held to settlement", hold)
        line("  first half", hold[: len(hold) // 2])
        line("  second half", hold[len(hold) // 2:])
        line("pessimistic bound", bound)
        print(f"    left out of the bound: price had moved up {moved}, no next copy {none}")
        for name, xs in ((f"{sport} own exits", S[B]), (f"{sport} held", hold)):
            t = stat(xs)[3]
            tests[name] = 1 if t != t else (1 - erf(t / sqrt(2))) / 2
    print("\nHolm over the 4 registered tests (a sport without data counts as p = 1):")
    run, done_ = 0.0, sorted(tests.items(), key=lambda x: x[1])
    for i, (name, p) in enumerate(done_):
        run = max(run, min(1.0, p * (4 - i)))
        print(f"  {name:<20} p {p:.4f}  Holm {run:.4f}")


if __name__ == "__main__":
    main()
