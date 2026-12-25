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


class Busy:
    """20,000 prints in the span, newest first, 1,000 a page, 167 a second; `at` prints through .49 at second 25 on both sides."""
    def __init__(self, t0, through=True, per_s=167):
        self.n = 0
        self.t = [(t0 + i / per_s, ".50", "no" if i % 2 else "yes") for i in range(per_s * 121)]
        if through:
            self.t += [(t0 + 25, ".40", "no"), (t0 + 26, ".60", "yes")]
        self.t.sort(reverse=True)

    def get(self, path, params=None):
        self.n += 1
        z = [x for x in self.t if params["min_ts"] <= x[0] <= params["max_ts"]]
        k = int(params.get("cursor") or 0)
        return dict(cursor=str(k + 1000) if k + 1000 < len(z) else "", trades=[
            dict(created_time=iso(a), yes_price_dollars=y, count_fp="1", taker_side=s, is_block_trade=False) for a, y, s in z[k:k + 1000]])


def test_busy():
    t0, bids = 1798000000.0, [("yes", .49, 5), ("no", .45, 5)]
    r = Busy(t0)
    c = J.Reads(r, dict(k=0))
    assert J.prints_of(c, "X", t0, t0 + 120) is None                          # does not fit: the old job dropped it here
    n0, out = r.n, J.busy_prints(c, "X", t0, bids)
    assert [round(J.fill(s, p, q, t0, out) - t0) for s, p, q in bids] == [25, 26] and r.n - n0 <= 9, r.n - n0
    quiet = Busy(t0, through=False)
    out = J.busy_prints(J.Reads(quiet, dict(k=0)), "X", t0, bids)             # no fill: read to the end, each print once
    assert all(J.fill(s, p, q, t0, out) is None for s, p, q in bids) and len(out) == 167 * 121, len(out)
    assert J.busy_prints(J.Reads(Busy(t0, False, 700), dict(k=0)), "X", t0, bids) is None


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
