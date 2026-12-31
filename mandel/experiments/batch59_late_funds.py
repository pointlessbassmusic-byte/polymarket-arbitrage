"""Batch 59, 2026-12-31: T-1207 to T-1213, funds of loans, junk bonds and high-yield municipals whose daily value may run late. Written before any return was read.

The fund list is the registered fallback (the SEC file answers 403 here): known survivors, one share class each, so every verdict says so, and values are not
checked against shareholder reports. Readings fixed here. Sessions are SPY's. A distribution above 1% of the value counts on its own day as a true fall;
smaller ones are spread over the month's sessions. T-1213's part A judges 2016 to 2026, the years the tests use, and prints earlier ones. The trend signal is taken on
the class index, its average being that of the last three month ends with the current one. The Holm family is T-1208, T-1209 and T-1211, the last with the larger of its two p values.
Upper and lower 90% bounds are the ends of a two-sided 90% interval. Replication starts in 2003, when IEF exists for every month."""

from __future__ import annotations

from datetime import date

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch6_surf import _out

FUNDS = {"loan": ("FFRHX", "PRFRX", "EIBLX", "LFRAX", "BFRAX"), "junk": ("PRHYX", "VWEHX", "SPHIX", "FHIIX"), "muni": ("NHMAX", "PRFHX", "ABHYX", "ORNAX", "MMHYX")}
TWIN = {"loan": "BKLN", "junk": "HYG", "muni": "HYD"}
ALL = [s for v in FUNDS.values() for s in v]
OWN = ("SRLN", "JNK", "SJNK", "HYMB")
P_, E_, NAV = "daily-history-{}".format, "daily-events-{}".format, "ssga-nav-history-{}".format
NEED = [P_(s) for s in (*ALL, "VFINX", *TWIN.values(), "SPY", "IEF")] + [E_(s) for s in (*ALL, "VFINX")] + ["fred-DTB3"]
NEED_OWN = [f(s) for s in OWN for f in (P_, E_, NAV)] + [P_("SPY"), P_("IEF")]
START, LAST, FIRST = "2016-01", "2026-11", "2000-08-31"
Z90, WAIT, NOTE = 1.645, 31, "hand list, survivors only; values not checked against reports"


def norm_p(t: float) -> float:
    from scipy.special import ndtr
    return float(ndtr(-t))


def ols(y, X, lag: int, keep=0) -> dict:
    """Slope(s) with Newey-West errors; ``keep`` a column or a weight vector over columns."""
    ok = np.isfinite(y) & np.isfinite(X).all(1)
    y, X = y[ok], X[ok]
    V = np.linalg.inv(X.T @ X)
    b = V @ (X.T @ y)
    G = X * (y - X @ b)[:, None]
    S = G.T @ G
    for k in range(1, lag + 1):
        A = G[k:].T @ G[:-k]
        S += (1 - k / (lag + 1)) * (A + A.T)
    w = np.eye(X.shape[1])[keep] if np.isscalar(keep) else np.asarray(keep, float)
    m, se = float(w @ b), float(np.sqrt(w @ V @ S @ V @ w))
    return {"n": len(y), "b": m, "se": se, "t": m / se, "low90": m - Z90 * se, "high90": m + Z90 * se, "coef": b.tolist()}


def panel_ols(y, X, day, lag: int, keep: int = 0) -> dict:
    """Pooled slope, errors from daily sums with Newey-West lags over sessions."""
    V = np.linalg.inv(X.T @ X)
    b = V @ (X.T @ y)
    G = np.zeros((day.max() + 1, X.shape[1]))
    np.add.at(G, day, X * (y - X @ b)[:, None])
    S = G.T @ G
    for k in range(1, lag + 1):
        A = G[k:].T @ G[:-k]
        S += (1 - k / (lag + 1)) * (A + A.T)
    se = float(np.sqrt((V @ S @ V)[keep, keep]))
    return {"n": len(y), "days": len(np.unique(day)), "b": float(b[keep]), "se": se, "t": float(b[keep] / se), "low90": float(b[keep] - Z90 * se), "high90": float(b[keep] + Z90 * se)}


