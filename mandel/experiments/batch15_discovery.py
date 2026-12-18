"""
Batch 15, the daily discovery sweeps (2026-12-15 onward): pre-registered sweep theories run as written.
=======================================================================================================

  * T-837  Emerging-market equity VRP: (VXEEM_t/100)^2 against EEM's realised variance over sessions t+1..t+21
           (dividend-adjusted log returns, annualised x 252/21). Entry every 21st EEM session from 2011-03-16;
           windows do not overlap. Statistic: mean gap and mean ratio 1 - RV/IV^2. Null: mean gap <= 0, one-sided
           circular block bootstrap (blocks of 6 windows, 20,000 draws, seed 0). Pass: mean gap > 0 with p < 0.01,
           mean ratio > 0.15, and the same three holding in both halves (2011-2018, 2019-2026); min_n 180 windows.
           No costs (existence test). Robustness reported only: RV from non-overlapping 2-day returns. The
           model-priced put spread named as a secondary report is not computed here and says so.
"""

from __future__ import annotations

import math

import numpy as np

from mandel.experiments.batch6_surf import _out

START = "2011-03-16"
SPLIT = "2019-01-01"
H = 21
BLOCK = 6
DRAWS = 20000
MIN_N = 180
BUNDLES_837 = ("cboe-VXEEM-history", "daily-history-EEM")


def _closes(archive, name: str, field: str) -> tuple[list, np.ndarray]:
    rows = {}
    for r in archive.load(name):
        v = r.get("value") or {}
        day = v.get("day") or r["observed_at"][:10]
        x = v.get(field)
        if x is not None and float(x) > 0:
            rows[day] = float(x)
    days = sorted(rows)
    return days, np.array([rows[d] for d in days])


