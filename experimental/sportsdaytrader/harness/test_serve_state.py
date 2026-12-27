"""python3 test_serve_state.py"""
from serve_state import features, fit, points, sig, snapshots

T = lambda s, srv: {"score": s, "srv_a": srv, "t": 0}
v = [T("0-0:0-0", True), T("0-0:15-0", True), T("0-0:15-15", True), T("0-0:15-40", True), T("0-0:30-40", True), T("0-1:0-0", False)]
c = points(v)[-1]
assert (c["sa"], c["sna"], c["sb"], c["snb"]) == (2, 6, 0, 0), c               # a held 2 of 6 service points
assert (c["ba"], c["bb"]) == (1, 1), c                                         # saved one break point, lost the next
v = [T("0-0:40-40", False), T("0-0:40-A", False), T("0-0:40-40", False), T("0-0:A-40", False), T("1-0:0-0", True)]
c = points(v)[-1]
assert (c["sb"], c["snb"], c["ba"], c["bb"]) == (1, 4, 1, 0), c                # b serves from deuce and is broken on a's first break point
v = [T("6-5:40-0", True), T("7-5, 0-0:0-0", False)]; c = points(v)[-1]; assert (c["sa"], c["sna"]) == (1, 1), c
v = [T("6-6:6-5", True), T("7-6, 0-0:0-0", True)]; assert points(v)[-1]["sna"] == 0      # tiebreaks are left out
v = [T("2-1:0-0", True), T("3-1:0-0", False), T("3-1:0-15", False), T("3-2:0-0", True)]; assert [i for i, _ in snapshots(v)] == [1, 3]
a = dict(sa=9, sna=12, sb=5, snb=11, ba=2, bb=1, srv=True, st={"done": 9}); b = dict(sa=5, sna=11, sb=9, snb=12, ba=1, bb=2, srv=False, st={"done": 9})
assert all(abs(x + y) < 1e-9 for x, y in zip(features(a, .6, .5), features(b, .4, .5)))   # swapping sides flips every feature
import random
random.seed(1); D = []
for i in range(3000):
    x = [random.gauss(0, 1) for _ in range(5)]; D.append((i, [(x, float(random.random() < sig(x[0] + .5 * x[1])), None, .5)]))
w = fit(D); assert abs(w[0] - 1) < .15 and abs(w[1] - .5) < .15 and max(map(abs, w[2:])) < .15, w
print("ok")


def test_payout_only_when_final():
    from serve_state import final
    px = {"value": "0.9900"}
    assert final({"state": "MARKET_STATE_CLOSED", "settlementPx": px}) is None and final({"state": "MARKET_STATE_EXPIRED", "settlementPx": px}) == px
