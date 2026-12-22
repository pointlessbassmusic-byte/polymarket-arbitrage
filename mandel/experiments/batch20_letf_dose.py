"""
Batch 20, 2026-12-22: T-985, the leveraged-fund selling dose behind the weak-close rebound.

The base rule is frozen as the daytrader desk ran it (program 15, DT-17; the close entry of program 18, DT-20a): on
SPY, QQQ and IWM buy the close when (close - low) / (high - low) < 0.30, sell the first later close with that ratio
above 0.5 or the fifth close, one position a fund, the next entry looked for from the exit close itself, log return of
the adjusted close less 2 bp. The question is whether, among those entries from 2006-07 on, the net return rises with

    dose   = K(t-1) x |min(day return, 0)| / mean dollar volume of t-20..t-1
    K(t-1) = sum over the ProShares funds on that index of assets(t-1) x (L^2 - L)

once the size of the fall has its own slope in each fund and in each year. The judged number is the date-clustered
slope of the net return on the standardised dose. K is a lower bound: Direxion and the other issuers are not in it.
Every period has been read by the weak-close family, so a pass earns a forward shadow and nothing more.
"""

from __future__ import annotations

import datetime as dt
import math

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need
from mandel.validation.backtest_eval import deflated_sharpe_ratio

HARNESS = "b20_weak_close_letf_dose"
FUNDS = ("SPY", "QQQ", "IWM")
NAV_BUNDLE = "proshares-nav-history-2026-12-22"
LEVERAGE = {"SPY": {"SSO": 2, "UPRO": 3, "SH": -1, "SDS": -2, "SPXU": -3},
            "QQQ": {"QLD": 2, "TQQQ": 3, "PSQ": -1, "QID": -2, "SQQQ": -3},
            "IWM": {"UWM": 2, "URTY": 3, "RWM": -1, "TWM": -2, "SRTY": -3}}
IBS_IN, IBS_OUT, MAX_HOLD = 0.30, 0.5, 5
DESK_START, DESK_TAIL = 200, 6           # program15.trades: the scan starts at bar 200 and stops six bars before the end
LO, SPLIT = "2006-07-01", "2016-01-01"
MIN_N, P_BAR, VIF_STOP, SHIFT, FAMILY_N = 1500, 0.01, 10.0, 250, 1179
LANE_ARMS_BEFORE = 10                    # batch 18 in the same lane: T-984 seven statistics (two of them at 4 bp), T-987 three
SESSION_S = 23_400                       # 09:30 to 16:00 New York
# The desk's own numbers for this rule (out/program15.json, "IBS<0.30, exit ibs_over_half, no filter"), bars to 2026-12-14.
DESK = {"bars_to": "2026-12-14", "split": "2018-01-02", "trades_from_split": 1270, "entry_days_from_split": 684,
        "entry_days_before_split": 1670, "net_bp_per_entry_day_from_split": 18.25, "net_bp_per_entry_day_before_split": 23.11}

