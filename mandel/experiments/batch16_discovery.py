"""
Batch 16, discovery sweeps from 2026-12-19: pre-registered sweep theories run as written.
=========================================================================================

  * T-866  Payrolls overnight premium after 2018. SPY close(t-1) -> open(t) log return, with the dividend added
           back on ex-dates (the change in Yahoo's adjclose/close factor), on Employment Situation release days
           against other sessions, 2018-06-01..2026-11-30, by OLS r = a + b*payrolls + c*FOMC-week + d*CPI-day (the
           dummies the trial names; b is the event-minus-other difference). Studentized circular block bootstrap
           of b (block 10). Pass: difference > 0,
           one-sided p < 0.05, point >= 5 bp, positive in 2018-06..2022-06 and 2022-07..2026-11, and > 0 after
           1 bp a side. 2020-03 and releases not on a Friday are reported with and without.
  * T-863  EFA-SPY on FOMC decision days split into EFA-HEFA (currency leg) and HEFA-SPY (equity leg),
           close-to-close adjusted log differences, 2014-02-18..2026-11-30, by OLS on an FOMC dummy and a
           month-end dummy (HEFA's hedge reset day). Step 1 stops with "no effect to split" unless EFA-SPY's event-minus-other is
           > 0 with one-sided Welch p < 0.10.
  * T-891  Miners overnight after 2018: equal-weight GDX+GDXJ+SIL overnight minus beta x SPY overnight, against
           the same for XLE+XLU+XLB, betas fitted on 2010-2017 overnight returns only. Pass: mean difference
           > 0 with Newey-West t >= 2.0 (5 lags) and positive in 2018-2022 and 2023-2026.
"""

from __future__ import annotations

import datetime as dt
import math

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch15_discovery import _event_days


def _need(archive, names) -> list:
    miss = []
    for b in names:
        try:
            archive.get(b)
        except KeyError:
            miss.append(b)
    return miss


def _ohlc(archive, sym: str) -> dict:
    out = {}
    for r in archive.load(f"daily-history-{sym}"):
        v = r.get("value") or {}
        day = v.get("day") or r["observed_at"][:10]
        o, c, a = v.get("open"), v.get("close"), v.get("adjclose")
        if o and c and a and o > 0 and c > 0 and a > 0:
            out[day] = (float(o), float(c), float(a))
    return out


def overnight(bars: dict) -> dict:
    """day -> log(open_t / close_{t-1}) + log(f_t / f_{t-1}), f = adjclose / close (the dividend added back)."""
    days = sorted(bars)
    out = {}
    for i in range(1, len(days)):
        o, c, a = bars[days[i]]
        _, c0, a0 = bars[days[i - 1]]
        out[days[i]] = math.log(o / c0) + math.log((a / c) / (a0 / c0))
    return out


def ols(y: np.ndarray, X: np.ndarray):
    """OLS with an intercept prepended; returns (coef, HC1 se)."""
    X = np.column_stack([np.ones(len(y)), X])
    xtx = np.linalg.pinv(X.T @ X)
    b = xtx @ X.T @ y
    e = y - X @ b
    n, k = X.shape
    meat = (X * e[:, None] ** 2).T @ X
    v = xtx @ meat @ xtx * n / max(n - k, 1)
    return b, np.sqrt(np.clip(np.diag(v), 0, None))


def _p_one(t: float) -> float:
    return 0.5 * (1 - math.erf(t / math.sqrt(2))) if np.isfinite(t) else float("nan")


