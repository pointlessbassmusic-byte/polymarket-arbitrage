import datetime as dt
import math
import random

from cryptobot import asset_tuning_study as A


def _walk(start, days, step_days, seed, ar=0.0, vol=0.02, weekdays_only=False):
    rng = random.Random(seed)
    d, c, prev, out = start, 100.0, 0.0, []
    while len(out) < days:
        if not (weekdays_only and d.weekday() >= 5):
            r = ar * prev + rng.gauss(0, vol)
            c *= math.exp(r)
            prev = r
            out.append((d, c, 1000.0 + rng.random() * 100))
        d += dt.timedelta(days=step_days)
    return out


def test_rules_are_576_and_named_uniquely():
    assert A.N_RULES == 576
    names = {A.rule_name(r) for r in range(A.N_RULES)}
    assert len(names) == A.N_RULES
    assert A.rule_name(A.rule_index(0, 0, 0, 1)).startswith("short when ret_1 is low; hold 3d")


def test_expanding_bands_never_look_ahead():
    rng = random.Random(1)
    xs = [rng.random() for _ in range(400)]
    b1 = A.expanding_bands(xs, min_prior=50)
    xs2 = xs[:300] + [10.0] * 100            # change only the future
    b2 = A.expanding_bands(xs2, min_prior=50)
    assert b1[:300] == b2[:300]
    assert b1[:50] == [-1] * 50 and set(b1[50:]) <= {0, 1, 2}


def test_outcomes_barriers_and_end_of_data():
    closes = [100.0 * (1.01 ** i) for i in range(30)]
    sig = [0.01] * 30
    lr, sr, ex = A.outcomes(closes, sig, 10, 1.0, 0.5)
    # target 1 x 1% x sqrt(10) = 3.16%: a 1%/day climb reaches it on day 4
    assert ex[0] == 4 and abs(lr[0] - (1.01 ** 4 - 1)) < 1e-12
    # the short's stop is 0.5 x 3.16% = 1.58%: hit on day 2
    assert abs(sr[0] - (1 - 1.01 ** 2)) < 1e-12
    assert math.isnan(lr[25])                 # the hold runs past the data
    lt, st, et = A.outcomes(closes, sig, 3, None, None)
    assert et[0] == 3 and abs(lt[0] - (1.01 ** 3 - 1)) < 1e-12


def test_walk_forward_finds_a_planted_per_asset_edge(monkeypatch):
    # BTC mean-reverts hard day to day; SPY is a plain random walk
    monkeypatch.setattr(A, "CLASSES", {"crypto_majors": ("BTC",), "us_index": ("SPY",)})
    monkeypatch.setattr(A, "CLASS_OF", {"BTC": "crypto_majors", "SPY": "us_index"})
    data = {"BTC": _walk(dt.date(2016, 1, 1), 3990, 1, seed=3, ar=-0.5),
            "SPY": _walk(dt.date(2016, 1, 4), 2750, 1, seed=4, weekdays_only=True)}
    res = A.run(data)
    assert set(res["levels"]) == set(A.LEVELS) and res["test"][0] == A.month_index(dt.date(2019, 1, 1))
    tot, n = res["asset_oos"]["ASSET"]["BTC"]
    assert n > 100 and tot / n > 0.005, (tot, n)
    pick = A.rule_name(res["picks"][2026]["ASSET"]["BTC"])
    assert ("long when ret_1 is low" in pick or "short when ret_1 is high" in pick
            or "range_20" in pick or "ret_5" in pick), pick
    assert res["verdict"][0] in ("candidate", "inconclusive", "killed")
    assert "verdict:" in A.render(res)


def test_frozen_stretch_is_dropped():
    d0 = dt.date(2020, 1, 1)
    rows = [(d0 + dt.timedelta(days=i), 1.0 + 0.01 * i, 1.0) for i in range(5)]
    rows += [(d0 + dt.timedelta(days=5 + i), 1.04, 1.0) for i in range(12)]          # frozen
    rows += [(d0 + dt.timedelta(days=17 + i), 1.05 + 0.01 * i, 1.0) for i in range(5)]
    kept = A.drop_frozen(rows)
    assert kept[0][1] == 1.05 and len(kept) == 5
    assert A.drop_frozen(rows[:5]) == rows[:5]
