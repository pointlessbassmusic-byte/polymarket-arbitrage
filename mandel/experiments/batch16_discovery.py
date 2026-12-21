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


# ============================================ follow-up 2026-12-20: is T-891 a metals or a volatility effect ==

POOL_918 = ("XBI", "XOP", "OIH", "KRE", "KBE", "SMH", "IBB", "ITB", "XHB", "XRT", "FXI", "EWZ", "EWW", "TAN", "EEM", "SPHB")


def _bars_full(archive, sym: str) -> dict:
    out = {}
    for r in archive.load(f"daily-history-{sym}"):
        v = r.get("value") or {}
        day = v.get("day") or r["observed_at"][:10]
        o, h, lo, c, a = (v.get(k) for k in ("open", "high", "low", "close", "adjclose"))
        if o and c and a and h and lo and min(o, c, a, h, lo) > 0:
            out[day] = (float(o), float(h), float(lo), float(c), float(a))
    return out


def on_simple(bars: dict) -> tuple[dict, dict, set]:
    """(overnight simple return with the dividend added, intraday simple return, open == close days)."""
    days = sorted(bars)
    on, intra, flat = {}, {}, set()
    for i in range(1, len(days)):
        o, _, _, c, a = bars[days[i]]
        _, _, _, c0, a0 = bars[days[i - 1]]
        on[days[i]] = o * ((a / c) / (a0 / c0)) / c0 - 1
        intra[days[i]] = c / o - 1
        if o == c:
            flat.add(days[i])
    return on, intra, flat


def _log_sd(on: dict, lo: str, hi: str) -> float:
    x = np.array([math.log1p(v) for d, v in on.items() if lo <= d <= hi])
    return float(x.std(ddof=1)) if len(x) > 50 else float("nan")


def _first_full_year(bars: dict) -> str:
    first = min(bars)
    return first if first[5:] <= "01-05" else f"{int(first[:4]) + 1}-01-01"


def b16_miners_vol_placebo(archive):
    """T-918: T-891 against a placebo of the three pool ETFs closest to the miners' 2010-2017 overnight SD."""
    syms = MINERS + POOL_918 + ("SPY", "GLD")
    miss = _need(archive, [f"daily-history-{s}" for s in syms])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    data = {s: on_simple(_bars_full(archive, s)) for s in syms}
    on = {s: data[s][0] for s in syms}
    sd = {s: _log_sd(on[s], "2010-01-01", "2017-12-31") for s in MINERS + POOL_918}
    target = float(np.mean([sd[s] for s in MINERS]))
    first = {s: min(on[s]) for s in POOL_918}
    ranked = sorted((s for s in POOL_918 if np.isfinite(sd[s])), key=lambda s: (abs(sd[s] - target), first[s]))
    placebo = tuple(ranked[:3])
    robust = ("EEM", "SPHB", "XBI")
    funds = MINERS + placebo + robust + ("GLD",)
    betas = {}
    for s in funds:
        ds = [d for d in on[s] if "2010-01-01" <= d <= "2017-12-31" and d in on["SPY"]]
        x, y = np.array([on["SPY"][d] for d in ds]), np.array([on[s][d] for d in ds])
        betas[s] = float(np.cov(x, y)[0, 1] / np.var(x, ddof=1))
    gds = [d for d in on["GLD"] if "2010-01-01" <= d <= "2017-12-31" and all(d in on[m] for m in MINERS)]
    mb = np.array([np.mean([on[m][d] for m in MINERS]) for d in gds])
    gx = np.array([on["GLD"][d] for d in gds])
    beta_gld = float(np.cov(gx, mb)[0, 1] / np.var(gx, ddof=1))
    allf = funds + ("SPY",)
    cand = [d for d in sorted(on["SPY"]) if "2018-01-01" <= d <= "2026-12-31" and all(d in on[s] for s in allf)]
    flat = [d for d in cand if any(d in data[s][2] for s in allf)]
    days = [d for d in cand if d not in set(flat)]

    def ex(s, d):
        return on[s][d] - betas[s] * on["SPY"][d]
    mex = np.array([np.mean([ex(s, d) for s in MINERS]) for d in days])
    pex = np.array([np.mean([ex(s, d) for s in placebo]) for d in days])
    rex = np.array([np.mean([ex(s, d) for s in robust]) for d in days])
    diff = mex - pex
    gold = np.array([np.mean([on[m][d] for m in MINERS]) - beta_gld * on["GLD"][d] for d in days])
    halves = {}
    for name, lo, hi in (("2018-2022", "2018-01-01", "2022-12-31"), ("2023-2026", "2023-01-01", "2026-12-31")):
        m = np.array([lo <= d <= hi for d in days])
        halves[name] = {"n": int(m.sum()), "mean_bp": float(diff[m].mean() * 1e4), "nw_t": _nw_t(diff[m])}
    t = _nw_t(diff)
    stat = {"n": len(days), "flat_nights_dropped": len(flat), "miners_sd_2010_2017": {s: sd[s] for s in MINERS},
            "target_sd": target, "pool_sd": {s: sd[s] for s in POOL_918}, "placebo": list(placebo), "betas": betas,
            "mean_diff_bp": float(diff.mean() * 1e4), "nw_t": t, "halves": halves,
            "secondary_gold_trend": {"beta_gld": beta_gld, "mean_bp": float(gold.mean() * 1e4), "nw_t": _nw_t(gold)},
            "secondary_robust_placebo_EEM_SPHB_XBI": {"mean_diff_bp": float((mex - rex).mean() * 1e4), "nw_t": _nw_t(mex - rex)},
            "placebo_own_excess_bp": float(pex.mean() * 1e4), "placebo_own_nw_t": _nw_t(pex),
            "miners_excess_bp": float(mex.mean() * 1e4), "cost_line": "2 bp a side, reported not judged"}
    if len(days) < 2000:
        return _out(stat, len(days), "inconclusive", f"{len(days)} nights < min_n 2000")
    ok = diff.mean() > 0 and t >= 2.0 and all(h["mean_bp"] > 0 for h in halves.values())
    hv = list(halves.values())
    reason = (f"miners minus a volatility-matched placebo ({'+'.join(placebo)}, 2010-2017 overnight SD nearest the "
              f"miners' {target * 1e4:.0f} bp), beta-adjusted simple overnight {diff.mean() * 1e4:+.2f} bp a night, "
              f"NW t {t:.2f}, n {len(days)}; halves {hv[0]['mean_bp']:+.2f} / {hv[1]['mean_bp']:+.2f} bp; placebo's own "
              f"excess {pex.mean() * 1e4:+.2f} bp; bar: t >= 2.0 and both halves > 0")
    if not ok:
        reason += "; T-891 not distinguishable from a volatility effect"
    return _out(stat, len(days), "supported" if ok else "not_supported", reason)


