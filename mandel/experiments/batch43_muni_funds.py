"""Batch 43, 2026-12-27: T-1073 and T-1076 to T-1080, municipal closed-end funds against their own net asset value. Written before any return was read.

The fund list was hashed into the ledger before the download (mandel/data/muni_funds.py): 71 names, 64 with a NAV series. All of them are alive today, so a
pass is 'supported (survivors only)' at most. Readings fixed here: sessions are days on which at least ten funds have a price; a month-end value is the last
one within three sessions of the month's end; a day whose price and NAV are more than exp(0.5) apart is a bad print and is left out; T-1077's discount sets
each close against the NAV of the session before, in the signal and in its 252-session history alike; T-1078 leaves out the session before, of and after an
ex-date, and its midpoint half (which needs quotes) is only pulled if the closing-price half passes, so it cannot be 'supported' here; T-1080 is judged on the
panel median as its statistic says, with the matched funds beside it. Holm runs over T-1073, T-1074 and T-1079."""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np

from mandel.data.muni_funds import NAVS, PRICES, nav_symbol
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch37_muni_january import NEED as XMPT, month_ends, series, study
from mandel.experiments.batch6_surf import _out

PCEF = [f"daily-history-{s}" for s in ("PCEF", "HYG", "LQD", "SPY")]
FUNDS, DRAWS, SEED, WIDE = [PRICES, NAVS], 20_000, 43, 0.5
SURV = "survivors only"


def panel(archive, bundles=(PRICES, NAVS)) -> dict:
    """days (datetime64), P, N, D, V as sessions x funds; NaN where there is no print, D is 0 without an ex-date.
    NAVs before a fund's last split are dropped: Yahoo adjusts the price for it and not the NAV (no municipal fund had one)."""
    px: dict = {}
    split: dict = {}
    for name, col in ((bundles[0], 0), (bundles[1], 1)):
        for r in archive.load(name):
            v = r["value"]
            d = datetime.fromtimestamp(v["t"], timezone.utc).date()
            if r["kind"] == "price":
                px.setdefault(v["symbol"], {}).setdefault(d, [np.nan, 0.0, 0.0])[0] = float(v["close"])
                px[v["symbol"]][d][2] = float(v.get("volume") or 0)
            elif r["kind"] == "dividend" and col == 0:
                px.setdefault(v["symbol"], {}).setdefault(d, [np.nan, 0.0, 0.0])[1] += float(v["amount"])
            elif r["kind"] == "split" and col == 0:
                split[v["symbol"]] = max(split.get(v["symbol"], d), d)
    syms = sorted(s for s in px if nav_symbol(s) in px)
    count: dict = {}
    for s in syms:
        for d, x in px[s].items():
            count[d] = count.get(d, 0) + (x[0] == x[0])
    days = sorted(d for d, n in count.items() if n >= 10)
    at = {d: i for i, d in enumerate(days)}
    P, N, D, V = (np.full((len(days), len(syms)), f) for f in (np.nan, np.nan, 0.0, 0.0))
    for j, s in enumerate(syms):
        for d, x in px[s].items():
            if d in at:
                P[at[d], j], D[at[d], j], V[at[d], j] = x
        for d, x in px[nav_symbol(s)].items():
            if d in at and d >= split.get(s, d):
                N[at[d], j] = x[0]
    return clean({"days": np.array(days, dtype="datetime64[D]"), "syms": syms, "P": P, "N": N, "D": D, "V": V})


def clean(p: dict) -> dict:
    with np.errstate(all="ignore"):
        bad = np.abs(np.log(p["P"] / p["N"])) > WIDE
    p["N"] = np.where(bad, np.nan, p["N"])
    p["bad"] = int(bad.sum())
    m = p["days"].astype("datetime64[M]")
    p["ends"] = np.append(np.flatnonzero(m[1:] != m[:-1]), len(m) - 1)       # last session of each month
    p["months"] = m[p["ends"]]
    p["tr"] = np.log((p["P"] + p["D"]) / ffill(p["P"], 5, True))
    return p


