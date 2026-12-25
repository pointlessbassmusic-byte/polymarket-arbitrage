"""Offline tests of ps035_job.py: python3 test_ps035_job.py (made-up venue, no network)."""
import random
import re
import tempfile
from datetime import datetime, timezone

import ps035_job as J

J.nap = lambda s: None
ROUTES = re.compile(r"/historical/cutoff|/markets|/markets/candlesticks|/historical/markets|/historical/markets/[A-Za-z0-9][A-Za-z0-9._-]*/candlesticks")
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Venue:
    """Hourly values with a planted reversal after three same-way hours; every book is 49/51 when the strike is the last value."""
    def __init__(self, lift, hist=True, fail_at=()):
        rg, self.n, self.hist, self.fail_at, self.V, self.by = random.Random(4), 0, hist, fail_at, {}, {}
        self.cut = J.T1 - 60 * 86400
        for c in J.SERIES:
            v, run, d = 50000.0, 0, None
            for t in range(J.T0, J.T1 + 1, 3600):
                p = 0.5 if run < 3 else (0.5 - lift if d else 0.5 + lift)
                up = rg.random() < p
                run, d = (run + 1, d) if up == d else (1, up)
                v += (rg.uniform(1, 200)) * (1 if up else -1)
                self.V[(c, t)] = round(v, 2)
        for (c, t) in self.V:
            self.by[J.event(c, t)] = (c, t)

    def get(self, path, p=None):
        if not ROUTES.fullmatch(path) or not self.hist and path.startswith("/historical/markets"):
            raise ValueError("not a route this reader signs: " + path)
        self.n += 1
        if self.n in self.fail_at:
            raise RuntimeError("503")
        if path == "/historical/cutoff":
            return dict(market_settled_ts=iso(self.cut))
        if path in ("/markets", "/historical/markets"):
            c, t = self.by.get(p["event_ticker"], (None, None))
            if c is None or (t < self.cut) != path.startswith("/historical") or t % (97 * 3600) == 0:   # some hours are missing
                return dict(markets=[])
            v, s = self.V[(c, t)], self.V.get((c, t - 3600), self.V[(c, t)])
            return dict(markets=[dict(ticker=f"{p['event_ticker']}-T{k}", close_time=iso(t), expiration_value=f"{v:,.2f}", floor_strike=k, result="yes" if v > k else "no")
                                 for k in [round(s + 250 * i, 2) for i in (-2, -1, 0, 1, 2)]])
        live = path == "/markets/candlesticks"
        q = lambda b, a: dict(yes_bid=dict(close_dollars=b, high_dollars=b) if live else dict(close=b, high=b), yes_ask=dict(close_dollars=a, low_dollars=a) if live else dict(close=a, low=a))
        ks = [dict(end_period_ts=p["start_ts"] + 60 * i, **q("0.4900", "0.5100")) for i in range(10)]
        assert (p["end_ts"] - p["start_ts"]) == 540
        return dict(markets=[dict(candlesticks=ks)]) if live else dict(candlesticks=ks)


def run(lift, d, **k):
    v = Venue(lift, **k)
    for i in range(12):
        s = J.job(v, d)
        if s["status"] == "complete":
            break
    return s, i + 1


def test_event():
    assert J.event("btc", int(datetime(2026, 7, 1, 21, tzinfo=timezone.utc).timestamp())) == "KXBTCD-26JUL0117"
    assert J.event("eth", int(datetime(2026, 1, 2, 4, tzinfo=timezone.utc).timestamp())) == "KXETHD-26JAN0123"
    assert abs(J.fee(.5) - .018) < 1e-9 and J.px(dict(close="0.5600")) == .56 and J.px(dict(close=56)) == .56 and J.value("63,250.11") == 63250.11


def test_planted():
    with tempfile.TemporaryDirectory() as d:
        s, runs = run(0.0, d)
        q = s["score"]
        assert q["VERDICT"] == "NOT SUPPORTED" and abs(q["judged"]["mean_c"] + 2.8) < 3 and q["rest_through"]["n"] == 0, q["judged"]
        assert s["results_agree_with_value"] == 1.0 and s["hours_with_a_value"] < s["hours_read"] == s["hours_wanted"]
        print("fair:", {k: q["judged"][k] for k in ("n", "mean_c", "t", "win")}, "calls", s["calls_total"], "runs", runs)
    with tempfile.TemporaryDirectory() as d:
        s, _ = run(0.08, d, fail_at=(500, 9000, 9001, 9002))
        q = s["score"]
        assert q["VERDICT"].startswith("PASS") and s["failed_reads"] == {"RuntimeError": 4} and s["hours_lost"] == 1, q["judged"]
        print("planted 8 points:", {k: q["judged"][k] for k in ("n", "mean_c", "t", "win")}, "control", q["run_1_or_2"]["mean_c"])


def test_no_route():
    with tempfile.TemporaryDirectory() as d:
        s = J.job(Venue(0, hist=False), d)
        assert "not a route" in s["status"] and "score" not in s and s["hours_read"] == 0, s


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
