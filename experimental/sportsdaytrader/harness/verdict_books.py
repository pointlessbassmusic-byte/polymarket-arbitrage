"""Registered statistics for SDT-007 (first 100 entries) and SDT-018 (first 100 closed underdog entries).

Written before either book reached its count. Each is shown at the paper price and re-priced at the first
two-sided tick 30 s or more after the signal; the amendment of 2026-12-22 reads verdicts on the re-priced one.
"""
from __future__ import annotations

import json
from bisect import bisect_left
from collections import defaultdict
from math import sqrt

from common import DATA
from live_paper import fee, parse_score

N = 100
two = lambda r: r["bid"] is not None and r["ask"] is not None


def ticks(src):
    by = defaultdict(list)
    for line in (DATA / src / "ticks.jsonl").open():
        r = json.loads(line)
        by[r["slug"]].append(r)
    return by, {s: [r["t"] for r in v] for s, v in by.items()}


def after(by, ts, slug, t, wait=300):
    v = by.get(slug, [])
    i = bisect_left(ts.get(slug, []), t)
    return next((r for r in v[i:] if r["t"] <= t + wait and two(r)), None)


def clustered(label, xs):
    """xs: (value, match). Mean, cluster-robust t."""
    n = len(xs)
    if n < 2:
        print(f"  {label:<46} n {n}")
        return
    m, by = sum(x for x, _ in xs) / n, defaultdict(float)
    for x, s in xs:
        by[s] += x - m
    g = len(by)
    se = sqrt(sum(v * v for v in by.values()) * g / (g - 1)) / n
    print(f"  {label:<46} n {n:>3} in {g:>2}  mean {m:+.4f}  t {m / se:+.2f}")


def slope(by):
    pts = []
    for s, v in by.items():
        if v[0]["lg"].startswith("utr"):
            continue
        done = None
        for i, r in enumerate(v):
            st = parse_score(str(r.get("score") or ""))
            if not st or r.get("f") is None or not two(r):
                continue
            if done is not None and st["done"] == done + 1:
                q = next((x for x in v[i:] if x["t"] >= r["t"] + 300 and two(x)), None)
                if q and q["t"] <= r["t"] + 420:
                    m = (r["bid"] + r["ask"]) / 2
                    pts.append((r["f"] - m, (q["bid"] + q["ask"]) / 2 - m, s))
            done = st["done"] if done is None else max(done, st["done"])
    n = len(pts)
    mx, my = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    b, sc = sum((p[0] - mx) * (p[1] - my) for p in pts) / sxx, defaultdict(float)
    for x, y, s in pts:
        sc[s] += (x - mx) * (y - my - b * (x - mx))
    g = len(sc)
    se = sqrt(sum(v * v for v in sc.values()) * g / (g - 1)) / sxx
    print(f"  slope of the next 5 min on (model - mid)       n {n} games in {g}  {b:+.3f}  t {b / se:+.2f}")


def main() -> None:
    by, ts = ticks("paper")
    L = [json.loads(x) for x in (DATA / "paper" / "ledger.jsonl").open()]
    E = [r for r in L if r["event"] == "enter"]
    print(f"SDT-007: {len(E)} entries so far, using the first {min(N, len(E))}")
    from exit_rules import settlements
    won = settlements(min(v[0]["t"] for v in by.values()))
    for name, lag in (("paper price", 0), ("re-priced 30 s", 30)):
        clv, ret = [], []
        for e in E[:N]:
            long_ = e["side"] == "long"
            p, t = e["price"], e["t"]
            if lag:
                q = after(by, ts, e["slug"], t + lag, 120)
                if q is None:
                    continue
                p, t = q["ask"] if long_ else 1 - q["bid"], q["t"]
            q = after(by, ts, e["slug"], t + 300)
            if q:
                m = (q["bid"] + q["ask"]) / 2
                clv.append(((m if long_ else 1 - m) - p - fee(p), e["slug"]))
            if e["slug"] in won:
                w = won[e["slug"]] if long_ else 1 - won[e["slug"]]
                ret.append((w - p - fee(p), e["slug"]))
        clustered(f"CLV at 5 min, {name}", clv)
        clustered(f"settled return a share, {name}", ret)
    slope(by)
    by, ts = ticks("tt")
    L, op, D = [json.loads(x) for x in (DATA / "tt" / "ledger.jsonl").open()], {}, []
    for r in L:
        if r["event"] == "enter":
            op[r["slug"]] = r
        elif r["tags"]["dog"]:
            D.append((op[r["slug"]], r))
    print(f"SDT-018: {len(D)} closed underdog entries so far, using the first {min(N, len(D))}")
    D = D[:N]
    last, bad = {}, set()
    for s, v in by.items():
        for a, b in zip(v, v[1:]):
            if two(a) and two(b) and a["score"] == b["score"] and abs(a["bid"] + a["ask"] - b["bid"] - b["ask"]) / 2 >= .15:
                bad.add(s)
    P, R = [], []
    for e, x in D:
        P.append((x["pnl"] / e["cost"], e["slug"], e["t"]))
        long_, q = e["side"] == "long", after(by, ts, e["slug"], e["t"] + 30, 120)
        if q is None:
            continue
        p = q["ask"] if long_ else 1 - q["bid"]
        y = None if x["event"] == "settle" else after(by, ts, x["slug"], x["t"] + 30, 120)
        val = x["value"] if y is None else (y["bid"] - fee(y["bid"]) if long_ else 1 - y["ask"] - fee(y["ask"]))
        if 0 < p < 1:
            R.append(((val - p - fee(p)) / (p + fee(p)), e["slug"], e["t"]))
    for name, X in (("paper price", P), ("re-priced 30 s", R)):
        clustered(f"return per $, {name}", [x[:2] for x in X])
        clustered("   unflagged matches", [x[:2] for x in X if x[1] not in bad])
        h = len(X) // 2
        clustered("   first half", [x[:2] for x in X[:h]])
        clustered("   second half", [x[:2] for x in X[h:]])


if __name__ == "__main__":
    main()
