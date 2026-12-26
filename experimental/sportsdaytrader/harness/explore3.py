"""Neighbourhood of the two leads of explore2: does the effect survive other thresholds, leagues, a later fill and other anchors?"""
import math
from collections import defaultdict
import live_paper as T, tt_paper as P
from explore_util import CUT, O, fee, load, ok
M = load()
def f(X):
    if len(X) < 8: return f"n{len(X)} --"
    m = sum(X) / len(X); s = math.sqrt(sum((x - m) ** 2 for x in X) / (len(X) - 1) / len(X)); return f"n{len(X):4d} {100*m:+6.2f}c t{m/s if s else 0:+.2f}"
import json
from common import DATA
PRE = {}                                                      # true pre-start mid, from the SDT-020 recorder
for l in (DATA / "tt_pre2" / "matches.jsonl").open():
    m = json.loads(l)
    if m.get("l") and m["l"]["ask"] - m["l"]["bid"] <= .05: PRE[m["slug"]] = (m["l"]["bid"] + m["l"]["ask"]) / 2
def collapse(hi, lo, anchor="first", delay=0, lg=None, early=99):
    D, C = [], []
    for s, v in M.items():
        if v[0]["sport"] != "tt" or s not in O or (lg and v[0]["lg"] != lg): continue
        w0 = next((r for r in v if ok(r)), None)
        if not w0: continue
        st0 = P.parse_score(w0["score"])
        if anchor == "first": pre = (w0["bid"] + w0["ask"]) / 2 if st0 and st0["ta"] + st0["tb"] <= early else None
        else: pre = PRE.get(s)
        if pre is None or not (pre >= hi or pre <= 1 - hi): continue
        L = pre >= hi
        for i, r in enumerate(v):
            if not ok(r) or r["asof"] < r["state_at"]: continue
            fav = r["ask"] if L else 1 - r["bid"]
            if fav < lo:
                q = next((x for x in v[i + delay:] if ok(x)), None)
                if q:
                    a, w = (1 - q["bid"], 1 - O[s]) if L else (q["ask"], O[s])
                    if .04 < a < .96: (D if v[0]["t"] < CUT else C).append(w - a - fee(a))
                break
    return f"dev {f(D):26s} chk {f(C):26s} all {f(D+C)}"
for an in ("first", "pre"):
    for hi in (.60, .65, .70, .75, .80):
        for lo in (.55, .45, .35, .25): print("oppose", an, hi, lo, collapse(hi, lo, an))
print("early anchor (<=6 pts)", collapse(.7, .45, early=6)); print("filled one book later", collapse(.7, .45, delay=1))
for lg in ("setkameua", "ttelite", "czechligapro", "setkawoua", "setkamecz", "setkamemd", "ttcup"): print(lg, collapse(.7, .45, lg=lg))
print("\ntennis favourite at the first current book")
for a0, a1 in ((.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, .96), (.5, .9)):
    for lgs in (None, "itfme", "itfwo", "utr"):
        D, C = [], []
        for s, v in M.items():
            if v[0]["sport"] != "tennis" or s not in O or (lgs and v[0]["lg"] != lgs): continue
            r = next((r for r in v if ok(r) and r["asof"] >= r["state_at"]), None)
            if not r: continue
            for a, w in ((r["ask"], O[s]), (1 - r["bid"], 1 - O[s])):
                if a0 <= a < a1: (D if v[0]["t"] < CUT else C).append(w - a - fee(a))
        print(a0, a1, lgs, "dev", f(D), "chk", f(C), "all", f(D + C))
