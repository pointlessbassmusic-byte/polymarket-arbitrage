"""PS-033 (streak fade) and PS-034 (breakaway) on Polymarket US 5-minute windows. Written before any price was read.
Clock (amendment 2026-12-25): a stored point stamped T is the quote at about T+60 s.
Usage: python3 ps033_score.py"""
import json
import math
import os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps033"
SPLIT = int(datetime(2026, 11, 28, tzinfo=timezone.utc).timestamp())
JUDGED, REST = ("btc", "eth", "sol"), ("xrp", "doge", "bnb", "hype", "zec")
API, LISTED = 0.0695, 0.11
GAP, WIDTH = 0.20, 0.03
fee = lambda p, c=API: c * p * (1 - p)


def load():
    up, agree = {}, [0, 0]
    for l in (D / "results.jsonl").open():
        r = json.loads(l)
        for w, k, s, pr in r["rows"]:
            pr = json.loads(pr) if isinstance(pr, str) else pr
            if not pr or len(pr) != 2 or {float(pr[0]), float(pr[1])} != {0.0, 1.0}:
                continue
            up[(r["k"][0], w)] = float(pr[0]) > 0.5
            if k and s:
                agree[1] += 1
                agree[0] += (float(s) >= float(k)) == (float(pr[0]) > 0.5)
    ph = {}
    for l in (D / "prices.jsonl").open():
        r = json.loads(l)
        ph[tuple(r["k"])] = {o: (a, b) for o, a, b in r["ph"] if a is not None and b is not None and 0 < a < 1 and 0 < b < 1}
    return up, ph, agree


def stat(v):
    n = len(v)
    if not n:
        return None
    m = sum(a for a, _ in v) / n
    cl = defaultdict(float)
    for a, c in v:
        cl[c] += a - m
    g = len(cl)
    se = math.sqrt(sum(x * x for x in cl.values()) * g / max(g - 1, 1)) / n
    return n, g, 100 * m, 100 * se, (m / se if se else float("nan"))


def fmt(s):
    return "n 0" if not s else f"n {s[0]:6d} closes {s[1]:5d} mean {s[2]:+.2f}c se {s[3]:.2f} t {s[4]:+.2f}"


def order(up, ph, c, w, yes, off):
    """Buy one side at stored point `off`: taker at the ask; a bid at the best bid, looked at again at the next stored point."""
    i = 0 if yes else 1
    pt, nx = ph[(c, w)].get(off), ph[(c, w)].get(off + 60)
    if not pt:
        return None
    p, q = pt[i], 1 - pt[1 - i]
    win = up[(c, w)] == yes
    through = bool(nx) and nx[i] <= q + 1e-9
    touch = through or (bool(nx) and 1 - nx[1 - i] < q - 1e-9)
    return dict(c=c, T=w + 300, p=p, q=q, win=win, api=win - p - fee(p), listed=win - p - fee(p, LISTED), mk=win - q, through=through, touch=touch)


def streaks(up, ph, off):
    out = []
    for (c, w) in ph:
        prev = up.get((c, w - 300))
        if prev is None or (c, w) not in up:
            continue
        n = 1
        while n < 12 and up.get((c, w - 300 * (n + 1))) == prev:
            n += 1
        o = order(up, ph, c, w, not prev, off)
        if o:
            out.append({**o, "streak": n})
    return out


def breakaways(up, ph, off=60):
    """Minutes 2-4 of 15 are 40-80 s of 5 minutes: the one stored point there is 60 s. Gap and width unchanged."""
    out = []
    book = lambda c, w: ph.get((c, w), {}).get(off)
    mid = lambda b: (b[0] + 1 - b[1]) / 2
    tight = lambda b: b is not None and b[0] - (1 - b[1]) <= WIDTH + 1e-9
    for (c, w) in ph:
        if (c, w) not in up:
            continue
        refs = [book(x, w) for x in JUDGED if x != c]
        b = book(c, w)
        if not tight(b) or not all(tight(x) for x in refs):
            continue
        gap = mid(b) - sum(mid(x) for x in refs) / len(refs)
        if abs(gap) < GAP - 1e-9:
            continue
        yes = gap > 0
        o = order(up, ph, c, w, yes, off)
        if 0.10 - 1e-9 <= o["p"] <= 0.90 + 1e-9:
            out.append({**o, "over_mid": o["win"] - (mid(b) if yes else 1 - mid(b))})
    return out


