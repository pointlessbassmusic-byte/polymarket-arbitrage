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
    t_print = bars[-1][0] + 2 * 3600

    async def prints(coin):
        return [(t_print, 0.0005)]                          # one funding print, longs pay 5 bp
    tour = T.Tournament(tmp_path, bars=feed, coins=("BTC",), clock=lambda: now["t"], funding=prints)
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
    assert long["why"] == "time" and abs(long["funding"] - 0.0005) < 1e-12
    assert abs(long["net"] - (bars[-1][1] / p["entry"] - 1 - 2 * T.fee_side("BTC") - 0.0005)) < 1e-12
    assert abs(tr["fade-1h-hold4h-k2"]["funding"] + 0.0005) < 1e-12        # the short is paid it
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
    for i in range(6):
        tour.book.add_trade({"variant": T.ACTIVE[2].name, "coin": "BTC", "opened": 86400 * i, "net": 0.03, "usd": 3.0})
    assert "CHECK QUOTES" in T.report(tmp_path).split(T.ACTIVE[2].name)[1].splitlines()[0]   # an implausible gain is flagged like a loss


def test_amendment_rules_and_roster(tmp_path):
    assert len(T.COINS) == 46 and "XOM" not in T.ORB_COINS and T.CLASS_OF["WTI"] == "energy" and len(T.XS_GROUP) == 9
    v = T.Variant("fund", 24, 72, 0.0003)
    assert v.name == "fund-24h-hold72h-k3bp"
    now = 1_800_000_000
    crowded = [(now - 3600 * h, 0.00012) for h in (1, 9, 17, 25)]          # three prints inside 24 hours: 3.6 bp
    assert T.fund_signal(v, crowded, now) == -1 and T.fund_signal(v, [(t, -r) for t, r in crowded], now) == 1
    assert T.fund_signal(v, crowded[:2], now) == 0
    assert T.funding_cost(-1, crowded, now - 10 * 3600, now) == -2 * 0.00012
    mids = {c: [100.0] * 30 + [100.0 + i] for i, c in enumerate(T.XS_GROUP)}  # each coin a little stronger than the last
    ts = {c: 86400 * 20000 for c in T.XS_GROUP}
    legs = T.xs_legs(T.Variant("xsmom", 24, 24), mids, ts, 86400 * 20000)
    assert sorted(c for c, s in legs.items() if s > 0) == sorted(T.XS_GROUP[-2:]) and sum(legs.values()) == 0
    assert T.xs_legs(T.Variant("xsrev", 24, 24), mids, ts, 86400 * 20000)[T.XS_GROUP[0]] == 1
    assert T.xs_legs(T.Variant("xsmom", 24, 24), {c: mids[c] for c in T.XS_GROUP[:4]}, ts, 86400 * 20000) == {}
    book = T.Book(tmp_path)
    book.save_roster({"active": [v.name for v in T.ACTIVE], "cut": {}, "flagged": {}, "next_reserve": 0, "last_review": 5.0, "started": 1.0})
    book.add_trade({"variant": T.ACTIVE[0].name, "coin": "AMD", "opened": 1, "net": -0.07, "usd": -7.0})
    book.add_trade({"variant": T.ACTIVE[0].name, "coin": "BTC", "class": "crypto", "opened": 1, "net": -0.01, "usd": -1.0})
    book.save_positions({"AMD|x": {"side": 1}})
    r = book.roster()                                                      # a book from before the amendment picks it up once
    assert len(r["active"]) == 24 and "xsrev-24h-hold24h" in r["active"] and "2026-12-21b" in r["amendments"]
    assert r["voided"] == 2 and book.trades() == [] and book.positions() == {} and r["started"] > 1.0   # pre-fix book set aside
    rep = T.report(tmp_path)
    assert (tmp_path / "tournament" / "trades_void_fill1.jsonl").exists() and "set aside" in rep
    assert "1 were crypto trades on clean quotes at -112.0 bp; including them, all variants: 1 trades" in rep   # shown at the measured fee
    assert "orb-5m-open" in r["active"] and "pair-72h-hold24h-k2" in r["active"] and "2026-12-22c" in r["amendments"]
    book.save_roster(r)
    assert len(book.roster()["active"]) == 24


