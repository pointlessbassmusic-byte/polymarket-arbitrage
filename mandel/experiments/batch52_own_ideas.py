"""Batch 52, 2026-12-29: two ideas of Mandel's own (T-1167, T-1168). Rules, costs and bars were registered before any result.

T-1167: bitcoin trades all weekend and the shares that follow it do not. If Monday's open takes in too little of a large weekend move, coin shares go on in
its direction from the open to the close. T-1168: Grayscale's single-coin trusts trade over the counter away from the coin they hold. When a trust falls at
least 10 percent behind its coin against its own past half year, buying it at the next open and holding 20 sessions beats the coin after a 2 percent cost.

T-1167 uses Coinbase minutes (stamped by their open time) and Yahoo's adjusted open and close; T-1168 Yahoo days and Coinbase days, which end at midnight
UTC, before the next US open. A trust's days stop where it became an exchange-traded fund (GBTC, ETHE, GSOL, GLNK)."""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import clustered, event_halves
from mandel.experiments.batch6_surf import _out

NY = ZoneInfo("America/New_York")
SHARES = ("COIN", "MARA", "RIOT", "CLSK", "HUT", "MSTR")
MONTHS = [f"{y}-{m:02d}" for y in range(2022, 2027) for m in range(1, 13)]
TRUSTS = {"GBTC": "BTC", "ETHE": "ETH", "LTCN": "LTC", "BCHG": "BCH", "ETCG": "ETC", "ZCSH": "ZEC", "GLNK": "LINK", "GSOL": "SOL", "GXLM": "XLM", "FILG": "FIL", "MANA": "MANA", "GLIV": "LPT", "GBAT": "BAT", "HZEN": "ZEN"}
FUND_FROM = {"GBTC": "2024-01-11", "ETHE": "2024-07-23", "GSOL": "2025-10-29", "GLNK": "2025-12-02"}
W_MOVE, W_COST, W_MIN = 0.02, 0.0020, 80
BACK, GAP, HOLD, T_COST, DOLLARS, T_MIN = 126, 0.10, 20, 0.02, 25_000, 40
NEED_W = [f"coinbase-1m-BTC-USD-{m}" for m in MONTHS] + [f"daily-history-{s}" for s in SHARES] + ["daily-history-SPY"]
NEED_T = [f"daily-history-{s}" for s in TRUSTS] + [f"coinbase-daily-{c}-USD" for c in TRUSTS.values()]


def days(archive, sym: str) -> dict:
    """{day: (adjusted open, adjusted close, dollar volume)}"""
    out = {}
    for r in archive.load(f"daily-history-{sym}"):
        v = r["value"]
        if v.get("open") and v.get("close") and v.get("adjclose"):
            k = v["adjclose"] / v["close"]
            out[r["observed_at"][:10]] = (v["open"] * k, v["adjclose"], v["close"] * (v.get("volume") or 0))
    return out


stamp = lambda d, h, m: int(datetime(int(d[:4]), int(d[5:7]), int(d[8:]), h, m, tzinfo=NY).timestamp())


def gaps(btc: dict, sessions: list) -> list:
    """[(day, nights without a session before it, bitcoin's move from the last 16:00 to 09:29 New York)]; btc: {minute's open stamp: close}."""
    out = []
    for a, b in zip(sessions, sessions[1:]):
        x, y = btc.get(stamp(a, 15, 59)), btc.get(stamp(b, 9, 28))
        if x and y:
            out.append((b, (np.datetime64(b) - np.datetime64(a)).astype(int), y / x - 1))
    return out


def follow(G: list, P: dict, spy: dict, weekend: bool) -> list:
    """[(day, open-to-close in the direction of the move less cost, the same less SPY, move)]"""
    out = []
    for d, n, m in G:
        r = [p[d][1] / p[d][0] - 1 for p in P.values() if d in p]
        if (n >= 3) == weekend and abs(m) >= W_MOVE and len(r) >= 3 and d in spy:
            s = np.sign(m)
            out.append((d, s * float(np.mean(r)) - W_COST, s * (float(np.mean(r)) - spy[d][1] / spy[d][0] + 1) - W_COST, m))
    return out