def total_returns(v: np.ndarray, div: np.ndarray, month: np.ndarray) -> dict:
    """raw change, total return with small distributions spread over the month, the same with last month's rate, and days of a large distribution."""
    prev = np.r_[np.nan, v[:-1]]
    raw = v / prev - 1
    big = div > 0.01 * np.nan_to_num(prev, nan=np.inf)
    n = np.bincount(month)
    rate = np.bincount(month, np.where(big, 0, div)) / np.maximum(n, 1)
    lump = np.where(big, div, 0)
    est = np.r_[0, rate[:-1]]
    return {"raw": raw, "tot": raw + (rate[month] + lump) / prev, "est": raw + (est[month] + lump) / prev, "big": big}


def mean_of(rows: list) -> np.ndarray:
    A = np.array(rows)
    n = np.isfinite(A).sum(0)
    return np.where(n > 0, np.nansum(A, 0) / np.maximum(n, 1), np.nan)


def load(archive) -> dict:
    px = lambda s, f: {r["observed_at"][:10]: r["value"][f] for r in archive.load(P_(s)) if r["value"].get(f)}
    D = sorted(d for d in px("SPY", "close") if d >= FIRST)
    at = {d: i for i, d in enumerate(D)}
    def line(q):
        v = np.full(len(D), np.nan)
        for d, x in q.items():
            if d in at:
                v[at[d]] = x
        return v
    ym = [d[:7] for d in D]
    M = sorted(set(ym))
    month = np.array([M.index(x) for x in ym])
    ret = lambda v: v / np.r_[np.nan, v[:-1]] - 1
    out = {"D": D, "M": M, "month": month, "fund": {}, "etf": {s: ret(line(px(s, "adjclose"))) for s in (*TWIN.values(), "SPY", "IEF")}}
    for s in (*ALL, "VFINX"):
        raw = px(s, "close")
        v, div = line(raw), np.zeros(len(D))
        for r in archive.load(E_(s)):
            if r["kind"] == "dividend" and r["value"]["ex_date"] in at:
                div[at[r["value"]["ex_date"]]] += r["value"]["amount"]
        span = np.flatnonzero(np.isfinite(v))
        f = {**total_returns(v, div, month), "v": v, "div": div, "adj": ret(line(px(s, "adjclose"))), "cover": len(span) / (span[-1] - span[0] + 1)}
        out["fund"][s] = f
    use = {c: [s for s in FUNDS[c] if out["fund"][s]["cover"] >= 0.95] for c in FUNDS}
    out["use"] = use
    for k in ("raw", "tot", "est"):
        out[k] = {c: mean_of([np.where(out["fund"][s]["big"], np.nan, out["fund"][s][k]) if k == "raw" else out["fund"][s][k] for s in use[c]]) for c in use}
    q = sorted((r["value"]["day"], r["value"]["value"]) for r in archive.load("fred-DTB3") if r["value"]["value"] is not None)
    days = [d for d, _ in q]
    y = np.array([q[max(np.searchsorted(days, d) - 1, 0)][1] for d in D]) / 100
    gap = np.r_[1, [(date.fromisoformat(b) - date.fromisoformat(a)).days for a, b in zip(D, D[1:])]]
    out["bill"], out["gap"] = y * gap / 360, gap
    return out


def lagcorr(x, y, k: int) -> float:
    """Correlation of the fund's change on t with the twin's return on t - k (k below zero is a value that knows tomorrow)."""
    a, b = (x[k:], y[:len(y) - k]) if k >= 0 else (x[:k], y[-k:])
    ok = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(a[ok], b[ok])[0, 1]) if ok.sum() > 100 else float("nan")