UNIVERSE_919 = ("AGG", "DBC", "EEM", "EFA", "FXA", "FXY", "GDX", "GDXJ", "GLD", "HYG", "IEF", "IJR", "IVV", "IWD", "IWF",
                "IWM", "LQD", "MBB", "PKW", "QQQ", "SIL", "SLV", "SPY", "TIP", "TLT", "USO", "VNQ", "VCIT",
                "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "PHYS", "SPHB", "SPLV", "USMV")
METALS_919 = {"GLD", "SLV", "GDX", "GDXJ", "SIL", "PHYS"}


def corwin_schultz(bars: dict, lo: str, hi: str) -> float:
    """Mean Corwin-Schultz (2012) two-day high-low spread estimate over [lo, hi], negatives set to zero."""
    days = [d for d in sorted(bars) if lo <= d <= hi]
    k = 3 - 2 * math.sqrt(2)
    out = []
    for i in range(1, len(days)):
        _, h1, l1, _, _ = bars[days[i - 1]]
        _, h2, l2, _, _ = bars[days[i]]
        beta = math.log(h1 / l1) ** 2 + math.log(h2 / l2) ** 2
        gamma = math.log(max(h1, h2) / min(l1, l2)) ** 2
        alpha = (math.sqrt(2 * beta) - math.sqrt(beta)) / k - math.sqrt(gamma / k)
        s = 2 * (math.exp(alpha) - 1) / (1 + math.exp(alpha))
        out.append(max(s, 0.0))
    return float(np.mean(out)) if out else float("nan")


def _xs_fit(gaps: dict, sd: dict, metal: dict, spr: dict, funds, with_metal=True) -> float:
    y = np.array([gaps[f] for f in funds])
    cols = [np.log([sd[f] for f in funds])]
    if with_metal:
        cols.append([metal[f] for f in funds])
    cols.append([spr[f] for f in funds])
    b, _ = ols(y, np.column_stack(cols))
    return b


def b16_etf_gap_vs_vol(archive):
    """T-919: across ~41 ETFs the 2018-2026 overnight-minus-intraday gap rises with 2010-2017 overnight SD."""
    miss = _need(archive, [f"daily-history-{s}" for s in UNIVERSE_919])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    sd, spr, metal, ser, flat_n = {}, {}, {}, {}, {}
    for f in UNIVERSE_919:
        bars = _bars_full(archive, f)
        on, intra, flat = on_simple(bars)
        lo = max("2010-01-01", _first_full_year(bars))
        sd[f] = _log_sd(on, lo, "2017-12-31")
        spr[f] = corwin_schultz(bars, lo, "2017-12-31")
        metal[f] = 1.0 if f in METALS_919 else 0.0
        ds = [d for d in sorted(on) if "2018-01-01" <= d <= "2026-12-31" and d not in flat]
        flat_n[f] = sum(1 for d in flat if d >= "2018-01-01")
        ser[f] = {d: (on[d], intra[d]) for d in ds}
    funds = [f for f in UNIVERSE_919 if np.isfinite(sd[f]) and np.isfinite(spr[f]) and ser[f]]
    gaps = {f: float(np.mean([v[0] for v in ser[f].values()]) - np.mean([v[1] for v in ser[f].values()])) for f in funds}
    lgaps = {f: float(np.mean([math.log1p(v[0]) for v in ser[f].values()]) - np.mean([math.log1p(v[1]) for v in ser[f].values()]))
             for f in funds}
    b = _xs_fit(gaps, sd, metal, spr, funds)
    nm = [f for f in funds if not metal[f]]
    b_nm = _xs_fit(gaps, sd, metal, spr, nm, with_metal=False)
    b_log = _xs_fit(lgaps, sd, metal, spr, funds)
    alld = sorted(set().union(*[set(ser[f]) for f in funds]))
    n = len(alld)
    pos = {d: i for i, d in enumerate(alld)}
    G = np.zeros((n, len(funds)))
    M = np.zeros((n, len(funds)))
    for j, f in enumerate(funds):
        for d, v in ser[f].items():
            G[pos[d], j] = v[0] - v[1]
            M[pos[d], j] = 1.0
    rng = np.random.default_rng(0)
    nb = math.ceil(n / 20)
    b1s, b2s, nms = [], [], []
    for _ in range(10000):
        idx = ((rng.integers(0, n, nb)[:, None] + np.arange(20)[None, :]) % n).ravel()[:n]
        c = np.bincount(idx, minlength=n).astype(float)
        w = c @ M
        gv = np.where(w > 0, (c @ G) / np.where(w > 0, w, 1), [gaps[f] for f in funds])
        g = dict(zip(funds, gv))
        bb = _xs_fit(g, sd, metal, spr, funds)
        b1s.append(bb[1])
        b2s.append(bb[2])
        nms.append(_xs_fit(g, sd, metal, spr, nm, with_metal=False)[1])
    b1s, b2s, nms = np.array(b1s), np.array(b2s), np.array(nms)
    p = float((np.sum(b1s - b[1] >= b[1]) + 1) / (len(b1s) + 1))
    p_nm = float((np.sum(nms - b_nm[1] >= b_nm[1]) + 1) / (len(nms) + 1))
    b2_ci = [float(np.percentile(b2s, 2.5)), float(np.percentile(b2s, 97.5))]
    stat = {"n_funds": len(funds), "funds": funds, "b1_bp_per_log_sd": float(b[1] * 1e4), "p_one_sided": p,
            "b2_metal_bp": float(b[2] * 1e4), "b2_ci95_bp": [x * 1e4 for x in b2_ci], "b3_spread": float(b[3]),
            "b1_no_metals_bp": float(b_nm[1] * 1e4), "p_no_metals": p_nm, "b1_log_returns_bp": float(b_log[1] * 1e4),
            "gaps_bp": {f: gaps[f] * 1e4 for f in funds}, "sd_2010_2017": sd, "cs_spread": spr,
            "flat_days_dropped": flat_n}
    if len(funds) < 35:
        return _out(stat, len(funds), "inconclusive", f"{len(funds)} funds < min_n 35")
    ok = b[1] > 0 and p < 0.025 and b_nm[1] > 0
    vol_class = ok and b2_ci[0] <= 0 <= b2_ci[1]
    stat["metals_premium_classed_as_volatility"] = bool(vol_class)
    reason = (f"slope of the 2018-2026 overnight-minus-intraday gap on log 2010-2017 overnight SD {b[1] * 1e4:+.1f} bp per "
              f"log unit, n {len(funds)} ETFs, bootstrap p {p:.4f}; without metal funds {b_nm[1] * 1e4:+.1f} bp (p {p_nm:.4f}); "
              f"metal dummy {b[2] * 1e4:+.2f} bp, 95% CI [{b2_ci[0] * 1e4:+.2f}, {b2_ci[1] * 1e4:+.2f}]; in log returns "
              f"{b_log[1] * 1e4:+.1f} bp; bar: p < 0.025 and the no-metals slope > 0")
    if vol_class:
        reason += "; the metals premium is classed as a volatility effect"
    return _out(stat, len(funds), "supported" if ok else "not_supported", reason)


HARNESSES.update({"b16_miners_vol_placebo": b16_miners_vol_placebo, "b16_etf_gap_vs_vol": b16_etf_gap_vs_vol})
THEORY_MAP.update({"T-918": "b16_miners_vol_placebo", "T-919": "b16_etf_gap_vs_vol"})


# ============================================================== discovery 2026-12-20: daily rain (T-929) ==

def _cside(c: dict, side: str):
    v = c.get(side) or {}
    for k in ("close_dollars", "close"):
        x = v.get(k)
        if x is not None:
            try:
                x = float(x)
            except (TypeError, ValueError):
                continue
            return x / 100.0 if x > 1.0 else x
    return None


def rain_rows(archive) -> list[dict]:
    """One row per settled market with a two-sided book in the last candle ending at or before the decision time."""
    out = []
    for r in archive.load("kalshi-rain-daily-decision"):
        v = r["value"]
        if v.get("result") not in ("yes", "no"):
            continue
        cs = [c for c in v.get("candles") or [] if int(c.get("end_period_ts", 0)) <= int(v["decision_ts"])]
        if not cs:
            continue
        c = max(cs, key=lambda k: int(k["end_period_ts"]))
        bid, ask = _cside(c, "yes_bid"), _cside(c, "yes_ask")
        if bid is None or ask is None or not (0 < bid < ask < 1):
            continue
        out.append({"ticker": v["ticker"], "day": v["event_day"], "series": v["series"], "bid": bid, "ask": ask,
                    "mid": (bid + ask) / 2, "yes": 1 if v["result"] == "yes" else 0})
    return out


def _cluster_t(x: np.ndarray, g: list) -> tuple[float, float]:
    """Mean and its date-clustered t."""
    m = float(x.mean())
    sums = {}
    for xi, gi in zip(x - m, g):
        sums[gi] = sums.get(gi, 0.0) + xi
    G = len(sums)
    v = sum(s * s for s in sums.values()) / len(x) ** 2 * (G / max(G - 1, 1))
    return m, (m / math.sqrt(v) if v > 0 else float("nan"))


US_HOLIDAYS_2025_2026 = {"2025-11-27", "2025-12-25", "2026-01-01", "2026-01-19", "2026-02-16", "2026-05-25", "2026-07-04",
                         "2026-09-07", "2026-10-12", "2026-11-11", "2026-11-26", "2026-12-25", "2025-12-24", "2025-12-31"}


def b16_rain_low_pop_no(archive):
    """T-929: on Kalshi daily rain, YES at 0.05-0.30 at noon local standard time the day before settles YES too rarely."""
    miss = _need(archive, ["kalshi-rain-daily-decision"])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    rows = rain_rows(archive)
    band = [r for r in rows if 0.05 <= r["mid"] <= 0.30]

    def leg(rs):
        if not rs:
            return {"n": 0}
        no_ask = np.array([1 - r["bid"] for r in rs])
        pay = np.array([1 - r["yes"] for r in rs], dtype=float)
        net = pay - no_ask - 0.07 * no_ask * (1 - no_ask)
        m, t = _cluster_t(net, [r["day"] for r in rs])
        return {"n": len(rs), "dates": len({r["day"] for r in rs}), "series": len({r["series"] for r in rs}),
                "mean_net_no": m, "t_date_clustered": t, "yes_freq": float(np.mean([r["yes"] for r in rs])),
                "mean_yes_mid": float(np.mean([r["mid"] for r in rs]))}
    main = leg(band)
    stat = {"rows_two_sided": len(rows), "band_0.05_0.30": main,
            "descriptive_0.30_0.70": leg([r for r in rows if 0.30 < r["mid"] <= 0.70]),
            "holiday_stratum": leg([r for r in band if r["day"] in US_HOLIDAYS_2025_2026])}
    n = main.get("n", 0)
    if n < 800 or main.get("dates", 0) < 100:
        return _out(stat, n, "inconclusive",
                    f"{n} contracts on {main.get('dates', 0)} dates in the 0.05-0.30 band, under the registered 800 contracts "
                    f"from 100 dates" + (f"; so far NO nets {main['mean_net_no']:+.3f} per contract, t {main['t_date_clustered']:.2f}, "
                                         f"YES settled {main['yes_freq']:.2f} against a mean mid {main['mean_yes_mid']:.2f}" if n else ""))
    ok = main["mean_net_no"] > 0 and main["t_date_clustered"] >= 2.0
    reason = (f"NO bought at the ask when YES mid is 0.05-0.30 at noon local standard time the day before: "
              f"{main['mean_net_no']:+.3f} per contract after fee, date-clustered t {main['t_date_clustered']:.2f}, n {n} on "
              f"{main['dates']} dates; YES settled {main['yes_freq']:.3f} against a mean mid {main['mean_yes_mid']:.3f}; bar: t >= 2.0")
    return _out(stat, n, "supported" if ok else "not_supported", reason)


HARNESSES.update({"b16_rain_low_pop_no": b16_rain_low_pop_no})
THEORY_MAP.update({"T-929": "b16_rain_low_pop_no"})


# ---------------------------------------------------------------- T-912, T-910 (sweep 2026-12-19 rebalanceflow lane)
BUNDLES_912 = ("daily-history-IEF", "daily-history-TIP")


def _weekday(d: str) -> int:
    return dt.date.fromisoformat(d).weekday()


def b16_friday_month_end_bond(archive):
    """T-912: the bond last-session excess is larger on Friday month-ends, net of the ordinary Friday effect."""
    miss = _need(archive, BUNDLES_912)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    lo, hi = "2003-01-01", "2026-11-30"
    rets = {s: {d: v for d, v in _rets(_adj(archive, s)).items() if lo <= d <= hi} for s in ("IEF", "TIP")}
    ex = {s: month_excess(r, lo, hi) for s, r in rets.items()}
    last = {}
    for r in rets.values():
        for d in r:
            if d > last.get(d[:7], ""):
                last[d[:7]] = d
    months = sorted(m for m in set(ex["IEF"]) | set(ex["TIP"]) if m in last)
    pooled = np.array([np.mean([ex[s][m] for s in ex if m in ex[s]]) for m in months])
    fri = np.array([_weekday(last[m]) == 4 for m in months])
    diff1 = float(pooled[fri].mean() - pooled[~fri].mean())
    me_weeks = {dt.date.fromisoformat(d).isocalendar()[:2] for d in last.values()}
    days = sorted(set(rets["IEF"]) | set(rets["TIP"]))
    daily = {d: float(np.mean([rets[s][d] for s in rets if d in rets[s]])) for d in days}
    calm = [d for d in days if dt.date.fromisoformat(d).isocalendar()[:2] not in me_weeks]
    fr = np.array([daily[d] for d in calm if _weekday(d) == 4])
    ot = np.array([daily[d] for d in calm if _weekday(d) != 4])
    placebo = float(fr.mean() - ot.mean())
    stat = diff1 - placebo
    a, b = pooled[fri], pooled[~fri]
    welch_t = float(diff1 / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))
    rng = np.random.default_rng(0)
    perm = np.empty(10000)
    for k in range(10000):
        f = rng.permutation(fri)
        perm[k] = pooled[f].mean() - pooled[~f].mean()
    p = float((np.sum(perm >= diff1) + 1) / (len(perm) + 1))
    halves = {}
    for name, l2, h2 in (("2003-2014", "2003-01", "2014-12"), ("2015-2026", "2015-01", "2026-11")):
        m = np.array([l2 <= x <= h2 for x in months])
        halves[name] = float((pooled[m & fri].mean() - pooled[m & ~fri].mean() - placebo) * 1e4)
    n = len(months)
    ok = stat * 1e4 >= 5 and p < 0.05
    verdict = "inconclusive" if n < 270 else ("supported" if ok else "not_supported")
    reason = (f"pooled IEF+TIP {lo[:7]}..{hi[:7]}, {n} month-ends ({int(fri.sum())} Fridays): Friday minus other last-session "
              f"excess {diff1 * 1e4:+.2f} bp, ordinary Friday effect on non-month-end weeks {placebo * 1e4:+.2f} bp, "
              f"net {stat * 1e4:+.2f} bp (bar >= 5); permutation p {p:.3f} (Welch t {welch_t:.2f}); halves net "
              f"{halves['2003-2014']:+.2f} / {halves['2015-2026']:+.2f} bp")
    return _out({"n": n, "n_friday": int(fri.sum()), "diff_month_end_bp": diff1 * 1e4, "placebo_bp": placebo * 1e4,
                 "stat_bp": stat * 1e4, "p_perm": p, "welch_t": welch_t, "halves_net_bp": halves}, n, verdict, reason)


