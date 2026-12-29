"""Batch 49, 2026-12-29: T-1145 (a coin far from the others late in a five-minute window) and the preferred-stock lane, T-1154 (January), T-1156
(PSK's premium) and T-1160 (PGX's ex-day). Written before any return, premium or result in them was read.

Readings fixed here. T-1145: ticks of seconds 195 to 245; all three big coins and the coin itself need two-sided books of 3c or less; first look only.
T-1154: weights are non-negative and free in sum (the rest is cash at zero), fitted fund by fund; the mix's excess is the funds' mean; the null draws one of
the twelve months of each February-to-January year. T-1156: the median is that of the 60 sessions before; distributions are added back from the event list,
so no window is dropped. T-1160: residual = return with the distribution less beta x (IEF, SPY, XLF); the trade is PGX alone less 9 bp; Fed days are not
flagged; the free fund page's 20 dates were compared by the verifier, not here. Holm runs over the three preferred tests."""

from __future__ import annotations

import math
from datetime import date, timedelta
from itertools import combinations

import numpy as np

from mandel.data.updown5_books import LATE, LATE_S
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch36_five_minute_books import ASK, BIG, FEE, LATE as TICK_LATE, NEED as BOOK_NEED, agreement, at, directions, matched, mid, runs, stat, W
from mandel.experiments.batch37_muni_january import month_ends, series
from mandel.experiments.batch40_own_ideas import clustered
from mandel.experiments.batch43_muni_funds import holm
from mandel.experiments.batch6_surf import _out

LATE_NEED = [LATE] + BOOK_NEED[1:]
SMALL, LOOKS, GAP = ("xrp", "doge", "hype", "bnb"), (200, 220, 240), 250


# ---- T-1145

def load_late(archive) -> dict:
    out = {}
    for r in archive.load(LATE):
        v = r["value"]
        out[v["coin"], v["t"]] = ({"Up": 1, "Down": 0}.get(v["outcome"]), np.array(v["s"], dtype=int), np.array([v["bu"], v["au"], v["bd"], v["ad"]], dtype=int).T.reshape(-1, 4))
    return out