def audit(W: dict) -> dict:
    yr = np.array([int(d[:4]) for d in W["D"]])
    pick = lambda v, y: np.where(yr == y, v, np.nan)
    T, fails = {}, []
    for c in FUNDS:
        x, e = W["raw"][c], W["etf"][TWIN[c]]
        T[c] = {}
        for y in range(2003, 2027):
            q = {k: lagcorr(pick(x, y), e, k) for k in range(-2, 3)}
            if np.isfinite(q[0]):
                T[c][y] = {str(k): round(v, 3) for k, v in q.items()}
                if y >= 2016 and not q[-1] < 0.5 * max(q[0], q[1]):
                    fails.append(f"{c} {y}")
    late = yr >= 2016
    sp = {str(k): lagcorr(np.where(late, W["fund"]["VFINX"]["raw"], np.nan), W["etf"]["SPY"], k) for k in range(-2, 3)}
    whole = {c: {str(k): lagcorr(np.where(late, W["raw"][c], np.nan), W["etf"][TWIN[c]], k) for k in range(-2, 3)} for c in FUNDS}
    div = {}
    for c in FUNDS:
        F = [W["fund"][s] for s in W["use"][c]]
        k = [np.flatnonzero((f["div"] > 0) & ~f["big"] & late & np.isfinite(f["raw"]) & np.isfinite(f["adj"])) for f in F]
        div[c] = {"adjusted_less_raw_bp": float(np.median(np.concatenate([1e4 * (f["adj"] - f["raw"])[j] for f, j in zip(F, k)]))), "raw_change_dollars": float(np.median(np.concatenate([np.diff(f["v"], prepend=np.nan)[j] for f, j in zip(F, k)])))}
    ok = not fails and max(sp, key=lambda q: abs(sp[q])) == "0" and all(d["adjusted_less_raw_bp"] >= 20 and abs(d["raw_change_dollars"]) <= 0.0101 for d in div.values())
    jump = {s: int(np.nansum((np.abs(f["raw"]) > 0.04) & (np.sign(f["raw"]) != np.sign(np.r_[f["raw"][1:], np.nan])) & (np.abs(np.r_[f["raw"][1:], np.nan]) > 0.03) & late)) for s, f in W["fund"].items()}
    return {"opens": bool(ok), "lead_failures": fails, "by_year": T, "2016_2026": whole, "sp500_fund": sp, "dividend_days": div, "jumps_that_reverse": jump, "left_out": [s for c in FUNDS for s in FUNDS[c] if s not in W["use"][c]],
            "unchanged_share": {s: float(np.mean(f["raw"][late & np.isfinite(f["raw"])] == 0)) for s, f in W["fund"].items()}}


def opened(archive):
    """(data, audit) or a stop."""
    if miss := _need(archive, NEED):
        return None, _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    W = load(archive)
    A = audit(W)
    if not A["opens"]:
        return None, _out({"audit": {k: A[k] for k in ("lead_failures", "sp500_fund", "dividend_days")}}, 0, "inconclusive", "the check of the fund values (T-1213, part A) did not pass, so nothing was read")
    return W, None


def monthly(W: dict, r: np.ndarray) -> np.ndarray:
    """Compounded by month; NaN when a session is missing."""
    s = np.bincount(W["month"], np.log1p(np.nan_to_num(r)), len(W["M"]))
    return np.where(np.bincount(W["month"], ~np.isfinite(r), len(W["M"])) > 0, np.nan, np.expm1(s))


def trend(W: dict, tot, est) -> np.ndarray:
    """By month m: is the month-end index above the mean of the last three? NaN without three."""
    m, e = monthly(W, tot), monthly(W, est)
    out = np.full(len(m), np.nan)
    for i in range(2, len(m)):
        if np.isfinite([m[i - 1], e[i]]).all():
            now, two = (1 + m[i - 1]) * (1 + e[i]), 1.0
            out[i] = now > (now + 1 + m[i - 1] + two) / 3
    return out


def hold(W: dict, sig, r, cost: float = 0.0, wait: int = WAIT, skip: int = 0) -> tuple:
    """(daily return, position, switches). Month m's signal trades at the value of session 1 + skip of m + 1, or the first one ``wait`` days after the last trade."""
    D, mo = [date.fromisoformat(d).toordinal() for d in W["D"]], W["month"]
    n = len(D)
    nth = np.zeros(n, int)
    for i in range(1, n):
        nth[i] = nth[i - 1] + 1 if mo[i] == mo[i - 1] else 0
    out, P, sw, pos, last = np.zeros(n), np.zeros(n), 0, None, -10 ** 6
    for i in range(n):
        out[i] = (r[i] if pos else W["bill"][i] - 0.001 * W["gap"][i] / 365)
        P[i] = bool(pos)
        m = mo[i] - 1 if nth[i] >= skip else mo[i] - 2
        s = sig[m] if m >= 0 else np.nan
        if np.isfinite(s) and np.isfinite(r[i]) and bool(s) != bool(pos) and (pos is None or D[i] - last >= wait):
            if pos is not None or s:
                out[i] -= cost
                sw += 1
                last = D[i]
            pos = bool(s)
        elif pos is None and np.isfinite(s):
            pos = bool(s)
    return out, P, sw


def window(W, a=START, b=LAST) -> np.ndarray:
    return np.array([a <= m <= b for m in W["M"]])


def excess(W, r) -> np.ndarray:
    return monthly(W, r) - monthly(W, W["bill"])


