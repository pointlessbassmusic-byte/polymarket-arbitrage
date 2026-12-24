"""Offline tests of ps031_job.py: python3 test_ps031_job.py (synthetic reader, simulated clock, no network)."""
import re
import tempfile
from datetime import datetime, timezone

import ps031_job as J


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def test_fill():
    t0 = 1000.0
    P = lambda *a: [(t0 + d, y, n, s) for d, y, n, s in a]     # noqa: E731
    assert J.fill("yes", .50, 10, t0, P((5, .50, 10, "no"))) is None           # only the queue ahead was served
    assert J.fill("yes", .50, 10, t0, P((5, .50, 10, "no"), (9, .50, 1, "no"))) == t0 + 9
    assert J.fill("yes", .50, 10, t0, P((5, .50, 99, "yes"))) is None          # a buyer of YES does not hit a YES bid
    assert J.fill("yes", .50, 999, t0, P((5, .49, 1, "no"))) == t0 + 5         # through
    assert J.fill("no", .48, 5, t0, P((5, .52, 6, "yes"))) == t0 + 5           # NO bid .48 = YES ask .52
    assert J.fill("no", .48, 999, t0, P((5, .53, 1, "yes"))) == t0 + 5
    assert J.fill("no", .48, 5, t0, P((5, .51, 99, "yes"))) is None            # better NO price than ours traded
    assert J.fill("yes", .50, 0, t0, P((.5, .50, 9, "no"), (121, .50, 9, "no"))) is None   # outside the bid's life


def test_mid():
    assert J.mid_at([(60, .4, .5), (120, 0, .02)], 100, 900) == .01
    assert J.mid_at([(60, .4, .5)], 100, 900) is None
    assert J.mid_at([(960, .4, .5)], 890, 900) is None


# the routes the box's reader signs (mandel/live/kalshi_read.py, ROUTES): any other path raises there, so it raises here
ROUTES = re.compile(r"/exchange/status|/series/[\w.-]+|/events/multivariate|/markets|/markets/trades|/markets/candlesticks|"
                    r"/markets/[A-Za-z0-9][\w.-]*/orderbook|/milestones|/historical/cutoff")


class Fake:
    """Book .49/.51 with 5 queued; sellers of YES print through at .48 for ETH, 6 contracts at .49 for BTC; the mid then
    sits at .52, so every YES bid is filled and earns +3c, and no NO bid is ever hit."""
    def __init__(self, clk, bad=(), broken=False):
        self.clk, self.n, self.bad, self.broken = clk, 0, bad, broken

    def get(self, path, params=None):
        if not ROUTES.fullmatch(path) or self.broken and path == "/markets":
            raise ValueError("not a route this reader signs: " + path)
        self.n += 1
        self.clk[0] += .5
        if self.n in self.bad:
            raise RuntimeError("503")
        if path.endswith("/orderbook"):
            return dict(orderbook_fp=dict(yes_dollars=[["0.4900", "5"]], no_dollars=[["0.4900", "5"]]))
        if path == "/markets/trades":
            y = "0.4900" if "BTC" in params["ticker"] else "0.4800"
            return dict(trades=[dict(created_time=iso(params["min_ts"] + 30), yes_price_dollars=y, count_fp="6", taker_side="no", is_block_trade=False),
                                dict(created_time=iso(params["min_ts"] + 20), yes_price_dollars="0.9000", count_fp="999", taker_side="yes", is_block_trade=True)])
        if path == "/markets/candlesticks":
            return dict(markets=[dict(candlesticks=[dict(end_period_ts=e, yes_bid=dict(close_dollars=".51"), yes_ask=dict(close_dollars=".53"))
                                                    for e in range(params["start_ts"] + 60, params["end_ts"] + 1, 60)])])
        assert path == "/markets" and params["max_close_ts"] < self.clk[0]
        coin = {v: k for k, v in J.SERIES.items()}[params["series_ticker"]]
        w = params["min_close_ts"] + 60 - 900
        return dict(markets=[dict(ticker=J.ticker(coin, w + 900), result="no"), dict(ticker=J.ticker(coin, w), result="yes")])


def run(bad=(), windows=6, orders=60, broken=False):
    clk = [1798000000.0]
    J.now, J.nap = (lambda: clk[0]), (lambda s: clk.__setitem__(0, clk[0] + s))
    J.MIN_WINDOWS, J.MIN_ORDERS = windows, orders
    with tempfile.TemporaryDirectory() as d:
        return J.job(Fake(clk, bad, broken), d)


def test_job():
    s = run()
    assert s["status"] == "complete" and s["drops"] == {} and s["orders"] % 12 == 0, s
    q = s["score"]
    assert q["per_fill_5min"]["mean_c"] == 3.0 and q["primary_per_order_5min"]["mean_c"] == 1.5 and q["fill_share"] == .5, q
    assert q["per_fill_settled"]["mean_c"] == 51.0
    s = run(bad=(3, 40))
    assert s["failed_reads"] == {"RuntimeError": 2} and s["status"] == "complete"
    s = run(windows=10 ** 6)
    assert "score" not in s and s["status"].startswith("stopped at a bound")
    assert s["orders"] == 12 * s["windows"] and s["windows"] in (75, 76, 77), s      # 19 h, the last window settled too
    assert s["prints"]["block_left_out"] == s["prints"]["read"] / 2 and s["prints"]["with_block_flag"] == s["prints"]["read"]
    print("calls per window", round(s["calls_total"] / s["windows"], 1))
    s = run(broken=True)
    assert s["status"].startswith("stopped: four windows") and s["windows"] == 0 and "not a route" in s["last_error"], s


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