def _reg(y, X, j=1, boot=False, block=10, draws=4000, seed=0) -> dict:
    """Coefficient j (1 = first regressor) with HC1 t, one-sided p, and optionally a studentized block-bootstrap p."""
    b, se = ols(y, X)
    t = float(b[j] / se[j]) if se[j] > 0 else float("nan")
    out = {"n": len(y), "n_event": int(X[:, j - 1].sum()), "coef_bp": float(b[j] * 1e4), "t": t, "p": _p_one(t)}
    if boot:
        n = len(y)
        rng = np.random.default_rng(seed)
        nb = math.ceil(n / block)
        ts = []
        for _ in range(draws):
            idx = ((rng.integers(0, n, nb)[:, None] + np.arange(block)[None, :]) % n).ravel()[:n]
            if X[idx, j - 1].sum() < 3:
                continue
            bb, ss = ols(y[idx], X[idx])
            if ss[j] > 0:
                ts.append((bb[j] - b[j]) / ss[j])
        ts = np.array(ts)
        out["boot_p"] = float((np.sum(ts >= t) + 1) / (len(ts) + 1))
    return out


BUNDLES_866 = ("daily-history-SPY", "macro-release-employment-situation", "macro-release-cpi", "fomc-meetings")
LO_866, MID_866, HI_866 = "2018-06-01", "2022-07-01", "2026-11-30"


def b16_nfp_overnight(archive):
    """T-866: SPY's overnight return on payrolls days exceeds other sessions' (2018-06..2026-11)."""
    miss = _need(archive, BUNDLES_866)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    r = overnight(_ohlc(archive, "SPY"))
    nfp_rows = {}
    for row in archive.load("macro-release-employment-situation"):
        v = row.get("value") or {}
        if v.get("day"):
            nfp_rows[v["day"]] = v
    nfp = {d for d in nfp_rows if d in r}
    cpi = _event_days(archive, "macro-release-cpi", field="day", scheduled_only=False)
    fomc = _event_days(archive, "fomc-meetings")
    fweeks = {dt.date.fromisoformat(d).isocalendar()[:2] for d in fomc}

    def design(lo, hi, drop=frozenset(), keep_nfp=None):
        ev_set = nfp if keep_nfp is None else keep_nfp
        days = [d for d in sorted(r) if lo <= d <= hi and d not in drop]
        y = np.array([r[d] for d in days])
        X = np.column_stack([[d in ev_set for d in days],
                             [dt.date.fromisoformat(d).isocalendar()[:2] in fweeks for d in days],
                             [d in cpi for d in days]]).astype(float)
        return y, X

    y, X = design(LO_866, HI_866)
    full = _reg(y, X, boot=True)
    full["event_mean_bp"] = float(y[X[:, 0] == 1].mean() * 1e4)
    full["other_mean_bp"] = float(y[X[:, 0] == 0].mean() * 1e4)
    halves = {name: _reg(*design(lo, hi)) for name, lo, hi in
              (("2018-06..2022-06", LO_866, "2022-06-30"), ("2022-07..2026-11", MID_866, HI_866))}
    ex2003 = _reg(*design(LO_866, HI_866, drop={d for d in r if d.startswith("2020-03")}))
    non_fri = {d for d in nfp if dt.date.fromisoformat(d).weekday() != 4}
    fri = _reg(*design(LO_866, HI_866, drop=non_fri, keep_nfp=nfp - non_fri))
    in_fw = sorted(d for d in nfp if LO_866 <= d <= HI_866 and dt.date.fromisoformat(d).isocalendar()[:2] in fweeks)
    on_cpi = sorted(d for d in nfp if LO_866 <= d <= HI_866 and d in cpi)
    net = full["coef_bp"] - 2.0
    stat = {"window": [LO_866, HI_866], "model": "r = a + b*payrolls + c*FOMC-week + d*CPI-day, HC1", "full": full,
            "halves": halves, "net_of_1bp_a_side_bp": net, "ex_2020_03": ex2003, "fridays_only": fri,
            "releases_in_fomc_week": in_fw, "releases_on_cpi_day": on_cpi,
            "non_friday_releases": sorted(d for d in non_fri if LO_866 <= d <= HI_866)}
    n = full["n_event"]
    if n < 90:
        return _out(stat, n, "inconclusive", f"{n} release days < min_n 90")
    ok = (full["coef_bp"] > 0 and full["boot_p"] < 0.05 and full["coef_bp"] >= 5.0
          and all(h["coef_bp"] > 0 for h in halves.values()) and net > 0)
    h = list(halves.values())
    reason = (f"payrolls-day overnight minus other sessions {full['coef_bp']:+.1f} bp with FOMC-week and CPI dummies "
              f"(raw event {full['event_mean_bp']:+.1f}, other {full['other_mean_bp']:+.1f}), n {n}, HC t {full['t']:.2f}, "
              f"bootstrap p {full['boot_p']:.3f}; halves {h[0]['coef_bp']:+.1f} / {h[1]['coef_bp']:+.1f} bp; net of "
              f"1 bp a side {net:+.1f} bp; bar: p < 0.05, >= 5 bp, both halves > 0")
    return _out(stat, n, "supported" if ok else "not_supported", reason)