CHOICES = [
    "Trades are the desk's own: program15.trades with threshold 0.30 and exit ibs_over_half, scanned from bar 200 of each fund's full history and stopped six bars before the last bar, the next entry looked for from the exit close itself (a forced fifth-session exit on a weak close re-enters at that close). Batch 18 skipped the exit close; this does not.",
    "The trade return is the desk's log return of the adjusted close in bp less 2 bp. It is at or below the simple return on every trade, and the gap grows with the size of the move.",
    "Day return is the adjusted close-to-close return of the fund itself on the entry day. IBS is read on raw prices, as the desk read it.",
    "Dollar volume is raw close x volume (both split-adjusted by the source, so the product is the dollars traded); the dividend-adjusted close would understate old volume. The mean is over t-20..t-1 and never includes t.",
    "Assets are the file's Assets Under Management column at the session before the entry, by exact date. A fund with no row that day adds nothing; before the first ProShares fund on an index K is zero and the entry is kept with dose zero (IWM until 2007-01-23).",
    "The fall's interaction with year uses one dummy a calendar year (the claim says each year), which nests a linear year interaction; the main year effect is a linear trend, as registered. Fund and year interactions are additive, not one slope per fund-year.",
    "20-day volatility is the standard deviation of the 20 adjusted daily returns ending on the entry day, as batch 18 read it. It is known at the close and takes more of the fall than a window ending at t-1 would.",
    "The dose is standardised inside each regression's own entries; only signs are compared across periods. Non-down entries are in the sample with dose zero.",
    "Date-clustered means clustered by entry date, with the G/(G-1) x (N-1)/(N-k) correction and a one-sided Student t on G-1 degrees of freedom.",
    "The registration does not say which way K is shifted for the placebo. Both ways are run (250 sessions earlier, and 250 sessions later on the entries that have one) and the slope must fall under both, each against the real slope on the same entries. One of two is undecided.",
    "The variance-inflation stop is applied to the main regression (not judged above 10) and to each sub-period and the QQQ-free arm (that sign is undecided above 10).",
    "The DSR is that of the dose tilt's P&L per entry date (residual dose x net return, summed over the date). N = 1,179 as registered, plus the 10 statistics batch 18 computed for T-984 and T-987 in the same lane, plus the regressions fitted here (seven when the earlier-K placebo covers every entry). It is reported; the pass text names no DSR bar.",
    "A 4 bp cost moves every trade by the same 2 bp, so the slope is unchanged; the mean net return at 4 bp is reported.",
    "The last bar is dropped while its available_at is in the future, as registered, and also when its bundle was stored before that session's close: a partial session stays partial after its stamp has passed.",
    "min_n 1500 is asked of the entries and also of the entries with a dose above zero, the ones that move the slope.",
]
LABELS = {"slope_positive_p_below_0.01": "slope above zero with one-sided p below 0.01", "positive_2006_2015": "positive slope in 2006-2015",
          "positive_2016_2026": "positive slope in 2016-2026", "positive_without_qqq": "positive slope without QQQ",
          "placebo_slope_falls": "fall in the slope under the placebo, both ways"}
NOT_DONE = [
    "The 15:30 read from 2016: its 30-minute bars are on the daytrader desk's disk, not in this archive.",
    "Direxion and other issuers' assets: no keyless history, so K is a lower bound whose share of the true figure drifts.",
    "First-seen asset values: the ProShares history file is read as served on 2026-12-22 and may have been restated.",
    "A standard error that allows for trades entered on neighbouring dates overlapping in time (holds run to five sessions): the registered clustering is by entry date.",
]


# ------------------------------------------------------------------------------------------------ bars and the rule

def _ts(stamp: str) -> float:
    t = dt.datetime.fromisoformat(stamp)
    return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).timestamp()


def complete_bars(rows: list, now: str, stored_at: str = "") -> tuple:
    """(bars oldest first, days dropped). The last bar goes while its available_at is in the future (the registered
    rule), or when the bundle was stored before that session's regular close (a partial session whatever the clock)."""
    rows = sorted(rows, key=lambda r: r["value"]["t"])
    dropped = []
    while rows:
        last = rows[-1]
        future = bool(last.get("available_at")) and _ts(str(last["available_at"])) > _ts(now)
        partial = bool(stored_at) and _ts(stored_at) < float(last["value"]["t"]) + SESSION_S
        if not (future or partial):
            break
        dropped.append(str(rows.pop()["observed_at"])[:10])
    return rows, dropped


def fund_arrays(day, o, h, lo, c, a, v) -> dict:
    """Arrays by session, oldest first. IBS on raw prices as the desk reads it (undefined on a zero range); returns on
    the adjusted close; adv20 is the mean dollar volume of t-20..t-1 and never includes t."""
    o, h, lo, c, a, v = (np.asarray(x, dtype=float) for x in (o, h, lo, c, a, v))
    n = len(c)
    rng = h - lo
    ibs = np.where(rng > 0, (c - lo) / np.where(rng > 0, rng, 1.0), np.nan)
    ret = np.full(n, np.nan)
    ret[1:] = a[1:] / a[:-1] - 1
    dollars = c * v
    vol20, adv20 = np.full(n, np.nan), np.full(n, np.nan)
    for i in range(20, n):
        vol20[i] = ret[i - 19:i + 1].std(ddof=1)
        adv20[i] = dollars[i - 20:i].mean()
    return {"day": list(day), "ibs": ibs, "adj": a, "ret": ret, "vol20": vol20, "adv20": adv20}