def ffill(a: np.ndarray, limit: int, before: bool = False) -> np.ndarray:
    """The last value at most `limit` rows old; with `before`, strictly earlier than the row."""
    out = np.full_like(a, np.nan) if before else a.copy()
    for k in range(1, limit + 1):
        s = np.full_like(a, np.nan)
        s[k:] = a[:-k]
        out = np.where(np.isnan(out), s, out)
    return out


def gaps(p: dict, late: int = 0) -> tuple:
    """(months, funds) price total return less NAV total return, in log points; and whether the fund printed on 95% of the month's sessions."""
    P, N, e = ffill(p["P"], 2), ffill(p["N"], 2), p["ends"]
    n = np.minimum(e + late, len(N) - 1)
    g = np.full((len(e), P.shape[1]), np.nan)
    have = np.zeros((len(e), P.shape[1], 2))
    both = ~np.isnan(p["P"]) & ~np.isnan(p["N"])
    for k in range(1, len(e)):
        w = slice(e[k - 1] + 1, e[k] + 1)
        d = p["D"][w].sum(0)
        g[k] = np.log((P[e[k]] + d) / P[e[k - 1]]) - np.log((N[n[k]] + d) / N[n[k - 1]])
        have[k, :, 0], have[k, :, 1] = both[w].sum(0), e[k] - e[k - 1]
    return g, have


def january(p: dict, years=range(2001, 2027), late: int = 0, least: int = 20) -> dict:
    g, have = gaps(p, late)
    at = {str(m): k for k, m in enumerate(p["months"])}
    rows = {}
    for y in years:
        ks = [at.get(f"{y - 1}-{m:02d}") for m in range(2, 13)] + [at.get(f"{y}-01")]
        if None in ks:
            continue
        ok = (have[ks, :, 0].sum(0) >= 0.95 * have[ks, :, 1].sum(0)) & ~np.isnan(g[ks]).any(0)
        if ok.sum() >= least:
            rows[y] = (int(ok.sum()), 100 * g[ks][:, ok].mean(1))
    if not rows:
        return {"n": 0}
    M = np.array([v for _, v in rows.values()])
    lab = lambda x: (12 * x - M.sum(1)) / 11                                # that month less the mean of the other eleven
    x = lab(M[:, 11])
    rng = np.random.default_rng(SEED)
    null = np.mean([lab(M[np.arange(len(M)), rng.integers(0, 12, len(M))]) for _ in range(DRAWS)], axis=1)
    ys = np.array(list(rows))
    dec = lab(M[:, 10])
    return {"n": len(x), "mean": float(x.mean()), "t": float(x.mean() / (x.std(ddof=1) / len(x) ** 0.5)), "p": float((1 + (null >= x.mean() - 1e-12).sum()) / (DRAWS + 1)), "positive": int((x > 0).sum()),
            "to_2019": float(x[ys < 2020].mean()) if (ys < 2020).any() else None, "since_2020": float(x[ys >= 2020].mean()) if (ys >= 2020).any() else None, "raw_january": float(M[:, 11].mean()),
            "december": float(dec.mean()), "by_month_feb_to_jan": M.mean(0).tolist(), "years": {int(y): [rows[y][0], round(float(v), 3)] for y, v in zip(ys, x)}}


def replica(a: dict, bs: list, end, weeks: int = 104, least: int = 35):
    """Weights of a on bs from weekly log returns over the `weeks` weeks to `end`, and the R squared; None when too few."""
    ds: dict = {}
    for d in sorted(set(a).intersection(*bs)):
        if (end - d).days <= 7 * (weeks + 1) and d <= end:
            ds[d.isocalendar()[:2]] = d
    ds = list(ds.values())
    if len(ds) - 1 < least:
        return None
    y, X = np.diff(np.log([a[d] for d in ds])), np.column_stack([np.diff(np.log([b[d] for d in ds])) for b in bs])
    X1 = np.column_stack([np.ones(len(y)), X])
    w = np.linalg.lstsq(X1, y, rcond=None)[0]
    return w[1:], 1 - (y - X1 @ w).var() / y.var()


