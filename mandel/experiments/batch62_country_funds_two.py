"""Batch 62, 2026-12-31: T-1150 and T-1151, two mechanisms for the country funds that give back part of New York's move overnight (T-1146, T-1147).
Written before either number was read.

Yahoo days, dividend-adjusted. Readings fixed here. T-1150: a home index bar's local date is its stamp plus ten hours; the home return is paired with the last SPY session before
that date; session returns are regular-hours open to close; date effects take SPY's session out for every fund alike; the rank uses each fund's own last 250 excess
moves. The 15:45 version needs intraday quotes that are not on disk, so the daily part can fail the claim but not pass it. T-1151: the auction's end is 17:35 in Paris, turned
into New York time and rounded up to a half hour; ten-minute SIP bars give SPY at that edge."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np

from mandel.experiments import batch48_country_funds as K
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch59_late_funds import ols
from mandel.experiments.batch6_surf import _out

HOME = {"EWA": "-AXJO", "EWH": "-HSI", "EWJ": "-N225", "EWS": "-STI", "EWT": "-TWII", "EWY": "-KS11"}
EUROPE, ASIA = ("EWG", "EWU", "EWL", "EWP", "EWI"), tuple(HOME)
MONEY = {"EWJ": "FXY", "EWA": "FXA"}
P = "daily-history-{}".format
TEN, FED, PAIRS = "alpaca-10m-sessions-spy-qqq-iwm-2026-12-22", "fomc-meetings", 500
N50 = [P(s) for s in ("SPY", *HOME, *HOME.values(), *MONEY.values())]
N51 = [P(s) for s in ("SPY", *EUROPE, *ASIA)] + [TEN, FED]


def panel(archive, syms) -> tuple:
    """(SPY's days, {fund: adjusted open, adjusted close, raw open to close})"""
    B = {s: {r["observed_at"][:10]: r["value"] for r in archive.load(P(s)) if r["value"].get("close") and r["value"].get("open") and r["value"].get("adjclose")} for s in syms}
    D = sorted(B["SPY"])
    return D, {s: np.array([[v["open"] * v["adjclose"] / v["close"], v["adjclose"], v["close"] / v["open"] - 1] if (v := b.get(d)) else [np.nan] * 3 for d in D]) for s, b in B.items()}


def home_closes(archive, sym: str) -> list:
    """[(local date, close)] oldest first."""
    q = {(datetime.fromisoformat(r["observed_at"]) + timedelta(hours=10)).date().isoformat(): float(r["value"]["close"]) for r in archive.load(P(sym)) if r["value"].get("close")}
    return sorted(q.items())


def pass_through(D: list, session, overnight, home: list) -> np.ndarray:
    """By New York day t: slope of home's return on the SPY session before it, over the last 500 pairs ending with home's close of local date t or earlier."""
    h, d = [x[0] for x in home], np.array(D)
    rows = []
    for i in range(1, len(home)):
        j = int(np.searchsorted(d, h[i])) - 1                             # last New York day before the local date
        if j >= 1 and np.isfinite(session[j]) and np.isfinite(overnight[j]) and D[j] >= h[i - 1]:
            rows.append((h[i], home[i][1] / home[i - 1][1] - 1, session[j], overnight[j]))
    day, Y = [r[0] for r in rows], np.array([r[1:] for r in rows])
    X = np.column_stack([Y[:, 1], Y[:, 2], np.ones(len(Y))])
    A, B = np.cumsum(np.einsum("ij,ik->ijk", X, X), 0), np.cumsum(X * Y[:, [0]], 0)
    out = np.full(len(D), np.nan)
    end = np.searchsorted(np.array(day), d, side="right")
    for t, e in enumerate(end):
        if e > PAIRS:
            out[t] = np.linalg.solve(A[e - 1] - A[e - 1 - PAIRS], B[e - 1] - B[e - 1 - PAIRS])[0]
    return out


def two_way(y, x, fund, day) -> dict:
    """Slope with date and fund effects, clustered by date."""
    def out(v):
        v = v.copy()
        for _ in range(60):
            for g in (day, fund):
                n = np.bincount(g)
                v -= (np.bincount(g, v) / np.maximum(n, 1))[g]
        return v
    _, day = np.unique(day, return_inverse=True)
    a, b = out(y), out(x)
    s = float(a @ b / (b @ b))
    e = np.bincount(day, b * (a - s * b))
    se = float(np.sqrt(e @ e) / (b @ b))
    return {"n": len(y), "dates": int(day.max() + 1), "slope": s, "se": se, "t": s / se, "high95_one_sided": s + 1.645 * se}


def b62_overshoot(archive):
    if miss := _need(archive, N50):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    D, X = panel(archive, ("SPY", *HOME, *MONEY.values()))
    spy = X["SPY"]
    overnight = np.r_[np.nan, spy[1:, 0] / spy[:-1, 1] - 1]
    d = np.array(D)
    use = (d >= "2014") & (d <= "2026-12-31")
    rows, fx, net = [], [], []
    for j, (f, h) in enumerate(HOME.items()):
        b = pass_through(D, spy[:, 2], overnight, home_closes(archive, h))
        y = K.hedged({f: X[f], "SPY": spy}, f, K.night)
        x = X[f][:, 2] - b * spy[:, 2]
        k = np.flatnonzero(use & np.isfinite(x) & np.isfinite(y))
        rows.append(np.column_stack([k, np.full(len(k), j), x[k], y[k]]))
        if f in MONEY:
            z = x - X[MONEY[f]][:, 2]
            m = np.flatnonzero(use & np.isfinite(z) & np.isfinite(y))
            fx.append({"fund": f, "with_currency": ols(y[k], np.column_stack([x[k], spy[k, 2], np.ones(len(k))]), 5), "without": ols(y[m], np.column_stack([z[m], spy[m, 2], np.ones(len(m))]), 5)})
        for i in range(250, len(k)):
            r = np.mean(x[k[i - 250:i]] < x[k[i]])
            if r <= 0.2 or r >= 0.8:
                net.append((k[i], (1 if r <= 0.2 else -1) * y[k[i]], K.cost(f)))
    R = np.concatenate(rows)
    f = lambda q: two_way(q[:, 3], q[:, 2], q[:, 1].astype(int), q[:, 0].astype(int))
    yr = d[R[:, 0].astype(int)]
    a, h1, h2 = f(R), f(R[yr < "2020"]), f(R[yr >= "2020"])
    N = np.array(net)
    u, g = np.unique(N[:, 0], return_inverse=True)
    day = lambda c: np.bincount(g, N[:, 1] - c * N[:, 2]) / np.bincount(g)
    res = {"all": a, "2014_2019": h1, "2020_2026": h2, "by_fund": {s: ols(q[:, 3], np.column_stack([q[:, 2], spy[q[:, 0].astype(int), 2], np.ones(len(q))]), 5) for s, q in zip(HOME, rows)}, "currency": fx,
           "fifths_bp": {lab: {q: 1e4 * v if q in ("mean",) else v for q, v in K.nw(day(c), 5).items()} for lab, c in (("gross", 0), ("net", 1), ("net_double", 2))}}
    good = a["slope"] < 0 and a["t"] <= -2.5 and max(h1["slope"], h2["slope"]) < 0
    v = "inconclusive" if a["n"] < 2500 or good else "not_supported"
    return _out(res, a["n"], v, f"the part of a fund's New York session beyond what home usually repeats, on the next hedged night: slope {a['slope']:+.3f} (t {a['t']:.1f}), 2014 to 2019 {h1['slope']:+.3f}, since {h2['slope']:+.3f}; fading the top and bottom fifths makes {res['fifths_bp']['gross']['mean']:+.1f} bp a night before and "
                f"{res['fifths_bp']['net']['mean']:+.1f} after costs" + ("; the daily part passes, the 15:45 version is still to be read" if good else ""))


def split_edge(day: str) -> int:
    """Ten-minute bars of the New York session that end by the half hour at or after 17:35 in Paris."""
    t = datetime.fromisoformat(day + "T17:35:00").replace(tzinfo=ZoneInfo("Europe/Paris")).astimezone(ZoneInfo("America/New_York"))
    m = t.hour * 60 + t.minute
    return (-(-m // 30) * 30 - 570) // 10


def b62_after_europe_closes(archive):
    if miss := _need(archive, N51):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    from mandel.experiments.batch13_calendar_b import fomc_scheduled
    FOMC_DAYS = fomc_scheduled(archive.load(FED))
    D, X = panel(archive, ("SPY", *EUROPE, *ASIA))
    at = {d: i for i, d in enumerate(D)}
    S = np.full((len(D), 2), np.nan)
    for r in archive.load(TEN):
        v = r["value"]
        if v["sym"] == "SPY" and v["day"] in at and len(v["bars"]) == 39:
            e, b = split_edge(v["day"]), v["bars"]
            S[at[v["day"]]] = b[e - 1][3] / b[0][0] - 1, b[-1][3] / b[e - 1][3] - 1
    d = np.array(D)
    def read(funds, k):
        y = np.mean([K.hedged({f: X[f], "SPY": X["SPY"]}, f, K.night) for f in funds], 0)
        Z = np.column_stack([S[:, 1], S[:, 0], np.ones(len(D))])
        w = lambda q: {n: v for n, v in ols(y[k], Z[k], 10, q).items() if n != "coef"}
        return {"after": w([1, 0, 0]), "before": w([0, 1, 0]), "difference": w([1, -1, 0])}, y
    use = (d >= "2016") & np.isfinite(S[:, 0])
    a, y = read(EUROPE, use)
    h1, h2 = read(EUROPE, use & (d < "2021"))[0], read(EUROPE, use & (d >= "2021"))[0]
    fed = np.isin(d, sorted(FOMC_DAYS))
    fade = -np.sign(S[:, 1]) * y - 0.0004
    res = {"all": a, "2016_2020": h1, "2021_2026": h2, "asia": read(ASIA, use)[0], "without_fed_days": read(EUROPE, use & ~fed)[0], "fed_days": read(EUROPE, use & fed)[0], "fade_the_late_move_bp": {q: (1e4 * v if q == "mean" else v) for q, v in K.nw(fade[use], 10).items()}}
    q = a["difference"]
    good = q["b"] < 0 and q["t"] <= -1.96 and a["after"]["b"] < 0 and max(h1["difference"]["b"], h2["difference"]["b"]) < 0
    v = "inconclusive" if q["n"] < 2000 else "supported" if good else "not_supported"
    return _out(res, q["n"], v, f"Europe funds' hedged night on SPY's move after Europe's close {a['after']['b']:+.3f} (t {a['after']['t']:.1f}) and before it {a['before']['b']:+.3f}: difference {q['b']:+.3f} (t {q['t']:.1f}); 2016 to 2020 {h1['difference']['b']:+.3f}, since {h2['difference']['b']:+.3f}; "
                f"Asia funds with the same split {res['asia']['difference']['b']:+.3f} (t {res['asia']['difference']['t']:.1f}); fading the late move nets {res['fade_the_late_move_bp']['mean']:+.1f} bp a night")


HARNESSES = {"b62_overshoot": b62_overshoot, "b62_after_europe_closes": b62_after_europe_closes}
THEORY_MAP = {"T-1150": "b62_overshoot", "T-1151": "b62_after_europe_closes"}
BUNDLES = {"b62_overshoot": N50, "b62_after_europe_closes": N51}