def load_fund(archive, sym: str, now: str | None = None) -> dict:
    """The desk's load_daily (bars with an open, a close and volume; adjusted close, else the close) on complete bars."""
    now = now or dt.datetime.now(dt.timezone.utc).isoformat()
    name = f"daily-history-{sym}"
    rows, dropped = complete_bars(list(archive.load(name)), now, str(getattr(archive.get(name), "created_at", "") or ""))
    by = {}
    for r in rows:
        v = r["value"]
        if v.get("open") and v.get("close") and (v.get("volume") or 0) > 0:
            by[str(r["observed_at"])[:10]] = (v["open"], v["high"], v["low"], v["close"], v.get("adjclose") or v["close"], v["volume"])
    days = sorted(by)
    b = fund_arrays(days, *([by[d][k] for d in days] for k in range(6)))
    b["dropped"] = dropped
    return b


def desk_trades(b: dict, cost_bp: float = 2.0, start: int = DESK_START) -> list:
    """The frozen base rule, line for line program15.trades(A, 0.30, "ibs_over_half", False): returns in bp, log."""
    ibs, adj, day = b["ibs"], b["adj"], b["day"]
    out, i, n = [], start, len(day)
    while i < n - DESK_TAIL:
        if ibs[i] == ibs[i] and ibs[i] < IBS_IN:
            j = i + MAX_HOLD
            for k in range(i + 1, i + MAX_HOLD + 1):
                if ibs[k] > IBS_OUT:
                    j = k
                    break
            gross = 1e4 * math.log(adj[j] / adj[i])
            out.append({"i": i, "j": j, "day": day[i], "exit_day": day[j], "hold": j - i, "gross_bp": gross, "net_bp": gross - cost_bp})
            i = j
        else:
            i += 1
    return out


def desk_check(funds: dict) -> dict:
    """The rule's counts on bars cut at the desk's last bar, beside the desk's own (out/program15.json)."""
    by_day, trades = {}, 0
    for b in funds.values():
        m = sum(1 for d in b["day"] if d <= DESK["bars_to"])
        for t in desk_trades({"day": b["day"][:m], "ibs": b["ibs"][:m], "adj": b["adj"][:m]}):
            by_day.setdefault(t["day"], []).append(t["net_bp"])
            trades += t["day"] >= DESK["split"]
    late = [float(np.mean(v)) for d, v in by_day.items() if d >= DESK["split"]]
    early = [float(np.mean(v)) for d, v in by_day.items() if d < DESK["split"]]
    got = {"trades_from_split": int(trades), "entry_days_from_split": len(late), "entry_days_before_split": len(early),
           "net_bp_per_entry_day_from_split": round(float(np.mean(late)), 2) if late else None,
           "net_bp_per_entry_day_before_split": round(float(np.mean(early)), 2) if early else None}
    counts = ("trades_from_split", "entry_days_from_split", "entry_days_before_split")
    return {"here": got, "desk": {k: DESK[k] for k in got}, "bars_to": DESK["bars_to"], "split": DESK["split"],
            "counts_match": all(got[k] == DESK[k] for k in counts)}


# ------------------------------------------------------------------------------------------------ assets and dose

def k_table(nav_rows) -> dict:
    """{index fund: {day: sum of assets x (L^2 - L)}} from rows {ticker, day, assets}. One row a fund a day (a repeat
    replaces, never adds); a missing or non-positive figure adds nothing."""
    lev = {tk: (idx, L) for idx, m in LEVERAGE.items() for tk, L in m.items()}
    seen = {}
    for r in nav_rows:
        tk, day, a = r.get("ticker"), r.get("day"), r.get("assets")
        if tk in lev and day and isinstance(a, (int, float)) and a > 0:
            seen[(tk, str(day))] = float(a)
    out = {s: {} for s in LEVERAGE}
    for (tk, day), a in seen.items():
        idx, L = lev[tk]
        out[idx][day] = out[idx].get(day, 0.0) + a * (L * L - L)
    return out


