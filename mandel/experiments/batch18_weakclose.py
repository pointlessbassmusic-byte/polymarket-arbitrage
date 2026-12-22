"""
Batch 18, 2026-12-22: two pre-registered weak-close tests from the 2026-12-22 sweep, run as written on archived
daily bars. Neither can license a trade by itself: every period has been read by the weak-close family.

  * T-984  Non-down weak closes. Base rule frozen (signal IBS < 0.30 at the close, exit the first later close with
           IBS > 0.5, at most five sessions, one open trade per fund, 2 bp round trip). Entries on days with an
           adjusted close-to-close return >= 0, when leveraged funds buy or do nothing, against the fund's mean
           return over the same number of sessions from non-signal closes in the same calendar year.
  * T-987  Where the rebound sits on the clock: night minus day after weak closes against other closes, 2016 on.
"""

from __future__ import annotations

import datetime as dt
import math

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

FUNDS = ("SPY", "QQQ", "IWM")
IBS_IN, IBS_OUT, MAX_HOLD = 0.30, 0.5, 5


def load_fund(archive, sym: str, now: str | None = None) -> dict:
    """Arrays by session, oldest first. A bar whose available_at is still in the future is a partial session: dropped."""
    now = now or dt.datetime.now(dt.timezone.utc).isoformat()
    rows = [r for r in archive.load(f"daily-history-{sym}") if str(r.get("available_at", "")) <= now]
    rows.sort(key=lambda r: r["value"]["t"])
    v = [r["value"] for r in rows]
    day = [dt.datetime.fromtimestamp(x["t"], dt.timezone.utc).strftime("%Y-%m-%d") for x in v]
    o, h, lo, c, a = (np.array([float(x[k]) for x in v]) for k in ("open", "high", "low", "close", "adjclose"))
    return fund_arrays(day, o, h, lo, c, a)


def fund_arrays(day, o, h, lo, c, a) -> dict:
    rng = h - lo
    ibs = np.where(rng > 0, (c - lo) / np.where(rng > 0, rng, 1.0), 0.5)
    f = a / c                                                                # dividend and split factor
    ret = np.full(len(c), np.nan)
    ret[1:] = a[1:] / a[:-1] - 1
    vol = np.full(len(c), np.nan)
    for i in range(20, len(c)):
        vol[i] = ret[i - 19:i + 1].std(ddof=1)
    return {"day": list(day), "open": o, "close": c, "adj": a, "adj_open": o * f, "ibs": ibs, "ret": ret, "vol20": vol}


def base_trades(b: dict, cost_bp: float = 2.0) -> list:
    """Frozen base rule. Entry at the signal close; a new entry is looked for from the session after an exit."""
    out, i, n = [], 1, len(b["day"])
    while i < n - 1:
        if b["ibs"][i] < IBS_IN:
            j = i + 1
            while j < n and b["ibs"][j] <= IBS_OUT and j - i < MAX_HOLD:
                j += 1
            if j >= n:
                break
            out.append({"i": i, "j": j, "day": b["day"][i], "hold": j - i, "gross": float(b["adj"][j] / b["adj"][i] - 1),
                        "net": float(b["adj"][j] / b["adj"][i] - 1 - cost_bp / 1e4), "day_ret": float(b["ret"][i]), "vol20": float(b["vol20"][i])})
            i = j + 1
        else:
            i += 1
    return out


def drift_table(b: dict) -> dict:
    """{(year, hold): mean return over `hold` sessions from non-signal closes of that calendar year}."""
    out, n = {}, len(b["day"])
    for h in range(1, MAX_HOLD + 1):
        acc = {}
        for k in range(1, n - h):
            if b["ibs"][k] >= IBS_IN:
                acc.setdefault(b["day"][k][:4], []).append(b["adj"][k + h] / b["adj"][k] - 1)
        for y, xs in acc.items():
            out[(y, h)] = float(np.mean(xs))
    return out


def _by_date(pairs: list) -> tuple:
    """pairs of (day, value) -> (sorted days, one mean per day)."""
    acc = {}
    for d, x in pairs:
        acc.setdefault(d, []).append(x)
    days = sorted(acc)
    return days, np.array([np.mean(acc[d]) for d in days])


