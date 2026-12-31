"""Batch 57, 2026-12-31: the tests registered on 2026-12-29 around T-556 (short a coin that bounced after a three-day fall), and T-1171.

T-1175 unseen coins, T-1176 with a bitcoin hedge, T-1177 is the bounce needed, T-1178 full costs with fills read from minutes, T-1180 dogecoin before 2021-06;
T-1171 month end against the 5-year auction. All shorts pay 30 bp a round trip and 0.01% funding per 8 hours.

Read as: T-1175's stopped coin is one whose last stored bar is more than a week older than the newest bar of any coin; it leaves at its last close. "Bars before
entry" include the signal day. T-1180's check runs dogecoin's own terciles on both sources cut to start on Coinbase's first day. T-1178: a stop fills at
the high of the first traded minute after the touch; a minute that reaches both counts as the stop. A verdict is "not supported" where the registered null
holds in the point estimate or the bar's own wording says so, and "inconclusive" where the sign is right and the bar is missed."""

from __future__ import annotations

import bisect
from collections import defaultdict

import numpy as np

from mandel.experiments import batch7_crypto as K
from mandel.experiments.batch11_xasset import last_n_flags, synth_returns
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import clustered
from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch6c_cryptovenue import T424_STABLE, T424_WRAPPED

COST, HOLD, FUND = 0.0030, K.T556_HOLD, K.T556_FUND_DAY
MINUTES, PERPS = "coinbase-1m-bounce-days-2026-12-31", "hyperliquid-perp-names-2026-12-31"
MEMES = frozenset("DOGE PEPE SHIB BONK FLOKI WIF POPCAT TURBO BRETT NEIRO GOAT MOODENG PNUT FARTCOIN SPX TRUMP AERO LUNC".split())
ALTS = frozenset("SOL XRP LINK LTC BCH SUI NEAR ZEC ADA AAVE BNB HYPE UNI WLD".split())
LEFT_OUT = T424_STABLE | T424_WRAPPED | MEMES | ALTS | {"BTC", "ETH"}
PAIR = [K.cbd(c) for c in K.T556_COINS]
FLOOR, FLOORS, LOOK, DRAWS = 1e6, (1e5, 1e6, 5e6), 30, 200


def bars(archive, name: str) -> dict:
    """K._ohlc plus volume and the day number of each bar."""
    by = {}
    for r in archive.load(name):
        v = r["value"]
        x = [v.get(k) for k in ("open", "high", "low", "close")]
        if v.get("t") is not None and all(q is not None and q > 0 for q in x):
            by[K._dday(v["t"])] = (*map(float, x), float(v.get("volume") or 0))
    d = sorted(by)
    a = np.array([by[q] for q in d], float).reshape(-1, 5)
    return {"days": d, "ord": np.array([K._ord(q) for q in d]), **{k: a[:, i] for i, k in enumerate(("open", "high", "low", "close", "volume"))}}


def table(b: dict, stopped: bool = False) -> dict:
    """T-556's short entered at the open of every bar: net return, exit bar, reason; NaN where the hold runs past the data."""
    O, H, L, C, D = (b[k].tolist() for k in ("open", "high", "low", "close", "ord"))
    n = len(O)
    net, out, why = np.full(n, np.nan), np.full(n, -1), [""] * n
    for j in range(n):
        last, cut = D[j] + HOLD - 1, False
        if D[-1] < last:
            if not stopped:
                continue
            cut = True
        stop, tgt, k, px = O[j] * (1 + K.T556_STOP), O[j] * (1 - K.T556_TARGET), j, None
        while k < n and D[k] <= last:
            if H[k] >= stop:
                px, w = max(stop, O[k]), "stop"
                break
            if L[k] < tgt:
                px, w = tgt, "target"
                break
            k += 1
        if px is None:
            k = min(k, n) - 1
            px, w = C[k], "stopped trading" if cut else "time"
        net[j], out[j], why[j] = 1 - px / O[j] - COST - FUND * (D[k] - D[j] + 1), k, w
    return {"net": net, "exit": out, "why": why}