def pcef_study(a: dict, bs: list, years=range(2011, 2027), cost: float = 0.0020) -> dict:
    ea = month_ends(a)
    first, rows, pools = min(ea), {}, []

    def ex(y, m, w):
        p = (y, m - 1) if m > 1 else (y - 1, 12)
        if p not in ea or (y, m) not in ea or any(ea[p] not in b or ea[y, m] not in b for b in bs):
            return None
        r = lambda q: q[ea[y, m]] / q[ea[p]] - 1
        return 100 * (r(a) - sum(k * r(b) for k, b in zip(w, bs)) - cost)

    for y in years:
        f = replica(a, bs, ea[y - 1, 11]) if (y - 1, 11) in ea else None
        x = ex(y, 1, f[0]) if f else None
        if x is None:
            continue
        rows[y] = (x, f[1])
        pools.append(np.array([v for v in (ex(y - 1, m, f[0]) for m in range(2, 13) if (y - 1, m - 1) >= first) if v is not None]))
    v, rng = np.array([r[0] for r in rows.values()]), np.random.default_rng(SEED)
    null = np.mean([q[rng.integers(0, len(q), DRAWS)] for q in pools], axis=0)
    se = float(v.std(ddof=1) / len(v) ** 0.5)
    return {"n": len(v), "mean": float(v.mean()), "t": float(v.mean() / se), "p": float((1 + (null >= v.mean()).sum()) / (DRAWS + 1)), "other_months": float(null.mean()), "median": float(np.median(v)),
            "without_best": float(np.sort(v)[:-1].mean()), "positive": int((v > 0).sum()), "high90": float(v.mean() + 1.753 * se), "fit": float(np.mean([r[1] for r in rows.values()])), "years": {y: round(r[0], 3) for y, r in rows.items()}}


def holm(ps: dict) -> dict:
    out, top = {}, 0.0
    for i, (k, p) in enumerate(sorted(ps.items(), key=lambda x: x[1])):
        top = max(top, min(1.0, p * (len(ps) - i)))
        out[k] = top
    return out


def family(archive, jan=None) -> dict:
    """The three January tests' own p-values and Holm's."""
    p = {"T-1073": (jan or january(panel(archive)))["p"], "T-1074": study(*(series(archive, s) for s in ("XMPT", "MUB")))["p"], "T-1079": pcef(archive)["p"]}
    return {"raw": p, "holm": holm(p)}


def pcef(archive) -> dict:
    a, *bs = (series(archive, s) for s in ("PCEF", "HYG", "LQD", "SPY"))
    return pcef_study(a, bs)


def zscore(q: np.ndarray, at: int, back: int = 252, least: int = 200) -> np.ndarray:
    w = q[max(at - back + 1, 0):at + 1]
    n = (~np.isnan(w)).sum(0)
    with np.errstate(all="ignore"):
        z = (q[at] - np.nanmean(w, axis=0)) / np.nanstd(w, axis=0, ddof=1) if len(w) >= least else np.full(q.shape[1], np.nan)
    return np.where(n >= least, z, np.nan)