BUNDLES_863 = ("daily-history-EFA", "daily-history-HEFA", "daily-history-SPY", "fomc-meetings")
LO_863, HI_863 = "2014-02-18", "2026-11-30"


def _adj_logret(archive, sym):
    b = _ohlc(archive, sym)
    d = sorted(b)
    return {d[i]: math.log(b[d[i]][2] / b[d[i - 1]][2]) for i in range(1, len(d))}


def b16_efa_hefa_fomc_split(archive):
    """T-863: EFA-SPY's FOMC-day excess is carried by the currency leg EFA-HEFA rather than HEFA-SPY."""
    miss = _need(archive, BUNDLES_863)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    efa, hefa, spy = (_adj_logret(archive, s) for s in ("EFA", "HEFA", "SPY"))
    days = sorted(d for d in efa if d in hefa and d in spy and LO_863 <= d <= HI_863)
    month_end = {days[i] for i in range(len(days) - 1) if days[i][:7] != days[i + 1][:7]}
    fomc = _event_days(archive, "fomc-meetings")
    X = np.column_stack([[d in fomc for d in days], [d in month_end for d in days]]).astype(float)
    tot = np.array([efa[d] - spy[d] for d in days])
    cur = np.array([efa[d] - hefa[d] for d in days])
    eq = np.array([hefa[d] - spy[d] for d in days])
    step1 = _reg(tot, X)
    legs = {"currency_EFA-HEFA": _reg(cur, X), "equity_HEFA-SPY": _reg(eq, X)}
    halves = {}
    for name, lo, hi in (("2014-2019", LO_863, "2019-12-31"), ("2020-2026", "2020-01-01", HI_863)):
        m = np.array([lo <= d <= hi for d in days])
        halves[name] = {"total": _reg(tot[m], X[m]), "currency": _reg(cur[m], X[m]), "equity": _reg(eq[m], X[m])}
    stat = {"window": [LO_863, HI_863], "model": "y = a + b*FOMC + c*month-end, HC1", "step1_EFA-SPY": step1,
            "legs": legs, "halves": halves, "cost_line_bp": "2 bp a side per leg",
            "fomc_on_month_end": sorted(d for d in days if d in fomc and d in month_end)}
    n = step1["n_event"]
    if n < 100:
        return _out(stat, n, "inconclusive", f"{n} decision days < min_n 100")
    c, e = legs["currency_EFA-HEFA"], legs["equity_HEFA-SPY"]
    if not (step1["coef_bp"] > 0 and step1["p"] < 0.10):
        reason = (f"no effect to split: EFA-SPY on FOMC days minus other sessions {step1['coef_bp']:+.1f} bp, "
                  f"t {step1['t']:.2f}, one-sided p {step1['p']:.2f} (needs p < 0.10), n {n}; legs reported only: "
                  f"currency {c['coef_bp']:+.1f} bp (t {c['t']:.2f}), equity {e['coef_bp']:+.1f} bp (t {e['t']:.2f})")
        return _out(stat, n, "not_supported", reason)
    rng = np.random.default_rng(0)
    shares = []
    for _ in range(3000):
        idx = rng.integers(0, len(days), len(days))
        bt, _ = ols(tot[idx], X[idx])
        bc, _ = ols(cur[idx], X[idx])
        if bt[1] > 0:
            shares.append(bc[1] / bt[1])
    lo_s, hi_s = (float(np.percentile(shares, q)) for q in (5, 95)) if shares else (float("nan"),) * 2
    share = c["coef_bp"] / step1["coef_bp"]
    stat["currency_share"] = {"point": share, "ci90": [lo_s, hi_s], "draws_kept": len(shares)}
    ok = c["coef_bp"] > 0 and c["p"] < 0.05 and lo_s > 0.5
    carrier = "currency" if ok else ("equity" if (e["coef_bp"] > 0 and e["p"] < 0.05 and not c["p"] < 0.05) else "neither")
    stat["carrier"] = carrier
    reason = (f"EFA-SPY {step1['coef_bp']:+.1f} bp (p {step1['p']:.3f}); currency leg {c['coef_bp']:+.1f} bp "
              f"(p {c['p']:.3f}), equity leg {e['coef_bp']:+.1f} bp (p {e['p']:.3f}); currency share "
              f"{share:.2f} [{lo_s:.2f}, {hi_s:.2f}]; carrier: {carrier}")
    return _out(stat, n, "supported" if ok else "not_supported", reason)