def line(x, extra=None):
    if not x:
        return "n 0"
    n = len(x)
    g = lambda k, sub=None: fmt(stat([(r[k], r["T"]) for r in x if sub is None or r[sub]]))
    s = f"ask {sum(r['p'] for r in x)/n:.4f} win {sum(r['win'] for r in x)/n:.4f} | taker API {g('api')} | taker 0.11 {g('listed')} | every bid {g('mk')}"
    s += f" | touch {100*sum(r['touch'] for r in x)/n:.0f}% {g('mk','touch')} | through {100*sum(r['through'] for r in x)/n:.0f}% {g('mk','through')}"
    return s + (f" | over mid {g(extra)}" if extra else "")


def block(x, extra=None):
    J = [r for r in x if r["c"] in JUDGED]
    print("   JUDGED all   :", line(J, extra))
    a, b = [r for r in J if r["T"] <= SPLIT], [r for r in J if r["T"] > SPLIT]
    print("   JUDGED fit   :", line(a, extra))
    print("   JUDGED hold  :", line(b, extra))
    for c in JUDGED + REST:
        print(f"   {c:13s}:", line([r for r in x if r["c"] == c], extra))
    return J, a, b


def verdict(J, a, b, need, taker, bar=2.5):
    if len(a) < need[0] or len(b) < need[1]:
        return "TOO FEW"
    s = lambda v, k, sub=None: stat([(r[k], r["T"]) for r in v if sub is None or r[sub]]) or (0, 0, 0, 0, 0)
    ok = lambda k, sub, t: s(a, k, sub)[2] > 0 and s(b, k, sub)[2] > 0 and s(b, k, sub)[4] >= t
    if taker and ok("api", None, bar):
        return "CANDIDATE as a taker"
    if ok("mk", "through", bar):
        return "CANDIDATE as a resting order (strict fills)"
    e = s(J, "mk")
    if e[2] >= 2 and e[4] >= 3 and s(a, "mk")[2] > 0 and s(b, "mk")[2] > 0:
        return "NOT SUPPORTED; open maker question (every bid at least +2c, strict fills do not pass)"
    return "NOT SUPPORTED"


def main():
    up, ph, agree = load()
    print(f"results {len(up)}, windows with prices {len(ph)}, outcome agrees with settlement >= strike {agree[0]}/{agree[1]}")
    if agree[1] == 0 or agree[0] / agree[1] < 0.99:
        print("CONTROL FAILED: VOID")
        return
    print("points per window", dict(sorted(((k, sum(len(v) == k for v in ph.values())) for k in range(8)))))
    for off in (60, 0):
        R = streaks(up, ph, off)
        print(f"\nPS-033 streak fade, stored point {off} s" + (" = true 120 s, PRIMARY" if off == 60 else " = true 60 s (second look)"))
        got = block([r for r in R if r["streak"] >= 3])
        if off == 60:
            print("   VERDICT PS-033:", verdict(*got, (5000, 3000), True))
        else:
            print("   second look, true 60 s, bar 2.8:", verdict(*got, (5000, 3000), True, 2.8))
        for n in (1, 2, 3, 4, 5):
            print(f"   judged, streak {n}{'+' if n == 5 else ' '}:", line([r for r in R if r["c"] in JUDGED and (r["streak"] == n or n == 5 <= r["streak"])]))
    print("\nPS-034 breakaway, stamp 60 (true 120 s) PRIMARY")
    got = block(breakaways(up, ph), "over_mid")
    print("   VERDICT PS-034:", verdict(*got, (300, 300), False))
    print("\nPS-034 second look, stamp 0 (true 60 s), bar 2.8")
    got = block(breakaways(up, ph, 0), "over_mid")
    print("   second look:", verdict(*got, (300, 300), False, 2.8))


if __name__ == "__main__":
    main()
