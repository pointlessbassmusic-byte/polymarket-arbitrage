"""CS-015: favourite's top scorer 'at least N points' Yes, bought alone at its pre-game ask. usage: cs015_score.py fit|holdout"""
import collections, glob, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import cs0710_score as S
from cs017_score_util import ct
from fees import pmus_single_taker
D = os.path.join(os.path.dirname(__file__), "..", "data")
for tag in sys.argv[1:]:
    b = S.base(tag); seen = {}; v = collections.defaultdict(list); drop = collections.Counter()
    for f in sorted(glob.glob(os.path.join(D, "cs007", f"games_{tag}_*.jsonl"))):
        for l in open(f): x = json.loads(l); seen.setdefault(x["slug"], x)
    for slug, x in seen.items():
        g = S.game(b[slug]) if slug in b else None
        if g is None or len(x["teams"]) != 2: drop["game unusable"] += 1; continue
        t = x["teams"]; fav, dog = (t[0], t[1]) if g["fl"] else (t[1], t[0])
        for nm, team, i in (("favourite's star", fav, 0), ("underdog's star", dog, 0), ("favourite's second", fav, 1), ("underdog's second", dog, 1)):
            ps = x["players"].get(team, [])
            if len(ps) <= i or not ps[i]["m"] or not ps[i]["q"]: drop[nm + ": no line or price"] += 1; continue
            y = S.won(ps[i]["m"])
            if y is None: drop[nm + ": not resolved at 0 or 1"] += 1; continue
            q = ps[i]["q"]; v[nm].append((g["date"], float(y), q["long_ask"], (q["long_ask"] + 1 - q["short_ask"]) / 2, q["short_ask"]))
    print(f"## {tag}: {len(seen)} games; dropped {dict(drop)}\n\n| leg | games | won | mean mid | mean ask | Yes: result - ask - fee | t by date | No: same | t |\n|---|---|---|---|---|---|---|---|---|")
    for nm, r in v.items():
        n = len(r); m, tt, _ = ct([(d, y - a - pmus_single_taker(a)) for d, y, a, _, _ in r]); m2, t2, _ = ct([(d, 1 - y - s - pmus_single_taker(s)) for d, y, _, _, s in r])
        print(f"| {nm} | {n} | {sum(z[1] for z in r)/n:.3f} | {sum(z[3] for z in r)/n:.3f} | {sum(z[2] for z in r)/n:.3f} | {m:+.3f} | {tt:+.1f} | {m2:+.3f} | {t2:+.1f} |")
    print()