MINERS = ("GDX", "GDXJ", "SIL")
PLACEBO = ("XLE", "XLU", "XLB")
BUNDLES_891 = tuple(f"daily-history-{s}" for s in MINERS + PLACEBO + ("SPY", "PHYS"))


def _nw_t(x: np.ndarray, lags: int = 5) -> float:
    n = len(x)
    c = x - x.mean()
    s = float(c @ c) / n
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * float(c[k:] @ c[:-k]) / n
    return float(x.mean() / math.sqrt(s / n)) if s > 0 else float("nan")


def b16_miners_overnight(archive):
    """T-891: GDX+GDXJ+SIL beta-adjusted overnight beats an XLE+XLU+XLB placebo, 2018-2026."""
    miss = _need(archive, BUNDLES_891)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    on = {s: overnight(_ohlc(archive, s)) for s in MINERS + PLACEBO + ("SPY", "PHYS")}
    betas = {}
    for s in MINERS + PLACEBO:
        ds = [d for d in on[s] if "2010-01-01" <= d <= "2017-12-31" and d in on["SPY"]]
        y, x = np.array([on[s][d] for d in ds]), np.array([on["SPY"][d] for d in ds])
        betas[s] = float(np.cov(x, y)[0, 1] / np.var(x, ddof=1))
    days = [d for d in sorted(on["SPY"]) if "2018-01-01" <= d <= "2026-12-31" and all(d in on[s] for s in MINERS + PLACEBO)]

    def ex(s, d):
        return on[s][d] - betas[s] * on["SPY"][d]
    diff = np.array([np.mean([ex(s, d) for s in MINERS]) - np.mean([ex(s, d) for s in PLACEBO]) for d in days])
    raw_m = np.array([np.mean([on[s][d] for s in MINERS]) for d in days])
    halves = {}
    for name, lo, hi in (("2018-2022", "2018-01-01", "2022-12-31"), ("2023-2026", "2023-01-01", "2026-12-31")):
        m = np.array([lo <= d <= hi for d in days])
        halves[name] = {"n": int(m.sum()), "mean_bp": float(diff[m].mean() * 1e4), "nw_t": _nw_t(diff[m])}
    phys = np.array([on["PHYS"][d] for d in days if d in on["PHYS"]])
    t = _nw_t(diff)
    stat = {"n": len(days), "betas_2010_2017": betas, "mean_diff_bp": float(diff.mean() * 1e4), "nw_t": t,
            "halves": halves, "miners_raw_overnight_bp": float(raw_m.mean() * 1e4),
            "miners_raw_net_2bp_a_side_bp": float(raw_m.mean() * 1e4 - 4.0),
            "phys_raw_overnight_bp": float(phys.mean() * 1e4), "phys_nw_t": _nw_t(phys)}
    if len(days) < 2000:
        return _out(stat, len(days), "inconclusive", f"{len(days)} nights < min_n 2000")
    ok = diff.mean() > 0 and t >= 2.0 and all(h["mean_bp"] > 0 for h in halves.values())
    hv = list(halves.values())
    reason = (f"miners minus placebo, beta-adjusted overnight {diff.mean() * 1e4:+.2f} bp a night, NW t {t:.2f}, "
              f"n {len(days)}; halves {hv[0]['mean_bp']:+.2f} / {hv[1]['mean_bp']:+.2f} bp; miners raw "
              f"{raw_m.mean() * 1e4:+.2f} bp ({raw_m.mean() * 1e4 - 4:+.2f} net of 2 bp a side); PHYS raw "
              f"{phys.mean() * 1e4:+.2f} bp; bar: t >= 2.0 and both halves > 0")
    return _out(stat, len(days), "supported" if ok else "not_supported", reason)


