"""Batch 56, 2026-12-30: bond funds around US Treasury auctions (T-1172, T-1173, T-1174), as registered on 2026-12-29.

T-1172: TIP against IEF from the announcement of a TIPS auction to the eve of the auction. T-1173: TLT against IEF before a 10-year auction. T-1174: IEF for
two sessions after a 7, 10, 20 or 30-year auction, by the surprise in bid-to-cover.

Read as: a window's residual is the sum over its sessions of the leg's return less b times IEF's, b fixed at entry, adjusted closes. A window is known by its
entry weekday and its length in sessions; an event is set against the controls of its own weekday and length, and an event without five of them is left out
and counted. A control may not touch any session after an auction's announcement up to the auction. The Treasury's public list stops at 2026-10-22 (read
2026-12-30), so no window runs past that day. Both nulls are one-sided."""

from __future__ import annotations

from datetime import date

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch52_own_ideas import days
from mandel.experiments.batch6_surf import _out

AUC, CPI, JOBS, FOMC = "treasury-auctions", "macro-release-cpi", "macro-release-employment-situation", "fomc-meetings"
LAST, JUDGE, BETA, DRAWS, CELL = "2026-10-22", "2014-01-01", 250, 4000, 5
NEED_2 = ["daily-history-TIP", "daily-history-IEF", AUC, CPI]
NEED_3 = ["daily-history-TLT", "daily-history-IEF", AUC, CPI, JOBS, FOMC]
NEED_4 = ["daily-history-IEF", AUC, CPI, JOBS, FOMC]


def auctions(archive, terms: tuple, tips: bool) -> list:
    """[(announcement date, auction date, term)] of one kind, reopenings kept."""
    return sorted({(v["announcemt_date"], v["auction_date"], v["original_security_term"]) for r in archive.load(AUC) if r["kind"] == "auction-announcement"
                   for v in (r["value"],) if v.get("announcemt_date") and v["original_security_term"] in terms and v["floating_rate"] != "Yes"
                   and (v["inflation_index_security"] == "Yes") == tips})


def month_ends(D: list, k: int = 3) -> set:
    """Indices of the last k sessions of each finished month."""
    ends = [i for i in range(len(D) - 1) if D[i][:7] != D[i + 1][:7]]
    return {i - q for i in ends for q in range(k)}


def series(leg: dict, base: dict, last: str = LAST, fixed: float = None) -> dict:
    """Sessions, daily returns of both and the trailing beta of the leg on the base as of each close."""
    D = sorted(d for d in set(leg) & set(base) if d <= last)
    a, b = (np.array([x[d][1] for d in D]) for x in (leg, base))
    ra, rb = np.r_[np.nan, a[1:] / a[:-1] - 1], np.r_[np.nan, b[1:] / b[:-1] - 1]
    beta = np.full(len(D), np.nan)
    for i in range(BETA, len(D)):
        x, y = rb[i - BETA + 1:i + 1], ra[i - BETA + 1:i + 1]
        beta[i] = fixed or np.cov(x, y, ddof=1)[0, 1] / x.var(ddof=1)
    return {"D": D, "ra": ra, "rb": rb, "beta": beta}


def windows(S: dict, A: list, hold_free: list, tail: int = 0) -> tuple:
    """(events, controls), each (entry index, exit index). ``hold_free``: sets of session indices no control may hold in (entry, exit]."""
    D = S["D"]
    at = lambda d: int(np.searchsorted(D, d))
    ev, busy = set(), set()
    for ann, auc, _ in A:
        e, q = at(ann), at(auc)
        if auc < D[0]:
            continue
        if q >= len(D) or D[q] != auc:                                  # after the last session, or a day the funds did not trade
            busy |= set(range(e + 1, min(q + 1, len(D))))
            continue
        busy |= {q} if tail else set(range(e + 1, q + 1))
        if q - 1 > e:
            ev.add((e, q - 1))
    bad = set().union(busy, *hold_free)
    wd = [date.fromisoformat(d).weekday() for d in D]
    want = {(wd[e], x - e) for e, x in ev}
    con = [(i, i + n) for i in range(len(D)) for w, n in want if wd[i] == w and i + n + tail < len(D)
           and not any(k in bad for k in range(i + 1, i + n + 1)) and not any(k in busy for k in range(i, i + n + tail + 1) if tail)]
    return sorted(ev), sorted(con)


