"""Offline tests of hosted_recorder.py: no network, simulated clock. Run: python3 test_hosted_recorder.py"""
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path

import hosted_recorder as h

BOOK = {"marketData": {"transactTime": "2026-12-22T09:00:01.0Z", "bids": [{"px": {"value": "0.48"}, "qty": "5"}],
                       "offers": [{"px": {"value": "0.50"}, "qty": "7"}], "stats": {}}}
TRADES = [{"time": "2026-12-22T09:00:00Z", "side": "buy", "size": "1", "price": "2"}]
GW, CB = "gateway.polymarket.us", "api.exchange.coinbase.com"


class T(unittest.TestCase):
    def setUp(self):
        self.t = [1797930000.0]                            # a window open (multiple of 900)
        self.calls, self.fail = [], {}                     # fail: {substring of url: HTTP code, exception or body}
        h.clock = lambda: self.t[0]
        h.nap = lambda s: self.t.__setitem__(0, self.t[0] + s)
        h.fetch = self.fetch
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def fetch(self, url, timeout):
        self.calls.append((self.t[0], url))
        for k, v in self.fail.items():
            if k in url:
                if isinstance(v, int):
                    raise urllib.error.HTTPError(url, v, "x", None, None)
                if isinstance(v, Exception):
                    raise v
                return v
        if "/trades" in url:
            return TRADES
        if "/incentives" in url:
            a = "cpc-btc-above-day" if "cpc-btc" in url else "cpceth-eth-above-day"
            p = "crypto_btc_above_day" if "cpc-btc" in url else "crypto_alt_above_day"
            return {"programs": [{"instrumentState": "INSTRUMENT_STATE_OPEN", "marketSlug": f"{a}-2026-12-22-1500-{100 + i}", "timePeriods": [{"programId": p}]} for i in range(9)]}
        if "/asset-prices" in url:
            return {"series": [{"candles": [{"close": "103"}]}]}
        if "/events/" in url:
            return {"event": {"markets": [{"status": "X", "assetPriceTerms": {"priceToBeat": {"value": "1"}}}]}}
        return BOOK

    def run_for(self, loop, secs):
        end = self.t[0] + secs
        while self.t[0] < end:
            t0 = loop.cycle()
            h.nap(max(0, t0 + 30 - self.t[0]))

    def n(self, host):
        return sum(host in u for _, u in self.calls)

    def summary(self):
        return json.loads((self.dir / "summary.json").read_text())

    def test_steady_state(self):
        self.run_for(h.Loop(h.Rec(self.dir)), 3600)
        g = [t for t, u in self.calls if GW in u]
        self.assertGreaterEqual(min(b - a for a, b in zip(g, g[1:])), 1.0)
        self.assertLess(len(g) / 60, 50)
        copies = [t for t, u in self.calls if "cpausp-gold-updown-1h" in u and "/book" in u]
        self.assertGreater(len(copies), 100)               # of 120 copies in the hour
        self.assertLessEqual(max(b - a for a, b in zip(copies, copies[1:])), 95)
        self.assertFalse([u for _, u in self.calls if "updown-1d" in u])
        s = self.summary()
        self.assertEqual(set(s["counts"]), {"crypto15", "daily", "windows", "coinbase", "hourly", "hourly_outcomes"})
        self.assertEqual((s["gaps"], s["failed"], s["malformed"]), ([], {}, {}))
        self.assertEqual(len([u for _, u in self.calls if CB in u]), 5 * 4)

    def test_401_and_403_stop_the_host_for_a_day_across_a_restart(self):
        for code in (401, 403):
            with self.subTest(code=code), tempfile.TemporaryDirectory() as d:
                self.dir, self.calls, self.fail = Path(d), [], {"polymarket": code}
                start = self.t[0]
                self.run_for(h.Loop(h.Rec(d)), 1800)
                self.assertEqual(self.n(GW), 1)
                self.assertGreater(self.n(CB), 0)          # the other host is not affected
                self.assertIn(str(code), self.summary()["gaps"][0]["why"])
                self.assertEqual(self.summary()["gaps"][0]["seconds"], 86400)
                self.fail = {}
                self.run_for(h.Loop(h.Rec(d)), 1800)       # restart: still stood down
                self.assertEqual(self.n(GW), 1)
                self.t[0] = start + 86400 + 60
                self.run_for(h.Loop(h.Rec(d)), 60)
                self.assertGreater(self.n(GW), 1)

    def test_coinbase_refusals(self):
        for code, calls in ((401, 1), (403, 1), (429, 4)):  # 429: 5 min, 10, 20 -> one call at each open in an hour
            with self.subTest(code=code), tempfile.TemporaryDirectory() as d:
                self.t[0] = 1797930000.0
                self.dir, self.calls, self.fail = Path(d), [], {"coinbase": code}
                self.run_for(h.Loop(h.Rec(d)), 3600)
                self.assertLessEqual(self.n(CB), calls)
                self.assertGreater(self.n(GW), 100)
                self.assertNotIn("coinbase", self.summary()["last_good"])

    def test_429_doubles_to_an_hour_then_resets(self):
        self.fail = {"polymarket": 429}
        loop = h.Loop(h.Rec(self.dir))
        self.run_for(loop, 4 * 3600)
        secs = [g["seconds"] for g in self.summary()["gaps"]]
        self.assertEqual(secs[:5], [300, 600, 1200, 2400, 3600])
        self.assertEqual(self.n(GW), len(secs))
        self.fail = {}
        self.run_for(loop, 2 * 3600)
        self.assertNotIn("backoff", self.summary()["hosts"][GW])

    def test_404_is_counted_and_nothing_stops(self):
        self.fail = {"cpc-btc-updown-15m": 404}
        self.run_for(h.Loop(h.Rec(self.dir)), 300)
        s = self.summary()
        self.assertEqual(s["gaps"], [])
        self.assertEqual(sum(s["failed"]["crypto15"].values()), 10)
        self.assertEqual(sum(s["counts"]["crypto15"].values()), 70)

    def test_closed_hourly_market_is_asked_every_five_minutes(self):
        self.fail = {"cpwtif": 404}
        self.run_for(h.Loop(h.Rec(self.dir)), 3600)
        self.assertLessEqual(sum("cpwtif" in u for _, u in self.calls), 13)
        self.assertFalse([u for _, u in self.calls if "/events/slug/wti" in u])

    def test_hourly_outcome_is_read_once_after_expiry(self):
        t0 = self.t[0] // 3600 * 3600
        self.run_for(h.Loop(h.Rec(self.dir)), 2 * 3600)
        g = [t for t, u in self.calls if "/events/slug/btc-updown-1h" in u]
        self.assertTrue(all((t - t0) % 3600 >= 300 for t in g))
        self.assertEqual(len(g), len({u for t, u in self.calls if "/events/slug/btc-updown-1h" in u}))

    def test_failed_reads_do_not_move_last_write(self):
        loop = h.Loop(h.Rec(self.dir))
        self.run_for(loop, 60)
        before = self.summary()["last_write"]
        self.fail = {"http": 404}
        self.run_for(loop, 1800)
        self.assertEqual(self.summary()["last_write"], before)
        self.assertNotEqual(self.summary()["alive"], before)

    def test_malformed_rows_are_counted_and_the_loop_goes_on(self):
        bad = {"marketData": {"transactTime": "x", "bids": [{"qty": "5"}]}}
        for k, v, stream in (("cpceth-eth-updown", bad, "crypto15"), ("above-day-2026", bad, "daily"), ("/events/", {"event": [1]}, "windows"),
                             ("/trades", {"message": "x"}, "coinbase"), ("/incentives", {"programs": [{"instrumentState": "INSTRUMENT_STATE_OPEN", "timePeriods": 3}]}, "ladder"),
                             ("cpcsol", ["a list"], "crypto15")):
            with self.subTest(k=k), tempfile.TemporaryDirectory() as d:
                self.dir, self.fail = Path(d), {k: v}
                self.run_for(h.Loop(h.Rec(d)), 1500)
                s = self.summary()
                self.assertGreater(sum(s["malformed"][stream].values()), 0)
                self.assertGreater(sum(s["counts"]["crypto15"].values()), 100)

    def test_network_error_waits_a_minute_and_restart_is_a_gap(self):
        self.fail = {"polymarket": TimeoutError()}
        self.run_for(h.Loop(h.Rec(self.dir)), 600)
        self.assertLessEqual(self.n(GW), 10)
        self.fail = {}
        self.t[0] += 120
        self.run_for(h.Loop(h.Rec(self.dir)), 60)
        self.t[0] += 500
        self.assertEqual(h.Rec(self.dir).s["gaps"][-1]["why"], "restart")

    def test_day_change_gzips(self):
        self.t[0] = (self.t[0] // 86400 + 1) * 86400 - 60
        self.run_for(h.Loop(h.Rec(self.dir)), 180)
        self.assertTrue(list(self.dir.glob("crypto15-*.jsonl.gz")))
        self.assertEqual(len(list(self.dir.glob("crypto15-*.jsonl"))), 1)


if __name__ == "__main__":
    unittest.main()