HARNESSES = {
    "b16_nfp_overnight": b16_nfp_overnight,
    "b16_efa_hefa_fomc_split": b16_efa_hefa_fomc_split,
    "b16_miners_overnight": b16_miners_overnight,
}
THEORY_MAP = {"T-866": "b16_nfp_overnight", "T-863": "b16_efa_hefa_fomc_split", "T-891": "b16_miners_overnight"}


# ================================================================ discovery 2026-12-20: month-end bond flow ==

FAMILY_REBAL = 6          # T-907..T-910, T-912, T-913 (T-911 is a method test outside the family)


def _adj(archive, sym: str) -> dict:
    return {d: v[2] for d, v in _ohlc(archive, sym).items()}


def _rets(adj: dict) -> dict:
    d = sorted(adj)
    return {d[i]: math.log(adj[d[i]] / adj[d[i - 1]]) for i in range(1, len(d))}


def _month_blocks_ci(x: np.ndarray, block: int = 3, draws: int = 10000, seed: int = 0) -> np.ndarray:
    """Circular month-block bootstrap draws of the mean."""
    n = len(x)
    rng = np.random.default_rng(seed)
    nb = math.ceil(n / block)
    idx = ((rng.integers(0, n, (draws, nb))[:, :, None] + np.arange(block)[None, None, :]) % n).reshape(draws, -1)[:, :n]
    return x[idx].mean(axis=1)


BUNDLES_911 = tuple(f"daily-history-{s}" for s in ("IEF", "TLT", "TIP", "LQD"))


def month_excess(r: dict, lo: str, hi: str) -> dict:
    """month -> last-session return minus the mean of the month's other sessions."""
    by = {}
    for d in sorted(r):
        if lo <= d <= hi:
            by.setdefault(d[:7], []).append(r[d])
    return {m: v[-1] - float(np.mean(v[:-1])) for m, v in by.items() if len(v) >= 10}