def test_daily_cross_section_opens_four_legs(tmp_path):
    t0 = 86400 * 20000 - 3600 * 299                                        # the 300th bar ends at 00:00 UTC
    feeds = {c: _bars(300, seed=i + 1, t0=t0) for i, c in enumerate(T.XS_GROUP)}

    async def feed(coin):
        return feeds[coin]

    async def none(coin):
        return []
    tour = T.Tournament(tmp_path, bars=feed, coins=T.XS_GROUP, clock=lambda: 86400 * 20000 + 60, funding=none)
    asyncio.run(tour.step())
    legs = [p for k, p in tour.book.positions().items() if k.endswith("|xsmom-24h-hold24h")]
    assert len(legs) == 4 and sum(p["side"] for p in legs) == 0 and all(p["due"] == 86400 * 20001 for p in legs)
    asyncio.run(tour.step())                                               # throttled: no second request this hour
    assert all(v > 86400 * 20000 + 60 for v in tour._next.values())


def test_pair_spread_opens_two_legs_and_closes_on_convergence(tmp_path):
    a, b = _bars(300, seed=5), _bars(300, seed=5)
    a[-1][1] *= 1.03; a[-1][2] *= 1.03                                     # WTI jumps 3% against Brent
    feeds = {"WTI": a, "BRENT": b}
    now = {"t": a[-1][0] + 60}

    async def feed(coin):
        return feeds[coin]

    async def none(coin):
        return []
    v = T.Variant("pair", 72, 24, 2.0)
    assert T.pair_z(v, a, b, a[-1][0]) is None                             # identical history: no spread to measure
    for i, row in enumerate(a[:-1]):                                       # give the ratio some ordinary wobble
        k = 1 + 0.0005 * ((i % 5) - 2)
        row[1] *= k; row[2] *= k
    assert T.pair_z(v, a, b, a[-1][0]) > 10
    tour = T.Tournament(tmp_path, bars=feed, coins=("WTI", "BRENT"), clock=lambda: now["t"], funding=none)
    asyncio.run(tour.step())
    pos = tour.book.positions()
    assert pos["WTI|pair-72h-hold24h-k2|WTI/BRENT"]["side"] == -1 and pos["BRENT|pair-72h-hold24h-k2|WTI/BRENT"]["side"] == 1
    legacy = {k.rsplit("|", 1)[0]: q for k, q in pos.items()}              # legs booked before amendment (e) had no pair in the key
    tour.book.save_positions(legacy)
    ts = a[-1][0] + 3600                                                   # next hour the ratio is back under its mean
    a.append([ts, b[-1][1] * 0.998, b[-1][2] * 0.998]); b.append([ts, b[-1][1], b[-1][2]])
    now["t"] = ts + 60
    asyncio.run(tour.step())
    tr = [t for t in tour.book.trades() if t["variant"] == "pair-72h-hold24h-k2"]
    assert len(tr) == 2 and {t["why"] for t in tr} == {"converged"} and sum(t["net"] for t in tr) > 0.02
    assert not [k for k in tour.book.positions() if "pair-72h" in k]


