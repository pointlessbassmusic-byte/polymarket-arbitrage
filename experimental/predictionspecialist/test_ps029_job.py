"""Offline test of ps029_job.py. Run: python3 test_ps029_job.py"""
import tempfile
import unittest

import ps023_job as base
import ps027_job as p27
import ps029_job as p
from test_ps027_job import Fav


class Refused(Exception):
    pass


class T(unittest.TestCase):
    def test_all_series_scored_and_modules_restored(self):
        before = base.SER, p27.SER, p27.MAX_CALLS
        f = Fav()
        with tempfile.TemporaryDirectory() as d:
            s = p.job(f, d)
            n = f.calls
            again = p.job(f, d)                           # resumes from the cache
        self.assertEqual((base.SER, p27.SER, p27.MAX_CALLS), before)
        self.assertEqual(s["status"], "complete")
        self.assertLessEqual(s["calls_this_run"], p.MAX_CALLS)
        self.assertEqual((again["calls_this_run"], f.calls, again["rows"]), (0, n, s["rows"]))
        self.assertEqual(set(s["rows"]["liveness"]), set(p.SER))
        c = s["rows"]["late_favourite"]["3 min left"]
        self.assertEqual((c["n"], c["close_times"], c["loss_rate"]), (3200, 400, 0.05))
        self.assertAlmostEqual(c["mean_c"], 100 * (0.95 - 0.97 - 0.0021), places=3)

    def test_stops_on_refusal(self):
        class R:
            calls = 0

            def get(self, *a):
                R.calls += 1
                raise Refused("429")
        with tempfile.TemporaryDirectory() as d:
            s = p.job(R(), d)
        self.assertTrue(s["status"].startswith("stopped"))
        self.assertEqual((R.calls, s["rows"]), (1, {}))


if __name__ == "__main__":
    unittest.main()
