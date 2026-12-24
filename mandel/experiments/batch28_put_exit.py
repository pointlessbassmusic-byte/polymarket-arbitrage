"""
Batch 28, 2026-12-24: two pre-registered tests of the 2026-12-23 discovery sweep on when to leave a short put position.

  * T-1016  Is Cboe's put-write premium larger in the last 10 trading days before the monthly roll?
  * T-1017  SPY 5%/10% put spread: closing at 12 to 17 days against holding. Step 1 measures how exactly the archived
            quotes price that close and stops the test, before any profit is computed, when they are too coarse.

Both work on dates known in advance and on quotes of the day they trade.
"""

from __future__ import annotations

import datetime as dt
from bisect import bisect_left, bisect_right
from collections import defaultdict

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

SPX, BILL = "daily-history--GSPC", "fred-DTB3"
INDEXES = ("PUT", "PUTY", "CNDR", "BFLY")
CHAIN, SPY = "dolt-chain-SPY", "daily-history-SPY"
MIN_CYCLES, MIN_ENTRIES, MAX_GAP = 130, 300, 0.03


# ---------------------------------------------------------------------------------------------------- T-1016
def roll_days(days: list) -> list:
    """The third Friday of each month, or the last session before it when that day is not a session."""
    have, out = set(days), []
    for ym in sorted({d[:7] for d in days}):
        first = dt.date.fromisoformat(ym + "-01")
        d = first + dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
        for back in range(5):
            s = (d - dt.timedelta(days=back)).isoformat()
            if s in have:
                out.append(s)
                break
    return out


def cycle_rows(index: dict, spx: dict, bill: dict, start: str, end: str) -> list:
    """One dict per day between two rolls: cycle, days to the next roll (0 on the roll day), excess returns of the index and the S&P 500."""
    days = sorted(set(index) & set(spx))
    rolls, bd = roll_days(days), sorted(bill)
    pos, out = {d: i for i, d in enumerate(days)}, []
    for c, (a, b) in enumerate(zip(rolls, rolls[1:])):
        for i in range(pos[a] + 1, pos[b] + 1):
            p, d = days[i - 1], days[i]
            gap = (dt.date.fromisoformat(d) - dt.date.fromisoformat(p)).days
            if d < start or d > end or gap > 5:
                continue
            rf = bill[bd[bisect_right(bd, p) - 1]] / 100 * gap / 360
            out.append({"cycle": c, "to_roll": pos[b] - i, "y": index[d] / index[p] - 1 - rf, "m": spx[d] / spx[p] - 1 - rf})
    return out


def _resid(y: np.ndarray, m: np.ndarray, square: bool) -> float:
    X = np.column_stack([np.ones_like(m), m, m * m])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    return float((y - b[1] * m - (b[2] * m * m if square else 0)).mean())


def late_minus_early(rows: list, with_roll: bool = False, square: bool = False) -> float:
    y, m, k = (np.array([r[x] for r in rows]) for x in ("y", "m", "to_roll"))
    late, early = (k <= 10) & (k >= (0 if with_roll else 1)), k > 10
    return _resid(y[late], m[late], square) - _resid(y[early], m[early], square)


