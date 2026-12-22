"""Offline test of ps008_score.py after the 2026-12-22 amendment: hand-computed income and fill loss a day.
Run: python3 test_ps008_score.py"""
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import ps008_score as s


class T(unittest.TestCase):
    def rows(self, step):
        """One market, one hour, constant 0.49/0.51 book of 5,000 a side; the bid is swept once and settles at 0."""
        t, bs = 0.0, []
        while t <= 3600:
            hit = t >= 1800                                  # stays down, so only the bid fills
            bs.append(dict(t=t, b=[["0.45" if hit else "0.49", "5000"]], o=[["0.48" if hit else "0.51", "5000"]]))
            t += step
        m = "cpc-btc-updown-1h-2026-12-22-0900z"
        s.load = lambda: ({m: 0.0}, {("btc_updown_1h", m): bs})
        return [r for r in s.run()[0] if r["q"] == 100]

    def test_day_scaling_does_not_depend_on_the_poll_interval(self):
        for step in (15.0, 30.0):
            r = self.rows(step)
            bid = [x for x in r if x["best_sz"]]
            hours = sum(x["dt"] for x in r) / 2 / 3600     # two sides
            self.assertAlmostEqual(hours, 1.0, places=6)
            self.assertAlmostEqual(sum(x["hi"] for x in bid), 25 / 24 * 100 / 5100, places=6)
            self.assertEqual([x["loss"] for x in r if x["thr"]], [49.0])
            # a day of one market-side: half of (income - 49) an hour, times 24
            self.assertAlmostEqual(s.per_day(r, "hi", "thr")[0], 24 * (25 / 24 * 100 / 5100 - 49) / 2, places=6)

    def test_fill_asks_only_for_missing_settled_markets(self):
        have, open_ = "cpc-btc-updown-1h-2026-12-22-0700z", "cpc-btc-updown-1h-2026-12-22-0900z"
        miss, strike = "cpausp-gold-updown-15m-2026-12-22-0815z", "cpc-btc-above-hr-2026-12-22-0800z-45000"
        with tempfile.TemporaryDirectory() as d:
            s.D = Path(d)
            s.load = lambda: ({have: 1.0}, {("btc_updown_1h", have): 0, ("btc_updown_1h", open_): 0, ("gold_updown_15m", miss): 0, ("btc_above_hr", strike): 0})
            asked = []

            def get(p):
                asked.append(p.rsplit("/", 1)[1])
                return {"event": {"markets": [{"slug": miss if "gold" in p else strike, "outcomePrices": '["1","0"]'}, {"slug": "other"}]}}
            now = datetime(2026, 12, 22, 9, 30, tzinfo=timezone.utc).timestamp()
            r = s.fill(get, now, 0)
            self.assertEqual(sorted(asked), ["btc-above-hr-2026-12-22-0800z", "gold-updown-15m-2026-12-22-0815z"])
            self.assertEqual((r["rows_added"], len((s.D / "outcomes.jsonl").read_text().splitlines())), (2, 2))

    def test_strikes_of_one_hour_are_one_cluster(self):
        self.assertEqual(s.expiry("cpc-btc-above-hr-2026-12-22-0900z-45000"), s.expiry("cpc-btc-above-hr-2026-12-22-0900z-45100"))
        self.assertEqual(s.expiry("cpceth-eth-above-day-2026-12-22-1500"), "2026-12-22-1500")


if __name__ == "__main__":
    unittest.main()