def _mean_t(x: np.ndarray) -> dict:
    n = len(x)
    if n < 10:
        return {"n_dates": n}
    h = n // 2
    return {"n_dates": n, "mean_bp": float(x.mean() * 1e4), "t": float(x.mean() / (x.std(ddof=1) / math.sqrt(n))),
            "halves_bp": [float(x[:h].mean() * 1e4), float(x[h:].mean() * 1e4)]}


def _welch(a: np.ndarray, b: np.ndarray) -> dict:
    if len(a) < 10 or len(b) < 10:
        return {"n": [len(a), len(b)]}
    d = a.mean() - b.mean()
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return {"n": [len(a), len(b)], "diff": float(d), "t": float(d / se)}


def nondown_family(funds: dict, lo: str = "2006-07-01", cost_bp: float = 2.0) -> dict:
    rows = []
    for sym, b in funds.items():
        dr = drift_table(b)
        for t in base_trades(b, cost_bp):
            if t["day"] < lo or t["day_ret"] != t["day_ret"] or t["vol20"] != t["vol20"]:
                continue
            base = dr.get((t["day"][:4], t["hold"]))
            if base is None:
                continue
            rows.append(dict(t, sym=sym, excess=t["net"] - base))
    nd, dn = [r for r in rows if r["day_ret"] >= 0], [r for r in rows if r["day_ret"] < 0]
    _, x_nd = _by_date([(r["day"], r["excess"]) for r in nd])
    _, x_dn = _by_date([(r["day"], r["excess"]) for r in dn])
    _, s_nd = _by_date([(r["day"], r["excess"] / r["vol20"]) for r in nd])
    _, s_dn = _by_date([(r["day"], r["excess"] / r["vol20"]) for r in dn])
    big = [r for r in nd if r["day_ret"] >= 0.0020]
    raw, scaled = _welch(x_dn, x_nd), _welch(s_dn, s_nd)
    return {"entries": len(rows), "non_down_entries": len(nd), "down_entries": len(dn),
            "non_down_excess": _mean_t(x_nd), "down_excess": _mean_t(x_dn),
            "non_down_net_bp": float(np.mean([r["net"] for r in nd]) * 1e4) if nd else None,
            "down_net_bp": float(np.mean([r["net"] for r in dn]) * 1e4) if dn else None,
            "down_minus_non_down_raw": dict(raw, diff_bp=raw.get("diff", float("nan")) * 1e4), "down_minus_non_down_per_vol": scaled,
            "non_down_up_20bp_or_more": _mean_t(_by_date([(r["day"], r["excess"]) for r in big])[1]) if big else {"n_dates": 0}}


def b18_weak_close_nondown(archive):
    """T-984: is leveraged-fund selling necessary for the weak-close rebound?"""
    miss = _need(archive, [f"daily-history-{s}" for s in FUNDS])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    funds = {s: load_fund(archive, s) for s in FUNDS}
    fam = nondown_family(funds)
    fam["at_4bp"] = {k: v for k, v in nondown_family(funds, cost_bp=4.0).items() if k in ("non_down_excess", "down_minus_non_down_raw")}
    fam["not_run"] = "the 15:30-read version from 2016: its 30-minute bars are on the daytrader branch, not in this archive"
    n = fam["non_down_entries"]
    if n < 300:
        return _out(fam, n, "inconclusive", f"{n} non-down entries < min_n 300")
    a, r, s = fam["non_down_excess"], fam["down_minus_non_down_raw"], fam["down_minus_non_down_per_vol"]
    va = a["mean_bp"] > 0 and a["t"] >= 2.0 and min(a["halves_bp"]) > 0
    vb = r.get("t", 0) >= 2.0 and s.get("t", 0) >= 2.0 and r.get("diff", 0) > 0 and s.get("diff", 0) > 0
    txt = (f"close-read rule 2006-07 on: non-down entries {n} on {a['n_dates']} dates earn {a['mean_bp']:+.1f} bp over matched drift (t {a['t']:.2f}, "
           f"halves {a['halves_bp'][0]:+.1f}/{a['halves_bp'][1]:+.1f}); down entries {fam['down_entries']} earn {fam['down_excess']['mean_bp']:+.1f} bp (t {fam['down_excess']['t']:.2f}); "
           f"down minus non-down {r['diff_bp']:+.1f} bp (t {r['t']:.2f}), per unit of volatility t {s['t']:.2f}")
    if va or vb:
        which = " and ".join(x for x, ok in (("A: selling is not necessary, the rebound is there on non-down days", va), ("B: down days earn more", vb)) if ok)
        return _out(fam, n, "supported", f"{txt}. Verdict {which}. Earns a forward shadow at most; every period has been read by the family")
    return _out(fam, n, "inconclusive", f"{txt}. Neither verdict A nor B reaches t 2.0, the outcome the registration called likeliest")


