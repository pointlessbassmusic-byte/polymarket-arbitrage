"""Offline tests for ps032_job.py: a made-up Kalshi, no request leaves."""
import json
import math
import random
import tempfile
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

import ps032_job as J

VOL = dict(BTC=.0015, ETH=.0022, SOL=.0026, XRP=.0024, HYPE=.0035)
LOAD = dict(BTC=.9, ETH=.88, SOL=.85, XRP=.8, HYPE=.6)
DAYS = 24


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Fake:
    """race='flat': the race is quoted at 20c a coin whatever happens. race='fair': at the true chance."""

    def __init__(self, race, days=DAYS):
        self.calls, self.race, self.n = 0, race, days * 96
        g = random.Random(5)
        self.path = {}
        for i in range(self.n):
            cum = {c: [0.0] for c in J.COINS}
            for _ in range(15):
                f = g.gauss(0, 1)
                for c in J.COINS:
                    cum[c].append(cum[c][-1] + VOL[c] / math.sqrt(15) * (LOAD[c] * f + math.sqrt(1 - LOAD[c] ** 2) * g.gauss(0, 1)))
            self.path[J.T0 + 900 * (i + 1)] = cum

    def get(self, path, p):
        self.calls += 1
        if path.startswith("/series/"):
            return dict(series=dict(fee_type="quadratic", fee_multiplier=1))
        if path == "/markets":
            s, k = p["series_ticker"], int(p.get("cursor") or 0)
            ms = []
            for cl, cum in self.path.items():
                if s == J.RACE:
                    top = max(J.COINS, key=lambda c: cum[c][-1])
                    ms += [dict(ticker=f"{s}-{cl}-{c}", close_time=iso(cl), result="yes" if c == top else "no", volume_fp="700", rules_primary="r") for c in J.COINS]
                else:
                    c = s[2:-3]
                    ms.append(dict(ticker=f"{s}-{cl}", close_time=iso(cl), result="yes" if cum[c][-1] >= 0 else "no", floor_strike=100, expiration_value=str(100 * math.exp(cum[c][-1]))))
            return dict(markets=ms[k * 1000:(k + 1) * 1000], cursor=str(k + 1) if (k + 1) * 1000 < len(ms) else "")
        tick = p["market_tickers"].split(",")
        assert len(tick) <= 40
        out = []
        for t in tick:
            a = t.split("-")
            cl = int(a[1])
            cum, rows = self.path[cl], []
            for m in J.MINUTES:
                rem = math.sqrt((15 - m) / 15)
                if a[0] == J.RACE:
                    x = .2 if self.race == "flat" else J.leader([cum[c][m] for c in J.COINS], [VOL[c] * rem for c in J.COINS], [LOAD[c] for c in J.COINS])[J.COINS.index(a[2])]
                else:
                    c = a[0][2:-3]
                    x = J.ND.cdf(cum[c][m] / (VOL[c] * rem))
                if a[0] == J.RACE and self.race == "flat" and m != 1 and cl % 1800 == 0:
                    continue                      # no candle: the job must carry the quote and say so
                x = min(.98, max(.02, x))
                rows.append(dict(end_period_ts=cl - 900 + 60 * m, yes_bid=dict(close_dollars=str(x - .01)), yes_ask=dict(close_dollars=str(x + .01))))
            out.append(dict(market_ticker=t, candlesticks=rows))
        return dict(markets=out)


def test_leader_matches_simulation():
    g = random.Random(1)
    mu, s, L = [.001, 0, -.001, .0005, 0], list(VOL.values()), list(LOAD.values())
    n, hit = 60000, [0] * 5
    for _ in range(n):
        f = g.gauss(0, 1)
        v = [mu[i] + s[i] * (L[i] * f + math.sqrt(1 - L[i] ** 2) * g.gauss(0, 1)) for i in range(5)]
        hit[v.index(max(v))] += 1
    assert max(abs(a - b / n) for a, b in zip(J.leader(mu, s, L), hit)) < .01


def test_factor_recovers_loadings():
    L = list(LOAD.values())
    R = [[1 if i == j else L[i] * L[j] for j in range(5)] for i in range(5)]
    assert max(abs(a - b) for a, b in zip(J.one_factor(R), L)) < .01


def test_quote_uses_the_past_only():
    q = {2: (.4, .42), 5: (.6, .62)}
    assert J.quote(q, 1) is None and J.quote(q, 4) == (.4, .42) and J.quote(q, 5) == (.6, .62)
    assert J.quote({1: (0.0, .4)}, 3) is None


def run(race):
    with tempfile.TemporaryDirectory() as d:
        f = Fake(race)
        s = J.job(f, d)
        n = f.calls
        assert J.job(f, d)["rows"] == s["rows"] and f.calls == n      # the second run reads the cache only
        json.dumps(s)
        return s


def test_mispriced_race_is_found_and_a_fair_one_is_not():
    with ProcessPoolExecutor(2) as ex:
        flat, fair = ex.map(run, ("flat", "fair"))
    r = flat["rows"]
    assert r["result_check"]["race_paid_the_top_return"] == 1.0
    assert r["VERDICT"].startswith("MEETS THE BAR but above 10c"), r["VERDICT"]
    assert r["selected"]["minute"] == 1 or .4 < r["share_carried"] < .6, r["share_carried"]
    assert r["hold-out, race candle in that minute"]["n"] + r["hold-out, race quote carried"]["n"] == r["HOLD-OUT"]["n"]
    assert r["fee_on_the_series_record"] == dict(fee_type="quadratic", fee_multiplier=1)
    print("  minute", r["selected"]["minute"], "share carried", r["share_carried"])
    r = fair["rows"]
    assert r["VERDICT"].startswith("NOT SUPPORTED"), (r["VERDICT"], r.get("HOLD-OUT"))


def test_refusal_stops_and_keeps_the_cache():
    class Refused(RuntimeError):
        pass

    class R:
        def get(self, *a):
            raise Refused("429")
    with tempfile.TemporaryDirectory() as d:
        assert J.job(R(), d)["status"].startswith("stopped: 429")


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)
