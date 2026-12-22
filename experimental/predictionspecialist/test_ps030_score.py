"""PS-030 scorer checks on made-up outcomes with a known answer."""
import random
import unittest

import ps030_score as s


def world(rule, n=20000, seed=1):
    rnd, t0 = random.Random(seed), s.SPAN["fit"][0]
    mv = {a: {} for a in s.COINS + s.FUNDS}
    for i in range(n):
        w = t0 + 900 * i
        for a in s.MAIN:
            mv[a][w] = rule(mv, a, w, rnd) * (1 + rnd.random())
    return mv


class T(unittest.TestCase):
    def test_noise_finds_nothing(self):
        t = s.table(world(lambda m, a, w, r: r.choice([-1, 1])), "fit")
        self.assertLess(max(abs(r[1]) for r in t.values() if r[2] >= 500), 4.0)

    def test_planted_follow_is_found_with_the_right_sign(self):
        def rule(m, a, w, r):
            if a == "ETH" and w - 900 in m["BTC"] and r.random() < 0.2:
                return 1 if m["BTC"][w - 900] > 0 else -1
            return r.choice([-1, 1])
        x = s.table(world(rule), "fit")["F4 BTC last -> ETH follows"]
        self.assertAlmostEqual(x[0], 0.6, delta=0.015)
        self.assertGreater(x[1], 10)

    def test_match_run_counts(self):
        seq = [(1, 1), (1, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)]    # match x3, differ x2, match
        t0 = s.SPAN["fit"][0]
        mv = {a: {} for a in s.COINS + s.FUNDS}
        for i, (a, b) in enumerate(seq):
            mv["BTC"][t0 + 900 * i], mv["ETH"][t0 + 900 * i] = a, b
        c = s.cells(mv, *s.SPAN["fit"])
        self.assertEqual([h for _, h, _ in c["F1 BTC-ETH matched 3 -> differ"]], [True])
        self.assertEqual([h for _, h, _ in c["F1 BTC-ETH matched 1 -> differ"]], [False])
        self.assertEqual([h for _, h, _ in c["F1 BTC-ETH differed 1 -> differ"]], [True])
        self.assertEqual([h for _, h, _ in c["F1 BTC-ETH differed 2 -> differ"]], [False])
        self.assertEqual([h for _, h, _ in c["F2 BTC-ETH matched 1-2 -> both reverse"]], [False, False, True, True])


if __name__ == "__main__":
    unittest.main()