def clock_family(funds: dict, lo: str = "2016-01-01") -> dict:
    weak, other = [], []
    for b in funds.values():
        for i in range(1, len(b["day"]) - 1):
            if b["day"][i] < lo:
                continue
            night = b["adj_open"][i + 1] / b["adj"][i] - 1                   # dividends land in the night
            day = b["close"][i + 1] / b["open"][i + 1] - 1
            (weak if b["ibs"][i] < IBS_IN else other).append((b["day"][i], float(night - day), float(night), float(day)))
    dw, xw = _by_date([(d, x) for d, x, _, _ in weak])
    do, xo = _by_date([(d, x) for d, x, _, _ in other])
    cut = "2021-01-01"

    def part(a, b):
        w = xw[[a <= d < b for d in dw]]
        o = xo[[a <= d < b for d in do]]
        return dict(_welch(w, o), weak_bp=float(w.mean() * 1e4), other_bp=float(o.mean() * 1e4))
    full = _welch(xw, xo)
    return {"weak_dates": len(dw), "other_dates": len(do), "weak_night_minus_day_bp": float(xw.mean() * 1e4), "other_night_minus_day_bp": float(xo.mean() * 1e4),
            "diff_bp": full["diff"] * 1e4, "t": full["t"],
            "weak_night_bp": float(np.mean([n for _, _, n, _ in weak]) * 1e4), "weak_day_bp": float(np.mean([d for _, _, _, d in weak]) * 1e4),
            "other_night_bp": float(np.mean([n for _, _, n, _ in other]) * 1e4), "other_day_bp": float(np.mean([d for _, _, _, d in other]) * 1e4),
            "2016_2020": part(lo, cut), "2021_2026": part(cut, "9999")}


def b18_weak_close_clock(archive):
    """T-987: after a weak close, is the rebound earned overnight or in the next session? A diagnostic, no trade."""
    miss = _need(archive, [f"daily-history-{s}" for s in FUNDS])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    fam = clock_family({s: load_fund(archive, s) for s in FUNDS})
    fam["not_run"] = "the reported extended-hours legs: no extended-hours bars in this archive"
    n = fam["weak_dates"]
    if n < 800:
        return _out(fam, n, "inconclusive", f"{n} weak-close dates < min_n 800")
    ok = fam["diff_bp"] > 0 and fam["t"] >= 2.0 and fam["2016_2020"]["diff"] > 0 and fam["2021_2026"]["diff"] > 0
    txt = (f"2016 on, {n} weak-close dates: night {fam['weak_night_bp']:+.1f} bp and next day {fam['weak_day_bp']:+.1f} bp after a weak close, "
           f"against {fam['other_night_bp']:+.1f} and {fam['other_day_bp']:+.1f} after other closes; night minus day differs by {fam['diff_bp']:+.1f} bp (t {fam['t']:.2f}); "
           f"2016-2020 {fam['2016_2020']['diff'] * 1e4:+.1f}, 2021-2026 {fam['2021_2026']['diff'] * 1e4:+.1f}")
    return _out(fam, n, "supported" if ok else "not_supported", txt + (". The rebound leans to the night" if ok else ". The rebound is not concentrated in the night"))


HARNESSES = {"b18_weak_close_nondown": b18_weak_close_nondown, "b18_weak_close_clock": b18_weak_close_clock}
THEORY_MAP = {"T-984": "b18_weak_close_nondown", "T-987": "b18_weak_close_clock"}