def cells(coins: dict) -> list:
    """[(coin, bar, one-day third, three-day third)] for every day with 120 earlier days; thirds pooled over the coins given, refitted daily."""
    by = defaultdict(list)
    for c, b in coins.items():
        for d, i, m1, m3 in K.child_features(b):
            by[d].append((c, i, m1, m3))
    s1, s3, seen, out = [], [], 0, []
    for d in sorted(by):
        if seen >= K.T556_MIN_HIST:
            c1, c3 = K.child_quantiles(s1), K.child_quantiles(s3)
            out += [(c, i, K.child_bucket(m1, c1), K.child_bucket(m3, c3)) for c, i, m1, m3 in by[d]]
        for _, _, m1, m3 in by[d]:
            bisect.insort(s1, m1)
            bisect.insort(s3, m3)
        seen += 1
    return out


def picks(b: dict, T: dict, idx) -> list:
    """Entry bars after signal bars ``idx``: the next calendar day's bar, one trade per 14 days."""
    out, free, D = [], -1, b["ord"]
    for i in sorted(idx):
        j = i + 1
        if j < len(D) and D[j] == D[i] + 1 and D[j] >= free and not np.isnan(T["net"][j]):
            out.append(j)
            free = D[j] + HOLD
    return out


def block_mean(rows: list, draws: int = 10000, width: int = 14, seed: int = 57) -> dict:
    """Mean over days of the day's mean, with whole blocks of calendar days drawn again. ``rows``: [(day number, value)]."""
    by = defaultdict(list)
    for d, x in rows:
        by[d].append(x)
    d = np.array(sorted(by))
    if len(d) < 20:
        return {"n": len(rows), "days": len(d), "mean": float(np.mean([np.mean(v) for v in by.values()])) if by else None, "low": None, "high": None, "halves": [None, None]}
    m = np.array([np.mean(by[q]) for q in d])
    g = (d - d[0]) // width
    s, n = np.bincount(g, m), np.bincount(g)
    s, n = s[n > 0], n[n > 0]
    pick = np.random.default_rng(seed).integers(len(s), size=(draws, len(s)))
    lo, hi = np.quantile(s[pick].sum(1) / n[pick].sum(1), [0.025, 0.975])
    mid = (d[0] + d[-1]) / 2
    return {"n": len(rows), "days": len(d), "mean": float(m.mean()), "low": float(lo), "high": float(hi), "halves": [float(m[d < mid].mean()), float(m[d >= mid].mean())]}


def unseen(archive) -> dict:
    """{coin: bars} of the coins T-556 and the desk have never used."""
    names = [n for n in (e.name for e in archive.entries()) if n.startswith("coinbase-daily-") and n.endswith("-USD")]
    return {c: bars(archive, n) for n in sorted(names) if (c := n[len("coinbase-daily-"):-4]) not in LEFT_OUT}


def dollar_volume(b: dict) -> np.ndarray:
    v = b["close"] * b["volume"]
    return np.array([np.median(v[i - LOOK + 1:i + 1]) if i >= LOOK - 1 else 0.0 for i in range(len(v))])


def prepared(archive) -> dict:
    U = unseen(archive)
    end = max(int(b["ord"][-1]) for b in U.values() if len(b["ord"]))
    out = {}
    for c, b in U.items():
        if len(b["ord"]) > K.T556_MIN_HIST + LOOK:
            gone = int(b["ord"][-1]) < end - 7
            out[c] = {"b": b, "gone": gone, "T": table(b, gone), "vol": dollar_volume(b), "cells": cells({c: b})}
    return out


def inside(b: dict, i: int, first: str = "2021-01-01", last: str = "2026-11-30") -> bool:
    return first <= b["days"][i] <= last