def b16_bond_month_end_decay(archive):
    """T-911: the pooled bond last-session excess after 2019-12 is under half its 2003-2019 value."""
    miss = _need(archive, BUNDLES_911)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    assets = ("IEF", "TLT", "TIP", "LQD")
    ex = {s: month_excess(_rets(_adj(archive, s)), "2003-01-01", "2026-11-30") for s in assets}
    months = sorted(set().union(*[set(v) for v in ex.values()]))
    pooled = {m: float(np.mean([ex[s][m] for s in assets if m in ex[s]])) for m in months}
    pre = np.array([pooled[m] for m in months if m < "2019-12"])
    post = np.array([pooled[m] for m in months if m >= "2019-12"])
    d_pt = post.mean() - 0.5 * pre.mean()
    dd = _month_blocks_ci(post, seed=1) - 0.5 * _month_blocks_ci(pre, seed=2)
    lo90, hi90 = (float(np.percentile(dd, q)) for q in (5, 95))
    per = {}
    for s in assets:
        a = np.array([v for m, v in ex[s].items() if m < "2019-12"])
        b = np.array([v for m, v in ex[s].items() if m >= "2019-12"])
        per[s] = {"pre_bp": float(a.mean() * 1e4), "post_bp": float(b.mean() * 1e4),
                  "D_bp": float((b.mean() - 0.5 * a.mean()) * 1e4), "n_pre": len(a), "n_post": len(b),
                  "unseen_asset": s in ("TIP", "LQD")}
    late = np.array([pooled[m] for m in months if m >= "2025-03"])
    lb = _month_blocks_ci(late, seed=3) if len(late) > 3 else np.array([np.nan])
    y22 = {"pre_2022": float(np.mean([pooled[m] for m in months if "2019-12" <= m < "2022-01"]) * 1e4),
           "2022_on": float(np.mean([pooled[m] for m in months if m >= "2022-01"]) * 1e4)}
    stat = {"pre_mean_bp": float(pre.mean() * 1e4), "post_mean_bp": float(post.mean() * 1e4), "n_pre": len(pre),
            "n_post": len(post), "D_bp": float(d_pt * 1e4), "D_ci90_bp": [lo90 * 1e4, hi90 * 1e4], "per_asset": per,
            "post_2025_03": {"n": len(late), "mean_bp": float(late.mean() * 1e4) if len(late) else None,
                             "ci90_bp": [float(np.nanpercentile(lb, 5) * 1e4), float(np.nanpercentile(lb, 95) * 1e4)]},
            "split_2022": y22, "persistence_shown": bool(lo90 > 0)}
    n = len(post)
    if n < 84:
        return _out(stat, n, "inconclusive", f"{n} post-break months < min_n 84")
    base = (f"pooled last-session excess {pre.mean() * 1e4:+.1f} bp before 2019-12 (n {len(pre)}), "
            f"{post.mean() * 1e4:+.1f} bp after (n {len(post)}); D = post - half of pre {d_pt * 1e4:+.1f} bp, "
            f"90% CI [{lo90 * 1e4:+.1f}, {hi90 * 1e4:+.1f}]")
    if hi90 < 0:
        return _out(stat, n, "supported", base + "; decay confirmed (upper bound < 0)")
    if lo90 > 0:
        return _out(stat, n, "not_supported", base + "; persistence shown (lower bound > 0): no decay beyond half")
    return _out(stat, n, "inconclusive", base + "; decay not resolved (CI spans 0), T-574's weight unchanged")


BUNDLES_908 = tuple(f"daily-history-{s}" for s in ("LQD", "IEF", "HYG", "VCIT"))


def _resid_series(rx: dict, ri: dict, lo: str, hi: str):
    days = sorted(d for d in rx if d in ri)
    out = {}
    for k in range(252, len(days)):
        d = days[k]
        if not (lo <= d <= hi):
            continue
        w = days[k - 252:k]
        x = np.array([ri[t] for t in w])
        y = np.array([rx[t] for t in w])
        b = float(np.cov(x, y)[0, 1] / np.var(x, ddof=1))
        out[d] = (rx[d] - b * ri[d], b)
    return out


def _last_flags(days: list) -> list:
    return [i == len(days) - 1 or days[i][:7] != days[i + 1][:7] for i in range(len(days))]