def rows(S: dict, W: list, drop: set = frozenset(), lo: str = JUDGE, hi: str = "9999") -> list:
    """[(entry day, (weekday, length), residual in bp)]"""
    out = []
    for e, x in W:
        if lo <= S["D"][e] < hi and np.isfinite(S["beta"][e]):
            k = [q for q in range(e + 1, x + 1) if q not in drop]
            out.append((S["D"][e], (date.fromisoformat(S["D"][e]).weekday(), x - e), 1e4 * float(sum(S["ra"][q] - S["beta"][e] * S["rb"][q] for q in k))))
    return out


def excess(E: list, C: list, seed: int = 0, draws: int = DRAWS) -> dict:
    """Mean event residual less the mean of controls of the same weekday and length, with the month bootstrap and the placement null."""
    cells = sorted({c for _, c, _ in E})
    n = {c: sum(1 for r in C if r[1] == c) for c in cells}
    use = [r for r in E if n[r[1]] >= CELL]
    cells = [c for c in cells if n[c] >= CELL]
    if len(use) < 20:
        return {"n": len(use), "excess": None, "left_out": len(E) - len(use)}
    C = [r for r in C if r[1] in cells]
    mon = sorted({r[0][:7] for r in use + C})
    mi, ci = {m: i for i, m in enumerate(mon)}, {c: i for i, c in enumerate(cells)}
    es, en, cs, cn = (np.zeros((len(mon), len(cells))) for _ in range(4))
    for R, s, k in ((use, es, en), (C, cs, cn)):
        for d, c, v in R:
            s[mi[d[:7]], ci[c]] += v
            k[mi[d[:7]], ci[c]] += 1

    def stat(w):
        a, b, p, q = (w @ z for z in (es, en, cs, cn))
        with np.errstate(invalid="ignore", divide="ignore"):
            ref = np.where(q > 0, p / q, 0.0)
        return (a.sum(-1) - (b * ref).sum(-1)) / b.sum(-1)

    obs = float(stat(np.ones(len(mon))))
    rng = np.random.default_rng(seed)
    boot = stat(rng.multinomial(len(mon), np.full(len(mon), 1 / len(mon)), size=draws).astype(float))
    ref = {c: cs[:, ci[c]].sum() / cn[:, ci[c]].sum() for c in cells}
    order = lambda d: 12 * int(d[:4]) + int(d[5:7])
    place, near = np.zeros(draws), 0
    for d, c, _ in use:                                                 # one control for each event, from its own month, else the nearest month that has one
        gap = np.array([abs(order(r[0]) - order(d)) for r in C if r[1] == c])
        v = np.array([r[2] for r in C if r[1] == c])[gap == gap.min()]
        near += int(gap.min() == 0)
        place += rng.choice(v, draws) - ref[c]
    place /= len(use)
    return {"n": len(use), "left_out": len(E) - len(use), "controls": len(C), "event_mean": float(np.mean([r[2] for r in use])), "excess": obs, "se": float(boot.std(ddof=1)),
            "p_month": float(np.mean(boot - obs <= obs)), "p_place": float((1 + np.sum(place <= obs)) / (1 + draws)), "own_month": near}