BUNDLES_910 = ("daily-history-TIP", "daily-history-SPY", "daily-history-TLT", "daily-history--GSPC", "fred-DGS10")


def _fred(archive, name):
    rows = sorted((r["value"]["day"], float(r["value"]["value"])) for r in archive.load(name)
                   if isinstance(r.get("value"), dict) and r["value"].get("value") is not None)
    return [d for d, _ in rows], np.array([v for _, v in rows])


def b16_quarter_end_bond_by_gap(archive):
    """T-910: the quarter-end last-session bond return is lower after bonds beat equities quarter-to-date at T-3."""
    from mandel.experiments.batch11_xasset import synth_returns
    miss = _need(archive, BUNDLES_910)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    d10, y10 = _fred(archive, "fred-DGS10")
    sd, sr = synth_returns(d10, y10, "1990-01-01", "2026-11-30")
    synth = dict(zip(sd, (math.log1p(x) for x in sr)))
    synth_days = sorted(synth)
    tip = {d: v for d, v in _rets(_adj(archive, "TIP")).items() if d >= "2003-12-01"}
    spy, tlt = _adj(archive, "SPY"), _adj(archive, "TLT")
    gspc = {d: v[1] for d, v in _ohlc(archive, "-GSPC").items()}
    lqd = _rets(_adj(archive, "LQD")) if not _need(archive, ["daily-history-LQD"]) else {}

    def stock(d):
        return spy.get(d) if d >= "1993-02-01" else gspc.get(d)
    eq_days = sorted(d for d in set(gspc) | set(spy) if "1989-12-01" <= d <= "2026-11-30")
    by_q = {}
    for d in eq_days:
        by_q.setdefault((d[:4], (int(d[5:7]) - 1) // 3), []).append(d)
    qs = sorted(by_q)
    synth_cum = np.cumsum([synth[d] for d in synth_days])
    cum = dict(zip(synth_days, synth_cum))

    def synth_level(d):                                    # cumulative log return to the last FRED day <= d
        i = np.searchsorted(synth_days, d, side="right") - 1
        return cum[synth_days[i]] if i >= 0 else None
    rows = []
    for k in range(1, len(qs)):
        q, prev = by_q[qs[k]], by_q[qs[k - 1]]
        if len(q) < 10 or k == len(qs) - 1:               # the last quarter in the data is unfinished (2026-Q4 ends after 11-30)
            continue
        base, t3, lastd = prev[-1], q[-4], q[-1]
        if not (stock(base) and stock(t3)):
            continue
        s_qtd = math.log(stock(t3) / stock(base))
        if t3 >= "2002-08-01" and tlt.get(base) and tlt.get(t3):
            b_qtd = math.log(tlt[t3] / tlt[base])
        else:
            lb, lt = synth_level(base), synth_level(t3)
            if lb is None or lt is None:
                continue
            b_qtd = lt - lb
        month = lastd[:7]
        s_last = max((d for d in synth_days if d[:7] == month), default=None)
        legs = {}
        if s_last:
            legs["synth10"] = synth[s_last]
        if lastd in tip:
            legs["TIP"] = tip[lastd]
        if not legs:
            continue
        rows.append({"q": f"{qs[k][0]}Q{qs[k][1] + 1}", "bond_over_stock": b_qtd > s_qtd, "pooled": float(np.mean(list(legs.values()))),
                     **legs, "LQD": lqd.get(lastd)})
    x = np.array([r["pooled"] for r in rows])
    g = np.array([r["bond_over_stock"] for r in rows])
    diff = float(x[g].mean() - x[~g].mean())
    welch_t = float(diff / math.sqrt(x[g].var(ddof=1) / g.sum() + x[~g].var(ddof=1) / (~g).sum()))
    rng = np.random.default_rng(0)
    perm = np.empty(10000)
    for k in range(10000):
        f = rng.permutation(g)
        perm[k] = x[f].mean() - x[~f].mean()
    p = float((np.sum(perm <= diff) + 1) / (len(perm) + 1))
    early = np.array([r["q"] < "2003" for r in rows])
    d_early = float(x[early & g].mean() - x[early & ~g].mean())
    per = {}
    for leg in ("synth10", "TIP", "LQD"):
        v = [(r[leg], r["bond_over_stock"]) for r in rows if r.get(leg) is not None]
        a = np.array([u for u, f in v if f]); b = np.array([u for u, f in v if not f])
        per[leg] = {"diff_bp": float((a.mean() - b.mean()) * 1e4) if len(a) and len(b) else None, "n": len(v)}
    n = len(rows)
    ok = diff * 1e4 <= -5 and p < 0.10 and d_early < 0
    verdict = "inconclusive" if n < 90 else ("supported" if ok else "not_supported")
    reason = (f"{n} quarter-ends {rows[0]['q']}..{rows[-1]['q']} ({int(g.sum())} bond-over-stock at T-3): pooled last-session "
              f"return difference {diff * 1e4:+.2f} bp (bar <= -5), permutation p {p:.3f} (Welch t {welch_t:.2f}); 1990-2002 "
              f"synthetic subsample {d_early * 1e4:+.2f} bp (must be negative); per leg synth10 {per['synth10']['diff_bp']:+.2f}, "
              f"TIP {per['TIP']['diff_bp']:+.2f} bp; LQD reported {per['LQD']['diff_bp'] if per['LQD']['diff_bp'] is None else round(per['LQD']['diff_bp'], 2)} bp")
    return _out({"n": n, "n_bond_over_stock": int(g.sum()), "diff_bp": diff * 1e4, "p_perm": p, "welch_t": welch_t,
                 "early_1990_2002_bp": d_early * 1e4, "per_leg": per}, n, verdict, reason)


HARNESSES.update({"b16_friday_month_end_bond": b16_friday_month_end_bond, "b16_quarter_end_bond_by_gap": b16_quarter_end_bond_by_gap})
THEORY_MAP.update({"T-912": "b16_friday_month_end_bond", "T-910": "b16_quarter_end_bond_by_gap"})


# ------------------------------------------- T-906, T-925 (observed-value tests: KXHIGH post-peak, monthly rain post-CLI)
def _ratio_cluster(groups: list) -> tuple[float, float]:
    """Contract-weighted mean of per-group (sum, count) with its cluster-robust t (ratio estimator)."""
    S = sum(s for s, _ in groups)
    N = sum(n for _, n in groups)
    if N <= 0:
        return float("nan"), float("nan")
    m = S / N
    k = len(groups)
    v = sum((s - m * n) ** 2 for s, n in groups) / N ** 2 * (k / max(k - 1, 1))
    return m, (m / math.sqrt(v) if v > 0 else float("nan"))


def _ceil_fee_10(p: float) -> float:
    """Kalshi taker fee per contract on a 10-contract order: ceil(0.07 * 10 * p * (1 - p)) cents over 10."""
    return math.ceil(round(0.07 * 10 * p * (1 - p) * 100, 6)) / 100 / 10


def b16_kxhigh_post_peak(archive):
    """T-906: the bucket holding the 18:40 running METAR max, >= 1F inside both edges, YES ask 0.85-0.98 at 19:00 LST."""
    miss = _need(archive, ["kalshi-high-observed-1900"])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    rows = [r["value"] for r in archive.load("kalshi-high-observed-1900")]
    scanned = len(rows)
    margin_ok = [v for v in rows if v.get("margin") is not None and v["margin"] >= 1.0 and v.get("result") in ("yes", "no")]
    quoted = [v for v in margin_ok if v.get("quote") and 0 < v["quote"]["bid"] < v["quote"]["ask"] < 1]
    band = [v for v in quoted if 0.85 <= v["quote"]["ask"] <= 0.98]
    per_city, nets, groups = {}, [], []
    miss_obs = 0
    for v in band:
        p = v["quote"]["ask"]
        cost = p + _ceil_fee_10(p)
        pay = 1.0 if v["result"] == "yes" else 0.0
        net = (pay - cost) / cost
        nets.append(net)
        groups.append((net, 1))
        per_city[v["cli"]] = per_city.get(v["cli"], 0.0) + net
        if v.get("settled_bucket") != v["ticker"]:
            miss_obs += 1
    n = len(band)
    stat = {"city_days_scanned": scanned, "margin_ok": len(margin_ok), "two_sided_quote": len(quoted), "in_band": n,
            "cities": len(per_city), "observed_not_settled_rate": (miss_obs / n if n else None),
            "mean_ask": (float(np.mean([v["quote"]["ask"] for v in band])) if n else None),
            "settle_rate": (float(np.mean([v["result"] == "yes" for v in band])) if n else None),
            "pnl_by_city": {k: round(x, 4) for k, x in sorted(per_city.items())}}
    if not n:
        return _out(stat, 0, "inconclusive", f"no city-day in the band out of {scanned} scanned")
    m, t = _ratio_cluster(groups)
    pos = sum(x for x in per_city.values() if x > 0)
    top = max(per_city.values()) / pos if pos > 0 else None
    stat.update({"mean_net_per_dollar": m, "t_cityday": t, "top_city_share_of_positive_pnl": top})
    if n < 300:
        return _out(stat, n, "inconclusive",
                    f"{n} city-days in the 0.85-0.98 band, under the registered 300; so far {m:+.4f} per dollar, t {t:.2f}, "
                    f"settle rate {stat['settle_rate']:.3f} vs mean ask {stat['mean_ask']:.3f}")
    ok = m > 0 and t >= 2.0 and (top is not None and top <= 0.25)
    reason = (f"{n} city-days over {len(per_city)} cities: YES at the 19:00 LST ask plus the 10-lot fee nets {m:+.4f} per dollar, "
              f"city-day t {t:.2f}; settle rate {stat['settle_rate']:.3f} vs mean ask {stat['mean_ask']:.3f}; observed bucket "
              f"not the settled bucket in {stat['observed_not_settled_rate']:.1%}; largest city "
              f"{'n/a' if top is None else f'{top:.0%}'} of positive P&L (bar 25%); bar: mean > 0, t >= 2.0")
    return _out(stat, n, "supported" if ok else "not_supported", reason)


def b16_rainm_post_cli(archive):
    """T-925: taker-YES prints <= 0.96 on a monthly rain strike after the CLI month-to-date passes it."""
    miss = _need(archive, ["kalshi-rainm-cli-episodes"])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    import datetime as _dt
    ts = lambda s: _dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    eps = [r["value"] for r in archive.load("kalshi-rainm-cli-episodes")]
    groups, pre97, not_yes, open_after, groups_ok = [], 0, 0, 0, []
    for e in eps:
        iss, cl = ts(e["issued"]), ts(e["close"])
        if cl > iss + 120:
            open_after += 1
        if e["result"] != "yes":
            not_yes += 1
        if any(t["p"] >= 0.97 for t in e["trades"] if ts(t["t"]) < iss):
            pre97 += 1
        settle = 1.0 if e["result"] == "yes" else 0.0
        q = [t for t in e["trades"] if iss + 120 <= ts(t["t"]) <= cl and t["side"] == "yes" and t["p"] <= 0.96]
        if q:
            g_ = (sum(t["n"] * (settle - t["p"] - 0.07 * t["p"] * (1 - t["p"])) for t in q), sum(t["n"] for t in q))
            groups.append(g_)
            if e["result"] == "yes":
                groups_ok.append(g_)
    n = len(eps)
    m_ok, t_ok = _ratio_cluster(groups_ok) if groups_ok else (float("nan"), float("nan"))
    k = len(groups)
    m, t = _ratio_cluster(groups) if groups else (float("nan"), float("nan"))
    stat = {"episodes": n, "events": len({e["event"] for e in eps}), "stations": len({e["station"] for e in eps}),
            "market_open_after_issuance_plus_2min": open_after, "kalshi_result_not_yes": not_yes,
            "share_traded_ge_0.97_before_issuance": (pre97 / n if n else None), "episodes_with_qualifying_print": k,
            "share_with_print": (k / n if n else None), "contracts": sum(c for _, c in groups),
            "mean_net_per_contract": m, "t_episode": t,
            "variant_excluding_result_contradicts_cli": {"episodes_with_print": len(groups_ok), "mean_net_per_contract": m_ok,
                                                         "t_episode": t_ok}}
    if n < 60:
        return _out(stat, n, "inconclusive", f"{n} episodes, under the registered 60")
    share = k / n
    ok = share >= 0.10 and k > 0 and m > 0 and t >= 2.0
    reason = (f"{n} CLI strike-crossing episodes on {stat['stations']} stations: {k} ({share:.1%}) had a taker-YES print <= 0.96 "
              f"after the issuance + 2 min (bar 10%); those prints net {m:+.4f} per contract after fee, episode-clustered t "
              f"{t:.2f} on {stat['contracts']:.0f} contracts; {stat['share_traded_ge_0.97_before_issuance']:.0%} of strikes "
              f"already traded >= 0.97 before the issuance; Kalshi result not YES in {not_yes} (a CLI later corrected, the "
              f"material-error class); excluding those, {len(groups_ok)} episodes net {m_ok:+.4f}, t {t_ok:.2f}")
    return _out(stat, n, "supported" if ok else "not_supported", reason)


HARNESSES.update({"b16_kxhigh_post_peak": b16_kxhigh_post_peak, "b16_rainm_post_cli": b16_rainm_post_cli})
THEORY_MAP.update({"T-906": "b16_kxhigh_post_peak", "T-925": "b16_rainm_post_cli"})


# ------------------------------------------------ T-934 (sweep 2026-12-21 goldsession): miners night attributed to metals
BUNDLES_934 = tuple(f"daily-history-{s}" for s in ("GDX", "GDXJ", "SIL", "GLD", "SLV", "SPY"))


def _cc_total(bars: dict) -> dict:
    """day -> close-to-close total return from adjclose."""
    days = sorted(bars)
    return {days[i]: bars[days[i]][4] / bars[days[i - 1]][4] - 1 for i in range(1, len(days))}


def metal_betas_934(archive, kind: str = "cc") -> dict:
    """Basket-on-(GLD, SLV, SPY) OLS betas over 2010-2017, from close-to-close (cc) or overnight (on) returns."""
    syms = ("GDX", "GDXJ", "SIL", "GLD", "SLV", "SPY")
    bars = {s: _bars_full(archive, s) for s in syms}
    ret = {s: (_cc_total(bars[s]) if kind == "cc" else on_simple(bars[s])[0]) for s in syms}
    ds = [d for d in sorted(ret["SPY"]) if "2010-01-01" <= d <= "2017-12-31" and all(d in ret[s] for s in syms)]
    y = np.array([np.mean([ret[m][d] for m in MINERS]) for d in ds])
    X = np.column_stack([[ret[s][d] for d in ds] for s in ("GLD", "SLV", "SPY")])
    b, _ = ols(y, X)
    g = np.array([ret["GLD"][d] for d in ds])
    return {"n_fit": len(ds), "GLD": float(b[1]), "SLV": float(b[2]), "SPY": float(b[3]),
            "gld_only": float(np.cov(g, y)[0, 1] / np.var(g, ddof=1))}


def b16_miners_metal_attribution(archive):
    """T-934: the miners' 2018-2026 night minus frozen 2010-2017 cc betas x same-night GLD, SLV, SPY."""
    miss = _need(archive, BUNDLES_934)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    beta = metal_betas_934(archive, "cc")
    beta_on = metal_betas_934(archive, "on")
    syms = ("GDX", "GDXJ", "SIL", "GLD", "SLV", "SPY")
    on = {s: on_simple(_bars_full(archive, s))[0] for s in syms}
    days = [d for d in sorted(on["SPY"]) if "2018-01-01" <= d <= "2026-12-31" and all(d in on[s] for s in syms)]
    rm = np.array([np.mean([on[m][d] for m in MINERS]) for d in days])
    g, sl, sp = (np.array([on[s][d] for d in days]) for s in ("GLD", "SLV", "SPY"))

    def leg(b, mask=None):
        mk = np.ones(len(days), bool) if mask is None else mask
        e = (rm - b["GLD"] * g - b["SLV"] * sl - b["SPY"] * sp)[mk]
        t = _nw_t(e)
        se = abs(e.mean() / t) if t and np.isfinite(t) and t != 0 else float("nan")
        expl = float(np.mean((b["GLD"] * g + b["SLV"] * sl)[mk]))
        tot = float(np.mean((rm - b["SPY"] * sp)[mk]))
        return {"n": int(mk.sum()), "mean_bp": float(e.mean() * 1e4), "nw_t": t,
                "upper90_bp": float((e.mean() + 1.645 * se) * 1e4), "explained_share": (expl / tot if tot else None),
                "excess_bp": tot * 1e4, "metal_part_bp": expl * 1e4}
    halves = {n_: np.array([lo <= d <= hi for d in days]) for n_, lo, hi in
              (("2018-2022", "2018-01-01", "2022-12-31"), ("2023-2026", "2023-01-01", "2026-12-31"))}
    main = leg(beta)
    hv = {k: leg(beta, m) for k, m in halves.items()}
    eg = rm - beta["gld_only"] * g
    stat = {"betas_cc_2010_2017": beta, "main": main, "halves": hv, "secondary_overnight_betas": {"betas": beta_on, **leg(beta_on)},
            "secondary_gld_only": {"beta": beta["gld_only"], "mean_bp": float(eg.mean() * 1e4), "nw_t": _nw_t(eg)}}
    n = main["n"]
    if n < 2000:
        return _out(stat, n, "inconclusive", f"{n} nights < min_n 2000")

    def metal_ok(r):
        return r["upper90_bp"] < 5 and r["explained_share"] is not None and r["explained_share"] >= 0.5
    a = metal_ok(main) and all(metal_ok(r) for r in hv.values())
    b_ = main["mean_bp"] > 0 and main["nw_t"] >= 2.0 and all(r["mean_bp"] > 0 for r in hv.values())
    outcome = "metal night" if a else ("own night" if b_ else "inconclusive")
    h = list(hv.values())
    reason = (f"outcome: {outcome}. {n} nights 2018-2026, frozen 2010-2017 cc betas GLD {beta['GLD']:.2f} SLV {beta['SLV']:.2f} "
              f"SPY {beta['SPY']:.2f}: residual {main['mean_bp']:+.2f} bp a night (NW t {main['nw_t']:.2f}, 90% upper "
              f"{main['upper90_bp']:+.2f} bp, bar < +5), metals explain {main['explained_share']:.2f} of the {main['excess_bp']:+.2f} bp "
              f"excess (bar >= 0.5); halves residual {h[0]['mean_bp']:+.2f} / {h[1]['mean_bp']:+.2f} bp, upper "
              f"{h[0]['upper90_bp']:+.2f} / {h[1]['upper90_bp']:+.2f}, share {h[0]['explained_share']:.2f} / {h[1]['explained_share']:.2f}")
    verdict = "supported" if a else ("not_supported" if b_ else "inconclusive")
    return _out(stat, n, verdict, reason)


HARNESSES.update({"b16_miners_metal_attribution": b16_miners_metal_attribution})
THEORY_MAP.update({"T-934": "b16_miners_metal_attribution"})


# ------------------------------------------------ T-935 (sweep 2026-12-21 goldsession): the GLD NAV night (close -> LBMA PM)
def _easter(y: int) -> dt.date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mo = (h + l_ - 7 * m + 114) // 31
    return dt.date(y, mo, (h + l_ - 7 * m + 114) % 31 + 1)


def uk_bank_holidays(y: int) -> set:
    """England and Wales bank holidays, with the one-off moves and additions 2004-2026."""
    def obs(d):
        return d + dt.timedelta(days={5: 2, 6: 1}.get(d.weekday(), 0))

    def first_mon(mo):
        d = dt.date(y, mo, 1)
        return d + dt.timedelta(days=(7 - d.weekday()) % 7)

    def last_mon(mo):
        d = dt.date(y, mo + 1, 1) - dt.timedelta(days=1)
        return d - dt.timedelta(days=d.weekday())
    e = _easter(y)
    out = {obs(dt.date(y, 1, 1)), e - dt.timedelta(days=2), e + dt.timedelta(days=1), first_mon(5), last_mon(5), last_mon(8)}
    xmas = dt.date(y, 12, 25)
    if xmas.weekday() == 5:
        out |= {dt.date(y, 12, 27), dt.date(y, 12, 28)}
    elif xmas.weekday() == 6:
        out |= {dt.date(y, 12, 26), dt.date(y, 12, 27)}
    elif xmas.weekday() == 4:
        out |= {xmas, dt.date(y, 12, 28)}
    else:
        out |= {xmas, dt.date(y, 12, 26)}
    moves = {2012: (last_mon(5), [dt.date(2012, 6, 4), dt.date(2012, 6, 5)]),
             2022: (last_mon(5), [dt.date(2022, 6, 2), dt.date(2022, 6, 3), dt.date(2022, 9, 19)]),
             2020: (first_mon(5), [dt.date(2020, 5, 8)])}
    if y in moves:
        out.discard(moves[y][0])
        out |= set(moves[y][1])
    out |= {d for d in (dt.date(2011, 4, 29), dt.date(2023, 5, 8)) if d.year == y}
    return {d.isoformat() for d in out}


def _us_half_days(y: int) -> set:
    tg = dt.date(y, 11, 1)
    tg += dt.timedelta(days=(3 - tg.weekday()) % 7 + 21)
    out = {(tg + dt.timedelta(days=1)).isoformat()}
    for d in (dt.date(y, 12, 24), dt.date(y, 7, 3)):
        if d.weekday() < 5:
            out.add(d.isoformat())
    return out


def _uk_us_mismatch(d: dt.date) -> bool:
    """US on daylight time while the UK is not (second Sunday of March to last Sunday of March; last Sunday of October
    to first Sunday of November); the LBMA PM then lands at 11:00 ET."""
    y = d.year
    mar2 = dt.date(y, 3, 1) + dt.timedelta(days=(6 - dt.date(y, 3, 1).weekday()) % 7 + 7)
    marl = dt.date(y, 3, 31) - dt.timedelta(days=(dt.date(y, 3, 31).weekday() + 1) % 7)
    octl = dt.date(y, 10, 31) - dt.timedelta(days=(dt.date(y, 10, 31).weekday() + 1) % 7)
    nov1 = dt.date(y, 11, 1) + dt.timedelta(days=(6 - dt.date(y, 11, 1).weekday()) % 7)
    return mar2 <= d < marl or octl <= d < nov1


def b16_gld_nav_night(archive):
    """T-935: ln(NAV_t / GLD close_{t-1}) + fee accrual, 2018-2026, with a timing check against hourly GLD first."""
    miss = _need(archive, ["ssga-gld-nav", "daily-history-GLD", "hourly-GLD"])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    nav, prem = {}, {}
    for r in archive.load("ssga-gld-nav"):
        v = r["value"]
        nav[v["day"]] = v["nav"]
        if v.get("premium_pct") is not None:
            prem[v["day"]] = v["premium_pct"] / 100.0
    bars = _bars_full(archive, "GLD")
    days = sorted(d for d in bars if d in nav)
    # timing check: correlation of ln(NAV_t / close_{t-1}) with GLD's cumulative return from close_{t-1} to each bar's end
    import zoneinfo
    ny = zoneinfo.ZoneInfo("America/New_York")
    hb = {}
    for r in archive.load("hourly-GLD"):
        v = r["value"]
        if not v.get("volume"):
            continue
        t = dt.datetime.fromtimestamp(v["t"], ny)
        hb.setdefault(t.date().isoformat(), {})[t.strftime("%H:%M")] = v["close"]
    corr = {}
    alld = sorted(bars)
    prev = {alld[i]: alld[i - 1] for i in range(1, len(alld))}
    for slot in ("09:30", "10:30", "11:30", "12:30", "13:30", "14:30", "15:30"):
        xs, ys = [], []
        for d, h in hb.items():
            if d in nav and d in prev and prev[d] in bars and slot in h:
                c0 = bars[prev[d]][3]
                xs.append(math.log(h[slot] / c0))
                ys.append(math.log(nav[d] / c0))
        if len(xs) > 50:
            corr[slot] = {"n": len(xs), "corr": float(np.corrcoef(xs, ys)[0, 1]),
                          "slope": float(np.polyfit(xs, ys, 1)[0])}
    peak = max(corr, key=lambda s: corr[s]["corr"]) if corr else None
    timing_ok = peak in ("09:30", "10:30")
    # nights
    drop_uk, drop_stale = 0, 0
    rows = []
    for i in range(1, len(days)):
        d, d0 = days[i], days[i - 1]
        if prev.get(d) != d0:
            continue
        dd = dt.date.fromisoformat(d)
        cal = (dd - dt.date.fromisoformat(d0)).days
        if d in uk_bank_holidays(dd.year) or d[5:] in ("12-24", "12-31") or d in _us_half_days(dd.year):
            drop_uk += 1
            continue
        if abs(math.log(nav[d] / nav[d0]) + 0.004 / 365 * cal) < 2e-6:
            drop_stale += 1
            continue
        c0 = bars[d0][3]
        o = bars[d][0]
        rows.append({"d": d, "nav": math.log(nav[d] / c0) + 0.004 / 365 * cal, "co": math.log(o / c0),
                     "mismatch": _uk_us_mismatch(dd),
                     "stripped": (math.log(nav[d] / (c0 / (1 + prem[d0]))) + 0.004 / 365 * cal) if d0 in prem else None})

    def leg(sel):
        x = np.array([r["nav"] for r in sel])
        if len(x) < 30:
            return {"n": len(x)}
        co = np.array([r["co"] for r in sel])
        return {"n": len(x), "mean_bp": float(x.mean() * 1e4), "nw_t": _nw_t(x), "close_open_bp": float(co.mean() * 1e4),
                "ratio_nav_over_close_open": float(x.mean() / co.mean()) if co.mean() else None}
    main_rows = [r for r in rows if "2018-01-01" <= r["d"] <= "2026-12-31"]
    main = leg(main_rows)
    h1 = leg([r for r in main_rows if r["d"] <= "2022-12-31"])
    h2 = leg([r for r in main_rows if r["d"] >= "2023-01-01"])
    st = [r["stripped"] for r in main_rows if r["stripped"] is not None and r["d"] >= "2025-01-01"]
    stat = {"timing_check": {"by_bar_open": corr, "peak": peak, "ok": timing_ok}, "dropped_uk_holiday_half_day": drop_uk,
            "dropped_stale_nav": drop_stale, "main_2018_2026": main, "2018-2022": h1, "2023-2026": h2,
            "era_2004_2017": leg([r for r in rows if r["d"] < "2018-01-01"]),
            "mismatch_weeks_2018_2026": leg([r for r in main_rows if r["mismatch"]]),
            "premium_stripped_2025_on": ({"n": len(st), "mean_bp": float(np.mean(st) * 1e4), "nw_t": _nw_t(np.array(st))}
                                         if len(st) > 30 else {"n": len(st)})}
    n = main.get("n", 0)
    if not timing_ok:
        return _out(stat, n, "inconclusive", f"timing check failed: the NAV correlates best with the {peak} bar, not 09:30 or 10:30")
    if n < 2000:
        return _out(stat, n, "inconclusive", f"{n} nights < min_n 2000")
    ok = main["mean_bp"] > 0 and main["nw_t"] >= 2.0 and h1["mean_bp"] > 0 and h2["mean_bp"] > 0
    ps = stat["premium_stripped_2025_on"]
    reason = (f"timing check peaks at the {peak} bar (corr {corr[peak]['corr']:.3f}); GLD NAV night (close to LBMA PM, fee added back) "
              f"{main['mean_bp']:+.2f} bp, NW t {main['nw_t']:.2f}, n {n} 2018-2026; halves {h1['mean_bp']:+.2f} / "
              f"{h2['mean_bp']:+.2f} bp (t {h1['nw_t']:.2f} / {h2['nw_t']:.2f}); close-to-open on the same nights "
              f"{main['close_open_bp']:+.2f} bp (ratio {main['ratio_nav_over_close_open']:.2f}, reported); premium-stripped 2025 on "
              f"{ps.get('mean_bp', float('nan')):+.2f} bp (n {ps['n']}); bar: t >= 2.0 and both halves > 0")
    return _out(stat, n, "supported" if ok else "not_supported", reason)


HARNESSES.update({"b16_gld_nav_night": b16_gld_nav_night})
THEORY_MAP.update({"T-935": "b16_gld_nav_night"})


# ---------------------------------------- T-920, T-932, T-955: overnight results re-measured with SIP quotes (alpaca-quote-rows)
def _quote_rows(archive) -> dict:
    """day -> symbol -> derived quote row."""
    out = {}
    for r in archive.load("alpaca-quote-rows"):
        v = r["value"]
        out.setdefault(v["d"], {})[v["s"]] = v
    return out


def _halves_1822(days: list, x: np.ndarray) -> dict:
    out = {}
    for name, lo, hi in (("2018-2022", "2018-01-01", "2022-12-31"), ("2023-on", "2023-01-01", "2099-12-31")):
        m = np.array([lo <= d <= hi for d in days])
        out[name] = {"n": int(m.sum()), "mean_bp": float(x[m].mean() * 1e4) if m.sum() else None,
                     "nw_t": _nw_t(x[m]) if m.sum() > 30 else None}
    return out


def b16_quote_open_recheck(archive):
    """T-920: T-891's miners-minus-placebo night and T-549's QQQ/IWM gap with the 09:31 NBBO mid as the open."""
    syms = MINERS + PLACEBO + ("SPY", "QQQ", "IWM")
    miss = _need(archive, ["alpaca-quote-rows"] + [f"daily-history-{s}" for s in syms])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    q = _quote_rows(archive)
    bars = {s: _ohlc(archive, s) for s in syms}
    on = {s: overnight(bars[s]) for s in syms}
    betas = {}
    for s in MINERS + PLACEBO:
        ds = [d for d in on[s] if "2010-01-01" <= d <= "2017-12-31" and d in on["SPY"]]
        y, x = np.array([on[s][d] for d in ds]), np.array([on["SPY"][d] for d in ds])
        betas[s] = float(np.cov(x, y)[0, 1] / np.var(x, ddof=1))
    seven = MINERS + PLACEBO + ("SPY",)

    def om(s, d):
        v = (q.get(d) or {}).get(s) or {}
        return None if v.get("open_mid_bp") is None else v["open_mid_bp"] / 1e4
    cand = [d for d in sorted(on["SPY"]) if d >= "2018-01-01" and all(d in on[s] for s in seven)]
    days = [d for d in cand if all(om(s, d) is not None for s in seven)]

    def diff(mid: bool):
        def o(s, d):
            return on[s][d] + (om(s, d) if mid else 0.0)
        return np.array([np.mean([o(s, d) - betas[s] * o("SPY", d) for s in MINERS])
                         - np.mean([o(s, d) - betas[s] * o("SPY", d) for s in PLACEBO]) for d in days])
    d_first, d_mid = diff(False), diff(True)
    ratio = float(d_mid.mean() / d_first.mean()) if d_first.mean() else float("nan")
    gaps = {}
    for s in ("QQQ", "IWM"):
        ds = [d for d in sorted(on[s]) if d >= "2018-01-01" and om(s, d) is not None]
        g_first = np.array([on[s][d] - math.log(bars[s][d][1] / bars[s][d][0]) for d in ds])
        g_mid = np.array([on[s][d] + om(s, d) - (math.log(bars[s][d][1] / bars[s][d][0]) - om(s, d)) for d in ds])
        gaps[s] = {"n": len(ds), "first_trade_gap_bp": float(g_first.mean() * 1e4), "mid_gap_bp": float(g_mid.mean() * 1e4),
                   "mid_nw_t": _nw_t(g_mid)}
    open_vs_mid = {s: float(np.mean([-om(s, d) for d in days]) * 1e4) for s in seven}
    stat = {"n": len(days), "nights_dropped_no_quote": len(cand) - len(days), "betas_2010_2017": betas,
            "first_trade_diff_bp": float(d_first.mean() * 1e4), "first_trade_nw_t": _nw_t(d_first),
            "mid_open_diff_bp": float(d_mid.mean() * 1e4), "mid_open_nw_t": _nw_t(d_mid), "ratio": ratio,
            "halves_mid": _halves_1822(days, d_mid), "qqq_iwm": gaps, "official_open_minus_0931_mid_bp": open_vs_mid}
    n = len(days)
    if n < 1800:
        return _out(stat, n, "inconclusive", f"{n} nights with a valid 09:31 quote for all seven funds < min_n 1800")
    t = stat["mid_open_nw_t"]
    ok = d_mid.mean() > 0 and t >= 1.65 and ratio >= 0.5 and all(g["mid_gap_bp"] > 0 for g in gaps.values())
    reason = (f"{n} nights 2018 on: miners minus placebo {d_first.mean() * 1e4:+.2f} bp with first-trade opens, "
              f"{d_mid.mean() * 1e4:+.2f} bp with the 09:31 mid (NW t {t:.2f}, ratio {ratio:.2f}; bar t >= 1.65, ratio >= 0.5); "
              f"QQQ gap {gaps['QQQ']['mid_gap_bp']:+.2f} bp (first trade {gaps['QQQ']['first_trade_gap_bp']:+.2f}), IWM "
              f"{gaps['IWM']['mid_gap_bp']:+.2f} bp (first trade {gaps['IWM']['first_trade_gap_bp']:+.2f}); bar: both > 0")
    return _out(stat, n, "supported" if ok else "not_supported", reason)


def b16_miners_quoted_cost(archive):
    """T-932: the miners night after the quoted half-spreads at the prior close and at 09:31."""
    miss = _need(archive, ["alpaca-quote-rows"] + [f"daily-history-{s}" for s in MINERS + ("SPY",)])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    q = _quote_rows(archive)
    on = {s: overnight(_ohlc(archive, s)) for s in MINERS + ("SPY",)}
    betas = {}
    for s in MINERS:
        ds = [d for d in on[s] if "2010-01-01" <= d <= "2017-12-31" and d in on["SPY"]]
        y, x = np.array([on[s][d] for d in ds]), np.array([on["SPY"][d] for d in ds])
        betas[s] = float(np.cov(x, y)[0, 1] / np.var(x, ddof=1))
    qdays = sorted(q)
    prev = {qdays[i]: qdays[i - 1] for i in range(1, len(qdays))}
    days = [d for d in sorted(on["SPY"]) if d >= "2018-01-01" and d in prev and all(d in on[s] for s in MINERS)]
    net, netb, used, no_quote = [], [], [], 0
    for d in days:
        costs = []
        for s in MINERS:
            a, c = (q[d].get(s) or {}).get("open_spread_bp"), (q[prev[d]].get(s) or {}).get("close_spread_bp")
            if a is not None and c is not None:
                costs.append((a + c) / 2 / 1e4)
        if not costs:
            no_quote += 1
            continue
        raw = float(np.mean([on[s][d] for s in MINERS]))
        cost = float(np.mean(costs))
        net.append(raw - cost)
        netb.append(float(np.mean([on[s][d] - betas[s] * on["SPY"][d] for s in MINERS])) - cost)
        used.append(d)
    net, netb = np.array(net), np.array(netb)
    hs, by_year = [], {}
    for d in qdays:
        for s in MINERS:
            v = q[d].get(s) or {}
            for k in ("open_spread_bp", "close_spread_bp"):
                if v.get(k) is not None:
                    by_year.setdefault(d[:4], {}).setdefault(s, []).append(v[k] / 2)
                    if d >= "2024-01-01":
                        hs.append((s, v[k] / 2))
    half = float(np.mean([np.mean([x for s2, x in hs if s2 == s]) for s in MINERS])) if hs else float("nan")
    stat = {"n": len(used), "nights_no_quote": no_quote, "half_spread_bp_2024_on": half,
            "half_spread_by_year": {y: {s: round(float(np.mean(v)), 2) for s, v in d_.items()} for y, d_ in sorted(by_year.items())},
            "net_bp": float(net.mean() * 1e4) if len(net) else None, "net_nw_t": _nw_t(net) if len(net) > 30 else None,
            "net_beta_adjusted_bp": float(netb.mean() * 1e4) if len(netb) else None,
            "net_beta_adjusted_nw_t": _nw_t(netb) if len(netb) > 30 else None,
            "halves_net": _halves_1822(used, net) if len(net) else {}}
    n = len(used)
    if n < 1500:
        return _out(stat, n, "inconclusive", f"{n} nights with quotes < min_n 1500")
    a_ok = half <= 3.0
    b_ok = net.mean() > 0 and stat["net_nw_t"] >= 1.65
    reason = (f"(a) mean quoted half-spread 2024 on {half:.2f} bp a side over GDX, GDXJ, SIL at the close and 09:31 (bar <= 3.0): "
              f"{'pass' if a_ok else 'fail'}; (b) {n} nights 2018 on, basket night minus both half-spreads {net.mean() * 1e4:+.2f} bp, "
              f"NW t {stat['net_nw_t']:.2f} (bar > 0, t >= 1.65): {'pass' if b_ok else 'fail'}; beta-adjusted net "
              f"{netb.mean() * 1e4:+.2f} bp (t {stat['net_beta_adjusted_nw_t']:.2f}), reported")
    return _out(stat, n, "supported" if (a_ok and b_ok) else "not_supported", reason)


FEE_955 = {"GLD": 0.0040, "SLV": 0.0050}


def b16_gld_slv_quote_night(archive):
    """T-955: the GLD+SLV night measured to the 09:31 NBBO mid, against the same nights' close-to-first-trade."""
    miss = _need(archive, ["alpaca-quote-rows", "daily-history-GLD", "daily-history-SLV"])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    q = _quote_rows(archive)
    per, per30 = {}, {}
    for s in ("GLD", "SLV"):
        bars = _bars_full(archive, s)
        ds = sorted(bars)
        for i in range(1, len(ds)):
            d, d0 = ds[i], ds[i - 1]
            if d < "2018-01-01":
                continue
            v = (q.get(d) or {}).get(s) or {}
            if v.get("open_mid_bp") is None:
                continue
            fee = FEE_955[s] / 365 * (dt.date.fromisoformat(d) - dt.date.fromisoformat(d0)).days
            first = math.log(bars[d][0] / bars[d0][3]) + fee
            per.setdefault(d, {})[s] = (first + v["open_mid_bp"] / 1e4, first)
            if v.get("open30_mid_bp") is not None:
                per30.setdefault(d, {})[s] = first + v["open30_mid_bp"] / 1e4
    days = sorted(per)
    one_fund = sum(1 for d in days if len(per[d]) == 1)
    mid = np.array([np.mean([x[0] for x in per[d].values()]) for d in days])
    first = np.array([np.mean([x[1] for x in per[d].values()]) for d in days])
    ratio = float(mid.mean() / first.mean()) if len(days) and first.mean() else float("nan")
    by_fund = {}
    for s in ("GLD", "SLV"):
        x = np.array([per[d][s][0] for d in days if s in per[d]])
        f = np.array([per[d][s][1] for d in days if s in per[d]])
        by_fund[s] = {"n": len(x), "mid_bp": float(x.mean() * 1e4), "nw_t": _nw_t(x), "first_trade_bp": float(f.mean() * 1e4)}
    m30 = np.array([np.mean(list(per30[d].values())) for d in sorted(per30)])
    n = len(days)
    stat = {"n": n, "nights_one_fund_only": one_fund, "mid_bp": float(mid.mean() * 1e4) if n else None,
            "nw_t": _nw_t(mid) if n > 30 else None, "first_trade_bp": float(first.mean() * 1e4) if n else None,
            "first_trade_nw_t": _nw_t(first) if n > 30 else None, "ratio": ratio, "by_fund": by_fund,
            "halves": _halves_1822(days, mid) if n else {},
            "sensitivity_0930_30_mid_bp": float(m30.mean() * 1e4) if len(m30) else None}
    if n < 1500:
        return _out(stat, n, "inconclusive", f"{n} nights with a valid 09:31 quote < min_n 1500")
    ok = mid.mean() > 0 and stat["nw_t"] >= 2.0 and ratio >= 0.5
    reason = (f"{n} nights 2018 on: GLD+SLV close to the 09:31 mid {mid.mean() * 1e4:+.2f} bp (NW t {stat['nw_t']:.2f}, bar >= 2.0) "
              f"against {first.mean() * 1e4:+.2f} bp to the first trade (ratio {ratio:.2f}, bar >= 0.5); GLD "
              f"{by_fund['GLD']['mid_bp']:+.2f} / SLV {by_fund['SLV']['mid_bp']:+.2f} bp; 09:30:30 mid "
              f"{stat['sensitivity_0930_30_mid_bp']:+.2f} bp")
    return _out(stat, n, "supported" if ok else "not_supported", reason)


HARNESSES.update({"b16_quote_open_recheck": b16_quote_open_recheck, "b16_miners_quoted_cost": b16_miners_quoted_cost,
                  "b16_gld_slv_quote_night": b16_gld_slv_quote_night})
THEORY_MAP.update({"T-920": "b16_quote_open_recheck", "T-932": "b16_miners_quoted_cost", "T-955": "b16_gld_slv_quote_night"})


# ------------------------------------------------ T-933: resting-side markout on Kalshi BTC hourly and 15-minute markets
def b16_kxbtc_maker_markout(archive):
    """T-933: +5 minute maker markout after a 0.0175 p(1-p) fee on public KXBTCD/KXBTC15M trades (aggregates bundle)."""
    miss = _need(archive, ["kalshi-btc-maker-markout-summary"])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    s = next(iter(archive.load("kalshi-btc-maker-markout-summary")))["value"]
    m5 = s["all"]["mk5"]
    n = m5["n"]
    if n < 2000:
        return _out(s, n, "inconclusive", f"{n} prints < min_n 2000")
    ok = m5["mean_c"] > 0 and m5["t"] >= 1.65
    v = s["variants"]
    ch = s["mk5_by_taker_chasing_5bp_spot_move"]
    reason = (f"{n} public prints on {s['tickers']} tickers: maker markout at +5 min after the registered fee {m5['mean_c']:+.2f}c "
              f"a contract, ticker-clustered t {m5['t']:.1f} (bar > 0, t >= 1.65); +1 min {s['all']['mk1']['mean_c']:+.2f}c "
              f"(t {s['all']['mk1']['t']:.1f}); KXBTCD {s['KXBTCD']['mk5']['mean_c']:+.2f}c (t {s['KXBTCD']['mk5']['t']:.1f}), "
              f"KXBTC15M {s['KXBTC15M']['mk5']['mean_c']:+.2f}c (t {s['KXBTC15M']['mk5']['t']:.1f}); at the series' own maker fee "
              f"of zero {v['fee_0_mk5']['mean_c']:+.2f}c (t {v['fee_0_mk5']['t']:.1f}), reported; when the taker chases a >= 5 bp "
              f"spot move {ch['chase']['mean_c']:+.2f}c (t {ch['chase']['t']:.1f}), otherwise {ch['other']['mean_c']:+.2f}c "
              f"(t {ch['other']['t']:.1f}), a post-hoc split; windows were chosen by a private trader's activity, and prints in "
              f"a market's last 5 minutes have no +5 mark")
    return _out(s, n, "supported" if ok else "not_supported", reason)


HARNESSES.update({"b16_kxbtc_maker_markout": b16_kxbtc_maker_markout})
THEORY_MAP.update({"T-933": "b16_kxbtc_maker_markout"})