def dose_rows(funds: dict, k: dict, lo: str = LO, cost_bp: float = 2.0, shift: int = SHIFT, start: int = DESK_START) -> tuple:
    """(one row an entry of the frozen rule from `lo` on, counts of what was left out). Assets are read at the session
    before the entry, never the entry day. The placebo doses read K `shift` sessions before and after that session,
    and are None where that session is off the price record or past the last published assets."""
    rows, skipped = [], {"before_window": 0, "under_20_sessions_of_history": 0, "assets_not_published": 0}
    for sym, b in funds.items():
        ks = k.get(sym, {})
        k_last = max(ks) if ks else ""
        day, n = b["day"], len(b["day"])
        for t in desk_trades(b, cost_bp, start):
            i = t["i"]
            if t["day"] < lo:
                skipped["before_window"] += 1
                continue
            adv, vol, ret = float(b["adv20"][i]), float(b["vol20"][i]), float(b["ret"][i])
            if not (adv == adv and adv > 0 and vol == vol and ret == ret):
                skipped["under_20_sessions_of_history"] += 1
                continue
            if day[i - 1] > k_last:
                skipped["assets_not_published"] += 1
                continue
            fall = max(-ret, 0.0)
            before, after = i - 1 - shift, i - 1 + shift
            k_prev = ks.get(day[i - 1], 0.0)
            k_lag = ks.get(day[before], 0.0) if before >= 0 else None
            k_lead = ks.get(day[after], 0.0) if after < n and day[after] <= k_last else None
            rows.append({"sym": sym, "day": t["day"], "year": int(t["day"][:4]), "hold": t["hold"], "net_bp": t["net_bp"],
                         "day_ret": ret, "fall": fall, "vol20": vol, "adv": adv, "k": k_prev, "dose": k_prev * fall / adv,
                         "dose_lag": None if k_lag is None else k_lag * fall / adv,
                         "dose_lead": None if k_lead is None else k_lead * fall / adv})
    return rows, skipped


# ------------------------------------------------------------------------------------------------ the regression

def _betacf(a: float, b: float, x: float) -> float:
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        for aa in (m * (b - m) * x / ((qam + 2 * m) * (a + 2 * m)), -(a + m) * (qab + m) * x / ((a + 2 * m) * (qap + 2 * m))):
            d = 1.0 + aa * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + aa / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < 3e-15:
            break
    return h


def t_sf(t: float, df: float) -> float:
    """P(T > t) for Student t with df degrees of freedom (regularised incomplete beta, no scipy)."""
    if t != t or df <= 0:
        return float("nan")
    x = df / (df + t * t)
    a, b = df / 2.0, 0.5
    if x >= 1.0:
        tail = 1.0
    else:
        front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
        tail = front * _betacf(a, b, x) / a if x < (a + 1.0) / (a + b + 2.0) else 1.0 - front * _betacf(b, a, 1.0 - x) / b
    return 0.5 * tail if t >= 0 else 1.0 - 0.5 * tail


def controls(rows: list) -> tuple:
    """(names, matrix) of the registered controls: day return, the fall, the fall by fund and by calendar year, 20-day
    volatility, fund effects and a linear year trend, with a constant. The first fund and year are the reference."""
    n = len(rows)
    sym = np.array([r["sym"] for r in rows])
    year = np.array([r["year"] for r in rows], dtype=float)
    fall = 100.0 * np.array([r["fall"] for r in rows], dtype=float)
    syms, years = sorted(set(sym.tolist())), sorted(set(year.tolist()))
    cols = {"const": np.ones(n), "day_ret": 100.0 * np.array([r["day_ret"] for r in rows], dtype=float), "fall": fall,
            "vol20": 100.0 * np.array([r["vol20"] for r in rows], dtype=float), "year_trend": year - (years[0] if years else 0.0)}
    for s in syms[1:]:
        cols[f"fund_{s}"] = (sym == s).astype(float)
        cols[f"fall_x_{s}"] = fall * (sym == s)
    for y in years[1:]:
        cols[f"fall_x_{int(y)}"] = fall * (year == y)
    return list(cols), np.column_stack(list(cols.values())) if n else np.zeros((0, len(cols)))