def alpha(y, xs: list, k) -> dict:
    """Yearly intercept in percent, Newey-West 3."""
    X = np.column_stack([np.ones(k.sum()), *[x[k] for x in xs]])
    a = ols(y[k], X, 3)
    return {"n": a["n"], "a_year": 1200 * a["b"], "t": a["t"], "low90": 1200 * a["low90"], "high90": 1200 * a["high90"], "betas": a["coef"][1:]}


def arms(W: dict, wait: int = WAIT, skip: int = 0) -> dict:
    """Monthly excess returns of rule and always held, by class, for funds and twins."""
    F, B, FE, BE, info = [], [], [], [], {}
    for c in FUNDS:
        s = trend(W, W["tot"][c], W["est"][c])
        r, p, n = hold(W, s, W["tot"][c], wait=wait, skip=skip)
        F.append(excess(W, r)); B.append(excess(W, W["tot"][c]))
        e = W["etf"][TWIN[c]]
        se = trend(W, e, e)
        q, _, ne = hold(W, se, e, 0.0005, wait, skip)
        FE.append(excess(W, q)); BE.append(excess(W, e))
        k = np.array([d >= START for d in W["D"]])
        info[c] = {"time_in": float(p[k].mean()), "switches": n, "twin_switches": ne, "cross": {"fund_signal_on_twin": excess(W, hold(W, s, e, 0.0005, wait, skip)[0]), "twin_signal_on_fund": excess(W, hold(W, se, W["tot"][c], 0, wait, skip)[0])}}
    return {"F": np.array(F), "B": np.array(B), "FE": np.array(FE), "BE": np.array(BE), "info": info}


CRASH = ("2020-03", "2020-04", "2020-05", "2020-06")