def _boot_p_greater(x: np.ndarray, block: int, draws: int, seed: int = 0) -> float:
    """One-sided p for mean > 0: circular block bootstrap of the centred series."""
    n = len(x)
    if n < 2:
        return float("nan")
    rng = np.random.default_rng(seed)
    c = x - x.mean()
    nb = math.ceil(n / block)
    starts = rng.integers(0, n, size=(draws, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
    means = c[idx.reshape(draws, -1)[:, :n]].mean(axis=1)
    return float((np.sum(means >= x.mean()) + 1) / (draws + 1))


def vrp_windows(days: list, adj: np.ndarray, vdays: list, v: np.ndarray, start: str = START, h: int = H) -> list[dict]:
    """Non-overlapping windows: entry at every h-th session from ``start``; IV is the index close on the entry day
    or, when Cboe has no print that day, the last close before it (never a later one)."""
    lr = np.diff(np.log(adj))                      # lr[k] = log(adj[k+1]/adj[k])
    out = []
    i = next((k for k, d in enumerate(days) if d >= start), None)
    j = -1
    while i is not None and i + h < len(days):
        d = days[i]
        while j + 1 < len(vdays) and vdays[j + 1] <= d:
            j += 1
        if j >= 0:
            iv2 = (v[j] / 100.0) ** 2
            r = lr[i:i + h]                         # sessions i+1 .. i+h
            rv = float(np.sum(r ** 2) * 252 / h)
            r2 = np.log(adj[i + 2:i + h + 1:2] / adj[i:i + h - 1:2])     # non-overlapping 2-day returns
            rv2 = float(np.sum(r2 ** 2) * 252 / (2 * len(r2))) if len(r2) else float("nan")
            out.append({"day": d, "iv2": float(iv2), "rv": rv, "rv_2day": rv2, "gap": float(iv2 - rv),
                        "ratio": float(1 - rv / iv2), "stale_iv": vdays[j] != d})
        i += h
    return out


def _summ(ws: list[dict]) -> dict:
    if not ws:
        return {"n": 0}
    g = np.array([w["gap"] for w in ws])
    q = np.array([w["ratio"] for w in ws])
    p = _boot_p_greater(g, BLOCK, DRAWS)
    return {"n": len(ws), "mean_gap": float(g.mean()), "mean_ratio": float(q.mean()), "median_ratio": float(np.median(q)),
            "p_gap_greater": p, "share_positive": float(np.mean(g > 0)),
            "pass": bool(g.mean() > 0 and p < 0.01 and q.mean() > 0.15)}


def b15_vrp_eem_vxeem(archive):
    """T-837: VXEEM^2 exceeds EEM's realised variance over the next 21 sessions (non-overlapping, 2011-03..)."""
    missing = []
    for b in BUNDLES_837:
        try:
            archive.get(b)
        except KeyError:
            missing.append(b)
    if missing:
        return _out({"missing": missing}, 0, "inconclusive", f"not archived: {', '.join(missing)} (rule 9)")
    days, adj = _closes(archive, "daily-history-EEM", "adjclose")
    vdays, v = _closes(archive, "cboe-VXEEM-history", "close")
    ws = vrp_windows(days, adj, vdays, v)
    full = _summ(ws)
    first = _summ([w for w in ws if w["day"] < SPLIT])
    second = _summ([w for w in ws if w["day"] >= SPLIT])
    g2 = np.array([w["iv2"] - w["rv_2day"] for w in ws if np.isfinite(w["rv_2day"])])
    robust = {"mean_gap_rv_2day": float(g2.mean()) if len(g2) else None,
              "p_gap_greater_rv_2day": _boot_p_greater(g2, BLOCK, DRAWS) if len(g2) > 1 else None}
    n = full["n"]
    if n < MIN_N:
        verdict = "inconclusive"
        why = f"{n} windows < min_n {MIN_N}"
    elif full["pass"] and first.get("pass") and second.get("pass"):
        verdict = "supported"
        why = "full sample and both halves pass"
    else:
        verdict = "not_supported"
        fails = [k for k, s in (("full", full), ("2011-2018", first), ("2019-2026", second)) if not s.get("pass")]
        why = "fails in " + ", ".join(fails)
    stat = {"full": full, "first_half": first, "second_half": second, "robust_2day": robust,
            "windows": [{k: w[k] for k in ("day", "iv2", "rv", "gap", "ratio")} for w in ws],
            "stale_iv_windows": int(sum(w["stale_iv"] for w in ws)), "start": START, "split": SPLIT, "horizon": H,
            "block_windows": BLOCK, "draws": DRAWS, "costs": "none (existence test, as registered)",
            "secondary_put_spread": "not computed in this run (registered as a secondary report only)"}

    def f(s):
        return (f"gap {s['mean_gap']:+.4f}, ratio {s['mean_ratio']:+.3f}, p {s['p_gap_greater']:.4f}, n {s['n']}"
                if s.get("n") else "n 0")
    reason = (f"VXEEM^2 vs EEM 21-session RV, non-overlapping from {START}: full {f(full)}; 2011-2018 {f(first)}; "
              f"2019-2026 {f(second)}; 2-day RV robustness gap {robust['mean_gap_rv_2day']:+.4f} — {why}")
    return _out(stat, n, verdict, reason)


HARNESSES = {"b15_vrp_eem_vxeem": b15_vrp_eem_vxeem}
THEORY_MAP = {"T-837": "b15_vrp_eem_vxeem"}


# ---------------------------------------------------------------------------------------------------------- T-844 --
#  * T-844  VIX-scaled max-loss budget on model-priced monthly ^GSPC 5%/10%-OTM put spreads, 1990-2026 (the T-131
#           engine: puts priced at flat VIX IV, standard monthly expiry calendar, collateral idle in both arms). Each cycle
#           risks f of equity at max loss: constant f = 2%, scaled f = 2% x min(20/VIX, 1.5) at the entry close;
#           scale-down-only min(20/VIX, 1.0) reported, not gated. Equity compounds per cycle. Statistic: CAGR / max
#           drawdown, scaled vs constant. Pass: scaled ratio >= 1.2 x constant ratio with a paired block bootstrap
#           (6-cycle blocks) p < 0.10, where p = share of draws with scaled < 1.2 x constant, AND the worst calendar year
#           no worse than the constant budget's. min_n 400 cycles. No costs in either arm (identical). MODEL-PRICED.

BUNDLES_844 = ("daily-history--GSPC", "cboe-VIX-history", "fred-DTB3")
F0, CAP_UP, CAP_DOWN, BAR = 0.02, 1.5, 1.0, 1.2
MIN_N_844 = 400


def _days_closes(archive, name: str):
    rows = {}
    for r in archive.load(name):
        v = r.get("value") or {}
        c = v.get("close")
        if c is not None and c > 0:
            rows[r["observed_at"][:10]] = float(c)
    days = sorted(rows)
    return days, np.array([rows[d] for d in days])


def _by_day(archive, name: str, field: str) -> dict:
    out = {}
    for r in archive.load(name):
        v = r.get("value") or {}
        if v.get(field) is not None and v.get("day"):
            out[str(v["day"])[:10]] = float(v[field])
    return out


def _path(x: np.ndarray, f: np.ndarray) -> np.ndarray:
    return np.cumprod(1.0 + f * x)


def _cagr_dd(eq: np.ndarray, years: float) -> tuple[float, float, float]:
    e = np.r_[1.0, eq]
    cagr = e[-1] ** (1 / years) - 1 if e[-1] > 0 else -1.0
    dd = float(np.max(1 - e / np.maximum.accumulate(e)))
    return float(cagr), dd, (cagr / dd if dd > 0 else float("inf"))


def _worst_year(x: np.ndarray, f: np.ndarray, exits: list) -> tuple[str, float]:
    yr = {}
    for xi, fi, d in zip(x, f, exits):
        yr[d[:4]] = yr.get(d[:4], 1.0) * (1 + fi * xi)
    y = min(yr, key=yr.get)
    return y, yr[y] - 1


def sizing_compare(x: np.ndarray, vix: np.ndarray, exits: list, years: float, draws: int = 5000, block: int = 6, seed: int = 0) -> dict:
    fc = np.full(len(x), F0)
    fs = F0 * np.minimum(20.0 / vix, CAP_UP)
    fd = F0 * np.minimum(20.0 / vix, CAP_DOWN)
    res = {}
    for k, f in (("constant", fc), ("scaled", fs), ("scale_down_only", fd)):
        c, dd, ratio = _cagr_dd(_path(x, f), years)
        wy, wr = _worst_year(x, f, exits)
        res[k] = {"cagr": c, "max_dd": dd, "ratio": ratio, "worst_year": wy, "worst_year_return": wr, "max_f": float(f.max()),
                  "gap_stress_20pct_worst": -float(f.max())}       # a -20% one-day gap puts both legs in the money: the full budget
    rng = np.random.default_rng(seed)
    n = len(x); nb = math.ceil(n / block); below = 0; rel = []
    for _ in range(draws):
        idx = ((rng.integers(0, n, nb)[:, None] + np.arange(block)[None, :]) % n).ravel()[:n]
        rc = _cagr_dd(_path(x[idx], fc[idx]), years)[2]
        rs = _cagr_dd(_path(x[idx], fs[idx]), years)[2]
        below += rs < BAR * rc
        rel.append(rs / rc if rc not in (0, float("inf")) else np.nan)
    res["p_scaled_below_bar"] = float((below + 1) / (draws + 1))
    res["relative_ratio"] = res["scaled"]["ratio"] / res["constant"]["ratio"]
    res["relative_ratio_boot_5_50_95"] = [float(np.nanpercentile(rel, q)) for q in (5, 50, 95)]
    return res


def b15_vix_scaled_sizing(archive):
    """T-844: VIX-scaled max-loss budget vs a constant 2% budget on model-priced monthly ^GSPC put spreads."""
    from mandel.experiments.structures import Q, metric, monthly_cycles, run_structure
    missing = []
    for b in BUNDLES_844:
        try:
            archive.get(b)
        except KeyError:
            missing.append(b)
    if missing:
        return _out({"missing": missing}, 0, "inconclusive", f"not archived: {', '.join(missing)} (rule 9)")
    days, closes = _days_closes(archive, "daily-history--GSPC")
    vix = _by_day(archive, "cboe-VIX-history", "close")
    rates = _by_day(archive, "fred-DTB3", "value")
    legs = [("put", "short", 1, 0.95), ("put", "long", 1, 0.90)]
    res = run_structure(days, closes, vix, rates, legs, 30, 21, ("flat", 1.0), None, start="1990-01-01", q=Q,
                        schedule=monthly_cycles(days))
    x = metric(res, "per_max_loss")
    n = len(x)
    if n < MIN_N_844:
        return _out({"n": n}, n, "inconclusive", f"{n} cycles < min_n {MIN_N_844}")
    years = (np.datetime64(res["exit"][-1]) - np.datetime64(res["day"][0])).astype(int) / 365.25
    cmp_ = sizing_compare(x, np.asarray(res["vix"], float), list(res["exit"]), float(years))
    C, S = cmp_["constant"], cmp_["scaled"]
    ok_ratio = cmp_["relative_ratio"] >= BAR and cmp_["p_scaled_below_bar"] < 0.10
    ok_year = S["worst_year_return"] >= C["worst_year_return"]
    verdict = "supported" if ok_ratio and ok_year else "not_supported"
    stat = {**cmp_, "n": n, "first": res["day"][0], "last": res["exit"][-1], "years": float(years),
            "mean_pnl_per_max_loss": float(x.mean()), "label": "MODEL-PRICED (flat VIX IV, no skew, no costs)"}
    D = cmp_["scale_down_only"]
    reason = (f"{n} monthly cycles {res['day'][0]}..{res['exit'][-1]}, model-priced: CAGR/maxDD constant "
              f"{C['cagr']*100:.2f}%/{C['max_dd']*100:.1f}% = {C['ratio']:.3f}, scaled {S['cagr']*100:.2f}%/{S['max_dd']*100:.1f}% = "
              f"{S['ratio']:.3f} (x{cmp_['relative_ratio']:.2f}, bar x{BAR}, p {cmp_['p_scaled_below_bar']:.3f}); worst year constant "
              f"{C['worst_year']} {C['worst_year_return']*100:+.2f}%, scaled {S['worst_year']} {S['worst_year_return']*100:+.2f}%; "
              f"scale-down-only {D['ratio']:.3f} (reported); -20% gap costs up to {S['max_f']*100:.1f}% scaled vs 2.0% constant — "
              f"{'pass' if verdict == 'supported' else 'fails: ' + ', '.join(m for m, ok in (('ratio bar', ok_ratio), ('worst year', ok_year)) if not ok)}")
    return _out(stat, n, verdict, reason)


HARNESSES["b15_vix_scaled_sizing"] = b15_vix_scaled_sizing
THEORY_MAP["T-844"] = "b15_vix_scaled_sizing"


# ---------------------------------------------------------------------------------------------------------- T-843 --
#  * T-843  Post-2020 decay of the S&P put-write premium. Month-end closes of Cboe PUT, WPUT, CNDR, BXM and ^GSPC;
#           simple monthly returns in excess of DTB3 (prior month-end print / 12). Each index's excess return is regressed
#           on ^GSPC's over the full common sample (2007-06..2026-11); monthly alpha = intercept + residual. Eras:
#           pre 2007-06..2019-12, post 2021-01..2026-11, 2020 in neither (primary). PUT-BXM uses the raw monthly
#           difference. Statistic D = 0.5 x pre mean - post mean; p = share of era-wise block-bootstrap draws (6-month
#           blocks, 10,000) with D <= 0. Pass: PUT post < 0.5 x pre with p < 0.10, AND the same direction (post below
#           pre) for WPUT, CNDR and PUT-BXM. A pre-era alpha <= 0 leaves nothing to decay and fails. min_n 70 post months.

BUNDLES_843 = ("cboe-PUT-history", "cboe-WPUT-history", "cboe-CNDR-history", "cboe-BXM-history", "fred-DTB3", "daily-history--GSPC")
PRE_843, POST_843, MIN_N_843 = ("2007-06", "2019-12"), ("2021-01", "2026-11"), 70


def _month_end(daymap: dict) -> dict:
    out = {}
    for d in sorted(daymap):
        out[d[:7]] = daymap[d]
    return out


def _monthly_returns(me: dict) -> dict:
    ks = sorted(me)
    return {k: me[k] / me[p] - 1 for p, k in zip(ks[:-1], ks[1:])}


def _era_boot_p(pre: np.ndarray, post: np.ndarray, draws: int = 10000, block: int = 6, seed: int = 0) -> float:
    rng = np.random.default_rng(seed)

    def bm(x):
        n = len(x); nb = math.ceil(n / block)
        idx = ((rng.integers(0, n, (draws, nb))[:, :, None] + np.arange(block)[None, None, :]) % n).reshape(draws, -1)[:, :n]
        return x[idx].mean(axis=1)
    d = 0.5 * bm(pre) - bm(post)
    return float((np.sum(d <= 0) + 1) / (draws + 1))


def decay_table(ex: dict, mkt: dict, months: list, eras=(PRE_843, POST_843), skip=("2020",), era_beta=False) -> dict:
    """ex: {name: {month: excess return}}, mkt: {month: excess return}. Returns pre/post alpha means per series."""
    out = {}
    pre_m = [m for m in months if eras[0][0] <= m <= eras[0][1] and m[:4] not in skip]
    post_m = [m for m in months if eras[1][0] <= m <= eras[1][1] and m[:4] not in skip]
    for name, s in ex.items():
        if name == "PUT-BXM":
            a = {m: s[m] for m in months if m in s}
        else:
            common = [m for m in months if m in s and m in mkt]

            def alphas(ms):
                y = np.array([s[m] for m in ms]); x = np.array([mkt[m] for m in ms])
                b = np.polyfit(x, y, 1)[0]
                return {m: s[m] - b * mkt[m] for m in ms}, float(b)
            if era_beta:
                a1, b1 = alphas([m for m in common if m in pre_m]); a2, b2 = alphas([m for m in common if m in post_m])
                a = {**a1, **a2}; beta = [b1, b2]
            else:
                a, beta = alphas(common)
        pre = np.array([a[m] for m in pre_m if m in a]); post = np.array([a[m] for m in post_m if m in a])
        out[name] = {"pre": float(pre.mean()) if len(pre) else None, "post": float(post.mean()) if len(post) else None,
                     "n_pre": len(pre), "n_post": len(post), "beta": None if name == "PUT-BXM" else beta,
                     "p": _era_boot_p(pre, post) if len(pre) > 6 and len(post) > 6 else None}
    return out


def b15_putwrite_decay(archive):
    """T-843: PUT's monthly alpha vs ^GSPC at least halves after 2020; WPUT, CNDR and PUT-BXM decline too."""
    missing = []
    for b in BUNDLES_843:
        try:
            archive.get(b)
        except KeyError:
            missing.append(b)
    if missing:
        return _out({"missing": missing}, 0, "inconclusive", f"not archived: {', '.join(missing)} (rule 9)")
    idx = {s: _month_end(_by_day(archive, f"cboe-{s}-history", "close")) for s in ("PUT", "WPUT", "CNDR", "BXM")}
    days, closes = _days_closes(archive, "daily-history--GSPC")
    spx = _month_end(dict(zip(days, closes)))
    rf_me = _month_end(_by_day(archive, "fred-DTB3", "value"))
    rk = sorted(rf_me)

    def rf(m):                                            # prior month-end bill print, monthly
        i = np.searchsorted(rk, m) - 1
        return rf_me[rk[i]] / 100 / 12 if i >= 0 else np.nan
    first = "2007-06"
    rets = {s: {m: r - rf(m) for m, r in _monthly_returns(v).items() if m >= first} for s, v in idx.items()}
    mkt = {m: r - rf(m) for m, r in _monthly_returns(spx).items() if m >= first}
    months = sorted(m for m in mkt if m <= POST_843[1])
    ex = {s: rets[s] for s in ("PUT", "WPUT", "CNDR")}
    ex["PUT-BXM"] = {m: rets["PUT"][m] - rets["BXM"][m] for m in months if m in rets["PUT"] and m in rets["BXM"]}
    prim = decay_table(ex, mkt, months)
    with2020 = decay_table(ex, mkt, months, skip=())
    erab = decay_table(ex, mkt, months, era_beta=True)
    P = prim["PUT"]
    n = P["n_post"]
    if n < MIN_N_843:
        return _out({"primary": prim}, n, "inconclusive", f"{n} post months < min_n {MIN_N_843}")
    put_ok = P["pre"] > 0 and P["post"] < 0.5 * P["pre"] and P["p"] < 0.10
    dirs = {k: prim[k]["post"] < prim[k]["pre"] for k in ("WPUT", "CNDR", "PUT-BXM")}
    verdict = "supported" if put_ok and all(dirs.values()) else "not_supported"
    stat = {"primary_ex2020": prim, "with_2020": with2020, "era_specific_beta": erab, "pre": PRE_843, "post": POST_843,
            "same_direction_reading": "post mean below pre mean (the claim's 'same direction'); the 50% bar applies to PUT only",
            "note": "^GSPC is a price index (no dividends): alphas carry the dividend yield, equally in both eras"}

    def f(k):
        r = prim[k]
        return f"{k} {r['pre']*100:+.3f}% -> {r['post']*100:+.3f}% a month (p {r['p']:.3f})"
    why = ("pass" if verdict == "supported" else "fails: " + ", ".join(
        (["PUT pre alpha <= 0"] if P["pre"] <= 0 else []) +
        (["PUT not halved at p < 0.10"] if P["pre"] > 0 and not put_ok else []) + [f"{k} not lower" for k, v in dirs.items() if not v]))
    reason = (f"monthly alpha vs ^GSPC over DTB3, eras {PRE_843[0]}..{PRE_843[1]} / {POST_843[0]}..{POST_843[1]}, 2020 out: "
              + "; ".join(f(k) for k in ("PUT", "WPUT", "CNDR", "PUT-BXM"))
              + f"; with 2020 PUT {with2020['PUT']['pre']*100:+.3f}% -> {with2020['PUT']['post']*100:+.3f}%; era betas PUT "
              f"{erab['PUT']['pre']*100:+.3f}% -> {erab['PUT']['post']*100:+.3f}% — {why}")
    return _out(stat, n, verdict, reason)


HARNESSES["b15_putwrite_decay"] = b15_putwrite_decay
THEORY_MAP["T-843"] = "b15_putwrite_decay"


# ---------------------------------------------------------------------------------------------------------- T-839 --
#  * T-839  Sector SPDR VRP below SPY's, 2019-02..2026-10, DoltHub iv_current. Snapshots from batch6b_volh.snapshots
#           (every symbol present on one quote date; stale snapshots and vendor IV glitches dropped). Entry dates are
#           taken greedily so consecutive entries are at least 21 sessions apart (non-overlapping windows). Ratio per
#           symbol = 1 - RV_fwd21 / IV^2, RV from adjusted-close log returns over sessions t+1..t+21 x 252/21.
#           Statistic: per date, the equal-weight mean over the nine sectors of (sector ratio - SPY ratio); pooled mean
#           over dates; date-clustered bootstrap (dates resampled, 20,000 draws). Pass: pooled difference < 0 with
#           one-sided p < 0.05 AND at least 7 of 9 sector point estimates below SPY's. Holm per-sector p reported.

def b15_sector_vrp_below_spy(archive):
    """T-839: the nine original sector SPDRs carry a smaller VRP ratio than SPY on matched dates."""
    from mandel.experiments import batch6b_volh as VH
    need = ("dolt-volhistory", "daily-history-SPY") + tuple(f"daily-history-{s}" for s in VH.SECTORS)
    missing = []
    for b in need:
        try:
            archive.get(b)
        except KeyError:
            missing.append(b)
    if missing:
        return _out({"missing": missing}, 0, "inconclusive", f"not archived: {', '.join(missing)} (rule 9)")
    syms = (VH.INDEX,) + tuple(VH.SECTORS)
    snaps, info = VH.snapshots(list(archive.load("dolt-volhistory")), syms=syms)
    snaps = {q: e for q, e in snaps.items() if not e["stale"]}
    px = {}
    for s in syms:
        d, a = _closes(archive, f"daily-history-{s}", "adjclose")
        px[s] = (d, {x: i for i, x in enumerate(d)}, a)
    days = px[VH.INDEX][0]
    pos = {d: i for i, d in enumerate(days)}
    entries, last = [], -10 ** 9
    for q in sorted(snaps):
        i = pos.get(q)
        if i is None or i - last < 21 or i + 21 >= len(days):
            continue
        entries.append(q); last = i
    diffs, per = [], {s: [] for s in VH.SECTORS}
    for q in entries:
        e = snaps[q]; ratio = {}
        ok = True
        for k, s in enumerate(syms):
            d, ix, a = px[s]
            j = ix.get(q)
            if j is None or j + 21 >= len(a):
                ok = False; break
            r = np.diff(np.log(a[j:j + 22]))
            rv = float(np.sum(r ** 2) * 252 / 21)
            ratio[s] = 1 - rv / float(e["iv"][k]) ** 2
        if not ok:
            continue
        dd = [ratio[s] - ratio[VH.INDEX] for s in VH.SECTORS]
        diffs.append(float(np.mean(dd)))
        for s, x in zip(VH.SECTORS, dd):
            per[s].append(x)
    x = np.array(diffs); n = len(x)
    if n < 80:
        return _out({"n": n, "info": {k: v for k, v in info.items() if k != "iv_glitches"}}, n, "inconclusive", f"{n} windows < min_n 80")
    rng = np.random.default_rng(0)
    boot = x[rng.integers(0, n, (20000, n))].mean(axis=1)
    p = float((np.sum(boot >= 0) + 1) / 20001)
    sec = {}
    for s in VH.SECTORS:
        y = np.array(per[s]); b = y[rng.integers(0, n, (20000, n))].mean(axis=1)
        sec[s] = {"mean": float(y.mean()), "p_below": float((np.sum(b >= 0) + 1) / 20001)}
    order = sorted(VH.SECTORS, key=lambda s: sec[s]["p_below"])
    for k, s in enumerate(order):                                  # Holm step-down, reported only
        sec[s]["holm_p"] = float(min(1.0, max(sec[o]["p_below"] * (len(order) - m) for m, o in enumerate(order[:k + 1]))))
    below = sum(1 for s in VH.SECTORS if sec[s]["mean"] < 0)
    verdict = "supported" if x.mean() < 0 and p < 0.05 and below >= 7 else "not_supported"
    stat = {"n": n, "pooled_mean_diff": float(x.mean()), "p_one_sided": p, "sectors_below_spy": below, "sectors": sec,
            "first": entries[0], "last": entries[-1], "snapshot_info": {k: v for k, v in info.items() if k != "iv_glitches"},
            "note": "ATM iv_current vs realised variance understates the variance-swap level (skew); bias runs against the claim for SPY, whose skew is steeper"}
    reason = (f"{n} non-overlapping 21-session windows {entries[0]}..{entries[-1]}: pooled sector-minus-SPY VRP ratio "
              f"{x.mean():+.3f} (one-sided p {p:.4f}); {below} of 9 sectors below SPY ("
              + ", ".join(f"{s} {sec[s]['mean']:+.3f}" for s in VH.SECTORS) + ") — "
              + ("pass" if verdict == "supported" else "fails: " + ", ".join(
                  (["pooled not below 0 at p < 0.05"] if not (x.mean() < 0 and p < 0.05) else []) + ([f"only {below} of 9 below"] if below < 7 else []))))
    return _out(stat, n, verdict, reason)


HARNESSES["b15_sector_vrp_below_spy"] = b15_sector_vrp_below_spy
THEORY_MAP["T-839"] = "b15_sector_vrp_below_spy"


# ---------------------------------------------------------------------------------------------------------- T-862 --
#  * T-862  Fresh risk-on pairs on FOMC decision days, 2007-04..2026-11: IWM-SPY, HYG-IEF, FXA-FXY, CPER-GLD (frozen
#           before reading returns), each joining when both legs trade. Daily basket = mean of the available pairs'
#           close-to-close adjusted log differences. Statistic: mean on scheduled decision days minus mean on other
#           sessions, Welch t (normal tail). Pass: event minus other > 0 with one-sided p < 0.05, positive in both halves
#           (split 2016-12-31), and at least 3 of 4 pairs positive; min_n 150 decision days. Reported: per pair, a
#           studentized circular block bootstrap (block 10), SPY-beta-removed pairs, a cost line of 2 bp a side per ETF
#           leg (8 bp a pair-day round trip), CPI and payroll days as a placebo.

PAIRS_862 = (("IWM", "SPY"), ("HYG", "IEF"), ("FXA", "FXY"), ("CPER", "GLD"))
WINDOW_862 = ("2007-04-01", "2026-11-30")


def _welch(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    from math import erf, sqrt
    d = float(x.mean() - y.mean())
    se = math.sqrt(x.var(ddof=1) / len(x) + y.var(ddof=1) / len(y))
    t = d / se if se > 0 else float("nan")
    p = 0.5 * (1 - erf(t / sqrt(2))) if np.isfinite(t) else float("nan")
    return d, t, p


def _logret(archive, sym: str) -> dict:
    d, a = _closes(archive, f"daily-history-{sym}", "adjclose")
    return {d[i]: float(np.log(a[i] / a[i - 1])) for i in range(1, len(d))}


def _event_days(archive, bundle: str, field: str = "decision_day", scheduled_only: bool = True) -> set:
    out = set()
    for r in archive.load(bundle):
        v = r.get("value") or {}
        if scheduled_only and v.get("scheduled") is False:
            continue
        if v.get("future"):
            continue
        day = v.get(field) or v.get("day")
        if day:
            out.add(str(day)[:10])
    return out


def b15_fomc_fresh_pairs(archive):
    """T-862: a frozen basket of four untested high-minus-low beta pairs earns more on FOMC decision days."""
    need = ["fomc-meetings"] + sorted({f"daily-history-{s}" for p in PAIRS_862 for s in p})
    missing = []
    for b in need:
        try:
            archive.get(b)
        except KeyError:
            missing.append(b)
    if missing:
        return _out({"missing": missing}, 0, "inconclusive", f"not archived: {', '.join(missing)} (rule 9)")
    lr = {s: _logret(archive, s) for p in PAIRS_862 for s in p}
    lo, hi = WINDOW_862
    days = sorted(d for d in lr["SPY"] if lo <= d <= hi)
    fomc = _event_days(archive, "fomc-meetings")
    pair = {f"{a}-{b}": {d: lr[a][d] - lr[b][d] for d in days if d in lr[a] and d in lr[b]} for a, b in PAIRS_862}
    basket = {d: float(np.mean([pair[k][d] for k in pair if d in pair[k]])) for d in days if any(d in pair[k] for k in pair)}
    bd = sorted(basket)
    x = np.array([basket[d] for d in bd]); ev = np.array([d in fomc for d in bd])
    n = int(ev.sum())
    if n < 150:
        return _out({"n": n}, n, "inconclusive", f"{n} decision days < min_n 150")
    diff, t, p = _welch(x[ev], x[~ev])
    halves = {}
    for lab, m in (("2007-2016", np.array([d <= "2016-12-31" for d in bd])), ("2017-2026", np.array([d > "2016-12-31" for d in bd]))):
        halves[lab] = _welch(x[ev & m], x[~ev & m])[:2]
    spy = np.array([lr["SPY"].get(d, np.nan) for d in bd])
    per = {}
    for k, s in pair.items():
        ks = sorted(s); y = np.array([s[d] for d in ks]); e = np.array([d in fomc for d in ks])
        sp = np.array([lr["SPY"][d] for d in ks]); b = np.polyfit(sp, y, 1)[0]; res = y - b * sp
        per[k] = {"diff": _welch(y[e], y[~e])[0], "t": _welch(y[e], y[~e])[1], "n_event": int(e.sum()), "first": ks[0],
                  "beta_spy": float(b), "diff_beta_removed": _welch(res[e], res[~e])[0], "t_beta_removed": _welch(res[e], res[~e])[1]}
    pos = sum(1 for v in per.values() if v["diff"] > 0)
    placebo_days = set()
    for bname in ("macro-release-cpi", "macro-release-employment-situation"):
        try:
            placebo_days |= _event_days(archive, bname, field="day", scheduled_only=False)
        except KeyError:
            pass
    pl = np.array([d in placebo_days and d not in fomc for d in bd])
    placebo = _welch(x[pl], x[~ev & ~pl])[:2] if pl.sum() > 10 else (None, None)
    ok = diff > 0 and p < 0.05 and all(h[0] > 0 for h in halves.values()) and pos >= 3
    verdict = "supported" if ok else "not_supported"
    stat = {"n_event": n, "n_other": int((~ev).sum()), "diff": diff, "t": t, "p_one_sided": p, "halves": halves, "pairs": per,
            "pairs_positive": pos, "cost_line_net_event_mean": float(x[ev].mean() - 0.0008), "placebo_cpi_payroll": placebo,
            "note": "FXA-FXY reported with T-583's prior failure; one trial in Guide's FOMC family (T-858's discovery set disclosed)"}
    reason = (f"{n} scheduled decision days {bd[0]}..{bd[-1]}: basket event minus other {diff*1e4:+.1f} bp, t {t:+.2f}, one-sided p {p:.4f}; "
              f"halves {halves['2007-2016'][0]*1e4:+.1f} / {halves['2017-2026'][0]*1e4:+.1f} bp; pairs "
              + ", ".join(f"{k} {v['diff']*1e4:+.1f} bp (t {v['t']:+.2f}, beta-removed t {v['t_beta_removed']:+.2f})" for k, v in per.items())
              + (f"; placebo CPI/payroll t {placebo[1]:+.2f}" if placebo[1] is not None else "; no placebo days archived"))
    reason += " — " + ("pass" if ok else "fails: " + ", ".join(
        (["not > 0 at p < 0.05"] if not (diff > 0 and p < 0.05) else []) + (["a half not positive"] if not all(h[0] > 0 for h in halves.values()) else [])
        + ([f"only {pos} of 4 pairs positive"] if pos < 3 else [])))
    return _out(stat, n, verdict, reason)


HARNESSES["b15_fomc_fresh_pairs"] = b15_fomc_fresh_pairs
THEORY_MAP["T-862"] = "b15_fomc_fresh_pairs"