def test_opening_range_rule(tmp_path):
    import datetime as dt
    assert T.orb_session(dt.datetime(2026, 12, 25, 15, 0, tzinfo=T.UTC).timestamp()) is None       # holiday
    assert T.orb_session(dt.datetime(2026, 12, 26, 15, 0, tzinfo=T.UTC).timestamp()) is None       # Saturday
    now = dt.datetime(2026, 12, 22, 14, 37, tzinfo=T.UTC).timestamp()                              # 09:37 New York
    sess = T.orb_session(now)
    assert sess["open"] == dt.datetime(2026, 12, 22, 14, 30, tzinfo=T.UTC).timestamp()

    def bar(ts, lo, hi, close, op=None):
        op = close if op is None else op
        return [ts, op - .01, hi - .01, lo - .01, close - .01, op + .01, hi + .01, lo + .01, close + .01]
    o = sess["open"]
    mins = [bar(o + 60 * i, 100 + .1 * i - .05, 100 + .1 * i + .05, 100 + .1 * i, 100 + .1 * (i - 1)) for i in range(1, 7)]
    d = T.orb_decision(mins, 2.0, sess)                                    # the 5-minute bar is up: long
    assert d["side"] == 1 and d["entry"] == mins[5][8] and abs(d["stop_px"] - (mins[5][4] + .01 - .2)) < 1e-9
    assert abs(d["target_px"] - (100.6 + 2.0)) < 1e-9 and T.orb_decision(mins[:5], 2.0, sess) is None
    p = {**d, "checked": d["opened"], "flat": sess["flat"]}
    assert T.orb_exit(p, [bar(o + 480, 100.5, 100.7, 100.6)], now) is None
    why, px, _ = T.orb_exit(p, [bar(o + 540, 100.3, 100.6, 100.35)], now)
    assert why == "stop" and abs(px - (d["stop_px"] - .01)) < 1e-9          # sold half a spread under the stop
    assert T.orb_exit(p, [bar(o + 540, 100.5, 103.0, 102.9)], now)[0] == "target"
    assert T.orb_exit(p, [bar(sess["flat"], 100.5, 100.7, 100.6)], now)[0] == "close"

    async def minutes(coin, start, end):
        return [m for m in mins + [bar(o + 540, 100.3, 100.6, 100.35)] if start < m[0] <= end or m[0] > start]

    async def atr(coin, at):
        return 2.0

    async def nobars(coin):
        return []
    clock = {"t": now}
    tour = T.Tournament(tmp_path, bars=nobars, coins=("NVDA",), clock=lambda: clock["t"], funding=nobars, minutes=minutes, atr=atr)
    asyncio.run(tour.step())
    assert tour.book.positions()["NVDA|orb-5m-open"]["side"] == 1
    clock["t"] = now + 300
    asyncio.run(tour.step())
    tr = tour.book.trades()
    assert len(tr) == 1 and tr[0]["why"] == "stop" and tr[0]["net"] < 0 and tour.book.positions() == {}
    asyncio.run(tour.step())                                               # one entry a day
    assert tour.book.positions() == {}


def test_wide_quotes_lead_and_sessions(tmp_path):
    import datetime as dt
    assert T.tradable(100.0, 100.1) and not T.tradable(100.0, 100.5) and not T.tradable(0.0, 1.0)
    calm, jump = _mids(_bars(300, seed=2)), _mids(_bars(300, seed=3, tail=(0.02,)))
    v = T.Variant("btclead", 1, 4, 2.0)
    assert v.name == "btclead-1h-hold4h-k2" and T.lead_signal(v, jump, calm) == 1       # BTC jumped, the coin has not
    assert T.lead_signal(v, jump, jump) == 0 and T.lead_signal(v, calm, jump) == 0
    sb, su = T.Variant("sessbtc", 16, 10), T.Variant("sessus500", 16, 9)
    assert (sb.name, su.name) == ("sess-btc-16to10et", "sess-us500-16to09et")
    fri = int(dt.datetime(2026, 12, 18, 21, 0, tzinfo=T.UTC).timestamp())               # Friday 16:00 New York
    assert T.session_due(sb, fri) == int(dt.datetime(2026, 12, 21, 15, 0, tzinfo=T.UTC).timestamp())   # Monday 10:00
    assert T.session_due(su, fri) == int(dt.datetime(2026, 12, 21, 14, 0, tzinfo=T.UTC).timestamp())
    assert T.session_due(sb, fri + 3600) is None and T.session_due(sb, fri + 86400) is None             # wrong hour; Saturday
    t0 = fri - 3600 * 299
    bars = _bars(300, t0=t0)

    async def feed(coin):
        return bars

    async def none(coin):
        return []
    tour = T.Tournament(tmp_path, bars=feed, coins=("BTC",), clock=lambda: fri + 60, funding=none)
    asyncio.run(tour.step())
    p = tour.book.positions()["BTC|sess-btc-16to10et"]
    assert p["side"] == 1 and p["due"] == T.session_due(sb, fri) and "US500|sess-us500-16to09et" not in tour.book.positions()


