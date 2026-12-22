"""Offline test of ps027_job.py leg (c), the late favourite, which the job's own self-test never enters.
Books are built so every number can be worked out by hand. Run: python3 test_ps027_job.py"""
import tempfile
import unittest

import ps027_job as p


class Fav(p._Fake):
    """400 windows a series. Minutes 10 to 14: YES ask 0.97 (bid 0.96) in even windows, YES bid 0.03 (NO ask 0.97) in
    odd ones. The favourite loses in every 20th window."""

    def get(self, path, params=None):
        if path == "/markets":
            j = super().get(path, dict(params, cursor=None))
            j = dict(markets=j["markets"][:400], cursor="")
            for i, m in enumerate(j["markets"]):
                yes_fav, lose = i % 2 == 0, i % 20 in (0, 1) and i % 40 < 2
                m["result"] = "yes" if yes_fav != lose else "no"
            return j
        if path == "/markets/candlesticks":
            out = []
            for t in params["market_tickers"].split(","):
                cl = int(t.rsplit("-", 1)[1])
                i = (cl - p.T0) // 900 - 1
                b, a = (0.96, 0.97) if i % 2 == 0 else (0.03, 0.04)
                out.append(dict(market_ticker=t, candlesticks=[dict(end_period_ts=cl - 900 + 60 * k, yes_bid=dict(close_dollars=f"{b if k >= 10 else 0.49}"),
                                                                    yes_ask=dict(close_dollars=f"{a if k >= 10 else 0.51}")) for k in range(1, 16)]))
            return dict(markets=out)
        return super().get(path, params)


class T(unittest.TestCase):
    def test_favourite(self):
        with tempfile.TemporaryDirectory() as d:
            s = p.job(Fav(), d)
        self.assertEqual(s["status"], "complete")
        f = s["rows"]["late_favourite"]
        fee = 0.0021                                       # ceil(700 x 0.97 x 0.03 = 20.37) / 10000
        for lead in p.LEADS:
            c = f[f"{lead} min left"]
            self.assertEqual((c["n"], c["close_times"], c["avg_ask"], c["loss_rate"]), (1600, 400, 0.97, 0.05))
            self.assertAlmostEqual(c["mean_c"], 100 * (0.95 - 0.97 - fee), places=3)
            self.assertAlmostEqual(c["break_even_loss"], 0.03 - fee, places=5)
        self.assertEqual(sum(f[f"3 min left, {n}"]["n"] for n in p.SER), 1600)
        self.assertEqual(f["3 min left, first half"]["n"] + f["3 min left, second half"]["n"], 1600)


if __name__ == "__main__":
    unittest.main()