def family(W: dict) -> dict:
    """The three tests of the family, together because Holm needs all three p values."""
    A, k = arms(W), window(W)
    mk = [excess(W, W["etf"][s]) for s in ("IEF", "SPY")]
    calm = k & ~np.isin(W["M"], CRASH)
    y, x, ye, xe = (A[q].mean(0) for q in ("F", "B", "FE", "BE"))
    f, e = alpha(y, [x, *mk], k), alpha(ye, [xe, *mk], k)
    Z = [np.column_stack([np.ones(k.sum()), q[k], *[m[k] for m in mk]]) for q in (x, xe)]
    ix = (np.random.default_rng(1209).integers(k.sum(), size=(5000, (k.sum() + 5) // 6))[:, :, None] + np.arange(6)).reshape(5000, -1)[:, :k.sum()] % k.sum()
    ic = lambda y, X, i: np.linalg.lstsq(X[i], y[k][i], rcond=None)[0][0]
    d = 1200 * np.array([ic(y, Z[0], i) - ic(ye, Z[1], i) for i in ix])
    diff = {"a_year": f["a_year"] - e["a_year"], "low90": float(np.quantile(d, 0.05)), "high90": float(np.quantile(d, 0.95)), "p": float((d <= 0).mean())}
    lead = junk_lead(W, k, calm)
    p = {"T-1208": norm_p(f["t"]), "T-1209": diff["p"], "T-1211": max(norm_p(lead["slope"]["t"]), norm_p(lead["rule"]["t"]))}
    order, passed, alive = sorted(p, key=p.get), {}, True
    for i, q in enumerate(order):
        alive = alive and p[q] < 0.05 / (3 - i)
        passed[q] = alive
    return {"A": A, "k": k, "calm": calm, "mk": mk, "fund": f, "etf": e, "diff": diff, "lead": lead, "p": p, "holm": passed}


def junk_lead(W: dict, k, calm) -> dict:
    j, l = excess(W, W["tot"]["junk"]), excess(W, W["tot"]["loan"])
    mo = W["month"]
    nth = np.zeros(len(mo), int)
    for i in range(1, len(mo)):
        nth[i] = nth[i - 1] + 1 if mo[i] == mo[i - 1] else 0
    back = lambda x: np.r_[np.nan, x[:-1]]
    bills = lambda x: monthly(W, np.where(nth >= 2, x, 0)) - monthly(W, np.where(nth >= 2, W["bill"], 0))     # from the value of the second session on
    def slope(y, m):
        a = ols(y[m], np.column_stack([back(j)[m], back(l)[m], np.ones(m.sum())]), 3)
        return {q: a[q] for q in ("n", "b", "t", "low90", "high90")}
    sig = np.where(np.isfinite(j), j > 0, np.nan)
    rule, _, n = hold(W, sig, W["tot"]["loan"])
    etf, _, _ = hold(W, sig, W["etf"]["BKLN"], 0.0005)
    old = window(W, "2003-01", "2015-12")
    return {"slope": slope(bills(W["tot"]["loan"]), k), "slope_calm": slope(bills(W["tot"]["loan"]), calm), "slope_full_month": slope(l, k), "slope_2003_2015": slope(bills(W["tot"]["loan"]), old), "slope_bkln": slope(bills(W["etf"]["BKLN"]), k),
            "rule": alpha(excess(W, rule), [l], k), "rule_calm": alpha(excess(W, rule), [l], calm), "rule_bkln": alpha(excess(W, etf), [excess(W, W["etf"]["BKLN"])], k), "switches": n}


def b59_value_audit(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    W = load(archive)
    A = audit(W)
    n = sum(d >= "2016" for d in W["D"])
    w = A["2016_2026"]
    v = "not_supported" if not A["opens"] else "inconclusive"
    return _out(A, n, v, f"part A {'passes and opens the fund tests' if A['opens'] else 'fails'}: value change against the ETF of the day after, the same day and the day before, 2016 to 2026: " + "; ".join(f"{c} {q['-1']:.2f}, {q['0']:.2f}, {q['1']:.2f}" for c, q in w.items())
                + f"; S&P 500 fund {A['sp500_fund']['-1']:.2f}, {A['sp500_fund']['0']:.2f}, {A['sp500_fund']['1']:.2f}; class years with a lead signal: {', '.join(A['lead_failures']) or 'none'}. Part B, 100 period ends against shareholder reports, needs the SEC's files and has not been done")


def b59_trend_31_days(archive):
    W, stop = opened(archive)
    if stop:
        return stop
    f = family(W)
    A, k, mk, a = f["A"], f["k"], f["mk"], f["fund"]
    calm = alpha(A["F"].mean(0), [A["B"].mean(0), *mk], f["calm"])
    long, late = arms(W, 91), arms(W, skip=1)
    pool = lambda q, kk=k: alpha(q["F"].mean(0), [q["B"].mean(0), *mk], kk)
    res = {"pooled": a, "calm": calm, "by_class": {c: alpha(A["F"][i], [A["B"][i], *mk], k) for i, c in enumerate(FUNDS)}, "hold_91_days": pool(long), "one_session_later": pool(late), "2003_2015": pool(A, window(W, "2003-01", "2015-12")),
           "p": f["p"], "holm": f["holm"], "info": {c: {q: x for q, x in v.items() if q != "cross"} for c, v in A["info"].items()}, "list": "hand list"}
    good = a["a_year"] >= 1.5 and a["t"] >= 1.65 and f["holm"]["T-1208"] and calm["a_year"] > 0
    v = "inconclusive" if a["n"] < 130 else "supported" if good else "not_supported" if a["high90"] < 1.5 else "inconclusive"
    return _out(res, a["n"], v, f"holding loan, junk and high-yield municipal funds only above their three-month trend, 31 days at least, 2016-01 to 2026-11: {a['a_year']:+.2f}% a year over holding them always ({a['low90']:+.2f} to {a['high90']:+.2f}, t {a['t']:.1f}); without March to June 2020 {calm['a_year']:+.2f}%; "
                + ", ".join(f"{c} {q['a_year']:+.2f}%" for c, q in res["by_class"].items()) + f"; one session later {res['one_session_later']['a_year']:+.2f}%; 2003 to 2015 {res['2003_2015']['a_year']:+.2f}% (t {res['2003_2015']['t']:.1f}). {NOTE}")


def b59_fund_less_twin(archive):
    W, stop = opened(archive)
    if stop:
        return stop
    f = family(W)
    d, e, A, k, mk = f["diff"], f["etf"], f["A"], f["k"], f["mk"]
    cross = {q: alpha(np.mean([A["info"][c]["cross"][q] for c in FUNDS], 0), [(A["BE"] if q == "fund_signal_on_twin" else A["B"]).mean(0), *mk], k) for q in ("fund_signal_on_twin", "twin_signal_on_fund")}
    good = d["a_year"] >= 1 and f["holm"]["T-1209"]
    v = "inconclusive" if e["n"] < 130 else "supported" if good else "not_supported" if d["high90"] < 1 and e["t"] >= 1.65 else "inconclusive"
    return _out({"difference": d, "fund": f["fund"], "etf": e, **cross, "p": f["p"], "holm": f["holm"]}, e["n"], v, f"the same rule on funds {f['fund']['a_year']:+.2f}% a year, on their ETF twins {e['a_year']:+.2f}% (t {e['t']:.1f}) after 5 bp a side: difference {d['a_year']:+.2f} ({d['low90']:+.2f} to {d['high90']:+.2f}); "
                f"fund signal on the ETF {cross['fund_signal_on_twin']['a_year']:+.2f}%, ETF signal on the fund {cross['twin_signal_on_fund']['a_year']:+.2f}%. {NOTE}")


def b59_junk_leads_loans(archive):
    W, stop = opened(archive)
    if stop:
        return stop
    f = family(W)
    L = f["lead"]
    s, c, r = L["slope"], L["slope_calm"], L["rule"]
    good = s["t"] >= 2 and c["t"] >= 2 and r["a_year"] >= 1 and r["t"] >= 1.65 and f["holm"]["T-1211"]
    v = "inconclusive" if s["n"] < 130 else "supported" if good else "not_supported" if s["high90"] < 0 or r["high90"] < 1 else "inconclusive"
    return _out({**L, "p": f["p"], "holm": f["holm"]}, s["n"], v, f"loan funds' next month (from the second session) on junk funds' month: slope {s['b']:+.2f} (t {s['t']:.1f}), without March to June 2020 {c['b']:+.2f} (t {c['t']:.1f}), on BKLN {L['slope_bkln']['b']:+.2f} (t {L['slope_bkln']['t']:.1f}); "
                f"holding loans only after a good junk month {r['a_year']:+.2f}% a year ({r['low90']:+.2f} to {r['high90']:+.2f}, t {r['t']:.1f}); 2003 to 2015 slope {L['slope_2003_2015']['b']:+.2f}. {NOTE}")


def lagged(x: np.ndarray, k: int) -> np.ndarray:
    return x if k == 0 else np.r_[np.full(k, np.nan), x[:-k]]


def b59_day_finished_later(archive):
    W, stop = opened(archive)
    if stop:
        return stop
    D = np.array(W["D"])
    def fit(y, twin, k, spy=True):
        X = [lagged(W["etf"][twin], j) for j in range(6)] + [lagged(W["etf"][s], j) for s in (("IEF", "SPY") if spy else ("IEF",)) for j in (0, 1)] + [np.ones(len(D))]
        X = np.column_stack(X)[k]
        w = lambda *js: [1.0 if i in js else 0.0 for i in range(X.shape[1])]
        a = ols(y[k], X, 10, w(2, 3, 4, 5))
        b = a["coef"][:6]
        return {"n": a["n"], "lags": b, "late_sum": a["b"], "t": a["t"], "lag1": b[1], "after_day_share": sum(b[1:]) / sum(b)}
    P = {"all": ("2016", "2027"), "2016_2019": ("2016", "2020"), "2020": ("2020", "2021"), "2021_2022_08": ("2021", "2022-09"), "from_2022_09": ("2022-09", "2027")}
    k = {q: (D >= a) & (D < b) for q, (a, b) in P.items()}
    res = {c: {q: fit(W["raw"][c], TWIN[c], kk) for q, kk in k.items()} for c in FUNDS}
    res["sp500_fund"] = fit(W["fund"]["VFINX"]["tot"], "SPY", k["all"], spy=False)
    good = [c for c in FUNDS if res[c]["all"]["late_sum"] > 0 and res[c]["all"]["t"] >= 3]
    keep = [c for c in good if res[c]["from_2022_09"]["late_sum"] > 0]
    share = res["loan"]["all"]["after_day_share"]
    n = min(res[c]["all"]["n"] for c in FUNDS)
    v = "inconclusive" if n < 2500 or abs(res["sp500_fund"]["t"]) >= 3 else "supported" if len(keep) >= 2 and share >= 1 / 3 else "not_supported"
    return _out(res, n, v, "fund value change on the ETF's return two to five days before, sum of slopes: " + "; ".join(f"{c} {res[c]['all']['late_sum']:+.3f} (t {res[c]['all']['t']:.1f}), since 2022-09 {res[c]['from_2022_09']['late_sum']:+.3f}, share after the day {100 * res[c]['all']['after_day_share']:.0f}%" for c in FUNDS)
                + f"; S&P 500 fund {res['sp500_fund']['late_sum']:+.3f} (t {res['sp500_fund']['t']:.1f}). A measurement, no trade. {NOTE}")


def savings(r, e, bill, shift: int = 1, wait: int = 5) -> np.ndarray:
    """bp saved by a buyer who starts on each session and waits, up to the fifth, while the twin's two-day return to ``shift`` sessions ago is below zero."""
    two = np.log1p(e) + lagged(np.log1p(e), 1)
    see = lagged(two, shift) if shift else two
    n, out = len(r), np.full(len(r), np.nan)
    g = np.log1p(r) - np.log1p(bill)
    for s in range(n - wait):
        if not np.isfinite(see[s:s + wait]).all() or not np.isfinite(g[s + 1:s + wait]).all():
            continue
        j = next((i for i in range(wait - 1) if see[s + i] >= 0), wait - 1)
        out[s] = -1e4 * g[s + 1:s + j + 1].sum()
    return out


def b59_wait_to_buy(archive):
    W, stop = opened(archive)
    if stop:
        return stop
    D = np.array(W["D"])
    k = D >= "2016"
    def arm(shift):
        F = np.array([savings(W["tot"][c], W["etf"][TWIN[c]], W["bill"], shift) for c in FUNDS])
        T = np.array([savings(W["etf"][TWIN[c]], W["etf"][TWIN[c]], W["bill"], shift) for c in FUNDS])
        return F, T
    m = lambda x, kk: {q: v for q, v in ols(x[kk], np.ones((kk.sum(), 1)), 10).items() if q != "coef"}
    F, T = arm(1)
    f, d = m(F.mean(0), k), m((F - T).mean(0), k)
    calm = m(F.mean(0), k & ~np.char.startswith(D, "2020"))
    L, _ = arm(0)
    first = np.r_[True, W["month"][1:] != W["month"][:-1]]
    sp = savings(W["fund"]["VFINX"]["tot"], W["etf"]["SPY"], W["bill"])
    res = {"saving_bp": f, "less_twin_bp": d, "without_2020": calm, "by_class": {c: m(F[i], k) for i, c in enumerate(FUNDS)}, "same_day_move": m(L.mean(0), k), "month_starts": m(F.mean(0), k & first), "sp500_fund": m(sp, k), "sp500_etf": m(savings(W["etf"]["SPY"], W["etf"]["SPY"], W["bill"]), k)}
    good = f["b"] >= 3 and f["t"] >= 1.96 and d["b"] > 0 and d["t"] >= 1.96 and calm["b"] > 0
    v = "inconclusive" if f["n"] < 2500 else "supported" if good else "not_supported" if f["high90"] < 3 else "inconclusive"
    return _out(res, f["n"], v, f"waiting up to five sessions to buy while the ETF is falling saves {f['b']:+.1f} bp ({f['low90']:+.1f} to {f['high90']:+.1f}, t {f['t']:.1f}), {d['b']:+.1f} bp more than on the ETF itself (t {d['t']:.1f}); without 2020 {calm['b']:+.1f}; "
                + ", ".join(f"{c} {q['b']:+.1f}" for c, q in res["by_class"].items()) + f"; S&P 500 fund {res['sp500_fund']['b']:+.1f}. {NOTE}")


def own_panel(archive) -> dict:
    """Rows of (fund, session, gap, own returns, hedged next five days, value's next five days, discount facts) with no ex-date from t - 1 to t + 5."""
    q = {s: {r["observed_at"][:10]: r["value"] for r in archive.load(P_(s))} for s in (*OWN, "SPY", "IEF")}
    D = [d for d in sorted(q["SPY"]) if d >= "2007-12-01" and d in q["IEF"]]
    n = len(D)
    col = lambda s, f: np.array([np.log(q[s][d][f]) if d in q[s] and q[s][d].get(f) else np.nan for d in D])
    adj = lambda s: (col(s, "adjclose"), col(s, "open") + col(s, "adjclose") - col(s, "close"))
    H = [adj(s) for s in ("SPY", "IEF")]
    out = []
    for j, s in enumerate(OWN):
        c, o, a = col(s, "close"), col(s, "open"), col(s, "adjclose")
        nav = {r["value"]["day"]: r["value"]["nav"] for r in archive.load(NAV(s))}
        v, ex = np.array([np.log(nav[d]) if d in nav else np.nan for d in D]), np.zeros(n, bool)
        for r in archive.load(E_(s)):
            if r["kind"] == "split":
                v[np.array(D) < r["value"]["ex_date"]] -= np.log(r["value"]["numerator"] / r["value"]["denominator"])
            ex |= np.array(D) == r["value"]["ex_date"]
        prem = c - v
        for t in range(521, n - 5):
            if D[t] < "2013-04" or ex[t - 1:t + 6].any() or not np.isfinite([c[t - 2], c[t - 1], c[t], v[t - 1], v[t], v[t + 5], o[t + 1], c[t + 5]]).all():
                continue
            w = np.arange(t - 520, t + 1, 5)
            y, X = np.diff(a[w]), np.column_stack([np.diff(h[0][w]) for h in H] + [np.ones(104)])
            if not np.isfinite(y).all():
                continue
            b = np.linalg.lstsq(X, y, rcond=None)[0]
            hedge = lambda start: sum(b[i] * (h[0][t + 5] - (h[1][t + 1] if start else h[0][t])) for i, h in enumerate(H))
            back = prem[t - 252:t]
            wide = np.isfinite(back).sum() > 200 and prem[t] < np.nanquantile(back, 0.05)
            out.append((j, t, (v[t] - v[t - 1]) - (c[t] - c[t - 1]), c[t] - c[t - 1], c[t - 1] - c[t - 2], c[t + 5] - o[t + 1] - hedge(True), c[t + 5] - c[t] - hedge(False), v[t + 5] - v[t], wide, prem[t] - np.nanmedian(back), c[t + 5] - c[t], int(D[t][:4]) * 100 + int(D[t][5:7])))
    return np.array(out, float)


def b59_value_leads_own_etf(archive):
    if miss := _need(archive, NEED_OWN):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    R = own_panel(archive)
    def fit(R, y, sign=1, lag=5):
        X = np.column_stack([sign * R[:, 2], R[:, 3], R[:, 4], *[(R[:, 0] == j) for j in range(4) if (R[:, 0] == j).any()]])
        return panel_ols(R[:, y], X, R[:, 1].astype(int), lag)
    a, b = fit(R, 5), fit(R, 7, -1)
    calm = R[(R[:, 11] < 202003) | (R[:, 11] > 202006)]
    W = R[R[:, 8] == 1]
    g = -W[:, 9].mean()
    wide = panel_ols(W[:, 5], np.ones((len(W), 1)), W[:, 1].astype(int), 5)
    res = {"value_to_price": a, "price_to_value": b, "from_the_same_close": fit(R, 6), "calm": {"value_to_price": fit(calm, 5), "price_to_value": fit(calm, 7, -1)}, "one_window_at_a_time": fit(R[R[:, 1] % 5 == 0], 5, lag=0), "by_fund": {s: fit(R[R[:, 0] == j], 5) for j, s in enumerate(OWN)},
           "wide_discount": {**wide, "gap": float(g), "closed_by_price": float(W[:, 10].mean() / g), "closed_by_value": float(-W[:, 7].mean() / g)}}
    good = a["low90"] > -0.25 and a["high90"] < 0.25 and b["b"] > 0 and b["t"] >= 3
    v = "inconclusive" if a["n"] < 2500 else "supported" if good else "not_supported" if a["low90"] > 0.25 or a["high90"] < -0.25 else "inconclusive"
    return _out(res, a["n"], v, f"value change the price did not make, on the ETF's hedged return from the next open to the fifth close: slope {a['b']:+.2f} ({a['low90']:+.2f} to {a['high90']:+.2f}); price change the value did not make, on the value's next five sessions: {b['b']:+.2f} (t {b['t']:.1f}); "
                f"from the same close the first reads {res['from_the_same_close']['b']:+.2f}; after wide discounts {100 * wide['b']:+.2f}% in five sessions (t {wide['t']:.1f}). Four State Street ETFs, days near an ex-date left out")


HARNESSES = {"b59_value_leads_own_etf": b59_value_leads_own_etf, "b59_trend_31_days": b59_trend_31_days, "b59_fund_less_twin": b59_fund_less_twin, "b59_day_finished_later": b59_day_finished_later, "b59_junk_leads_loans": b59_junk_leads_loans,
             "b59_wait_to_buy": b59_wait_to_buy, "b59_value_audit": b59_value_audit}
THEORY_MAP = dict(zip([f"T-{n}" for n in range(1207, 1214)], HARNESSES))
BUNDLES = {h: NEED for h in HARNESSES} | {"b59_value_leads_own_etf": NEED_OWN}