def b57_unseen_coins(archive):
    if miss := _need(archive, [PERPS]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived: the reference list of perpetuals")
    perp = {(k[1:] if k[0] == "k" else k) for k in (r["key"] for r in archive.load(PERPS))}
    U, rng, R = prepared(archive), np.random.default_rng(1175), []
    for c, u in U.items():
        b, T = u["b"], u["T"]
        month = defaultdict(list)
        for j in np.flatnonzero(~np.isnan(T["net"])):
            month[b["days"][j][:7]].append(j)
        for f in FLOORS:
            for j in picks(b, T, [i for _, i, one, three in u["cells"] if one == 2 and three == 0 and inside(b, i) and u["vol"][i] >= f]):
                rnd = float(T["net"][rng.choice(month[b["days"][j][:7]], DRAWS)].mean())
                R.append({"coin": c, "floor": f, "ord": int(b["ord"][j]), "day": b["days"][j], "net": float(T["net"][j]), "ex": float(T["net"][j]) - rnd, "why": T["why"][j],
                          "vol": float(u["vol"][j - 1]), "perp": c in perp, "gone": u["gone"]})
    J = [r for r in R if r["floor"] == FLOOR]
    f = lambda rows, k="net": block_mean([(r["ord"], r[k]) for r in rows])
    a, e = f(J), f(J, "ex")
    med = defaultdict(list)
    for r in J:
        med[r["ord"]].append(r["vol"])
    no = f([r for r in J if not r["perp"]])
    res = {"net": a, "excess": e, "no_perp": no, "with_perp": f([r for r in J if r["perp"]]), "still_trading": f([r for r in J if not r["gone"]]), "gone_since": f([r for r in J if r["gone"]]),
           "above_median_volume": f([r for r in J if r["vol"] > np.median(med[r["ord"]])]), "below_median_volume": f([r for r in J if r["vol"] < np.median(med[r["ord"]])]),
           "floors": {str(int(q)): {"net": f([r for r in R if r["floor"] == q]), "excess": f([r for r in R if r["floor"] == q], "ex")} for q in FLOORS},
           "years": {y: f([r for r in J if r["day"][:4] == y]) for y in sorted({r["day"][:4] for r in J})}, "coins": len({r["coin"] for r in J}), "coins_looked_at": len(U),
           "exits": {w: sum(r["why"] == w for r in J) for w in sorted({r["why"] for r in J})}, "per_trade_mean": float(np.mean([r["net"] for r in J]))}
    n = len(J)
    ok = a["low"] > 0 and e["low"] > 0 and min(a["halves"]) > 0 and (no["mean"] or 0) > 0
    v = "inconclusive" if n < 600 else "supported" if ok else "not_supported" if a["mean"] <= 0 or e["mean"] <= 0 else "inconclusive"
    return _out(res, n, v, f"T-556's rule on {res['coins']} coins it never saw: {100 * a['mean']:+.2f}% an entry day after costs ({100 * a['low']:+.2f} to {100 * a['high']:+.2f}; {n} trades, {a['days']} days), "
                f"halves {100 * a['halves'][0]:+.2f}% and {100 * a['halves'][1]:+.2f}%; against random shorts of the same coin and month {100 * e['mean']:+.2f} points ({100 * e['low']:+.2f} to {100 * e['high']:+.2f}); "
                f"coins with no offshore perpetual {100 * (no['mean'] or 0):+.2f}% ({no['n']} trades)")


def frozen(archive) -> tuple:
    """T-556's own trades at the new cost: (coins, trades)."""
    coins = {c: bars(archive, K.cbd(c)) for c in K.T556_COINS}
    return coins, K.short_trades(coins, K.child_signals(coins), cost=COST)


def boot(x, days: list, two: bool = False, n: int = None) -> dict:
    lab = [f"{d[:4]}-{(int(d[5:7]) - 1) // 2 if two else d[5:7]}" for d in days]
    r = K._boot(x, lab, n)
    return {"mean": float(np.mean(x)), "low": r["ci"][0], "high": r["ci"][1], "n": len(x)}


def b57_bitcoin_hedge(archive):
    if miss := _need(archive, [*PAIR, K.cbd("BTC-USD")]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived")
    _, tr = frozen(archive)
    B = bars(archive, K.cbd("BTC-USD"))
    at = {d: i for i, d in enumerate(B["days"])}
    day = [t["entry_day"] for t in tr]
    def leg(edge: str):
        return np.array([B[edge if t["why"] != "time" else "close"][at[t["exit_day"]]] / B["open"][at[t["entry_day"]]] - 1 for t in tr])
    x, res = np.array([t["net"] for t in tr]), {"trades": len(tr)}
    for name, b in (("exit_at_close", leg("close")), ("exit_at_open", leg("open"))):
        p = {h: x + h * (b - 0.0022) for h in (0.5, 1.0)}
        s = np.polyfit(b, x, 1)
        res[name] = {"half": boot(p[0.5], day), "half_two_months": boot(p[0.5], day, True), "full": boot(p[1.0], day), "by_coin": {c: float(p[0.5][[t["coin"] == c for t in tr]].mean()) for c in K.T556_COINS},
                     "slope_on_bitcoin": float(s[0]), "intercept": float(s[1]), "bitcoin_mean": float(b.mean()), "bitcoin_part_of_short": float(s[0] * b.mean())}
    res["unhedged"] = boot(x, day)
    r = [res["exit_at_close"], res["exit_at_open"]]
    n = len(tr)
    ok = all(q["half"]["low"] > 0 and min(q["by_coin"].values()) > 0 for q in r)
    wide = all(q["half_two_months"]["low"] > 0 for q in r)
    v = "inconclusive" if n < 100 else "supported" if ok and wide else "not_supported" if min(q["half"]["mean"] for q in r) <= 0 else "inconclusive"
    c = r[0]
    return _out(res, n, v, f"DOGE and SHIB shorts with half as much bitcoin bought: {100 * c['half']['mean']:+.2f}% a pair ({100 * c['half']['low']:+.2f} to {100 * c['half']['high']:+.2f}), with bitcoin sold at the exit day's open "
                f"{100 * r[1]['half']['mean']:+.2f}% (low end {100 * r[1]['half']['low']:+.2f}); two-month clusters low end {100 * c['half_two_months']['low']:+.2f}; unhedged {100 * res['unhedged']['mean']:+.2f}%; "
                f"slope on bitcoin {c['slope_on_bitcoin']:+.2f}, intercept {100 * c['intercept']:+.2f}%; {n} trades")


def month_diff(A: list, B: list, draws: int = 10000, seed: int = 1177) -> dict:
    """Mean of A less mean of B, whole calendar months drawn again. Rows are (month, value)."""
    M = sorted({m for m, _ in A + B})
    at = {m: i for i, m in enumerate(M)}
    S = [(np.bincount([at[m] for m, _ in R], [x for _, x in R], len(M)), np.bincount([at[m] for m, _ in R], minlength=len(M))) for R in (A, B)]
    k = np.random.default_rng(seed).integers(len(M), size=(draws, len(M)))
    with np.errstate(invalid="ignore", divide="ignore"):
        d = S[0][0][k].sum(1) / S[0][1][k].sum(1) - S[1][0][k].sum(1) / S[1][1][k].sum(1)
    lo, hi = np.nanquantile(d, [0.025, 0.975])
    return {"diff": float(np.mean([x for _, x in A]) - np.mean([x for _, x in B])), "low": float(lo), "high": float(hi), "a": float(np.mean([x for _, x in A])), "b": float(np.mean([x for _, x in B])), "n_a": len(A), "n_b": len(B)}


def shifted(coins: dict, T: dict, sig: dict, draws: int, seed: int) -> np.ndarray:
    """Mean and t of the trades when every signal date moves by one common offset, wrapped inside each coin's scoreable bars."""
    rng, out = np.random.default_rng(seed), []
    size = {c: int(np.flatnonzero(~np.isnan(T[c]["net"]))[-1]) for c in coins}
    for off in rng.integers(60, 1501, draws):
        x = np.concatenate([T[c]["net"][picks(coins[c], T[c], (np.asarray(sig[c]) + off) % size[c])] for c in coins if len(sig[c])])
        out.append((x.mean(), x.mean() / x.std(ddof=1) * len(x) ** 0.5))
    return np.array(out)


def b57_bounce_needed(archive):
    if miss := _need(archive, PAIR):
        return _out({"missing": miss}, 0, "inconclusive", "not archived")
    coins = {c: bars(archive, K.cbd(c)) for c in K.T556_COINS}
    T = {c: table(b) for c, b in coins.items()}
    X = [q for q in cells(coins) if inside(coins[q[0]], q[1], K.T556_FIRST_SIGNAL, K.T556_LAST_SIGNAL)]
    sig = lambda f: {c: [i for k, i, one, three in X if k == c and f(one, three)] for c in coins}
    def rows(s):
        return [(coins[c]["days"][j][:7], float(T[c]["net"][j])) for c in coins for j in picks(coins[c], T[c], s[c])]
    sa, sb = sig(lambda o, t: t == 0 and o == 2), sig(lambda o, t: t == 0 and o != 2)
    A, B = rows(sa), rows(sb)
    d = month_diff(A, B)
    null = shifted(coins, T, sa, 10000, 1177)[:, 0]
    q95 = float(np.quantile(null, 0.95))
    nine = {f"{o}{t}": sig(lambda a, b, o=o, t=t: a == o and b == t) for o in range(3) for t in range(3)}
    tt = {}
    for k, s in nine.items():
        x = np.array([v for _, v in rows(s)])
        tt[k] = {"n": len(x), "mean": float(x.mean()), "t": float(x.mean() / x.std(ddof=1) * len(x) ** 0.5)}
    best = np.max([shifted(coins, T, s, 1000, 9)[:, 1] for s in nine.values()], axis=0)
    qd, quarter = [], lambda m: f"{m[:4]}{(int(m[5:7]) - 1) // 3}"
    for q in sorted({quarter(m) for m, _ in A} & {quarter(m) for m, _ in B}):
        qd.append(np.mean([x for m, x in A if quarter(m) == q]) - np.mean([x for m, x in B if quarter(m) == q]))
    UA, UB = [], []
    for u in prepared(archive).values():
        for f, dst in ((lambda o, t: t == 0 and o == 2, UA), (lambda o, t: t == 0 and o != 2, UB)):
            dst += [(u["b"]["days"][j][:7], float(u["T"]["net"][j])) for j in picks(u["b"], u["T"], [i for _, i, o, t in u["cells"] if f(o, t) and inside(u["b"], i) and u["vol"][i] >= FLOOR])]
    res = {"contrast": d, "shifted_dates": {"mean": float(null.mean()), "q95": q95, "p": float((null >= d["a"]).mean())}, "inside_quarters": {"n": len(qd), "mean": float(np.mean(qd))},
           "nine_cells (one-day third, three-day third)": tt, "best_of_nine": {"t": max(v["t"] for v in tt.values()), "p": float((best >= max(v["t"] for v in tt.values())).mean())}, "unseen_coins": month_diff(UA, UB)}
    ok = d["low"] > 0 and d["a"] > q95
    v = "inconclusive" if d["n_a"] < 100 else "supported" if ok else "not_supported" if d["diff"] <= 0 else "inconclusive"
    u = res["unseen_coins"]
    return _out(res, d["n_a"], v, f"after a three-day fall with a bounce the DOGE and SHIB shorts made {100 * d['a']:+.2f}% ({d['n_a']}), without a bounce {100 * d['b']:+.2f}% ({d['n_b']}): difference {100 * d['diff']:+.2f} points "
                f"({100 * d['low']:+.2f} to {100 * d['high']:+.2f}); moved dates {100 * res['shifted_dates']['mean']:+.2f}% on average, 95th percentile {100 * q95:+.2f}%; on the unseen coins {100 * u['a']:+.2f}% against {100 * u['b']:+.2f}%, "
                f"difference {100 * u['diff']:+.2f} ({100 * u['low']:+.2f} to {100 * u['high']:+.2f})")


def walk(coins: dict, trades: list, read) -> list:
    """T-556's trades filled from minutes. ``read(product, day)`` gives [(second, open, high, low, close)]."""
    out = []
    for t in trades:
        b = coins[t["coin"]]
        j = bisect.bisect_left(b["days"], t["entry_day"])
        e, last = t["entry"], int(b["ord"][j]) + HOLD - 1
        stop, tgt = e * (1 + K.T556_STOP), e * (1 - K.T556_TARGET)
        px, touched, hit, k, both = None, False, False, j, False
        while k < len(b["days"]) and b["ord"][k] <= last and px is None:
            if hit or b["high"][k] >= stop or b["low"][k] <= tgt:
                both |= bool(b["high"][k] >= stop and b["low"][k] <= tgt)
                for _, _, h, lo, _ in read(t["coin"], b["days"][k]):
                    if hit:
                        px, why = max(h, stop), "stop"
                        break
                    if h >= stop:
                        hit, high = True, h
                    elif touched and lo <= tgt * 0.9995:
                        px, why = tgt, "target"
                        break
                    elif lo <= tgt:
                        touched = True
            k += 1
        k -= 1
        if px is None:
            px, why = (max(high, stop), "stop") if hit else (b["close"][k], "time")
        out.append({"coin": t["coin"], "day": t["entry_day"], "why": why, "was": t["why"], "both": both, "gross": 1 - px / e, "net": 1 - px / e - COST - FUND * (int(b["ord"][k]) - int(b["ord"][j]) + 1), "old": t["net"]})
    return out


def b57_real_costs(archive):
    if miss := _need(archive, [*PAIR, MINUTES]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived")
    M = defaultdict(list)
    for r in archive.load(MINUTES):
        M[r["key"], r["value"]["day"]].append((r["value"]["t"], *r["value"]["ohlc"]))
    W = walk(*frozen(archive), lambda p, d: sorted(M[p, d]))
    x, day = np.array([w["net"] for w in W]), [w["day"] for w in W]
    a = boot(x, day, n=100000)
    slip = np.array([-w["gross"] - K.T556_STOP for w in W if w["why"] == "stop"])
    res = {"full_cost": a, "two_month_clusters": boot(x, day, True), "daily_bar_fills_same_cost": float(np.mean([w["old"] for w in W])), "stops": len(slip), "stop_slip_mean": float(slip.mean()), "stop_slip_worst": float(slip.max()),
           "exits": {w: sum(q["why"] == w for q in W) for w in ("stop", "target", "time")}, "changed_exits": sum(q["why"] != q["was"] for q in W), "days_with_both_touched": sum(q["both"] for q in W),
           "round_trip_cost_where_mean_is_zero": a["mean"] + COST, "round_trip_cost_where_low_end_is_zero": a["low"] + COST, "by_coin": {c: float(np.mean([w["net"] for w in W if w["coin"] == c])) for c in K.T556_COINS}}
    n = len(W)
    v = "inconclusive" if n < 100 else "supported" if a["low"] > 0 else "not_supported"
    return _out(res, n, v, f"T-556's trades with stops and targets filled from minutes and 30 bp a round trip: {100 * a['mean']:+.2f}% a trade ({100 * a['low']:+.2f} to {100 * a['high']:+.2f}, {n} trades); stops filled {100 * slip.mean():.2f} points past "
                f"the level on average, {100 * slip.max():.1f} at worst ({len(slip)} stops); the low end reaches zero at {1e4 * res['round_trip_cost_where_low_end_is_zero']:.0f} bp a round trip, the mean at {1e4 * res['round_trip_cost_where_mean_is_zero']:.0f}")


def b57_dogecoin_early(archive):
    if miss := _need(archive, ["daily-history-DOGE-USD", PAIR[0]]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived")
    Y, C = bars(archive, "daily-history-DOGE-USD"), bars(archive, PAIR[0])
    cut = lambda b, d: {k: v[bisect.bisect_left(b["days"], d):] for k, v in b.items()}
    run = lambda b, last: K.short_trades({"DOGE-USD": b}, K.child_signals({"DOGE-USD": b}), first="2017", last=last, cost=COST)
    yy, cc = ([t["net"] for t in run(b, K.T556_LAST_SIGNAL)] for b in (cut(Y, C["days"][0]), C))
    gap = float(np.mean(yy) - np.mean(cc))
    res = {"check": {"yahoo": float(np.mean(yy)), "coinbase": float(np.mean(cc)), "n": [len(yy), len(cc)], "gap": gap}}
    if abs(gap) > 0.005:
        return _out(res, 0, "inconclusive", f"stopped at the registered check: from 2021-06 the rule gives {100 * np.mean(yy):+.2f}% on Yahoo's dogecoin bars and {100 * np.mean(cc):+.2f}% on Coinbase's, more than half a point apart, so the early years were not scored")
    E = run(Y, "2021-05-30")
    c = clustered([t["net"] for t in E], [t["entry_day"][:7] for t in E])
    at = {d: i for i, d in enumerate(Y["days"])}
    worst = [float(Y["high"][at[t["entry_day"]]:at[t["exit_day"]] + 1].max() / t["entry"] - 1) for t in E]
    late = [t["net"] for t in E if t["entry_day"] >= "2021-01"]
    res |= {"early": c, "before_2021": float(np.mean([t["net"] for t in E if t["entry_day"] < "2021"])), "2021_jan_to_may": {"n": len(late), "mean": float(np.mean(late)) if late else None},
            "trades": [{"entry": t["entry_day"], "exit": t["exit_day"], "why": t["why"], "net": t["net"], "worst_rise": w} for t, w in zip(E, worst)]}
    v = "not_supported" if c["mean"] <= 0 else "supported" if c["n"] >= 25 and c["t"] >= 1.645 else "inconclusive"
    return _out(res, c["n"], v, f"dogecoin before June 2021, own thirds: {100 * c['mean']:+.2f}% a trade after costs (t {c['t']:.1f}, {c['n']} trades); before 2021 {100 * res['before_2021']:+.2f}%; largest rise against a short before its exit {100 * max(worst):.0f}%")


def auction_flags(D: list, A: list) -> dict:
    """Session flags around the auction days: before (1 to 5), after (1 to 5), the day itself."""
    f = {k: np.zeros(len(D)) for k in ("before", "after", "day")}
    at = {d: i for i, d in enumerate(D)}
    for q in (at[d] for d in A if d in at):
        f["day"][q] = 1
        f["before"][max(q - 5, 0):q] = 1
        f["after"][q + 1:q + 6] = 1
    return f


def gaps(D: list, x: np.ndarray, f: dict, me: np.ndarray, draws: int = 10000, seed: int = 1171) -> dict:
    """G_raw, G_adj and D in basis points with a bootstrap over calendar months."""
    months = sorted({d[:7] for d in D})
    at = np.array([months.index(d[:7]) for d in D])
    one = np.ones(len(D))
    pick = np.random.default_rng(seed).integers(len(months), size=(draws, len(months)))
    def fit(cols):
        X = np.column_stack(cols)
        XX, Xy = np.zeros((len(months), X.shape[1], X.shape[1])), np.zeros((len(months), X.shape[1]))
        np.add.at(XX, at, X[:, :, None] * X[:, None, :])
        np.add.at(Xy, at, X * x[:, None])
        g = lambda a, b: 5e4 * (lambda c: c[..., 2] - c[..., 1])(np.linalg.solve(a, b[..., None])[..., 0])
        w = np.apply_along_axis(np.bincount, 1, pick, minlength=len(months))
        return float(g(XX.sum(0), Xy.sum(0))), g(np.einsum("dm,mij->dij", w, XX), np.einsum("dm,mi->di", w, Xy))
    raw, br = fit([one, f["before"], f["after"], f["day"]])
    adj, ba = fit([one, f["before"], f["after"], f["day"], me.astype(float)])
    d = ba - 0.5 * br
    return {"raw": raw, "raw_p": float((br <= 0).mean()), "adj": adj, "adj_low": float(np.quantile(ba, 0.025)), "adj_high": float(np.quantile(ba, 0.975)), "D": adj - 0.5 * raw, "p_below": float((d >= 0).mean()), "p_above": float((d <= 0).mean()), "D_se": float(d.std())}


def b57_month_end_or_auction(archive):
    need = ["treasury-auctions", "fred-DGS5"]
    if miss := _need(archive, need):
        return _out({"missing": miss}, 0, "inconclusive", "not archived")
    y = {r["value"]["day"]: float(r["value"]["value"]) for r in archive.load("fred-DGS5") if r["value"]["value"] is not None}
    A = sorted({v["auction_date"] for r in archive.load("treasury-auctions") if r["kind"] == "auction-announcement" for v in (r["value"],) if v["original_security_term"] == "5-Year"
                and v["inflation_index_security"] != "Yes" and v["floating_rate"] != "Yes" and v.get("auction_date")})
    days = sorted(y)
    def run(lo, hi, k=3, skip=False):
        D, x = synth_returns(days, [y[d] for d in days], lo, hi, 5)
        a = [d for d in A if lo <= d <= hi and d in set(D)]
        f, me = auction_flags(D, a), last_n_flags(D, k)
        if skip:
            keep = np.array([not (f["day"][i] or (i and f["day"][i - 1])) for i in range(len(D))])
            D, x, me, f = [d for d, q in zip(D, keep) if q], x[keep], me[keep], {q: v[keep] for q, v in f.items()}
            f["day"] = np.zeros(len(D))
            f["day"][0] = 1e-9
        return {**gaps(D, x, f, me), "auctions": len(a), "month_end_auctions": sum(bool(m) for d, m in zip(D, me) if d in set(a))}
    a = run("1991-01-01", "2010-05-31")
    res = {"judged": a, "two_session_month_end": run("1991-01-01", "2010-05-31", 2), "one_session_month_end": run("1991-01-01", "2010-05-31", 1), "published_replication_2010_06_on": run("2010-06-01", "2026-10-14")}
    n = a["auctions"]
    v = "inconclusive" if n < 190 or a["raw"] <= 0 or a["raw_p"] >= 0.05 else "supported" if a["p_below"] < 0.05 else "not_supported" if a["p_above"] < 0.05 else "inconclusive"
    return _out(res, n, v, f"5-year notes around their auctions, 1991 to 2010-05 ({n} auctions): after less before {a['raw']:+.1f} bp (p {a['raw_p']:.3f}); with the last three sessions of the month taken out {a['adj']:+.1f} bp "
                f"({a['adj_low']:+.1f} to {a['adj_high']:+.1f}); D {a['D']:+.1f} bp, se {a['D_se']:.1f}, p {a['p_below']:.3f} below zero and {a['p_above']:.3f} above")


HARNESSES = {"b57_unseen_coins": b57_unseen_coins, "b57_bitcoin_hedge": b57_bitcoin_hedge, "b57_bounce_needed": b57_bounce_needed, "b57_real_costs": b57_real_costs, "b57_dogecoin_early": b57_dogecoin_early,
             "b57_month_end_or_auction": b57_month_end_or_auction}
THEORY_MAP = {"T-1175": "b57_unseen_coins", "T-1176": "b57_bitcoin_hedge", "T-1177": "b57_bounce_needed", "T-1178": "b57_real_costs", "T-1180": "b57_dogecoin_early", "T-1171": "b57_month_end_or_auction"}
BUNDLES = {"b57_unseen_coins": [PERPS], "b57_bitcoin_hedge": [*PAIR, K.cbd("BTC-USD")], "b57_bounce_needed": PAIR, "b57_real_costs": [*PAIR, MINUTES], "b57_dogecoin_early": ["daily-history-DOGE-USD", PAIR[0]],
           "b57_month_end_or_auction": ["treasury-auctions", "fred-DGS5"]}
