"""Batch 57: the lookup of shorts equals T-556's own code, minute fills, block and month draws, auction gaps."""
import numpy as np

from mandel.experiments import batch57_coin_shorts as B
from mandel.experiments import batch7_crypto as K


def coin(seed, n=900, first="2021-01-01"):
    rng = np.random.default_rng(seed)
    c = np.exp(np.cumsum(rng.normal(0, 0.06, n)))
    o = np.r_[1.0, c[:-1]] * np.exp(rng.normal(0, 0.01, n))
    d0 = K._ord(first)
    return {"days": [K._iso(d0 + i) for i in range(n)], "ord": np.arange(d0, d0 + n), "open": o, "close": c, "high": np.maximum(o, c) * 1.03, "low": np.minimum(o, c) * 0.97, "volume": np.full(n, 1e7)}


def test_cells_and_lookup_match_the_rule_of_t556():
    coins = {"A": coin(1), "B": coin(2, 700, "2021-05-01")}
    sig = K.child_signals(coins)
    X = B.cells(coins)
    assert sorted((c, i) for c, i, a, b in X if a == 2 and b == 0) == sorted((c, i) for c, _, i in sig)
    old = K.short_trades(coins, sig, cost=B.COST)
    new = {c: B.picks(b, B.table(b), [i for k, _, i in sig if k == c]) for c, b in coins.items()}
    assert len(old) > 20 and sum(map(len, new.values())) == len(old)
    for t in old:
        b, T = coins[t["coin"]], B.table(coins[t["coin"]])
        j = b["days"].index(t["entry_day"])
        assert j in new[t["coin"]] and abs(T["net"][j] - t["net"]) < 1e-12 and T["why"][j] == t["why"]


def test_a_coin_that_stops_trading_leaves_at_its_last_close():
    b = {k: v[:20] for k, v in coin(3).items()}
    b["high"], b["low"] = b["open"] * 1.001, b["open"] * 0.999
    assert np.isnan(B.table(b)["net"][15])
    T = B.table(b, stopped=True)
    assert T["why"][15] == "stopped trading" and abs(T["net"][15] - (1 - b["close"][19] / b["open"][15] - B.COST - 5 * B.FUND)) < 1e-12


def test_minute_fills():
    d0 = K._ord("2022-01-01")
    n = 20
    b = {"days": [K._iso(d0 + i) for i in range(n)], "ord": np.arange(d0, d0 + n), "open": np.full(n, 1.0), "close": np.full(n, 0.95), "high": np.full(n, 1.02), "low": np.full(n, 0.9)}
    t = {"coin": "A", "entry_day": "2022-01-01", "entry": 1.0, "why": "stop", "net": 0.0}
    b["high"][3] = 1.2
    m = {"2022-01-04": [(0, 1, 1.05, 1, 1), (60, 1, 1.11, 1, 1), (120, 1, 1.14, 1, 1), (180, 1, 1.2, 1, 1)]}
    w = B.walk({"A": b}, [t], lambda c, d: m[d])[0]
    assert w["why"] == "stop" and abs(w["gross"] + 0.14) < 1e-12 and abs(w["net"] - (w["gross"] - B.COST - 4 * B.FUND)) < 1e-12
    b["high"][3], b["low"][3], b["low"][5] = 1.02, 0.8, 0.79
    m = {"2022-01-04": [(0, 1, 1, 0.8, 0.8), (60, 0.8, 0.82, 0.7999, 0.81)], "2022-01-06": [(0, 1, 1, 0.79, 0.8)]}
    w = B.walk({"A": b}, [t], lambda c, d: m[d])[0]                       # the touch alone does not fill; the trade goes on to a later day
    assert w["why"] == "target" and abs(w["gross"] - 0.2) < 1e-12 and abs(w["net"] - (0.2 - B.COST - 6 * B.FUND)) < 1e-12


def test_draws_find_a_planted_mean_and_leave_noise_alone():
    rng = np.random.default_rng(0)
    d = np.repeat(np.arange(1000), 2)
    a = B.block_mean([(int(q), x) for q, x in zip(d, rng.normal(0.02, 0.1, 2000))])
    assert a["low"] > 0 and a["days"] == 1000 and abs(a["mean"] - 0.02) < 0.01
    z = B.month_diff([(f"m{i % 40}", x) for i, x in enumerate(rng.normal(0, 1, 400))], [(f"m{i % 40}", x) for i, x in enumerate(rng.normal(0, 1, 400))])
    assert z["low"] < 0 < z["high"] and z["n_a"] == 400


def test_the_month_end_flag_takes_the_gap_only_when_it_owns_it():
    days = [d for d in (K._iso(K._ord("1991-01-01") + i) for i in range(5000)) if K.date.fromisoformat(d).weekday() < 5] if hasattr(K, "date") else None
    from datetime import date
    days = days or [d for d in (K._iso(K._ord("1991-01-01") + i) for i in range(5000)) if date.fromisoformat(d).weekday() < 5]
    months = sorted({d[:7] for d in days})
    auc = [[d for d in days if d[:7] == m][-4] for m in months[:-1]]
    f, me, rng = B.auction_flags(days, auc), B.last_n_flags(days, 3), np.random.default_rng(5)
    noise = rng.normal(0, 0.0005, len(days))
    a = B.gaps(days, noise + 0.002 * me, f, me, draws=500)
    b = B.gaps(days, noise + 0.002 * f["after"], f, me, draws=500)
    assert a["raw"] > 20 and a["p_below"] < 0.01 and abs(a["adj"]) < 10
    assert b["p_above"] < 0.01 and abs(b["adj"] - 100) < 15