def clustered_slope(y, x, Z, groups) -> dict:
    """OLS of y on x and Z (Z holds the constant). The slope on x, its standard error clustered on `groups` with the
    G/(G-1) x (N-1)/(N-k) correction, the one-sided p (slope <= 0) from Student t on G-1 degrees of freedom, and the
    variance inflation of x given Z. By Frisch-Waugh the slope is that of y on the part of x that Z does not explain;
    `tilt` is that part times y, summed inside each group."""
    y, x, Z = np.asarray(y, dtype=float), np.asarray(x, dtype=float), np.asarray(Z, dtype=float)
    n = len(y)
    labels = sorted(set(groups))
    G = len(labels)
    out = {"n": int(n), "n_dates": int(G), "slope": None, "se": None, "t": None, "p_one_sided": None, "vif": None, "tilt": np.zeros(0)}
    total = float(((x - x.mean()) ** 2).sum()) if n else 0.0
    if n < 3 or total <= 0:
        return out
    norm = np.sqrt((Z * Z).sum(axis=0))
    Zs = Z[:, norm > 0] / norm[norm > 0]
    both = np.column_stack([x, y])
    coef, _, rank, _ = np.linalg.lstsq(Zs, both, rcond=None)
    xr, yr = (both - Zs @ coef).T
    sxx = float(xr @ xr)
    k = int(rank) + 1
    if sxx <= 1e-10 * total:
        out["vif"] = float("inf")
        return out
    out["vif"] = total / sxx
    if G < 3 or n <= k:
        return out
    beta = float(xr @ yr) / sxx
    pos = {g: j for j, g in enumerate(labels)}
    idx = np.array([pos[g] for g in groups])
    score, tilt = np.zeros(G), np.zeros(G)
    np.add.at(score, idx, xr * (yr - beta * xr))
    np.add.at(tilt, idx, xr * y)
    se = math.sqrt(float((score ** 2).sum()) / sxx ** 2 * (G / (G - 1.0)) * ((n - 1.0) / (n - k)))
    t = beta / se if se > 0 else float("nan")
    out.update({"slope": beta, "se": se, "t": t, "p_one_sided": t_sf(t, G - 1.0) if t == t else None, "tilt": tilt, "k": k})
    return out


def fit(rows: list, key: str = "dose") -> dict:
    """The registered regression on these entries with `key` as the dose, standardised inside these entries."""
    rows = [r for r in rows if r.get(key) is not None]
    x = np.array([r[key] for r in rows], dtype=float)
    sd = float(x.std(ddof=1)) if len(rows) > 2 else 0.0
    if sd <= 0:
        return {"n": len(rows), "n_dates": len({r["day"] for r in rows}), "slope_bp_per_sd": None, "vif": None, "tilt": np.zeros(0)}
    _, Z = controls(rows)
    res = clustered_slope([r["net_bp"] for r in rows], (x - x.mean()) / sd, Z, [r["day"] for r in rows])
    slope = res["slope"]
    return {"n": res["n"], "n_dates": res["n_dates"], "slope_bp_per_sd": slope, "se_bp": res["se"], "t": res["t"],
            "p_one_sided": res["p_one_sided"], "vif": res["vif"], "dose_sd": sd,
            "slope_bp_per_1pct_of_volume": None if slope is None else slope / sd * 0.01, "tilt": res["tilt"]}


def _positive(arm: dict):
    """True or False for the sign of a slope; None when it cannot be estimated or its variance inflation is above 10."""
    if arm.get("slope_bp_per_sd") is None or arm.get("vif") is None or arm["vif"] > VIF_STOP:
        return None
    return bool(arm["slope_bp_per_sd"] > 0)


def _clears_bar(arm: dict):
    """The registered bar on the main slope: above zero with one-sided date-clustered p below 0.01 (p at 0.01 fails)."""
    if arm.get("slope_bp_per_sd") is None or arm.get("p_one_sided") is None:
        return None
    return bool(arm["slope_bp_per_sd"] > 0 and arm["p_one_sided"] < P_BAR)