def b16_ig_month_end(archive):
    """T-908: LQD's IEF-hedged residual is higher on the last session of the month (2002-07..2026-11)."""
    miss = _need(archive, BUNDLES_908)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    lo, hi = "2002-07-01", "2026-11-30"
    r = {s: _rets(_adj(archive, s)) for s in ("LQD", "IEF", "HYG", "VCIT")}
    res = _resid_series(r["LQD"], r["IEF"], lo, hi)
    days = sorted(res)
    last = np.array(_last_flags(days), dtype=float)
    y = np.array([res[d][0] for d in days])
    full = _reg(y, last[:, None], boot=True, block=21)
    holm = min(1.0, full["boot_p"] * FAMILY_REBAL)
    halves = {}
    for name, a, b in (("2002-07..2014-06", lo, "2014-06-30"), ("2014-07..2026-11", "2014-07-01", hi)):
        m = np.array([a <= d <= b for d in days])
        halves[name] = _reg(y[m], last[m][:, None])
    crisis = np.array([not ("2008-09" <= d[:7] <= "2009-03" or d.startswith("2020-03")) for d in days])
    beta = float(np.mean([res[d][1] for d in days]))

    def raw(sym, lo_=lo):
        ds = [d for d in sorted(r[sym]) if lo_ <= d <= hi]
        f = np.array(_last_flags(ds), dtype=float)
        return _reg(np.array([r[sym][d] for d in ds]), f[:, None])
    vres = _resid_series(r["VCIT"], r["IEF"], "2009-11-01", hi)
    vd = sorted(vres)
    vcit = _reg(np.array([vres[d][0] for d in vd]), np.array(_last_flags(vd), dtype=float)[:, None])
    net = full["coef_bp"] - 2 * (1 + abs(beta))
    stat = {"full": full, "holm_p_family6": holm, "halves": halves, "mean_beta": beta, "net_1bp_a_side_each_leg_bp": net,
            "ex_crises": _reg(y[crisis], last[crisis][:, None]), "raw_LQD": raw("LQD"), "raw_HYG": raw("HYG"),
            "VCIT_resid": vcit}
    n = full["n_event"]
    if n < 280:
        return _out(stat, n, "inconclusive", f"{n} month-ends < min_n 280")
    ok = (full["coef_bp"] >= 2.0 and full["boot_p"] < 0.05 and holm < 0.05
          and all(h["coef_bp"] > 0 for h in halves.values()))
    h = list(halves.values())
    reason = (f"LQD minus beta x IEF on the last session {full['coef_bp']:+.2f} bp vs other sessions, n {n}, block-bootstrap "
              f"p {full['boot_p']:.3f} (Holm over the 6-test lane family {holm:.3f}); halves {h[0]['coef_bp']:+.2f} / "
              f"{h[1]['coef_bp']:+.2f} bp; raw LQD {stat['raw_LQD']['coef_bp']:+.2f} bp, VCIT residual "
              f"{vcit['coef_bp']:+.2f} bp; bar: >= 2 bp, p < 0.05, both halves > 0")
    return _out(stat, n, "supported" if ok else "not_supported", reason)


BUNDLES_909 = tuple(f"daily-history-{s}" for s in ("SPY", "TLT", "TIP", "IEF"))


