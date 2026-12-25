"""Batch 34, 2026-12-25: where in the night the overnight return sits (T-1060 QQQ and IWM, T-1061 gold and silver), what
the overnight venue quotes (T-1063, an early table), closing quotes on early-close days (T-1024), bitcoin's variance on
NYSE holidays (T-1027) and five-minute runs at quarter-hour starts (T-1055). Every choice below was written before any
mean was computed; no trade is claimed by any of them."""

from __future__ import annotations

import math
from collections import Counter
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np

from mandel.data.alpaca_quotes import early_close_days
from mandel.experiments.batch16_discovery import _need, _nw_t
from mandel.experiments.batch30_updown5 import boundary_values, streak_calls
from mandel.experiments.batch32_updown_horizons import NEED as STREAK_NEED, Y26, _samples
from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch6c_cal import _daily, mean_ci, pre_holiday_sessions, scheduled_holidays

ET = ZoneInfo("America/New_York")
MARKS, QUOTES, BOATS = "night-marks-2018-2026", "alpaca-quote-rows", "night-boats-2026-12-25"
CAP, AGE = 25.0, 120.0
LEGS = ("L1", "L2", "L3", "L4", "L5")                 # close-19:55, 19:55-04:15 (dark), 04:15-08:00, 08:00-09:25, 09:25-09:31
FEE = {"GLD": 40.0, "SLV": 50.0}                      # sponsor fee, basis points a year
HOURS = 8765.82


def _hist(s):
    return f"daily-history-{s}"


def night_legs(m: dict, q: dict, close: dict, opens: dict, adj: dict, cap: float = CAP):
    """The five legs of one fund's night in bp, or None with any invalid mark. The dividend goes to the dark leg."""
    d, p = m["d"], m["p"]
    ks = [m[k] for k in ("1955", "0415", "0800", "0925")]
    if any(k is None or k["spread"] > cap or k["age"] > AGE for k in ks) or not q or q["open_mid_bp"] is None:
        return None
    if q["open_spread_bp"] is None or q["open_spread_bp"] > cap or (q["open_lag_s"] or 0) > AGE or d not in opens or p not in close:
        return None
    x = [0.0] + [k["m"] for k in ks] + [1e4 * math.log(opens[d] / close[p]) + q["open_mid_bp"]]
    out = [b - a for a, b in zip(x, x[1:])]
    div = 1e4 * math.log((adj[d] / close[d]) / (adj[p] / close[p]))
    out[1] += div if div > 0.5 else 0.0               # under half a basis point is rounding in the adjusted series, not a dividend
    return out


def load(archive, funds, cap: float = CAP) -> tuple:
    """({night: legs of the equal-weight pair, both funds needed}, drops by fund and year, {night: session before})."""
    quotes = {(r["value"]["d"], r["value"]["s"]): r["value"] for r in archive.load(QUOTES)}
    marks = [r["value"] for r in archive.load(MARKS) if r["value"]["s"] in funds]
    H = {}
    for s in funds:
        days, c = _daily(archive, _hist(s), "close")
        opens = {datetime.fromtimestamp(float(r["value"]["t"]), tz=ZoneInfo("UTC")).strftime("%Y-%m-%d"): float(r["value"]["open"])
                 for r in archive.load(_hist(s)) if r["value"].get("open")}
        H[s] = (dict(zip(days, c)), opens, dict(zip(*_daily(archive, _hist(s)))))
    got, prev, drops, whole = {}, {}, Counter(), {}
    for m in marks:
        d, p, s = m["d"], m["p"], m["s"]
        if date.fromisoformat(p) in early_close_days(int(p[:4])):
            continue
        prev[d] = p
        q = quotes.get((d, s))
        v = night_legs(m, q, *H[s], cap)
        if v is None:
            drops[f"{s} {d[:4]}"] += 1
        else:
            got.setdefault(d, {})[s] = v
        if q and q["open_mid_bp"] is not None and p in H[s][0] and d in H[s][1]:
            whole.setdefault(d, {})[s] = 1e4 * math.log(H[s][1][d] / H[s][0][p]) + q["open_mid_bp"]
    pair = {d: np.mean([v[s] for s in funds], axis=0) for d, v in sorted(got.items()) if len(v) == len(funds)}
    full = {d: float(np.mean(list(v.values()))) for d, v in whole.items() if len(v) == len(funds)}
    kept, lost = [full[d] for d in full if d in pair], [full[d] for d in full if d not in pair]
    info = {"kept": len(pair), "dropped": dict(sorted(drops.items())), "night_mean_kept_bp": float(np.mean(kept)) if kept else None,
            "night_mean_dropped_bp": float(np.mean(lost)) if lost else None, "n_dropped_nights": len(lost)}
    return pair, prev, info