def dose_family(rows: list, split: str = SPLIT, family_n: int = FAMILY_N + LANE_ARMS_BEFORE) -> dict:
    """Every registered arm on one table of entries: the slope, both periods, without QQQ, the placebo both ways."""
    arms = 0

    def run(sub, key="dose"):
        nonlocal arms
        arms += 1
        return fit(sub, key)

    main = run(rows)
    early, late = run([r for r in rows if r["day"] < split]), run([r for r in rows if r["day"] >= split])
    no_qqq = run([r for r in rows if r["sym"] != "QQQ"])
    placebo, falls = {}, []
    for name, key in (("k_250_sessions_earlier", "dose_lag"), ("k_250_sessions_later", "dose_lead")):
        sub = [r for r in rows if r.get(key) is not None]
        fake = run(sub, key)
        real = main if len(sub) == len(rows) else run(sub)
        ok = None if fake.get("slope_bp_per_sd") is None or real.get("slope_bp_per_sd") is None else bool(fake["slope_bp_per_sd"] < real["slope_bp_per_sd"])
        falls.append(ok)
        placebo[name] = {"placebo": _public(fake), "real_same_entries": _public(real), "falls": ok}
    tilt = main.get("tilt", np.zeros(0))
    crit = {"slope_positive_p_below_0.01": _clears_bar(main),
            "positive_2006_2015": _positive(early), "positive_2016_2026": _positive(late), "positive_without_qqq": _positive(no_qqq),
            "placebo_slope_falls": True if all(f is True for f in falls) else (False if all(f is False for f in falls) else None)}
    net = np.array([r["net_bp"] for r in rows], dtype=float)
    at4 = fit([dict(r, net_bp=r["net_bp"] - 2.0) for r in rows])
    return {"entries": len(rows), "entry_dates": len({r["day"] for r in rows}), "down_entries": sum(1 for r in rows if r["fall"] > 0),
            "positive_dose_entries": sum(1 for r in rows if r["dose"] > 0),
            "by_fund": {s: sum(1 for r in rows if r["sym"] == s) for s in sorted({r["sym"] for r in rows})},
            "mean_net_bp": {"at_2bp": float(net.mean()) if len(net) else None, "at_4bp": float(net.mean() - 2.0) if len(net) else None},
            "primary": _public(main), "2006_2015": _public(early), "2016_2026": _public(late), "without_qqq": _public(no_qqq),
            "slope_at_4bp_bp_per_sd": at4.get("slope_bp_per_sd"), "placebo": placebo, "criteria": crit,
            "arms_fitted": arms, "dsr_trials": family_n + arms,
            "dsr_of_dose_tilt": float(deflated_sharpe_ratio(tilt, family_n + arms)) if len(tilt) > 2 and float(np.std(tilt)) > 0 else None}


def _public(arm: dict) -> dict:
    return {k: v for k, v in arm.items() if k != "tilt"}


def decide(fam: dict) -> tuple:
    """(verdict, why). Under min_n (entries, and entries with a dose above zero) nothing is judged; above the
    variance-inflation stop nothing is judged; then every criterion must pass, one failure is not supported, and an
    undecided criterion with no failure is inconclusive."""
    n, main = fam["entries"], fam["primary"]
    live = fam.get("positive_dose_entries", n)
    if n < MIN_N:
        return "inconclusive", f"{n} entries < min_n {MIN_N}"
    if live < MIN_N:
        return "inconclusive", f"{live} entries with a dose above zero < min_n {MIN_N} ({n} entries in all)"
    if main.get("vif") is not None and main["vif"] > VIF_STOP:
        return "inconclusive", f"variance inflation of the dose is {main['vif']:.1f}, above {VIF_STOP:.0f}: reported and not judged, as registered"
    if main.get("slope_bp_per_sd") is None:
        return "inconclusive", "the slope cannot be estimated on these entries"
    crit = fam["criteria"]
    failed = [LABELS.get(k, k) for k, v in crit.items() if v is False]
    undecided = [LABELS.get(k, k) for k, v in crit.items() if v is None]
    if failed:
        return "not_supported", "no " + "; no ".join(failed)
    if undecided:
        return "inconclusive", "undecided: " + "; ".join(undecided)
    return "supported", "every registered criterion passes"


def k_summary(rows: list) -> dict:
    """Median K over 20-day dollar volume by fund and period: the scale the dose rides on (no return is read)."""
    out = {}
    for s in sorted({r["sym"] for r in rows}):
        for label, a, b in (("2006_2010", "2006", "2011"), ("2011_2015", "2011", "2016"), ("2016_2021", "2016", "2022"), ("2022_2026", "2022", "9999")):
            x = [r["k"] / r["adv"] for r in rows if r["sym"] == s and a <= r["day"] < b]
            out.setdefault(s, {})[label] = float(np.median(x)) if x else None
    return out


# ------------------------------------------------------------------------------------------------ the harness

def _f(x, nd: int = 1) -> str:
    return "n/a" if x is None else f"{x:+.{nd}f}"