def _halves(E: list, C: list) -> list:
    ds = sorted(r[0] for r in E)
    m = ds[len(ds) // 2]
    return [excess([r for r in E if r[0] < m], [r for r in C if r[0] < m]), excess([r for r in E if r[0] >= m], [r for r in C if r[0] >= m])]


def released(archive, name: str, D: list) -> set:
    pos = {d: i for i, d in enumerate(D)}
    key = "decision_day" if name == FOMC else "day"
    return {pos[r["value"][key]] for r in archive.load(name) if r["value"].get(key) in pos}


def _verdict(a: dict, h: list, min_n: int, more: bool = True) -> str:
    if a["n"] < min_n or a["excess"] is None:
        return "inconclusive"
    if a["excess"] <= -6 and max(a["p_month"], a["p_place"]) < 0.05 and all((x["excess"] or 0) < 0 for x in h) and more:
        return "supported"
    return "inconclusive" if a["excess"] < 0 else "not_supported"


def _say(a: dict) -> str:
    return "too few" if a["excess"] is None else f"{a['excess']:+.1f} bp (SE {a['se']:.1f}, p {a['p_month']:.2f} and {a['p_place']:.2f}, {a['n']} auctions)"


def b56_tips_concession(archive):
    if miss := _need(archive, NEED_2):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    S = series(days(archive, "TIP"), days(archive, "IEF"))
    D, A = S["D"], auctions(archive, ("5-Year", "10-Year", "30-Year"), True)
    cpi, pos = released(archive, CPI, D), {d: i for i, d in enumerate(D)}
    nominal = {pos[a[1]] for a in auctions(archive, ("2-Year", "3-Year", "5-Year", "7-Year", "10-Year", "20-Year", "30-Year"), False) if a[1] in pos}
    ev, con = windows(S, A, [cpi, month_ends(D)])
    has = lambda w, s: any(k in s for k in range(w[0] + 1, w[1] + 1))
    clean, dirty = [w for w in ev if not has(w, cpi)], [w for w in ev if has(w, cpi)]
    C = rows(S, con)
    E = rows(S, clean)
    a, h = excess(E, C), _halves(E, C)
    after = [(x + 1, x + 4) for _, x in ev if x + 4 < len(D)]
    res = {"judged": a, "halves": h, "cpi_windows": excess(rows(S, dirty), C), "with_a_nominal_auction": excess(rows(S, [w for w in clean if has(w, nominal)]), C),
           "without_one": excess(rows(S, [w for w in clean if not has(w, nominal)]), C), "before_2014": excess(rows(S, clean, lo="2003", hi=JUDGE), rows(S, con, lo="2003", hi=JUDGE)),
           "three_sessions_after_bp": float(np.mean([r[2] for r in rows(S, after)])), "net_of_3bp": None if a["excess"] is None else -a["excess"] - 3}
    return _out(res, a["n"], _verdict(a, h, 110), f"TIP less its IEF beta from a TIPS announcement to the eve of the auction, against like windows, 2014 to 2026-10: {_say(a)}; halves {h[0]['excess'] or 0:+.1f} and {h[1]['excess'] or 0:+.1f}; 2003 to 2013 {_say(res['before_2014'])}")


def b56_ten_year_concession(archive):
    if miss := _need(archive, NEED_3):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    T, I = days(archive, "TLT"), days(archive, "IEF")
    S, F = series(T, I), series(T, I, fixed=1.78)
    D = S["D"]
    ten = [a for a in auctions(archive, ("10-Year",), False)]
    pos = {d: i for i, d in enumerate(D)}
    long_ = {pos[a[1]] for a in auctions(archive, ("10-Year", "20-Year", "30-Year"), False) if a[1] in pos}
    jobs, fomc = released(archive, JOBS, D), released(archive, FOMC, D)
    ev, con = windows(S, ten, [month_ends(D)], tail=2)
    con = [w for w in con if not any(k in long_ for k in range(w[0], w[1] + 3))]
    E, C = rows(S, ev), rows(S, con)
    a, h = excess(E, C), _halves(E, C)
    q = excess(rows(S, ev, jobs), rows(S, con, jobs))
    res = {"judged": a, "halves": h, "without_the_payroll_session": q, "payroll_windows": sum(any(k in jobs for k in range(e + 1, x + 1)) for e, x in ev if D[e] >= JUDGE),
           "before_2014": excess(rows(S, ev, lo="2003", hi=JUDGE), rows(S, con, lo="2003", hi=JUDGE)), "from_2022": excess(rows(S, ev, lo="2022"), rows(S, con, lo="2022")),
           "without_fomc_windows": excess(rows(S, [w for w in ev if not any(k in fomc for k in range(w[0] + 1, w[1] + 1))]), C), "fixed_ratio": excess(rows(F, ev), rows(F, con)),
           "net_of_costs": None if a["excess"] is None else -a["excess"] - 3 - 30 * float(np.mean([x - e for e, x in ev])) / 252}
    more = q["excess"] is not None and q["excess"] <= -3 and max(q["p_month"], q["p_place"]) < 0.10
    return _out(res, a["n"], _verdict(a, h, 150, more), f"TLT less its IEF beta from a 10-year announcement to the eve of the auction, against like windows, 2014 to 2026-10: {_say(a)}; without the payroll session {_say(q)}; "
                f"halves {h[0]['excess'] or 0:+.1f} and {h[1]['excess'] or 0:+.1f}; 2003 to 2013 {_say(res['before_2014'])}")


def surprises(R: list, warm: int = 24) -> list:
    """[(auction date, term, surprise in past residual SDs)] from [(date, term, value)]: AR(3) on the term's earlier auctions only."""
    out = []
    for t in sorted({r[1] for r in R}):
        x = sorted((d, v) for d, u, v in R if u == t)
        y = np.array([v for _, v in x])
        for i in range(warm, len(y)):
            X = np.column_stack([np.ones(i - 3), y[2:i - 1], y[1:i - 2], y[:i - 3]])
            b, *_ = np.linalg.lstsq(X, y[3:i], rcond=None)
            sd = (y[3:i] - X @ b).std(ddof=4)
            out.append((x[i][0], t, float((y[i] - b @ [1, y[i - 1], y[i - 2], y[i - 3]]) / sd)))
    return sorted(out)


def slope(x, y, wk, seed: int = 0, draws: int = DRAWS) -> dict:
    """OLS slope of y on x with a week-clustered error and a wild bootstrap by week under a zero slope."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    _, k = np.unique(np.asarray(wk), return_inverse=True)
    G, u = k.max() + 1, x - x.mean()
    sxx = u @ u

    def fit(Y):
        b = Y @ u / sxx
        r = Y - Y.mean(-1, keepdims=True) - b[..., None] * u
        g = np.stack([np.bincount(k, z, G) for z in np.atleast_2d(r * u)])
        return b, np.sqrt((g ** 2).sum(-1)) / sxx
    b, se = fit(y[None])
    w = np.random.default_rng(seed).choice([-1.0, 1.0], (draws, G))[:, k]
    bb, ss = fit(y.mean() + w * (y - y.mean()))
    return {"n": int(x.size), "slope": float(b[0]), "se": float(se[0]), "t": float(b[0] / se[0]), "p_wild": float(np.mean(bb / ss >= b[0] / se[0]))}


def b56_bid_cover_surprise(archive):
    if miss := _need(archive, NEED_4):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    I = {d: v for d, v in days(archive, "IEF").items() if d <= LAST}
    D, C = sorted(I), np.array([I[d][1] for d in sorted(I)])
    pos = {d: i for i, d in enumerate(D)}
    V = [r["value"] for r in archive.load(AUC) if r["kind"] == "auction-result"]
    V = [v for v in V if v["inflation_index_security"] != "Yes" and v["floating_rate"] != "Yes" and v["original_security_term"] in ("7-Year", "10-Year", "20-Year", "30-Year")]
    raw = sorted({(v["auction_date"], v["original_security_term"], float(v["bid_to_cover_ratio"])) for v in V if v.get("bid_to_cover_ratio")})
    Z = surprises(raw)
    disp = {(d, t): z for d, t, z in surprises(sorted({(v["auction_date"], v["original_security_term"], float(v["high_yield"]) - float(v["avg_med_yield"])) for v in V if v.get("high_yield") and v.get("avg_med_yield")}))}
    flagged = released(archive, CPI, D) | released(archive, JOBS, D) | released(archive, FOMC, D) | month_ends(D)

    def table(Z, lo, hi="9999"):
        by = {}
        for d, t, z in Z:
            if lo <= d < hi and d in pos and pos[d] + 2 < len(D):
                by.setdefault(d, []).append(z)
        ds = sorted(by)
        return ds, np.array([np.mean(by[d]) for d in ds]), np.array([1e4 * (C[pos[d] + 2] / C[pos[d]] - 1) for d in ds]), ["%d-%02d" % date.fromisoformat(d).isocalendar()[:2] for d in ds]
    ds, x, y, wk = table(Z, JUDGE)
    a = slope(x, y, wk)
    rng, J, hit = np.random.default_rng(1), [z for z in Z if z[0] >= JUDGE], 0
    terms = {t: [i for i, z in enumerate(J) if z[1] == t] for t in {z[1] for z in J}}
    for _ in range(1000):
        v = np.array([z[2] for z in J])
        for ix in terms.values():
            v[ix] = v[rng.permutation(ix)]
        _, xs, ys, _ = table([(d, t, s) for (d, t, _), s in zip(J, v)], JUDGE)
        hit += np.cov(xs, ys, ddof=1)[0, 1] / xs.var(ddof=1) >= a["slope"]
    a["p_shuffle"] = (1 + hit) / 1001
    m = len(ds) // 2
    h = [slope(x[:m], y[:m], wk[:m], draws=200), slope(x[m:], y[m:], wk[m:], draws=200)]
    calm = [i for i, d in enumerate(ds) if not {pos[d], pos[d] + 1, pos[d] + 2} & flagged]
    o = table(Z, "2002-08", JUDGE)
    both = [(z, disp[(d, t)], 1e4 * (C[pos[d] + 2] / C[pos[d]] - 1)) for d, t, z in J if (d, t) in disp and d in pos and pos[d] + 2 < len(D)]
    M = np.array(both) if len(both) > 30 else None
    side = np.where(x > .5, 1, np.where(x < -.5, -1, 0))
    net = (side * y - 2)[side != 0]
    res = {"judged": a, "auctions": len(J), "halves": h, "without_flagged_days": slope(x[calm], y[calm], [wk[i] for i in calm], draws=200), "before_2014": slope(*o[1:], draws=200) if len(o[0]) > 30 else None,
           "with_bid_dispersion": None if M is None else [float(v) for v in np.linalg.lstsq(np.column_stack([np.ones(len(M)), M[:, :2]]), M[:, 2], rcond=None)[0][1:]],
           "trade_line_net_bp": {"n": int(net.size), "mean": float(net.mean()), "t": float(net.mean() / net.std(ddof=1) * np.sqrt(net.size))}}
    ok = a["slope"] >= 5 and max(a["p_wild"], a["p_shuffle"]) < 0.05 and min(z["slope"] for z in h) > 0
    v = "inconclusive" if a["n"] < 450 else "supported" if ok else "not_supported"
    return _out(res, a["n"], v, f"IEF over the two sessions after 7 to 30-year auctions per SD of bid-to-cover surprise, 2014 to 2026-10: {a['slope']:+.1f} bp (SE {a['se']:.1f}, p {a['p_wild']:.2f} and {a['p_shuffle']:.2f}, {a['n']} days); "
                f"halves {h[0]['slope']:+.1f} and {h[1]['slope']:+.1f}; trade line net {res['trade_line_net_bp']['mean']:+.1f} bp (n {net.size})")


HARNESSES = {"b56_tips_concession": b56_tips_concession, "b56_ten_year_concession": b56_ten_year_concession, "b56_bid_cover_surprise": b56_bid_cover_surprise}
THEORY_MAP = {"T-1172": "b56_tips_concession", "T-1173": "b56_ten_year_concession", "T-1174": "b56_bid_cover_surprise"}
BUNDLES = {"b56_tips_concession": NEED_2, "b56_ten_year_concession": NEED_3, "b56_bid_cover_surprise": NEED_4}
