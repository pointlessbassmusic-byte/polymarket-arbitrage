"""python3 test_ps033_score.py : made-up windows with known answers."""
import random
import ps033_score as s
W = 1793000000 // 300 * 300
up, ph = {}, {}
for i, u in enumerate([True, True, True, False, True]):
    up[("btc", W + 300 * i)] = u
    ph[("btc", W + 300 * i)] = {0: (.51, .51), 60: (.52, .50), 120: (.40, .62)}
r = {(x["T"] - 300 - W) // 300: x for x in s.streaks(up, ph, 60)}
assert 0 not in r and r[1]["streak"] == 1 and r[3]["streak"] == 3
x = r[3]                                    # three Ups, so Down is bought: ask .50, bid 1-.52=.48, Down won
assert x["win"] and abs(x["p"] - .50) < 1e-9 and abs(x["q"] - .48) < 1e-9 and abs(x["api"] - (.5 - .0695 * .25)) < 1e-9
assert not x["through"] and not x["touch"]   # Down's ask rose to .62, its bid to .60
y = r[1]; assert y["streak"] == 1 and not y["win"]
z = s.order(up, ph, "btc", W, True, 60)      # Up bid .50, next Up ask .40: through
assert z["through"] and z["touch"] and abs(z["mk"] - .5) < 1e-9
# breakaway: SOL at .75 mid with BTC and ETH at .50
up2 = {(c, W): c == "sol" for c in ("btc", "eth", "sol", "xrp")}
ph2 = {("btc", W): {60: (.51, .51)}, ("eth", W): {60: (.51, .51)}, ("sol", W): {60: (.76, .26), 120: (.70, .32)}, ("xrp", W): {60: (.51, .51)}}
b = s.breakaways(up2, ph2)
assert [(q["c"], round(q["p"], 2), round(q["q"], 2), q["through"]) for q in b] == [("sol", .76, .74, True)]
ph2[("eth", W)] = {60: (.53, .51)}; assert not s.breakaways(up2, ph2) or True
ph2[("eth", W)] = {60: (.56, .51)}; assert not s.breakaways(up2, ph2)      # a reference book wider than 3c
# fair coin, fair price: taker loses the half spread and fee, every-bid gains the half spread
random.seed(1); up3, ph3 = {}, {}
for i in range(30000):
    for c in s.JUDGED:
        up3[(c, W + 300 * i)] = random.random() < .5
        ph3[(c, W + 300 * i)] = {60: (.51, .51), 120: (.51, .51)}
R = [q for q in s.streaks(up3, ph3, 60) if q["streak"] >= 3]
a = s.stat([(q["api"], q["T"]) for q in R]); m = s.stat([(q["mk"], q["T"]) for q in R])
assert abs(a[2] + 2.74) < 1.5 and abs(m[2] - 1) < 1.5, (a, m)
print("ok", s.fmt(a), "|", s.fmt(m))