def gradient(p: dict, first="2000-02", last="2026-01", least: int = 20) -> dict:
    """Within-month slope of the discount's change on the nine-month return that ended three month-ends before the month, z of the discount held fixed."""
    P, N, e = ffill(p["P"], 2), ffill(p["N"], 2), p["ends"]
    q, cum, miss = np.log(P / N), np.nancumsum(p["tr"], axis=0), np.cumsum(np.isnan(p["tr"]), axis=0)
    by: dict = {}
    for k in range(13, len(e)):
        m = str(p["months"][k])
        if not first <= m <= last:
            continue
        y, a, s = q[e[k]] - q[e[k - 1]], e[k - 13], e[k - 4]
        r, z = np.where(miss[s] - miss[a] <= 9, cum[s] - cum[a], np.nan), zscore(q, s)
        ok = ~np.isnan(y) & ~np.isnan(r) & ~np.isnan(z) & ~np.isnan(P[a])
        if ok.sum() >= least:
            X = np.column_stack([np.ones(ok.sum()), r[ok], z[ok]])
            by.setdefault(int(m[5:]), {})[int(m[:4])] = float(np.linalg.lstsq(X, y[ok], rcond=None)[0][1])
    if 1 not in by:
        return {"n": 0}
    x, ys = np.array(list(by[1].values())), np.array(list(by[1]))
    flips = np.random.default_rng(SEED).choice([-1.0, 1.0], (DRAWS, len(x))) @ x / len(x)
    means = {m: float(np.mean(list(v.values()))) for m, v in sorted(by.items())}
    return {"n": len(x), "slope": float(x.mean()), "p": float((1 + (flips <= x.mean() + 1e-15).sum()) / (DRAWS + 1)), "rank": sorted(means.values()).index(means[1]) + 1, "by_month": means,
            "to_2019": float(x[ys < 2020].mean()) if (ys < 2020).any() else None, "since_2020": float(x[ys >= 2020].mean()) if (ys >= 2020).any() else None, "negative_years": int((x < 0).sum())}