def b52_weekend_coin_shares(archive):
    if miss := _need(archive, NEED_W):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    btc = {int(r["value"]["t"]): r["value"]["close"] for m in MONTHS for r in archive.load(f"coinbase-1m-BTC-USD-{m}") if r["value"].get("close")}
    P, spy = {s: days(archive, s) for s in SHARES}, days(archive, "SPY")
    G = gaps(btc, sorted(d for d in spy if d >= "2022-01-01"))
    E, N = follow(G, P, spy, True), follow(G, P, spy, False)
    c = lambda x, i=1: clustered([r[i] for r in x], [r[0] for r in x])
    a, h = c(E), event_halves([(r[0], r[1]) for r in E])
    res = {"weekend": a, "halves": h, "less_spy": c(E, 2), "after_up": c([r for r in E if r[3] > 0]), "after_down": c([r for r in E if r[3] < 0]), "ordinary_nights": c(N),
           "faded_instead": clustered([-(r[1] + W_COST) - W_COST for r in E], [r[0] for r in E]), "moves_of_4pct": c([r for r in E if abs(r[3]) >= 0.04])}
    ok = a["mean"] > 0 and a["t"] >= 2.24 and min(x["mean"] or 0 for x in h) > 0
    v = "inconclusive" if a["n"] < W_MIN else "supported" if ok else "not_supported"
    return _out(res, a["n"], v, f"coin shares, open to close on the first session after a weekend with a bitcoin move of 2% or more, in its direction, after 0.2%: {100 * a['mean']:+.2f}% (t {a['t']:.1f}, {a['n']} weekends), halves {100 * h[0]['mean']:+.2f}% and {100 * h[1]['mean']:+.2f}%; "
                f"less SPY {100 * res['less_spy']['mean']:+.2f}%; ordinary nights {100 * res['ordinary_nights']['mean']:+.2f}% (n {res['ordinary_nights']['n']})")


def trust_trades(T: dict, coin: dict, last: str = "9999") -> list:
    """[(entry day, excess over the coin after cost, trust's own return after cost, lag at the signal)]; one position at a time."""
    D = sorted(d for d in T if d in coin and d < last)
    if len(D) <= BACK + HOLD + 1:
        return []
    r = np.array([np.log(T[d][1] / coin[d]) for d in D])
    vol = np.array([T[d][2] for d in D])
    out, free = [], 0
    for i in range(BACK, len(D) - HOLD - 1):
        lag = r[i] - r[i - BACK:i].mean()
        if i >= free and lag <= -GAP and np.median(vol[i - 19:i + 1]) >= DOLLARS:
            own = T[D[i + HOLD]][1] / T[D[i + 1]][0] - 1
            out.append((D[i + 1], own - (coin[D[i + HOLD]] / coin[D[i]] - 1) - T_COST, own - T_COST, float(lag)))
            free = i + HOLD
    return out


def b52_trust_discount(archive):
    if miss := _need(archive, NEED_T):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    by = {}
    for s, c in TRUSTS.items():
        coin = {r["observed_at"][:10]: r["value"]["close"] for r in archive.load(f"coinbase-daily-{c}-USD") if r["value"].get("close")}
        by[s] = trust_trades(days(archive, s), coin, FUND_FROM.get(s, "9999"))
    E = sorted(r for v in by.values() for r in v)
    if not E:
        return _out({}, 0, "inconclusive", "no trade")
    c = lambda x, i=1: clustered([r[i] for r in x], [r[0][:7] for r in x])
    a, h = c(E), event_halves([(r[0], r[1]) for r in E])
    w = {s: c(v) for s, v in by.items()}
    res = {"all": a, "halves": h, "own_return": c(E, 2), "by_trust": w, "without_the_best_trust": c([r for s, v in by.items() if s != max((k for k in by if by[k]), key=lambda k: sum(x[1] for x in by[k])) for r in v]),
           "worst": min(r[1] for r in E), "share_positive": float(np.mean([r[1] > 0 for r in E]))}
    ok = a["mean"] > 0 and a["t"] >= 2.24 and min(x["mean"] or 0 for x in h) > 0 and res["without_the_best_trust"]["mean"] > 0 and a["median"] > 0
    v = "inconclusive" if a["n"] < T_MIN or a["clusters"] < 20 else "supported" if ok else "not_supported"
    return _out(res, a["n"], v, f"single-coin trusts bought 10% or more behind their coin, 20 sessions, against the coin after 2%: {100 * a['mean']:+.2f}% a trade (median {100 * a['median']:+.2f}%, t {a['t']:.1f}, {a['n']} trades in {a['clusters']} months), "
                f"halves {100 * (h[0]['mean'] or 0):+.2f}% and {100 * (h[1]['mean'] or 0):+.2f}%, without the best trust {100 * res['without_the_best_trust']['mean']:+.2f}%; the trust alone {100 * res['own_return']['mean']:+.2f}%")


HARNESSES = {"b52_weekend_coin_shares": b52_weekend_coin_shares, "b52_trust_discount": b52_trust_discount}
THEORY_MAP = {"T-1167": "b52_weekend_coin_shares", "T-1168": "b52_trust_discount"}
BUNDLES = {"b52_weekend_coin_shares": NEED_W, "b52_trust_discount": NEED_T}