def b16_bond_leg_by_gap(archive):
    """T-909: TIP+IEF over the last two sessions is higher after stock-over-bond months than bond-over-stock ones."""
    miss = _need(archive, BUNDLES_909)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    adj = {s: _adj(archive, s) for s in ("SPY", "TLT", "TIP", "IEF")}
    days = sorted(set.intersection(*[set(v) for v in adj.values()]))
    days = [d for d in days if "2003-11-01" <= d <= "2026-11-30"]
    by = {}
    for d in days:
        by.setdefault(d[:7], []).append(d)
    ms = sorted(by)
    rows = []
    for k in range(1, len(ms)):
        m, prev = ms[k], ms[k - 1]
        if m < "2003-12" or len(by[m]) < 5:
            continue
        p0, t3, t2, t = by[prev][-1], by[m][-4], by[m][-3], by[m][-1]
        gap = (adj["SPY"][t3] / adj["SPY"][p0] - 1) - (adj["TLT"][t3] / adj["TLT"][p0] - 1)
        out = 0.5 * (math.log(adj["TIP"][t] / adj["TIP"][t2]) + math.log(adj["IEF"][t] / adj["IEF"][t2]))
        tip = math.log(adj["TIP"][t] / adj["TIP"][t2])
        ief = math.log(adj["IEF"][t] / adj["IEF"][t2])
        if gap > 0.02:
            rows.append((m, 1, out, tip, ief))
        elif gap < -0.02:
            rows.append((m, 0, out, tip, ief))
    lab = np.array([x[1] for x in rows], dtype=bool)
    y = np.array([x[2] for x in rows])
    diff = float(y[lab].mean() - y[~lab].mean())
    rng = np.random.default_rng(0)
    perm = np.empty(10000)
    for i in range(10000):
        pl = rng.permutation(lab)
        perm[i] = y[pl].mean() - y[~pl].mean()
    p_perm = float((np.sum(perm >= diff) + 1) / 10001)
    n = len(rows)
    nb = math.ceil(n / 3)
    bd = []
    for _ in range(10000):
        idx = ((rng.integers(0, n, nb)[:, None] + np.arange(3)[None, :]) % n).ravel()[:n]
        ll, yy = lab[idx], y[idx]
        if ll.sum() and (~ll).sum():
            bd.append(yy[ll].mean() - yy[~ll].mean())
    bd = np.array(bd)
    p_boot = float((np.sum(bd - diff >= diff) + 1) / (len(bd) + 1))
    holm = min(1.0, max(p_perm, p_boot) * FAMILY_REBAL)
    halves = {}
    for name, a, b in (("2003-12..2014-12", "2003-12", "2014-12"), ("2015-01..2026-11", "2015-01", "2026-11")):
        m = np.array([a <= x[0] <= b for x in rows])
        halves[name] = {"n_stock": int((lab & m).sum()), "n_bond": int((~lab & m).sum()),
                        "diff_bp": float((y[lab & m].mean() - y[~lab & m].mean()) * 1e4)}
    sep = {nm: float((np.array([x[j] for x in rows])[lab].mean() - np.array([x[j] for x in rows])[~lab].mean()) * 1e4)
           for nm, j in (("TIP", 3), ("IEF", 4))}
    stat = {"n_stock_over_bond": int(lab.sum()), "n_bond_over_stock": int((~lab).sum()), "diff_bp": diff * 1e4,
            "p_permutation": p_perm, "p_block_bootstrap": p_boot, "holm_p_family6": holm, "halves": halves,
            "separate": sep, "mde_stated_bp": 13, "net_1bp_a_side_bp": diff * 1e4 - 2}
    if n < 120:
        return _out(stat, n, "inconclusive", f"{n} signal months < min_n 120")
    ok = (diff * 1e4 >= 5 and p_perm < 0.05 and p_boot < 0.05 and holm < 0.05
          and all(h["diff_bp"] > 0 for h in halves.values()))
    hv = list(halves.values())
    reason = (f"TIP+IEF over the last two sessions {diff * 1e4:+.1f} bp higher after stock-over-bond months "
              f"({int(lab.sum())}) than bond-over-stock ({int((~lab).sum())}); permutation p {p_perm:.3f}, block p {p_boot:.3f}, "
              f"Holm (6) {holm:.3f}; halves {hv[0]['diff_bp']:+.1f} / {hv[1]['diff_bp']:+.1f} bp; TIP {sep['TIP']:+.1f}, "
              f"IEF {sep['IEF']:+.1f} bp; bar: >= 5 bp, p < 0.05 both, same sign both halves")
    return _out(stat, n, "supported" if ok else "not_supported", reason)


HARNESSES.update({
    "b16_bond_month_end_decay": b16_bond_month_end_decay,
    "b16_ig_month_end": b16_ig_month_end,
    "b16_bond_leg_by_gap": b16_bond_leg_by_gap,
})
THEORY_MAP.update({"T-911": "b16_bond_month_end_decay", "T-908": "b16_ig_month_end", "T-909": "b16_bond_leg_by_gap"})