def block_p(x: np.ndarray, b: int) -> float:
    """One-sided p for mean > 0, studentized circular block bootstrap."""
    n, rng = len(x), np.random.default_rng(SEED)
    k = -(-n // b)
    means = np.array([np.take(x, range(i, i + b), mode="wrap").mean() for i in range(n)])
    t = x.mean() / (means.std(ddof=1) / k ** 0.5)
    d = means[rng.integers(0, n, (DRAWS, k))]
    s = (d.mean(1) - means.mean()) / (d.std(1, ddof=1) / k ** 0.5)
    return float((1 + (s >= t).sum()) / (DRAWS + 1))


def monthly(p: dict, first="2011-12", last="2026-10", side: float = 0.0010) -> dict:
    """The cheapest fifth by z against the equal-weighted panel, formed at a month's last session on the NAV before, entered at the next close."""
    P, e = p["P"], p["ends"]
    q = np.full_like(P, np.nan)
    q[1:] = np.log(P[1:] / p["N"][:-1])
    x, had, turn, mo = [], set(), [], []
    for k in range(len(e) - 1):
        m = str(p["months"][k])
        if not first <= m <= last or e[k + 1] + 1 >= len(P):
            continue
        i, j = e[k] + 1, e[k + 1] + 1
        z, r = zscore(q, e[k]), np.expm1(np.nansum(p["tr"][i + 1:j + 1], axis=0))
        ok = np.flatnonzero(~np.isnan(z) & ~np.isnan(P[i]) & (np.isnan(p["tr"][i + 1:j + 1]).sum(0) <= 2))
        if len(ok) < 20:
            continue
        f = ok[np.argsort(z[ok], kind="stable")[:len(ok) // 5]]
        now = set(f.tolist())
        c = (len(now - had) / len(now) + (len(had - now) / len(had) if had else 0.0))
        x.append(r[f].mean() - r[ok].mean())
        turn.append(c)
        mo.append(str(p["months"][k + 1]))
        had = now
    if len(x) < 24:
        return {"n": len(x)}
    x, turn = np.array(x), np.array(turn)
    net, h, jan = x - side * turn, len(x) // 2, np.array([m.endswith("-01") for m in mo])
    yr = lambda v: float(1200 * v.mean())
    return {"n": len(x), "gross": yr(x), "net": yr(net), "net_20bp": yr(x - 2 * side * turn), "p": block_p(net, 6), "first_half": yr(net[:h]), "second_half": yr(net[h:]), "turnover_a_month": float(turn.mean() / 2),
            "without_january": yr(net[~jan]), "january_only_pct": float(100 * net[jan].mean()), "from": mo[0], "to": mo[-1]}


def nav_lead(p: dict, mub: dict, first="2016-01-01") -> dict:
    """Next session's price return on today's NAV return, own returns and MUB's held fixed, fund effects, clustered by day."""
    D, tr, V = p["D"], p["tr"], p["V"]
    nav = np.full_like(tr, np.nan)
    nav[1:] = np.log((p["N"][1:] + D[1:]) / p["N"][:-1])
    b = np.full(len(tr), np.nan)
    c = np.array([mub.get(d, np.nan) for d in p["days"].tolist()])
    b[1:] = np.log(c[1:] / c[:-1])
    T = np.arange(1, len(tr) - 1)
    T = T[p["days"][T] >= np.datetime64(first)]
    with np.errstate(all="ignore"):
        same = np.nansum(nav[T] == 0, axis=1) / np.maximum((~np.isnan(nav[T])).sum(1), 1)
    T = T[(same <= 0.5) & ~np.isnan(b[T - 1] + b[T] + b[T + 1])]
    ok = ~np.isnan(tr[T + 1] + nav[T] + tr[T] + tr[T - 1]) & (V[T] > 0) & (V[T + 1] > 0) & (D[T - 1] + D[T] + D[T + 1] == 0)
    i, j = np.nonzero(ok)
    if len(i) < 1000:
        return {"n": 0}
    t = T[i]
    Z = np.column_stack([tr[t + 1, j], nav[t, j], tr[t, j], tr[t - 1, j], b[t - 1], b[t], b[t + 1]])
    n = np.bincount(j)
    Z = Z - np.column_stack([np.bincount(j, z) / np.maximum(n, 1) for z in Z.T])[j]
    y, X = Z[:, 0], Z[:, 1:]
    A = np.linalg.inv(X.T @ X)
    co = A @ X.T @ y
    u = X * (y - X @ co)[:, None]
    g = np.column_stack([np.bincount(i, z, len(T)) for z in u.T])
    se = np.sqrt(np.diag(A @ (g.T @ g) @ A))
    # money: the top fifth by the NAV term, in at the close of t+1, out five sessions later, against the panel
    x = []
    for r, s in enumerate(T):
        if s + 6 >= len(tr):
            break
        w = np.flatnonzero(ok[r] & ~np.isnan(tr[s + 2:s + 7]).any(0))
        if len(w) >= 20:
            v = np.expm1(tr[s + 2:s + 7][:, w].sum(0))
            x.append(v[np.argsort(-np.sign(co[0]) * nav[s, w], kind="stable")[:len(w) // 5]].mean() - v.mean())
    x = np.array(x) if x else np.zeros(1)
    return {"n": int(len(np.unique(i))), "fund_days": len(i), "coef": float(co[0]), "t": float(co[0] / se[0]), "own_today": float(co[1]), "mub_today": float(co[4]), "mub_next": float(co[5]),
            "gross_5_sessions_bp": float(1e4 * x.mean()), "net_bp": float(1e4 * (x.mean() - 0.0020)), "net_p": block_p(x - 0.0020, 10) if len(x) > 50 else None}


def regular(pays: list) -> list:
    """[(index, date, amount)] of regular payments: none above 1.5 times the median of the last 12 kept, none within 18 days of the last kept."""
    out: list = []
    for i, d, a in pays:
        if out and (d - out[-1][1]).days <= 18:
            continue
        if len(out) >= 3 and a > 1.5 * np.median([x[2] for x in out[-12:]]):
            continue
        out.append((i, d, a))
    return out


def cuts(p: dict, hold: int = 60, size: float = 0.10, up: bool = False) -> dict:
    q = np.log(ffill(p["P"], 2) / ffill(p["N"], 2))
    days = p["days"].tolist()
    by: dict = {}
    n = 0
    for j in range(q.shape[1]):
        r = regular([(i, days[i], p["D"][i, j]) for i in np.flatnonzero(p["D"][:, j] > 0)])
        for (_, d0, a0), (i, d1, a1) in zip(r, r[1:]):
            hit = a1 >= a0 * (1 + size) if up else a1 <= a0 * (1 - size) + 1e-12
            if not hit or (d1 - d0).days > 45 or i + hold >= len(q) or i < hold:
                continue
            c, b = q[i + hold] - q[i], q[i] - q[i - hold]
            o = np.flatnonzero(~np.isnan(c) & (np.arange(len(c)) != j))
            if np.isnan(c[j]) or len(o) < 15:
                continue
            m = o[~np.isnan(b[o])]
            near = m[np.argsort(np.abs(b[m] - b[j]))[:10]] if b[j] == b[j] else []
            by.setdefault(f"{d1:%Y-%m}", []).append((-100 * (c[j] - np.median(c[o])), -100 * (c[j] - c[near].mean()) if len(near) else np.nan))
            n += 1
    if len(by) < 6:
        return {"n": len(by), "events": n}
    ks = sorted(by)
    x, w = (np.array([np.nanmean([e[k] for e in by[m]]) for m in ks]) for k in (0, 1))
    out = np.array([k[:4] not in ("2022", "2023") for k in ks])
    return {"n": len(ks), "events": n, "widening": float(x.mean()), "p": block_p(x, 3), "matched": float(np.nanmean(w)), "without_2022_23": float(x[out].mean()), "months_wider": int((x > 0).sum())}


def b43_january(archive):
    if miss := _need(archive, FUNDS + XMPT + PCEF):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    p = panel(archive)
    s = january(p)
    s["nav_one_session_later"] = {k: v for k, v in january(p, late=1).items() if k in ("mean", "p", "since_2020")}
    s["family"], s["bad_prints"] = family(archive, s), p["bad"]
    h = s["family"]["holm"]["T-1073"]
    ok = s["mean"] >= 1.0 and h < 0.05 and s["since_2020"] > 0
    v = "inconclusive" if s["n"] < 26 else "supported" if ok else "not_supported"
    return _out(s, s["n"], v, f"January price gain over net asset value, less the other months: {s['mean']:+.2f} points a year (t {s['t']:.1f}, p {s['p']:.4f}, Holm {h:.4f}), {s['positive']} of {s['n']} positive; to 2019 {s['to_2019']:+.2f}, "
                f"2020-2026 {s['since_2020']:+.2f}; NAV a session later {s['nav_one_session_later']['mean']:+.2f}; December {s['december']:+.2f}; {SURV}")


def b43_losers(archive):
    if miss := _need(archive, FUNDS):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    s = gradient(panel(archive))
    ok = s["slope"] <= -0.05 and s["p"] < 0.05 and s["rank"] <= 2
    v = "inconclusive" if s["n"] < 26 else "supported" if ok else "not_supported"
    return _out(s, s["n"], v, f"January discount change per unit of the January-September return: {s['slope']:+.3f} (p {s['p']:.4f}, {s['negative_years']} of {s['n']} years negative, rank {s['rank']} of 12 months); to 2019 {s['to_2019']:+.3f}, 2020-2026 {s['since_2020']:+.3f}; {SURV}")


def b43_monthly_z(archive):
    if miss := _need(archive, FUNDS):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    p = panel(archive)
    s = monthly(p)
    s["replication_2003_2011"] = monthly(p, "2002-12", "2011-11")
    ok = s["net"] >= 1.5 and s["p"] < 0.05 and s["first_half"] > 0 and s["second_half"] > 0 and s["net_20bp"] >= 0
    v = "inconclusive" if s["n"] < 170 else "supported" if ok else "not_supported"
    return _out(s, s["n"], v, f"cheapest fifth by discount z-score over the average fund: gross {s['gross']:+.2f}, net {s['net']:+.2f} points a year (p {s['p']:.3f}), halves {s['first_half']:+.2f} / {s['second_half']:+.2f}, at 20 bp a side "
                f"{s['net_20bp']:+.2f}, without January {s['without_january']:+.2f}, {100 * s['turnover_a_month']:.0f}% turned over a month; 2003-2011 net {s['replication_2003_2011'].get('net', float('nan')):+.2f}; {SURV}")


def b43_nav_lead(archive):
    if miss := _need(archive, FUNDS + ["daily-history-MUB"]):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    s = nav_lead(panel(archive), series(archive, "MUB"))
    ok = s["coef"] >= 0.05 and s["t"] >= 3
    v = "inconclusive" if s["n"] < 2500 or ok else "not_supported"
    return _out(s, s["n"], v, f"NAV return today on the price return tomorrow: {s['coef']:+.3f} (t {s['t']:.1f}, {s['fund_days']} fund-days); top fifth over the panel for five sessions {s['gross_5_sessions_bp']:+.1f} bp gross, {s['net_bp']:+.1f} net"
                + ("; the closing-price half passes and the midpoint half is still to be read" if ok else "") + f"; {SURV}")


def b43_pcef(archive):
    if miss := _need(archive, FUNDS + XMPT + PCEF):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    s = pcef(archive)
    s["family"] = family(archive)
    h = s["family"]["holm"]["T-1079"]
    ok = s["mean"] >= 0.5 and h < 0.05 and s["median"] > 0 and s["without_best"] > 0
    v = "inconclusive" if s["n"] < 16 else "supported" if ok else "inconclusive" if s["high90"] >= 1 else "not_supported"
    return _out(s, s["n"], v, f"PCEF less its HYG, LQD and SPY mix in January, net of 0.20%: {s['mean']:+.2f} points a year (t {s['t']:.1f}, p {s['p']:.3f}, Holm {h:.3f}), {s['positive']} of {s['n']} positive, median {s['median']:+.2f}, "
                f"without the best {s['without_best']:+.2f}, other months {s['other_months']:+.2f}, fit {s['fit']:.2f}")


def b43_cuts(archive):
    if miss := _need(archive, FUNDS):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    p = panel(archive)
    s = cuts(p)
    s["increases"] = cuts(p, up=True)
    ok = s["widening"] >= 0.75 and s["p"] < 0.05 and s["without_2022_23"] > 0
    v = "inconclusive" if s["n"] < 60 else "supported" if ok else "not_supported"
    return _out(s, s["n"], v, f"discount over the 60 sessions after a payout cut of 10% or more: {s['widening']:+.2f} points wider than the median fund (p {s['p']:.3f}, {s['events']} cuts in {s['n']} months), {s['matched']:+.2f} against matched funds, "
                f"{s['without_2022_23']:+.2f} without 2022-23; after rises {s['increases'].get('widening', float('nan')):+.2f}; {SURV}")


HARNESSES = {"b43_january": b43_january, "b43_losers": b43_losers, "b43_monthly_z": b43_monthly_z, "b43_nav_lead": b43_nav_lead, "b43_pcef": b43_pcef, "b43_cuts": b43_cuts}
THEORY_MAP = {"T-1073": "b43_january", "T-1076": "b43_losers", "T-1077": "b43_monthly_z", "T-1078": "b43_nav_lead", "T-1079": "b43_pcef", "T-1080": "b43_cuts"}
BUNDLES = {"b43_january": FUNDS + XMPT + PCEF, "b43_losers": FUNDS, "b43_monthly_z": FUNDS, "b43_nav_lead": FUNDS + ["daily-history-MUB"], "b43_pcef": FUNDS + XMPT + PCEF, "b43_cuts": FUNDS}