def block_p(rows: list, draws: int = 5000, block: int = 6, seed: int = 1016) -> tuple:
    """(one-sided p, bootstrap standard error): whole cycles are drawn in circular blocks of six and the betas are fitted again."""
    by = defaultdict(list)
    for r in rows:
        by[r["cycle"]].append(r)
    cyc = [by[c] for c in sorted(by)]
    arr = [np.array([[r["y"], r["m"], r["to_roll"]] for r in c]) for c in cyc]
    real, rng, n, got = late_minus_early(rows), np.random.default_rng(seed), len(arr), []
    for _ in range(draws):
        i = (rng.integers(0, n, n // block + 1)[:, None] + np.arange(block)).ravel()[:n] % n
        z = np.concatenate([arr[j] for j in i])
        la, ea = (z[:, 2] <= 10) & (z[:, 2] >= 1), z[:, 2] > 10
        got.append(_resid(z[la, 0], z[la, 1], False) - _resid(z[ea, 0], z[ea, 1], False))
    got = np.array(got)
    return float((np.sum(got - real >= real) + 1) / (draws + 1)), float(got.std(ddof=1))


def b28_premium_by_days_to_roll(archive):
    names = [f"cboe-{s}-history" for s in INDEXES]
    miss = _need(archive, [*names, SPX, BILL])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    spx = {r["observed_at"][:10]: r["value"]["close"] for r in archive.load(SPX) if r["value"]["close"]}
    bill = {r["value"]["day"]: r["value"]["value"] for r in archive.load(BILL) if r["value"]["value"] is not None}
    idx = {s: {r["value"]["day"]: r["value"]["close"] for r in archive.load(n)} for s, n in zip(INDEXES, names)}
    res = {}
    for s in INDEXES:
        rows = cycle_rows(idx[s], spx, bill, "2015-09-01", "2026-12-31")
        res[s] = {"cycles": len({r["cycle"] for r in rows}), "days": len(rows), "bp": 1e4 * late_minus_early(rows), "bp_with_roll": 1e4 * late_minus_early(rows, True), "bp_square": 1e4 * late_minus_early(rows, square=True)}
    rows = cycle_rows(idx["PUT"], spx, bill, "2015-09-01", "2026-12-31")
    p, se = block_p(rows)
    old = cycle_rows(idx["PUT"], spx, bill, "2007-06-21", "2015-08-31")
    calm = [r for lo, hi in (("2015-09-01", "2019-12-31"), ("2021-01-01", "2026-12-31")) for r in cycle_rows(idx["PUT"], spx, bill, lo, hi)]
    res.update(p_one=p, se_bp=1e4 * se, PUT_2007_2015_bp=1e4 * late_minus_early(old), PUT_without_2020_bp=1e4 * late_minus_early(calm))
    a = res["PUT"]
    same = sum(res[s]["bp"] > 0 for s in INDEXES[1:])
    ok = a["bp"] > 0 and p < 0.05 and a["bp_with_roll"] > 0 and same >= 2
    return _out(res, a["cycles"], "inconclusive" if a["cycles"] < MIN_CYCLES else "supported" if ok else "not_supported",
                f"PUT, {a['cycles']} monthly cycles since September 2015: the last ten days before the roll less the earlier days {a['bp']:+.2f} bp a day after beta (standard error {1e4 * se:.2f}, one-sided p {p:.3f}); "
                f"with the roll day {a['bp_with_roll']:+.2f}, with the squared term {a['bp_square']:+.2f}, 2007-2015 {res['PUT_2007_2015_bp']:+.2f}, without 2020 {res['PUT_without_2020_bp']:+.2f}; "
                + ", ".join(f"{s} {res[s]['bp']:+.2f}" for s in INDEXES[1:]) + ". A gap under about 2.2 bp a day could not be seen here, so a null is weak evidence")


# ---------------------------------------------------------------------------------------------------- T-1017
def put_chain(rows) -> dict:
    """{quote day: {expiry: {strike: (bid, ask)}}} of the puts with a valid two-sided quote that is not marked stale."""
    out = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        v = r["value"]
        if v["type"] == "put" and not v.get("stale") and v.get("bid") and v.get("ask") is not None and v["ask"] > v["bid"]:
            out[dt.date.fromisoformat(v["quote_date"])][dt.date.fromisoformat(v["expiry"])][v["strike"]] = (v["bid"], v["ask"])
    return out


def entries(chain: dict, close: dict, last_expiry: dt.date, all_days: list) -> list:
    """The Guide's test 6.1 list: the first quote day of each week, the expiry nearest 30 days inside 21 to 45, strikes nearest 95% and 90% of spot."""
    week, days, out = {}, sorted(close), []
    for q in all_days:
        week.setdefault(q.isocalendar()[:2], q)
    for q in sorted(week.values()):
        ex = [e for e in sorted(chain.get(q, ())) if 21 <= (e - q).days <= 45 and e <= last_expiry]
        if q not in close or not ex:
            continue
        e = min(ex, key=lambda z: abs((z - q).days - 30))
        c, s = chain[q][e], close[q]
        if len(c) < 2:
            continue
        a, b = (min(c, key=lambda k: abs(k - s * w)) for w in (0.95, 0.90))
        i = bisect_right(days, e) - 1
        credit = c[a][0] - c[b][1]
        if a <= b or (e - days[i]).days > 4 or not 0 < credit < a - b:
            continue
        out.append({"q": q, "e": e, "short": a, "long": b, "credit": credit, "max_loss": a - b - credit, "settle": close[days[i]]})
    return out


def limits(quotes: dict, k: float, side: int):
    """(lower, upper) limit of the bid (side 0) or ask (side 1) at strike k from its neighbours, because put prices are convex and
    rise with the strike. The two are equal for a listed strike. None when k has no neighbour on one side."""
    if k in quotes:
        return quotes[k][side], quotes[k][side]
    ks = sorted(quotes)
    i = bisect_left(ks, k)
    if i == 0 or i == len(ks):
        return None
    f = lambda j: quotes[ks[j]][side]
    line = lambda j, h: f(j) + (f(h) - f(j)) * (k - ks[j]) / (ks[h] - ks[j])
    up = line(i - 1, i)
    low = [f(i - 1)] + ([line(i - 2, i - 1)] if i >= 2 else []) + ([line(i, i + 1)] if i + 1 < len(ks) else [])
    return min(max(low), up), up


def convex_breaks(quotes: dict, tick: float = 0.01) -> int:
    """Listed strikes whose mid lies above the line between its neighbours by more than one tick."""
    ks = sorted(quotes)
    mid = [sum(quotes[k]) / 2 for k in ks]
    return sum(mid[i] - (mid[i - 1] + (mid[i + 1] - mid[i - 1]) * (ks[i] - ks[i - 1]) / (ks[i + 1] - ks[i - 1])) > tick for i in range(1, len(ks) - 1))


def closing_band(chain: dict, days: list, x: dict):
    """The close on the first quote day 12 to 17 days before expiry: its day, worst and best cost. None when a strike is not bracketed."""
    for q in days:
        if x["q"] < q and 12 <= (x["e"] - q).days <= 17 and x["e"] in chain[q]:
            c = chain[q][x["e"]]
            ask, bid = limits(c, x["short"], 1), limits(c, x["long"], 0)
            if not ask or not bid:
                return None
            return {"day": q, "worst": ask[1] - bid[0], "best": ask[0] - bid[1], "exact": x["short"] in c and x["long"] in c, "breaks": convex_breaks(c), "short_quote": tuple(sum(limits(c, x["short"], s)) / 2 for s in (0, 1))}
    return None


def cluster_mean(v: np.ndarray, g: list) -> tuple:
    sums = defaultdict(float)
    for a, b in zip(v - v.mean(), g):
        sums[b] += a
    n = len(sums)
    return float(v.mean()), float(np.sqrt(n / (n - 1) * sum(s * s for s in sums.values())) / len(v)), n


def _tail(v: np.ndarray) -> float:
    return float(np.sort(v)[:max(1, round(0.05 * len(v)))].mean())


def b28_put_spread_two_week_exit(archive):
    miss = _need(archive, [CHAIN, SPY, BILL])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    raw = list(archive.load(CHAIN))
    chain = put_chain(raw)
    all_days = sorted({dt.date.fromisoformat(r["value"]["quote_date"]) for r in raw if r["value"]["type"] == "put" and not r["value"].get("stale")})
    close = {dt.date.fromisoformat(r["observed_at"][:10]): r["value"]["close"] for r in archive.load(SPY)}
    ent = entries(chain, close, dt.date(2026, 11, 30), all_days)
    days = sorted(chain)
    for x in ent:
        x["exit"] = closing_band(chain, days, x)
    got = [x for x in ent if x["exit"]]
    gap = np.array([(x["exit"]["worst"] - x["exit"]["best"]) / x["max_loss"] for x in got])
    res = {"entries": len(ent), "bracketed": len(got), "both_strikes_listed": sum(x["exit"]["exact"] for x in got), "convexity_broken_days": sum(x["exit"]["breaks"] > 0 for x in got),
           "gap_median": float(np.median(gap)) if len(gap) else None, "gap_p25_p75": [float(z) for z in np.percentile(gap, [25, 75])] if len(gap) else None}
    head = (f"{len(ent)} weekly entries, {len(got)} with both strikes bracketed on the first quote day 12 to 17 days before expiry ({res['both_strikes_listed']} with both listed exactly); "
            f"the worst and best closing prices differ by {100 * (res['gap_median'] or 0):.1f}% of maximum loss at the median")
    if len(got) < MIN_ENTRIES or res["gap_median"] > MAX_GAP:
        return _out(res, len(got), "inconclusive", head + f", against the registered limit of {100 * MAX_GAP:.0f}%. Stopped at step 1; no profit was computed")
    clusters = [(x["e"].year, x["e"].month) for x in ent]
    hold = np.array([(x["credit"] - max(x["short"] - x["settle"], 0) + max(x["long"] - x["settle"], 0)) / x["max_loss"] for x in ent])
    ok = []
    for case in ("worst", "best"):
        early = np.array([(x["credit"] - x["exit"][case]) / x["max_loss"] if x["exit"] else h for x, h in zip(ent, hold)])
        m, se, g = cluster_mean(early - hold, clusters)
        cut = 1 - _tail(early) / _tail(hold)
        res[case] = {"diff": m, "se": se, "clusters": g, "close_mean": float(early.mean()), "hold_mean": float(hold.mean()), "tail_cut": cut}
        ok.append(m + 1.96 * se < 0 and cut >= 0.30)
    # Reported only, none of it gates: clean quote days, the split by whether the short strike was breached, early exercise.
    bill = {dt.date.fromisoformat(r["value"]["day"]): r["value"]["value"] for r in archive.load(BILL) if r["value"]["value"] is not None}
    bd = sorted(bill)
    worst = np.array([(x["credit"] - x["exit"]["worst"]) / x["max_loss"] - h if x["exit"] else 0.0 for x, h in zip(ent, hold)])
    spot = [close.get(x["exit"]["day"]) if x["exit"] else None for x in ent]
    pick = {"clean_quote_days": [bool(x["exit"]) and not x["exit"]["breaks"] for x in ent], "above_short_strike": [s is not None and s >= x["short"] for s, x in zip(spot, ent)],
            "below_short_strike": [s is not None and s < x["short"] for s, x in zip(spot, ent)], "2019_2022": [x["e"].year < 2023 for x in ent], "2023_2026": [x["e"].year >= 2023 for x in ent]}
    for k, mask in pick.items():
        mask = np.array(mask)
        if mask.sum() > 5:
            m, se, _ = cluster_mean(worst[mask], [c for c, u in zip(clusters, mask) if u])
            res[k] = {"n": int(mask.sum()), "worst_case_diff": m, "se": se}
    early = 0
    for x, s in zip(ent, spot):
        if s is not None:
            t = (x["e"] - x["exit"]["day"]).days / 365
            carry = x["short"] * (1 - np.exp(-bill[bd[bisect_right(bd, x["exit"]["day"]) - 1]] / 100 * t))
            early += s < x["short"] and sum(x["exit"]["short_quote"]) / 2 - (x["short"] - s) < carry
    res["early_exercise_worth_it"] = early / len(got)
    res["gap_mean"], res["gap_max"] = float(gap.mean()), float(gap.max())
    return _out(res, len(ent), "supported" if all(ok) else "inconclusive" if any(ok) else "not_supported",
                head + "; " + "; ".join(f"{c} case: closing less holding {100 * res[c]['diff']:+.1f}% of maximum loss (se {100 * res[c]['se']:.1f}), worst 5% of trades {100 * res[c]['tail_cut']:+.0f}% smaller" for c in ("worst", "best")))


HARNESSES = {"b28_premium_by_days_to_roll": b28_premium_by_days_to_roll, "b28_put_spread_two_week_exit": b28_put_spread_two_week_exit}
THEORY_MAP = {"T-1016": "b28_premium_by_days_to_roll", "T-1017": "b28_put_spread_two_week_exit"}
BUNDLES = {"b28_premium_by_days_to_roll": [*(f"cboe-{s}-history" for s in INDEXES), SPX, BILL], "b28_put_spread_two_week_exit": [CHAIN, SPY, BILL]}