def test_index_leads_stocks_and_pair_only_market(tmp_path):
    t0 = 1_800_000_000
    idx, stock, xom = _bars(300, seed=7, tail=(0.02,), t0=t0), _bars(300, seed=8, t0=t0), _bars(300, seed=9, tail=(0.05,), t0=t0)
    feeds = {"USTECH100": idx, "NVDA": stock, "XOM": xom, "VZ": _bars(300, seed=10, t0=t0)}

    async def feed(coin):
        return feeds[coin]

    async def none(coin):
        return []
    tour = T.Tournament(tmp_path, bars=feed, coins=tuple(feeds), clock=lambda: idx[-1][0] + 60, funding=none)
    asyncio.run(tour.step())
    pos = tour.book.positions()
    assert pos["NVDA|ndxlead-1h-hold4h-k2"]["side"] == 1                   # the index jumped, the stock had not
    assert "VZ|ndxlead-1h-hold4h-k2" not in pos                            # not a follower
    assert not [k for k in pos if k.startswith("XOM|")]                    # 5% jump, but XOM is for pairs only
    gap = [r for r in stock if r[0] != stock[-2][0]]                       # the stock's previous hour is missing
    feeds["NVDA"] = gap
    tour2 = T.Tournament(tmp_path / "b", bars=feed, coins=tuple(feeds), clock=lambda: idx[-1][0] + 60, funding=none)
    asyncio.run(tour2.step())
    assert "NVDA|ndxlead-1h-hold4h-k2" not in tour2.book.positions()
    assert ("XOM", "WTI") in T.PAIRS and len(T.PAIRS) == 10


def test_measured_fees_by_class_and_the_one_time_re_mark(tmp_path):
    assert T.fee_side("BTC") == 0.0010 and T.fee_side("WTI") == T.fee_side("EURUSD") == T.fee_side("GOLD") == T.fee_side("US500") == 0.00015
    assert T.fee_side("NVDA") == T.FEE_SIDE == 0.0004                      # stocks: not measured, the registered figure stays
    book = T.Book(tmp_path)
    r = book.roster()
    r["fill_model"] = 2
    book._save("roster.json", r)
    book.add_trade({"variant": T.ACTIVE[0].name, "coin": "BTC", "class": "crypto", "opened": 1, "net": 0.0020, "usd": 0.20})
    book.add_trade({"variant": T.ACTIVE[0].name, "coin": "WTI", "class": "energy", "opened": 1, "net": 0.0020, "usd": 0.20})
    book.add_trade({"variant": T.ACTIVE[0].name, "coin": "NVDA", "class": "stocks", "opened": 1, "net": 0.0020, "usd": 0.20})
    r = book.roster()
    nets = [round(t["net"], 6) for t in book.trades()]
    assert r["fill_model"] == 3 and r["remarked"] == 3 and nets == [0.0008, 0.0025, 0.0020]      # -12 bp, +5 bp, unchanged
    assert not r.get("voided") and not (tmp_path / "tournament" / "trades_void_fill2.jsonl").exists()
    book.roster()
    assert [round(t["net"], 6) for t in book.trades()] == nets and "3 earlier trades re-marked" in T.report(tmp_path)   # once only
