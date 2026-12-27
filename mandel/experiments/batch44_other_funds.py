"""Batch 44, 2026-12-27: T-1133, the wide-discount rule of T-1077 on every other listed closed-end fund with a NAV series. Written before any of their
prices was read. The signal is batch 43's, unchanged. Two sums are judged: the money (net of 20 bp a side) and the part of it that is price return less the
fund's own NAV return, which holds no bet on a kind of asset. A fund counts in a month when price and NAV both have a value at entry and exit."""

from __future__ import annotations

import numpy as np

from mandel.data.muni_funds import OTHER_NAVS, OTHER_PRICES
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch43_muni_funds import block_p, ffill, panel, zscore
from mandel.experiments.batch6_surf import _out

NEED, SIDE, MEDIAN_GAP = [OTHER_PRICES, OTHER_NAVS], 0.0020, 0.35


def rule(p: dict, first="2011-12", last="2026-10", late: int = 1, side: float = SIDE, volume: float = 0.0, least: int = 20) -> dict:
    P, N, e, D = p["P"], p["N"], p["ends"], p["D"]
    q = np.full_like(P, np.nan)
    q[1:] = np.log(P[1:] / N[:-1])
    with np.errstate(all="ignore"):
        fine = np.abs(np.nanmedian(np.log(P / N), axis=0)) <= MEDIAN_GAP
    n2 = ffill(N, 2)
    x, w, turn, mo, size, had = [], [], [], [], [], set()
    for k in range(len(e) - 1):
        m = str(p["months"][k])
        i, j = e[k] + late, e[k + 1] + late
        if not first <= m <= last or j >= len(P):
            continue
        z = zscore(q, e[k])
        lr = np.nansum(p["tr"][i + 1:j + 1], axis=0)
        nav = np.log((n2[j] + D[i + 1:j + 1].sum(0)) / n2[i])
        ok = fine & ~np.isnan(z) & ~np.isnan(P[i]) & ~np.isnan(nav) & (np.isnan(p["tr"][i + 1:j + 1]).sum(0) <= 2)
        if volume:
            ok &= np.nan_to_num(np.nanmean(P[e[k] - 60:e[k] + 1] * p["V"][e[k] - 60:e[k] + 1], axis=0)) >= volume
        ok = np.flatnonzero(ok)
        if len(ok) < least:
            continue
        f = ok[np.argsort(z[ok], kind="stable")[:len(ok) // 5]]
        r, g, now = np.expm1(lr), lr - nav, set(f.tolist())
        x.append(r[f].mean() - r[ok].mean())
        w.append(g[f].mean() - g[ok].mean())
        turn.append(len(now - had) / len(now) + (len(had - now) / len(had) if had else 0.0))
        mo.append(str(p["months"][k + 1]))
        size.append(len(ok))
        had = now
    if len(x) < 24:
        return {"n": len(x)}
    x, w, turn = np.array(x), np.array(w), np.array(turn)
    net, h, yr = x - side * turn, len(x) // 2, lambda v: float(1200 * v.mean())
    jan, by = np.array([m.endswith("-01") for m in mo]), {}
    for m, v in zip(mo, net):
        by[m[:4]] = by.get(m[:4], 0.0) + 100 * v
    return {"n": len(x), "gross": yr(x), "net": yr(net), "p": block_p(net, 6), "first_half": yr(net[:h]), "second_half": yr(net[h:]), "less_nav": yr(w), "less_nav_p": block_p(w, 6),
            "without_january": yr(net[~jan]), "turnover_a_month": float(turn.mean() / 2), "funds": [min(size), max(size)], "years": {y: round(float(v), 1) for y, v in by.items()}}


def b44_other_funds(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    p = panel(archive, (OTHER_PRICES, OTHER_NAVS))
    s = rule(p)
    if s["n"] < 24:
        return _out(s, s["n"], "inconclusive", "too few months with twenty funds")
    short = lambda v: {k: v.get(k) for k in ("n", "net", "less_nav")}
    s["shown"] = {"entry_3_late": short(rule(p, late=3)), "entry_5_late": short(rule(p, late=5)), "1m_a_day": short(rule(p, volume=1e6)), "at_10bp": short(rule(p, side=0.0010)), "2003_2011": short(rule(p, "2002-12", "2011-11"))}
    s["with_nav_series"], s["bad_prints"] = len(p["syms"]), p["bad"]
    ok = s["net"] >= 1.5 and s["p"] < 0.05 and min(s["first_half"], s["second_half"]) > 0 and s["less_nav"] > 0 and s["less_nav_p"] < 0.05
    v = "inconclusive" if s["n"] < 170 else "supported" if ok else "not_supported"
    return _out(s, s["n"], v, f"cheapest fifth by discount z-score over the average of {s['funds'][0]} to {s['funds'][1]} other closed-end funds: gross {s['gross']:+.2f}, net at 20 bp a side {s['net']:+.2f} points a year (p {s['p']:.3f}), halves "
                f"{s['first_half']:+.2f} / {s['second_half']:+.2f}; price less own NAV {s['less_nav']:+.2f} (p {s['less_nav_p']:.3f}); three sessions later {s['shown']['entry_3_late']['net']:+.2f}, five {s['shown']['entry_5_late']['net']:+.2f}, "
                f"without January {s['without_january']:+.2f}; survivors only")


HARNESSES = {"b44_other_funds": b44_other_funds}
THEORY_MAP = {"T-1133": "b44_other_funds"}
BUNDLES = {"b44_other_funds": NEED}
