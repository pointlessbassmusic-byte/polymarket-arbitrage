"""Checks for rt_paper.py on a fake venue: python3 test_rt_paper.py"""
import tempfile
import time
from pathlib import Path

import rt_paper as R

R.OUT = Path(tempfile.mkdtemp())
B, G = {}, {}
R.book = lambda slug: {"asof": time.time() - B["age"], "tt": None, **B}
R.score = lambda sid, slug, h: {"title": "x", "live": True, "srv_a": True, **G}


def fresh():
    return {"pos": {}, "m": {"s": {"sport": "tt", "lg": "setkameua", "next": 0, "seen": time.time()}}, "series": {"tt": {"setkameua": 1}}}


def at(S, bid, ask, score, pt_ago=5.0, age=0.0, size=100.0):
    B.clear(); B.update(bid=bid, ask=ask, bsz=size, asz=size, age=age)
    G.clear(); G.update(score=score, state_at=time.time() - pt_ago)
    R.visit(S, None, "s")
    return S["pos"].get("s")


S = fresh(); assert at(S, .49, .51, "0-0") is None and "a" in S["m"]["s"]
assert at(S, .49, .51, "8-2", age=20) is None                                 # old copy
assert at(S, .49, .51, "8-2", pt_ago=-1) is None                              # a point after the copy
assert at(S, .49, .51, "8-2", size=0) is None                                 # nothing on offer
p = at(S, .49, .51, "8-2"); assert p and p["side"] == "long" and p["price"] == .51 and p["shares"] == 1
assert at(S, .49, .51, "8-2", age=20) is p                                    # an old copy cannot sell
assert at(S, .97, .98, "8-2") is None                                         # sold at the bid
rows = [__import__("json").loads(x) for x in (R.OUT / "ledger.jsonl").open()]
assert [r["event"] for r in rows] == ["missed", "enter", "exit_model"] and abs(rows[2]["value"] - (.97 - R.fee(.97))) < 1e-4
assert at(S, .49, .51, "8-2") is None                                         # cooldown
S = fresh(); at(S, .49, .51, "0-0", pt_ago=-1); assert "a" not in S["m"]["s"]  # no anchor on an unpaired copy
S = fresh(); at(S, .49, .51, "0-0"); p = at(S, .19, .21, "4-3", size=1.0); assert p["shares"] == 1 and p["side"] == "long"
S["pos"]["s"]["t"] -= 481; assert at(S, .10, .12, "4-3") is None              # time exit
print("ok")
