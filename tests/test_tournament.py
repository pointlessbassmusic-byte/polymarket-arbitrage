import asyncio
import math
import random

from cryptobot import tournament as T


def _bars(n, seed=1, tail=(), t0=1_800_000_000):
    rng = random.Random(seed)
    px, out = 100.0, []
    moves = [rng.gauss(0, 0.004) for _ in range(n - len(tail))] + list(tail)
    for i, m in enumerate(moves):
        px *= math.exp(m)
        out.append([t0 + 3600 * i, px * 0.9999, px * 1.0001])
    return out


def _mids(bars):
    return [(b + a) / 2 for _, b, a in bars]


def test_signals():
    up = _mids(_bars(300, tail=(0.02, 0.02)))
    assert T.signal(T.Variant("brk", 24, 4), up) == 1 and T.signal(T.Variant("brkdn", 24, 4), up) == 0
    assert T.signal(T.Variant("mom", 1, 4, 2.0), up) == 1 and T.signal(T.Variant("fade", 1, 4, 2.0), up) == -1
    down = _mids(_bars(300, tail=(-0.02, -0.02)))
    assert T.signal(T.Variant("brkdn", 24, 4), down) == -1 and T.signal(T.Variant("fade", 1, 4, 2.0), down) == 1
    assert T.signal(T.Variant("brk", 24, 4), _mids(_bars(50))) == 0        # too little history
    assert len({v.name for v in T.ACTIVE + T.RESERVE}) == len(T.ACTIVE) + len(T.RESERVE) == 20


def test_paper_round_trip_at_the_quotes_with_fees(tmp_path):
    bars = _bars(300, tail=(0.02,))
    now = {"t": bars[-1][0] + 60}

    async def feed(coin):
        return bars
    tour = T.Tournament(tmp_path, bars=feed, coins=("BTC",), clock=lambda: now["t"])
    asyncio.run(tour.step())
    pos = tour.book.positions()
    p = pos["BTC|brk-24h-hold4h"]
    assert p["side"] == 1 and p["entry"] == bars[-1][2]                      # bought at the ask
    assert pos["BTC|fade-1h-hold4h-k2"]["side"] == -1 and pos["BTC|fade-1h-hold4h-k2"]["entry"] == bars[-1][1]
    asyncio.run(tour.step())                                               # same bar again: nothing new
    assert tour.book.positions() == pos and tour.book.trades() == []
    for _ in range(4):                                                     # four flat hours: the 4-hour holds time out
        ts, b, a = bars[-1]
        bars.append([ts + 3600, b, a])
        now["t"] = ts + 3660
        asyncio.run(tour.step())
    tr = {t["variant"]: t for t in tour.book.trades()}
    long = tr["brk-24h-hold4h"]
    assert long["why"] == "time" and abs(long["net"] - (bars[-1][1] / p["entry"] - 1 - 2 * T.FEE_SIDE)) < 1e-12
    assert long["net"] < 0 and "BTC|brk-24h-hold4h" not in tour.book.positions()


def test_review_cuts_replaces_and_flags(tmp_path):
    tour = T.Tournament(tmp_path, clock=lambda: 0)
    bad, good = T.ACTIVE[0].name, T.ACTIVE[1].name
    for i in range(120):
        tour.book.add_trade({"variant": bad, "coin": "BTC", "opened": 86400 * i, "net": -0.002 + 0.0005 * (i % 3), "usd": -0.2})
        tour.book.add_trade({"variant": good, "coin": "BTC", "opened": 86400 * i, "net": 0.003 + 0.001 * (i % 3), "usd": 0.3})
    assert tour.review(1.0) == []                                          # not a week yet
    notes = tour.review(0.0, force=True)
    r = tour.book.roster()
    assert bad in r["cut"] and bad not in r["active"] and T.RESERVE[0].name in r["active"] and r["next_reserve"] == 1
    assert good in r["flagged"] and good in r["active"] and len(notes) == 2
    assert "CUT" in notes[0] and "not a trade" in notes[1]
    rep = T.report(tmp_path)
    assert "FLAGGED" in rep and f"cut: {bad}" in rep and "no real orders" in rep
    assert T.decide({"n": 29, "t": -5.0, "mean": -0.01}) is None           # too few trades to cut