def row(x) -> dict:
    x = np.asarray(x, float)
    return {"n": len(x), "mean_bp": float(x.mean()), "t": _nw_t(x), "sd_bp": float(x.std(ddof=1)), "detectable_bp": float(2.8 * x.std(ddof=1) / math.sqrt(len(x)))}


def share_ci(num, den, n_boot: int = 4000, block: int = 5, seed: int = 20261225) -> list:
    rng = np.random.default_rng(seed)
    n = len(num)
    out = []
    for _ in range(n_boot):
        i = (rng.integers(0, n, n // block + 1)[:, None] + np.arange(block)).ravel()[:n] % n
        out.append(num[i].sum() / den[i].sum())
    return [float(np.quantile(out, q)) for q in (0.05, 0.95)]


def _missing(archive, names):
    miss = _need(archive, names)
    return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)") if miss else None


B1060, B1061 = [MARKS, QUOTES, _hist("QQQ"), _hist("IWM")], [MARKS, QUOTES, _hist("GLD"), _hist("SLV")]


def b34_equity_night_legs(archive):
    if bad := _missing(archive, B1060):
        return bad
    pair, prev, info = load(archive, ("QQQ", "IWM"))
    ds = list(pair)
    X = np.array([pair[d] for d in ds])
    P, N, dark = X[:, 2:].sum(1), X.sum(1), X[:, 1]
    late = np.array([d >= "2023-01-01" for d in ds])
    gap = np.array([(date.fromisoformat(d) - date.fromisoformat(prev[d])).days for d in ds])
    stat = {**info, "legs": {k: row(X[:, i]) for i, k in enumerate(LEGS)}, "premarket": row(P), "night": row(N), "share": float(P.mean() / N.mean()),
            "share_90": share_ci(P, N), "dark_share": float(dark.mean() / N.mean()), "premarket_2018_22": row(P[~late]), "premarket_2023_26": row(P[late]),
            "dark_2018_22": row(dark[~late]), "dark_2023_26": row(dark[late]), "weekday_nights": {"premarket": row(P[gap == 1]), "dark": row(dark[gap == 1])},
            "weekend_and_holiday_nights": {"premarket": row(P[gap > 1]), "dark": row(dark[gap > 1])}}
    win = lambda x, sh: row(x)["t"] >= 2 and x.mean() > 0 and sh >= 0.5 and x[~late].mean() > 0 and x[late].mean() > 0
    ok, other = win(P, stat["share"]), win(dark, stat["dark_share"])
    stat["label"] = "pre-market premium" if ok else "dark-leg premium" if other else "none"
    stat["imprecise"] = stat["share_90"][0] < 0.25
    v = "inconclusive" if len(ds) < 1800 else "supported" if ok else "not_supported" if other else "inconclusive"
    L = stat["legs"]
    return _out(stat, len(ds), v, f"QQQ and IWM, {len(ds)} nights: pre-market legs {P.mean():+.2f} bp (t {stat['premarket']['t']:.1f}), {100 * stat['share']:.0f}% of the night's {N.mean():+.2f} bp "
                f"(90% range {100 * stat['share_90'][0]:.0f} to {100 * stat['share_90'][1]:.0f}%); 19:55 to 04:15 {dark.mean():+.2f} bp (t {L['L2']['t']:.1f}); close to 19:55 {L['L1']['mean_bp']:+.2f}, "
                f"04:15 to 08:00 {L['L3']['mean_bp']:+.2f}, 08:00 to 09:25 {L['L4']['mean_bp']:+.2f}, 09:25 to 09:31 {L['L5']['mean_bp']:+.2f}. Label: {stat['label']}. Quote mids, no cost, no trade")


def b34_metals_dark_leg(archive):
    if bad := _missing(archive, B1061):
        return bad
    pair, prev, info = load(archive, ("GLD", "SLV"))
    ds = list(pair)
    X = np.array([pair[d] for d in ds])
    gap = np.array([(date.fromisoformat(d) - date.fromisoformat(prev[d])).days for d in ds])
    fee = np.mean(list(FEE.values())) / HOURS
    dark = X[:, 1] + fee * (24 * (gap - 1) + 8 + 1 / 3)
    rest_h = 3 + 55 / 60 + 5 + 16 / 60
    rest = X[:, [0, 2, 3, 4]].sum(1) + fee * rest_h
    wk = gap == 1
    d = dark[wk] / (8 + 1 / 3) - rest[wk] / rest_h
    old = np.array([x < "2024-08-01" for x in ds])
    day = {}
    for s in ("GLD", "SLV"):
        c = dict(zip(*_daily(archive, _hist(s), "close")))
        q = {r["value"]["d"]: r["value"] for r in archive.load(QUOTES) if r["value"]["s"] == s}
        o = {datetime.fromtimestamp(float(r["value"]["t"]), tz=ZoneInfo("UTC")).strftime("%Y-%m-%d"): float(r["value"]["open"]) for r in archive.load(_hist(s)) if r["value"].get("open")}
        for x in ds:
            day.setdefault(x, []).append(1e4 * math.log(c[x] / o[x]) - q[x]["open_mid_bp"])
    stat = {**info, "dark": row(dark), "dark_2018_to_2024_07": row(dark[old]), "dark_since_2024_08": row(dark[~old]), "legs": {k: row(X[:, i]) for i, k in enumerate(LEGS)},
            "per_hour_dark_minus_rest_bp": float(d.mean()), "per_hour_t": _nw_t(d), "weekday_dark": row(dark[wk]), "weekend_and_holiday_dark": row(dark[~wk]), "day_leg_0931_to_close": row([np.mean(day[x]) for x in ds])}
    r = stat["dark"]
    ok = r["mean_bp"] > 0 and r["t"] >= 2 and dark[old].mean() > 0
    stat["label"] = ("Asian-hours premium" if d.mean() > 0 else "spread across the night") if ok else "none"
    return _out(stat, len(ds), "inconclusive" if len(ds) < 1500 else "supported" if ok else "not_supported",
                f"GLD and SLV, {len(ds)} nights: 19:55 to 04:15 {r['mean_bp']:+.2f} bp (t {r['t']:.1f}), {dark[old].mean():+.2f} bp to July 2024; per hour {d.mean():+.2f} bp against the rest of the night "
                f"(t {stat['per_hour_t']:.1f}); 09:31 to the close {stat['day_leg_0931_to_close']['mean_bp']:+.2f} bp. Label: {stat['label']}. Quote mids, no cost, no trade")


def b34_boats_quotes(archive):
    if bad := _missing(archive, [BOATS]):
        return bad
    rows = [r["value"] for r in archive.load(BOATS)]
    cells = {}
    for r in rows:
        cells.setdefault((r["s"], r["mark"]), []).append(r)
    med = lambda x: float(np.median(x))
    T = {f"{s} {m}": {"half_bp": med([math.inf if r["half_bp"] is None else r["half_bp"] for r in x]), "size": med([r["size"] or 0 for r in x]),
                      "no_quote_pct": 100 * sum(r["half_bp"] is None for r in x) / len(x), "n": len(x)} for (s, m), x in cells.items()}
    judged = {k: v for k, v in T.items() if k.split()[0] in ("QQQ", "IWM", "SPY", "GLD")}
    bad = [k for k, v in judged.items() if v["half_bp"] > 2 or v["size"] < 100]
    n = len({r["d"] for r in rows})
    for v in T.values():
        v["half_bp"] = None if math.isinf(v["half_bp"]) else v["half_bp"]
    return _out({"cells": T, "cells_outside": bad}, n, "inconclusive" if n < 60 else "not_supported" if bad else "supported",
                f"Early table on {n} nights, 60 needed: {len(judged) - len(bad)} of {len(judged)} judged cells are inside 2.0 bp and 100 shares; outside: {', '.join(bad) or 'none'}. Not a verdict")


def b34_early_close(archive):
    if bad := _missing(archive, [QUOTES]):
        return bad
    rows = {r["value"]["d"]: r["value"] for r in archive.load(QUOTES) if r["value"]["s"] == "IWM"}
    ds = sorted(rows)

    def read(days):
        out = []
        for d in days:
            i = ds.index(d)
            near = [rows[x]["close_spread_bp"] for x in ds[max(0, i - 10):i] + ds[i + 1:i + 11] if rows[x]["close_spread_bp"] is not None]
            r = rows[d]
            if r["close_spread_bp"] is not None and r["close_mid_bp"] is not None:
                out.append((d, r["close_spread_bp"] / float(np.median(near)), abs(r["close_mid_bp"])))
        return {"n": len(out), "spread_ratio": float(np.median([x[1] for x in out])), "gap_bp": float(np.median([x[2] for x in out])), "worst_ratio": max(out, key=lambda x: x[1])[:2], "worst_gap": max((x[2], x[0]) for x in out)}
    early = [d for d in ds if date.fromisoformat(d) in early_close_days(int(d[:4]))]
    a, b = read(early), read([d for d in pre_holiday_sessions(ds[0], ds[-1]) if d in rows])
    ok = a["spread_ratio"] <= 2 and a["gap_bp"] <= 1.5
    return _out({"early_closes": a, "pre_holiday": b}, a["n"], "inconclusive" if a["n"] < 19 else "supported" if ok else "not_supported",
                f"IWM on {a['n']} early closes: last-seconds spread {a['spread_ratio']:.2f} times its neighbours (limit 2), last mid {a['gap_bp']:.2f} bp from the official close (limit 1.5); "
                f"{b['n']} pre-holiday sessions {b['spread_ratio']:.2f} times and {b['gap_bp']:.2f} bp. Large-size cost is not measured")


BTC = [f"coinbase-1m-BTC-USD-{y}-{m:02d}" for y in range(2022, 2027) for m in range(1, 13)]


def day_logrv(archive) -> tuple:
    """{day: log realised variance 09:30-16:00 ET} and the same for 09:30-10:30. A day needs 95% of its minutes."""
    day, hour, off = {}, {}, {}
    for name in BTC:
        for r in archive.load(name):
            t = int(r["value"]["t"])
            h = t // 3600
            if h not in off:
                off[h] = int(datetime.fromtimestamp(h * 3600, ET).utcoffset().total_seconds())
            loc = t + off[h]
            m = loc % 86400 // 60
            if 569 <= m < 960:                                             # the 09:29 close is the 09:30 price
                day.setdefault(loc // 86400, {})[m] = math.log(r["value"]["close"])
    full = {}
    for k, v in day.items():
        d = (date(1970, 1, 1) + timedelta(days=k)).isoformat()
        for lo, hi, out in ((569, 960, full), (569, 630, hour)):
            x = [v[m] for m in range(lo, hi) if m in v]
            if len(x) >= 0.95 * (hi - lo):
                out[d] = math.log(float(np.sum(np.diff(x) ** 2)))
    return full, hour


def matched(v: dict, d: str, ok) -> float | None:
    """v[d] minus the mean of the two nearest allowed same weekdays on each side."""
    if d not in v:
        return None
    near = []
    for sign in (-1, 1):
        x, k = date.fromisoformat(d), 0
        for _ in range(12):
            x += timedelta(days=7 * sign)
            s = x.isoformat()
            if s in v and ok(s):
                near.append(v[s]); k += 1
                if k == 2:
                    break
        if k < 2:
            return None
    return v[d] - sum(near) / 4


def b34_btc_holiday_variance(archive):
    if bad := _missing(archive, BTC):
        return bad
    full, hour = day_logrv(archive)
    hol = {d.isoformat(): n for d, n in scheduled_holidays("2022-01-01", "2026-12-24") if d.weekday() < 5}

    def ordinary(s):
        d = date.fromisoformat(s)
        near = lambda step: d + timedelta(days=step * (3 if (d.weekday() == 0 and step < 0) or (d.weekday() == 4 and step > 0) else 1))
        return d.weekday() < 5 and s not in hol and d not in early_close_days(d.year) and all(near(k).isoformat() not in hol for k in (-1, 1))
    ds = {d: matched(full, d, ordinary) for d in hol}
    ds = {d: x for d, x in ds.items() if x is not None}
    x = np.array(list(ds.values()))
    n = len(x)
    pl = np.array([y for y in (matched(full, d, ordinary) for d in full if ordinary(d)) if y is not None])
    rng = np.random.default_rng(20261225)
    means = np.array([rng.choice(pl, n, replace=False).mean() for _ in range(20000)]) if n else np.array([0.0])
    t = float(x.mean() / (x.std(ddof=1) / math.sqrt(n)))
    from scipy.stats import binomtest, t as tdist
    p, sign = float(tdist.cdf(t, n - 1)), float(binomtest(int((x < 0).sum()), n, 0.5, alternative="greater").pvalue)
    after = []
    for d in ds:
        y = date.fromisoformat(d) + timedelta(days=1)
        while y.weekday() > 4 or y.isoformat() in hol:
            y += timedelta(days=1)
        after.append(matched(hour, y.isoformat(), ordinary))
    after = [a for a in after if a is not None]
    names = {}
    for d, v in ds.items():
        names.setdefault(hol[d], []).append(v)
    ratio, q05 = float(math.exp(x.mean())), float(np.quantile(means, 0.05))
    ok = ratio < 0.7 and p < 0.01 and x.mean() < q05
    return _out({"ratio": ratio, "ratio_95": [math.exp(z) for z in mean_ci(x, 1)], "t": t, "p": p, "p_sign": sign, "below": int((x < 0).sum()), "placebo_n": len(pl), "placebo_ratio": float(math.exp(pl.mean())),
                 "placebo_ratio_5pct": math.exp(q05), "by_holiday": {str(k): {"n": len(v), "ratio": math.exp(float(np.mean(v)))} for k, v in names.items()},
                 "hour_after_reopening": {"n": len(after), "ratio": math.exp(float(np.mean(after)))}}, n, "inconclusive" if n < 45 else "supported" if ok else "not_supported",
                f"Bitcoin on {n} weekday NYSE holidays, 09:30 to 16:00 ET: variance {ratio:.2f} times its level on matched weekdays (t {t:.1f}, {int((x < 0).sum())} of {n} lower; ordinary days {math.exp(pl.mean()):.2f}, "
                f"5th percentile {math.exp(q05):.2f}); the first hour after the reopening {math.exp(float(np.mean(after))):.2f} times. An input for bitcoin ladders on holidays, not a trade")


def contrast(calls: list, start: int) -> dict:
    """calls: [(window start, reversed)] after runs of three or more. Reversal share of the windows whose start is ``start``
    seconds past a quarter hour minus the share of the rest, coins averaged within a window time, clustered by UTC day."""
    by: dict = {}
    for t, y in calls:
        by.setdefault(t, []).append(y)
    T = np.array(sorted(by))
    y, a = np.array([np.mean(by[t]) for t in T]), T % 900 == start
    p1, p0 = y[a].mean(), y[~a].mean()
    psi = np.where(a, (y - p1) / a.sum(), -(y - p0) / (~a).sum())
    _, k = np.unique(T // 86400, return_inverse=True)
    c = np.bincount(k, psi)
    se = math.sqrt(float(c @ c) * len(c) / (len(c) - 1))
    return {"n": len(T), "share": float(p1), "rest": float(p0), "diff_pts": float(100 * (p1 - p0)), "t": float((p1 - p0) / se)}


def b34_quarter_marks(archive):
    if bad := _missing(archive, STREAK_NEED):
        return bad
    calls = []
    for coin, m, lo, hi in _samples(archive):
        calls += [(t, y, coin) for t, k, y in streak_calls(boundary_values(m, 300, "avg4", lo, hi), 300, lo, hi) if k >= 3]
    pick = lambda f, s=0: contrast([(t, y) for t, y, _ in calls if f(t)], s)
    al = lambda t: True
    a, old, new = pick(al), pick(lambda t: t < Y26), pick(lambda t: t >= Y26)
    pl = {":05, :20, :35, :50": pick(al, 300), ":10, :25, :40, :55": pick(al, 600)}
    hour = contrast([(t, y) for t, y, _ in calls if t % 900 or t % 3600 == 0], 0)
    fund = contrast([(t, y) for t, y, _ in calls if t % 900 or t % 28800 == 0], 0)
    ok = a["diff_pts"] >= 1 and a["t"] >= 2.5 and min(old["diff_pts"], new["diff_pts"]) > 0 and a["diff_pts"] > max(x["diff_pts"] for x in pl.values())
    return _out({"quarter": a, "btc_2022_25": old, "five_2026": new, "placebo": pl, "top_of_hour": hour, "funding_hours": fund}, a["n"],
                "inconclusive" if a["n"] < 50000 else "supported" if ok else "not_supported",
                f"{a['n']} five-minute windows after a run of three or more: those that start on a quarter hour reversed {100 * a['share']:.2f}% of the time, the rest {100 * a['rest']:.2f}% "
                f"({a['diff_pts']:+.2f} points, t {a['t']:.1f}; BTC 2022-25 {old['diff_pts']:+.2f}, five coins 2026 {new['diff_pts']:+.2f}; placebo starts {', '.join(format(x['diff_pts'], '+.2f') for x in pl.values())}). Direction only")


HARNESSES = {"b34_quarter_marks": b34_quarter_marks, "b34_equity_night_legs": b34_equity_night_legs, "b34_metals_dark_leg": b34_metals_dark_leg, "b34_boats_quotes": b34_boats_quotes,
             "b34_early_close": b34_early_close, "b34_btc_holiday_variance": b34_btc_holiday_variance}
THEORY_MAP = {"T-1055": "b34_quarter_marks", "T-1060": "b34_equity_night_legs", "T-1061": "b34_metals_dark_leg", "T-1063": "b34_boats_quotes", "T-1024": "b34_early_close", "T-1027": "b34_btc_holiday_variance"}
BUNDLES = {"b34_quarter_marks": STREAK_NEED, "b34_equity_night_legs": B1060, "b34_metals_dark_leg": B1061, "b34_boats_quotes": [BOATS], "b34_early_close": [QUOTES], "b34_btc_holiday_variance": BTC}