def reason_text(fam: dict, verdict: str, why: str) -> str:
    m, pl, dk = fam["primary"], fam["placebo"], fam.get("desk_check")
    head = (f"Close-read base rule as the desk ran it, entries {fam.get('first_entry') or LO} to {fam.get('last_entry') or 'the last bar'}: "
            f"{fam['entries']} entries on {fam['entry_dates']} dates, {fam['down_entries']} on a down day and {fam['positive_dose_entries']} with a dose above zero, mean net {_f(fam['mean_net_bp']['at_2bp'])} bp at 2 bp "
            f"and {_f(fam['mean_net_bp']['at_4bp'])} bp at 4 bp")
    if m.get("slope_bp_per_sd") is None:
        body = "The slope of net return on the standardised dose cannot be estimated on these entries"
    else:
        early, late, noq = fam["2006_2015"], fam["2016_2026"], fam["without_qqq"]
        a, b = pl["k_250_sessions_earlier"], pl["k_250_sessions_later"]
        body = (f"Slope of net return on the standardised dose {_f(m['slope_bp_per_sd'], 2)} bp per standard deviation (date-clustered standard error "
                f"{m['se_bp']:.2f}, t {m['t']:.2f}, one-sided p {m['p_one_sided']:.4f}; {_f(m['slope_bp_per_1pct_of_volume'], 2)} bp per 1% of 20-day dollar volume), "
                f"variance inflation {m['vif']:.2f}. By period: 2006-2015 {_f(early.get('slope_bp_per_sd'), 2)} on {early['n']} entries, "
                f"2016-2026 {_f(late.get('slope_bp_per_sd'), 2)} on {late['n']}; without QQQ {_f(noq.get('slope_bp_per_sd'), 2)} on {noq['n']}. "
                f"Placebo with K read 250 sessions earlier {_f(a['placebo'].get('slope_bp_per_sd'), 2)} against {_f(a['real_same_entries'].get('slope_bp_per_sd'), 2)} on the same "
                f"{a['placebo']['n']} entries; 250 sessions later {_f(b['placebo'].get('slope_bp_per_sd'), 2)} against {_f(b['real_same_entries'].get('slope_bp_per_sd'), 2)} on "
                f"{b['placebo']['n']}. The slope is the same at 4 bp because the cost is one constant. "
                f"DSR of the dose tilt at N = {fam['dsr_trials']:,}: {'n/a' if fam['dsr_of_dose_tilt'] is None else format(fam['dsr_of_dose_tilt'], '.3f')} (reported, not a bar)")
    check = ""
    if dk:
        h, d = dk["here"], dk["desk"]
        check = (f" Desk check on bars to {dk['bars_to']}: {h['trades_from_split']} trades and {h['entry_days_from_split']} entry days from {dk['split']} here "
                 f"against the desk's {d['trades_from_split']} and {d['entry_days_from_split']}; {h['entry_days_before_split']} entry days before it against {d['entry_days_before_split']}.")
    tail = {"supported": f"Supported as registered: {why}. That earns a forward shadow and nothing more, since every period has been read by the weak-close family",
            "not_supported": f"Not supported: {why}", "inconclusive": f"Not judged: {why}"}[verdict]
    return (f"{head}. {body}.{check} {tail}. Not done: the 15:30 read from 2016 (its 30-minute bars are not in this archive). "
            f"K holds ProShares funds only, so the dose is a lower bound")


def b20_weak_close_letf_dose(archive):
    """T-985: does the weak-close rebound rise with leveraged-fund selling beyond what the size of the fall explains?"""
    need = [f"daily-history-{s}" for s in FUNDS] + [NAV_BUNDLE]
    miss = _need(archive, need)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    try:
        nav = [r.get("value", r) for r in archive.load(NAV_BUNDLE)]
    except FileNotFoundError:
        return _out({"missing": [NAV_BUNDLE]}, 0, "inconclusive", f"not on this machine: {NAV_BUNDLE} is a local-only bundle (rule 9)")
    funds = {s: load_fund(archive, s) for s in FUNDS}
    k = k_table(nav)
    rows, skipped = dose_rows(funds, k)
    fam = dose_family(rows)
    fam.update({"skipped": skipped, "desk_check": desk_check(funds), "k_over_dollar_volume_median": k_summary(rows),
                "last_bar": {s: funds[s]["day"][-1] if funds[s]["day"] else None for s in FUNDS},
                "dropped_bars": {s: funds[s]["dropped"] for s in FUNDS},
                "last_assets_day": {s: max(k[s]) if k.get(s) else None for s in FUNDS},
                "first_entry": min((r["day"] for r in rows), default=None), "last_entry": max((r["day"] for r in rows), default=None),
                "choices": list(CHOICES), "not_done": list(NOT_DONE)})
    verdict, why = decide(fam)
    return _out(fam, fam["entries"], verdict, reason_text(fam, verdict, why))


HARNESSES = {HARNESS: b20_weak_close_letf_dose}
THEORY_MAP = {"T-985": HARNESS}
BUNDLES = {HARNESS: [f"daily-history-{s}" for s in FUNDS] + [NAV_BUNDLE]}
