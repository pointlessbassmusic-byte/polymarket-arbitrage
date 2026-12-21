import datetime as dt
import random

from cryptobot import bounce_alts_study as B


def _candles(n, seed, drift=0.0):
    rng = random.Random(seed)
    t0 = dt.datetime(2022, 1, 1, tzinfo=dt.timezone.utc).timestamp()
    px, out = 100.0, []
    for i in range(n):
        o = px
        px *= 1 + drift + rng.gauss(0, 0.05)
        out.append(B.C(t0 + i * 86400, o, max(o, px) * 1.01, min(o, px) * 0.99, px))
    return out


def test_runs_and_verdict_rule():
    candles = {"SOL": _candles(900, 1, -0.002), "XRP": _candles(900, 2, -0.002)}
    res = B.run(candles, {"BTC": _candles(900, 3)})
    assert res["pooled"]["n"] > 20 and res["uncond"]["n"] > 50
    assert res["verdict"][0] in ("candidate", "inconclusive", "killed")
    assert "verdict:" in B.render(res)
    good = {"pooled": {"n": 200, "mean": 0.02, "t": 2.5, "half1": 0.01, "half2": 0.03}, "uncond": {"mean": 0.005}}
    assert B.passes(good)[0] == "candidate"
    assert B.passes({**good, "uncond": {"mean": 0.03}})[0] == "inconclusive"     # no better than always short
    assert B.passes({"pooled": {**good["pooled"], "mean": -0.001}, "uncond": {}})[0] == "killed"
    assert B.passes({"pooled": {**good["pooled"], "n": 100}, "uncond": {"mean": 0.0}})[0] == "inconclusive"
