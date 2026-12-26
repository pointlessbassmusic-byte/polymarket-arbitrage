"""Development, second look: state-conditioned buy-and-hold, one bet a match (first qualifying current book).
Every row is one variant of one family; count them all before believing any."""
import json, math
from collections import defaultdict
import live_paper as T, tt_paper as P
from common import DATA
from explore_util import CUT, O, fee, load, ok
M = load(); res = []
def stat(X):
    if len(X) < 15: return None
    m = sum(X) / len(X); s = math.sqrt(sum((x - m) ** 2 for x in X) / (len(X) - 1) / len(X)); return m, m / s if s else 0, len(X)
def first(sport, name, rule):
    """rule(st, r, pre) -> 'a' | 'b' | None; buys that side at its touch."""
    D, C = [], []
    for s, v in M.items():
        if v[0]["sport"] != sport or s not in O: continue
        pre = next(((r["bid"] + r["ask"]) / 2 for r in v if ok(r)), None)
        for r in v:
            if not ok(r) or r["asof"] < r["state_at"]: continue
            st = (P if sport == "tt" else T).parse_score(r["score"])
            if not st: continue
            z = rule(st, r, pre)
            if not z: continue
            a, w = (r["ask"], O[s]) if z == "a" else (1 - r["bid"], 1 - O[s])
            if not .04 <= a <= .96: break
            (D if v[0]["t"] < CUT else C).append(w - a - fee(a)); break
    d, c = stat(D), stat(C)
    f = lambda x: f"n{x[2]:4d} {100*x[0]:+6.2f}c t{x[1]:+.2f}" if x else "--"
    res.append((sport, name)); print(f"{sport:6s} {name:52s} dev {f(d):26s} chk {f(c)}")
def swap(f):
    return f
tt = "tt"
for g, lab in (((1, 0), "1-0"), ((2, 0), "2-0"), ((2, 1), "2-1"), ((1, 1), "1-1"), ((2, 2), "2-2")):
    for who in ("leader", "trailer") if g[0] != g[1] else ("won last game", "lost last game", "favourite", "underdog"):
        def rule(st, r, pre, g=g, who=who):
            if st["pa"] + st["pb"] > 3: return None
            if g[0] == g[1]:
                if (st["ga"], st["gb"]) != g: return None
                if who in ("won last game", "lost last game"): return "a" if st["last_a"] == (who[0] == "w") else "b"
                up = (r["bid"] + r["ask"]) / 2 > .5; return "a" if up == (who == "favourite") else "b"
            if (st["ga"], st["gb"]) == g: return "a" if who == "leader" else "b"
            if (st["gb"], st["ga"]) == g: return "b" if who == "leader" else "a"
        first(tt, f"games {lab}, new game: {who}", rule)
for lo in (4, 6, 8):
    for who in ("ahead", "behind"):
        first(tt, f"game lead of {lo}+ points: {who}", lambda st, r, pre, lo=lo, who=who: None if abs(st["pa"] - st["pb"]) < lo else ("a" if (st["pa"] > st["pb"]) == (who == "ahead") else "b"))
for lo in (.6, .7):
    first(tt, f"pre-match favourite {lo}+ now under 45c: back it", lambda st, r, pre, lo=lo: None if pre is None else "a" if pre >= lo and r["ask"] < .45 else "b" if pre <= 1 - lo and 1 - r["bid"] < .45 else None)
    first(tt, f"pre-match favourite {lo}+ now under 45c: oppose", lambda st, r, pre, lo=lo: None if pre is None else "b" if pre >= lo and r["ask"] < .45 else "a" if pre <= 1 - lo and 1 - r["bid"] < .45 else None)
te = "tennis"
for a, b, lab in ((1, 0, "one set up"), (1, 1, "one set all")):
    for who in ("leader", "trailer") if a != b else ("favourite", "underdog"):
        def rule(st, r, pre, a=a, b=b, who=who):
            k = (st["sets_a"], st["sets_b"])
            if a == b:
                if k != (1, 1): return None
                return "a" if ((r["bid"] + r["ask"]) / 2 > .5) == (who == "favourite") else "b"
            if k == (1, 0): return "a" if who == "leader" else "b"
            if k == (0, 1): return "b" if who == "leader" else "a"
        first(te, f"{lab}: {who}", rule)
for lo in (.6, .7):
    first(te, f"pre favourite {lo}+ now under 45c: back it", lambda st, r, pre, lo=lo: None if pre is None else "a" if pre >= lo and r["ask"] < .45 else "b" if pre <= 1 - lo and 1 - r["bid"] < .45 else None)
    first(te, f"pre favourite {lo}+ now under 45c: oppose", lambda st, r, pre, lo=lo: None if pre is None else "b" if pre >= lo and r["ask"] < .45 else "a" if pre <= 1 - lo and 1 - r["bid"] < .45 else None)
for s in ("tennis", "tt"):
    for lo, hi in ((.1, .3), (.3, .5), (.5, .7), (.7, .9)):
        first(s, f"first current book, ask {lo}-{hi}", lambda st, r, pre, lo=lo, hi=hi: "a" if lo <= r["ask"] < hi else "b" if lo <= 1 - r["bid"] < hi else None)
print("variants", len(res))