def late_gaps(win: dict, cb: dict, drop: set) -> tuple:
    """(first late look with a gap of 25c or more: rows, looks with a gap under 10c: the comparison)."""
    out, calm, run = [], [], runs(win)
    for t in sorted({t for _, t in win}):
        done = set()
        for look in LOOKS:
            q = {c: at(win[c, t], look, TICK_LATE) for c in (*BIG, *SMALL) if (c, t) in win}
            big = [mid(q[c][1]) if q.get(c) else None for c in BIG]
            if None in big:
                continue
            for c in SMALL:
                if not q.get(c) or c in done or (c, t // 86400) in drop:
                    continue
                z = q[c][1]
                x = mid(z)
                if x is None:
                    continue
                g = x - sum(big) / 3
                side = int(g > 0)
                ms, a = mid(z, side), z[1] if side else z[3]
                if ms is None:
                    continue
                up = win[c, t][0]
                full = up if up is not None else cb.get((c, t))
                pay = lambda u: None if u is None else 100.0 * (u == side)
                row = {"c": c, "t": t, "look": look, "mid": ms / 10, "ask": a / 10, "won": pay(full), "file": pay(up), "blank": up is None, "run": run[c, t][0]}
                if abs(g) < 100:
                    calm.append(row)
                if abs(g) >= GAP and ASK[0] <= a <= ASK[1]:
                    done.add(c)
                    out.append(row)
    return out, calm


def late_table(win: dict, cb: dict) -> dict:
    drop, agree, days = agreement(win, cb)
    sig, calm = late_gaps(win, cb, drop)
    ok = [r for r in sig if r["won"] is not None]
    half = (min(r["t"] for r in ok) + max(r["t"] for r in ok)) / 2 if ok else 0
    f = lambda v, k="won", less=lambda r: r["mid"]: stat([(r["t"], r[k] - less(r)) for r in v])
    fee = lambda r: r["ask"] + FEE * r["ask"] * (100 - r["ask"]) / 100
    j = stat([(r["t"], r["won"] - r["mid"]) for r in ok], half)
    if "t" in j:
        j["high95"] = j["mean_c"] + 1.96 * abs(j["mean_c"] / j["t"]) if j["t"] else j["mean_c"]
    return {"agree_with_coinbase": agree, "coin_days": days, "coin_days_dropped": len(drop), "signals": len(sig), "blank_in_file": sum(r["blank"] for r in sig), "no_result_anywhere": len(sig) - len(ok), "mean_mid": float(np.mean([r["mid"] for r in ok])) if ok else None,
            "judged": j, "blanks_dropped": f([r for r in sig if r["file"] is not None], "file"), "blanks_at_50": stat([(r["t"], (50.0 if r["file"] is None else r["file"]) - r["mid"]) for r in sig]),
            "ask_after_fee": f(ok, less=fee), "by_coin": {c: f([r for r in ok if r["c"] == c]) for c in SMALL}, "by_look": {str(k): f([r for r in ok if r["look"] == k]) for k in LOOKS},
            "no_run_of_three": f([r for r in ok if (r["run"] or 0) < 3]), "same_price_no_gap": matched(ok, calm)}


def b49_late_gap(archive):
    if miss := _need(archive, LATE_NEED):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    win = load_late(archive)
    ts = [t for _, t in win]
    s = late_table(win, directions(archive, min(ts), max(ts) + W))
    j, b = s["judged"], s["blanks_at_50"]
    if j["n"] < 1500:
        v = "inconclusive"
    else:
        v = "supported" if j["mean_c"] >= 1 and j["t"] >= 2.5 and min(j["halves_c"]) > 0 and b["mean_c"] > 0 else "not_supported"
    say = lambda x: f"{x['mean_c']:+.2f}c (t {x['t']:.1f})" if "mean_c" in x else "none"
    return _out(s, j["n"], v, f"XRP, DOGE, HYPE and BNB 25c or more from the big three at {LATE_S[0] + 5} to 240 s of a five-minute window: result less the side's mid {say(j)} on {j['n']}, halves {j.get('halves_c')}, blanks at 50c {say(b)}, "
                f"blanks dropped {say(s['blanks_dropped'])}, at the ask after the fee {say(s['ask_after_fee'])}; same price with no gap {s['same_price_no_gap']['comparison_c']}. Reference venue only, no trade there")


# ---- the preferred-stock lane

HEDGE = ("IEF", "LQD", "SPY", "XLF")
LANE = [f"daily-history-{s}" for s in ("PGX", "PSK", "PFF", *HEDGE)] + [f"daily-events-{s}" for s in ("PGX", "PSK", "PFF")] + ["ssga-psk-nav"]
YEARS, COST, DRAWS, SEED = range(2010, 2027), 0.20, 100_000, 49


def long_only(y, X) -> tuple:
    """Least squares with a constant and no negative weight: the best of all subsets whose weights are all positive. (weights, R squared)"""
    y0, X0, k = y - y.mean(), X - X.mean(0), X.shape[1]
    best, w = float(y0 @ y0), np.zeros(k)
    for n in range(1, k + 1):
        for s in combinations(range(k), n):
            b = np.linalg.lstsq(X0[:, s], y0, rcond=None)[0]
            e = y0 - X0[:, s] @ b
            if (b >= 0).all() and e @ e < best:
                best, w = float(e @ e), np.zeros(k)
                w[list(s)] = b
    return w, 1 - best / float(y0 @ y0)


def weights(a: dict, bs: list, end: date, least: int = 52):
    ds: dict = {}
    for d in sorted(set(a).intersection(*bs)):
        if end - timedelta(weeks=105) < d <= end:
            ds[d.isocalendar()[:2]] = d
    ds = list(ds.values())
    if len(ds) - 1 < least:
        return None
    g = lambda q: np.diff(np.log([q[d] for d in ds]))
    return long_only(g(a), np.column_stack([g(b) for b in bs]))


def january(funds: dict, bs: list, years=YEARS) -> dict:
    """funds: {name: {date: total-return price}}. One row a year: the mean excess in points of the funds that are old enough."""
    ends = month_ends(bs[2])
    rows, pools, used, fits = {}, [], {}, []

    def ex(a, w, y, m):
        p = (y, m - 1) if m > 1 else (y - 1, 12)
        if p not in ends or (y, m) not in ends or any(ends[k] not in q for k in (p, (y, m)) for q in (a, *bs)):
            return None
        r = lambda q: q[ends[y, m]] / q[ends[p]] - 1
        return 100 * (r(a) - sum(k * r(b) for k, b in zip(w, bs))) - COST

    for y in years:
        got = {f: weights(a, bs, ends[y - 1, 11]) for f, a in funds.items()} if (y - 1, 11) in ends else {}
        got = {f: g for f, g in got.items() if g}
        mean = lambda yy, m: None if not got or any((v := ex(funds[f], g[0], yy, m)) is None for f, g in got.items()) else float(np.mean([ex(funds[f], g[0], yy, m) for f, g in got.items()]))
        x = mean(y, 1)
        if x is None:
            continue
        rows[y], used[y] = x, sorted(got)
        fits += [g[1] for g in got.values()]
        pools.append(np.array([x] + [v for v in (mean(y - 1, m) for m in range(2, 13)) if v is not None]))
    v, rng = np.array(list(rows.values())), np.random.default_rng(SEED)
    null = np.mean([q[rng.integers(0, len(q), DRAWS)] for q in pools], axis=0)
    se = float(v.std(ddof=1) / len(v) ** 0.5)
    no = lambda y: float(np.mean([x for k, x in rows.items() if k != y]))
    dec = [float(q[-1]) for q in pools]
    return {"n": len(v), "mean": float(v.mean()), "t": float(v.mean() / se), "p": float((1 + (null >= v.mean() - 1e-12).sum()) / (DRAWS + 1)), "median": float(np.median(v)), "without_best": float(np.sort(v)[:-1].mean()), "without_2019": no(2019), "without_2023": no(2023),
            "since_2020": float(np.mean([x for y, x in rows.items() if y >= 2020])) if max(rows) >= 2020 else float("nan"), "positive": int((v > 0).sum()), "low90": float(v.mean() - 1.746 * se), "high90": float(v.mean() + 1.746 * se), "other_months": float(np.mean([q[1:].mean() for q in pools])),
            "december": float(np.mean(dec)), "fit": float(np.mean(fits)), "years": {y: round(x, 3) for y, x in rows.items()}, "funds": {y: "+".join(u) for y, u in used.items()}}


def daily(archive, sym: str) -> dict:
    """{date: [open, close, volume, distribution that goes ex that day]}, raw."""
    out = {date.fromisoformat(r["observed_at"][:10]): [r["value"]["open"], r["value"]["close"], r["value"].get("volume") or 0, 0.0] for r in archive.load(f"daily-history-{sym}") if r["value"].get("close") and r["value"].get("open")}
    if sym in ("PGX", "PSK", "PFF"):
        for r in archive.load(f"daily-events-{sym}"):
            d = date.fromisoformat(r["observed_at"][:10])
            if r["kind"] == "dividend" and d in out:
                out[d][3] += float(r["value"]["amount"])
    return out


def premium(psk: dict, pgx: dict, nav: dict) -> dict:
    """T-1156. Events first; no return is computed when there are fewer than 60."""
    days = sorted(set(psk) & set(pgx))
    q = np.array([math.log(psk[d][1] / nav[d]) if d in nav and psk[d][2] >= 20_000 else np.nan for d in days])
    n, sig, i = len(days), [], 60
    while i < n - 7:
        back = q[i - 60:i]
        if np.isfinite(q[i]) and np.isfinite(back).sum() >= 50 and abs(g := q[i] - np.nanmedian(back)) >= 0.0030:
            sig.append((i, g))
            i += 6                                                     # the next look is the close this trade ends on
        else:
            i += 1
    res = {"events": len(sig), "rich_events": sum(g > 0 for _, g in sig), "thin_or_no_value_days": int(np.isnan(q).sum())}
    if len(sig) < 60:
        return res
    P, G = np.array([psk[d] for d in days], float), np.array([pgx[d] for d in days], float)
    tr = lambda a, i, j, col=1: (a[j, 1] + a[i + 1:j + 1, 3].sum()) / a[i, col] - 1
    day = lambda a: np.append(np.nan, (a[1:, 1] + a[1:, 3]) / a[:-1, 1] - 1)
    rp, rg = day(P), day(G)
    key = [str(days[i])[:7] for i, _ in sig]
    pair = lambda off, ln=5, col=1: [-math.copysign(1, g) * (tr(P, i + off, i + off + ln, col) - tr(G, i + off, i + off + ln, col)) - 0.002 for i, g in sig]
    main = pair(1)
    long = []
    for i, g in sig:
        if g < 0 and i >= 253:
            y, x = rp[i - 251:i + 1], rg[i - 251:i + 1]
            long.append((tr(P, i + 1, i + 6) - float(np.cov(x, y)[0, 1] / x.var(ddof=1)) * tr(G, i + 1, i + 6) - 0.001, str(days[i])[:7]))
    h = len(sig) // 2
    calm = [(v, k) for v, k in zip(main, key) if k not in ("2020-03", "2020-04")]
    C = lambda v, k=key: clustered(v, k)
    Z = lambda x: clustered([v for v, _ in x], [k for _, k in x]) if x else {"n": 0}
    side = lambda up: Z([(v, k) for v, k, (_, g) in zip(main, key, sig) if (g > 0) == up])
    # entered at the open of t+1: the distribution of that same day is not earned, tr() leaves it out
    return {**res, "net": C(main), "halves": [C(main[:h], key[:h]), C(main[h:], key[h:])], "one_session_later": C(pair(2)), "at_the_next_open": C(pair(1, 5, 0)), "without_spring_2020": Z(calm),
            "rich": side(True), "cheap": side(False), "long_only_cheap_less_beta": Z(long)}


def exday(a: dict, hedge: list) -> dict:
    """T-1160. a: daily(); hedge: total-return price series."""
    days = sorted(set(a).intersection(*hedge))
    A = np.array([a[d] for d in days], float)
    r = np.append(np.nan, (A[1:, 1] + A[1:, 3]) / A[:-1, 1] - 1)
    X = np.column_stack([np.append(np.nan, np.diff([h[d] for d in days]) / np.array([h[d] for d in days])[:-1]) for h in hedge])
    res = np.full(len(days), np.nan)
    monday = [k for k in range(1, len(days)) if days[k].isocalendar()[:2] != days[k - 1].isocalendar()[:2]]
    ex = [k for k in range(253, len(days)) if A[k, 3] > 0]
    months = {(days[k].year, days[k].month) for k in ex}
    exw = {days[k].isocalendar()[:2] for k in range(len(days)) if A[k, 3] > 0}
    ctl = [k for k in monday if k >= 253 and (days[k].year, days[k].month) in months and days[k].isocalendar()[:2] not in exw]
    for k in {*ex, *ctl}:
        Z = np.column_stack([np.ones(252), X[k - 252:k]])
        res[k] = r[k] - X[k] @ np.linalg.lstsq(Z, r[k - 252:k], rcond=None)[0][1:]
    by: dict = {}
    for j, ks in enumerate((ex, ctl)):
        for k in ks:
            by.setdefault((days[k].year, days[k].month), ([], []))[j].append(1e4 * res[k])
    M = sorted(by)
    S = np.array([[sum(by[m][0]), len(by[m][0]), sum(by[m][1]), len(by[m][1])] for m in M], float)
    idx = np.random.default_rng(SEED).integers(len(M), size=(10_000, len(M)))
    T = S[idx].sum(1)
    d = lambda s: float(s[0] / s[1] - s[2] / s[3])
    draws = T[:, 0] / T[:, 1] - T[:, 2] / T[:, 3]
    e = np.array(ex)
    own, h = 1e4 * r[e] - 9, len(M) // 2
    third = [k for k in monday if k >= 253 and k not in ex and any(days[k] - timedelta(days=j) == third_friday(days[k]) for j in (3, 4))]
    y9 = [1e4 * res[k] for k in ex if days[k].year <= 2009]
    return {"n": len(ex), "controls": len(ctl), "difference_bp": d(S.sum(0)), "p": float(np.mean(draws <= 0)), "low90": float(np.quantile(draws, 0.05)), "high90": float(np.quantile(draws, 0.95)), "halves_bp": [d(S[:h].sum(0)), d(S[h:].sum(0))],
            "difference_cents": d(S.sum(0)) / 1e4 * 100 * float(A[e, 1].mean()), "ex_residual_bp": float(np.mean(1e4 * res[e])), "trade_net_bp": float(own.mean()), "trade_net_t": float(own.mean() / (own.std(ddof=1) / len(own) ** 0.5)), "hedged_net_bp": float(np.mean(1e4 * res[e]) - 9),
            "ex_days_that_open_a_week": sum(k in set(monday) for k in ex), "other_mondays_after_expiry": len(third), "2009_bp": float(np.mean(y9)) if y9 else None}


def third_friday(d: date) -> date:
    f = date(d.year, d.month, 1)
    return f + timedelta(days=(4 - f.weekday()) % 7 + 14)


def lane(archive) -> dict:
    s = {k: series(archive, k) for k in ("PGX", "PSK", "PFF", *HEDGE)}
    raw = {k: daily(archive, k) for k in ("PGX", "PSK", "PFF")}
    nav = {date.fromisoformat(r["value"]["day"]): r["value"]["nav"] for r in archive.load("ssga-psk-nav")}
    bs = [s[k] for k in HEDGE]
    j = january({k: s[k] for k in ("PGX", "PSK")}, bs)
    j["PFF_alone"] = january({"PFF": s["PFF"]}, bs, range(2009, 2027))
    p = premium(raw["PSK"], raw["PGX"], nav)
    e = exday(raw["PGX"], [s[k] for k in ("IEF", "SPY", "XLF")])
    e["PFF_apart"] = {k: v for k, v in exday(raw["PFF"], [s[k] for k in ("IEF", "SPY", "XLF")]).items() if k in ("n", "difference_bp", "p", "trade_net_bp")}
    raw_p = {"T-1154": j["p"], "T-1156": 0.5 * math.erfc(p["net"]["t"] / math.sqrt(2)) if "net" in p else 1.0, "T-1160": e["p"]}
    return {"january": j, "premium": p, "exday": e, "p": raw_p, "holm": holm(raw_p)}


def _lane(archive):
    if miss := _need(archive, LANE):
        return None, _out({"missing": miss}, 0, "inconclusive", f"not archived: {miss} (rule 9)")
    return lane(archive), None


def b49_preferred_january(archive):
    r, out = _lane(archive)
    if out:
        return out
    s, h = r["january"], r["holm"]["T-1154"]
    ok = s["mean"] >= 0.5 and h < 0.05 and s["median"] > 0 and s["without_best"] > 0 and s["since_2020"] > 0
    v = "inconclusive" if s["n"] < 17 else "supported" if ok else "inconclusive" if s["high90"] >= 0.5 else "not_supported"
    return _out({**s, "holm": r["holm"]}, s["n"], v, f"PGX and PSK less their own IEF, LQD, SPY and XLF mix in January, net of 0.20%: {s['mean']:+.2f} points a year (t {s['t']:.1f}, p {s['p']:.3f}, Holm {h:.3f}), {s['positive']} of {s['n']} positive, median {s['median']:+.2f}, "
                f"without the best {s['without_best']:+.2f}, 2020 to 2026 {s['since_2020']:+.2f}, other months {s['other_months']:+.2f}, 90% interval {s['low90']:+.2f} to {s['high90']:+.2f}; PFF {s['PFF_alone']['mean']:+.2f}")


def b49_preferred_premium(archive):
    r, out = _lane(archive)
    if out:
        return out
    s, h = r["premium"], r["holm"]["T-1156"]
    if "net" not in s:
        return _out({**s, "holm": r["holm"]}, s["events"], "inconclusive", f"PSK 0.30 points off its 60-session norm against its published value: {s['events']} events, under 60, so no return was read")
    a, b, c = s["net"], s["halves"], s["one_session_later"]
    ok = a["mean"] > 0 and a["t"] >= 2.5 and h < 0.05 and min(x["mean"] for x in b) > 0 and c["mean"] > 0
    return _out({**s, "holm": r["holm"]}, a["n"], "supported" if ok else "not_supported",
                f"PSK against PGX over five sessions after a 0.30 point gap to its published value, net of 0.20%: {1e4 * a['mean']:+.1f} bp (t {a['t']:.1f}, {a['n']} events), halves {1e4 * b[0]['mean']:+.1f} and {1e4 * b[1]['mean']:+.1f}, one session later {1e4 * c['mean']:+.1f}")


def b49_preferred_exday(archive):
    r, out = _lane(archive)
    if out:
        return out
    s, h = r["exday"], r["holm"]["T-1160"]
    ok = s["difference_bp"] >= 5 and h < 0.05 and min(s["halves_bp"]) > 0 and s["trade_net_bp"] > 0
    v = "inconclusive" if s["n"] < 200 else "supported" if ok else "inconclusive" if s["high90"] >= 5 else "not_supported"
    return _out({**s, "holm": r["holm"]}, s["n"], v, f"PGX on its ex-day with the distribution added, less its hedge, against other first sessions of weeks: {s['difference_bp']:+.1f} bp (p {s['p']:.3f}, Holm {h:.3f}, 90% interval {s['low90']:+.1f} to {s['high90']:+.1f}), "
                f"halves {s['halves_bp'][0]:+.1f} and {s['halves_bp'][1]:+.1f}; the trade alone after 9 bp {s['trade_net_bp']:+.1f} bp (t {s['trade_net_t']:.1f}), {s['n']} ex-days")


HARNESSES = {"b49_late_gap": b49_late_gap, "b49_preferred_january": b49_preferred_january, "b49_preferred_premium": b49_preferred_premium, "b49_preferred_exday": b49_preferred_exday}
THEORY_MAP = {"T-1145": "b49_late_gap", "T-1154": "b49_preferred_january", "T-1156": "b49_preferred_premium", "T-1160": "b49_preferred_exday"}
BUNDLES = {h: LATE_NEED if h == "b49_late_gap" else LANE for h in HARNESSES}
