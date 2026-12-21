"""Program 3 simulator (DT-5 runs T-670). See PROGRAM-3.md.

  python3 -m experimental.daytrader.program3 trades    # build the trade list (no spread cost yet)
  python3 -m experimental.daytrader.program3 score     # after the quote sample: costs, statistics, verdict
"""
from __future__ import annotations

import json
import pickle
import random
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, dsr
from experimental.daytrader.program3_fetch import D, eligibility, load_daily

TICK = 0.01
OOS = 20240102
SEC = [(20200218, 22.10), (20210225, 5.10), (20220514, 22.90), (20230227, 8.00), (20240522, 27.80),
       (20250514, 0.0), (20251001, 20.60)]  # $ per $1M of sales, by effective date


def sec_bp(d):
    r = 0.0
    for eff, rate in SEC:
        if d >= eff:
            r = rate
    return r / 100.0  # $/1M -> bp


def sim(side, level, atr, bars, close):
    """Returns (entry, exit, stopped, entry_minute, entry_index) or None if never triggered."""
    dist = 0.1 * atr
    entry = None
    for i, (m, o, h, l, c) in enumerate(bars):
        if entry is None:
            if side > 0 and h >= level:
                entry = o if o > level else level + TICK
            elif side < 0 and l <= level:
                entry = o if o < level else level - TICK
            if entry is None:
                continue
            em, ei = int(m), i
            stop = entry - side * dist
            if (side > 0 and l <= stop) or (side < 0 and h >= stop):
                return entry, stop - side * TICK, True, em, ei
            continue
        if side > 0:
            if o <= stop:
                return entry, o, True, em, ei
            if l <= stop:
                return entry, stop - TICK, True, em, ei
        else:
            if o >= stop:
                return entry, o, True, em, ei
            if h >= stop:
                return entry, stop + TICK, True, em, ei
    if entry is None:
        return None
    return entry, close, False, em, ei


def sim_from(side, entry, atr, bars, close):
    """A trade of the given side opened at `entry` at bars[0] (used for the random-direction arm)."""
    dist = 0.1 * atr
    stop = entry - side * dist
    for j, (m, o, h, l, c) in enumerate(bars):
        if j > 0 and ((side > 0 and o <= stop) or (side < 0 and o >= stop)):
            return o, True
        if (side > 0 and l <= stop) or (side < 0 and h >= stop):
            return stop - side * TICK, True
    return close, False


def build_trades():
    sel = pickle.load(open(D / "selections.pkl", "rb"))
    el = eligibility()
    need = {(p["sym"], d) for d, ps in sel.items() for p in ps}
    closes = {}
    for s, v in load_daily().items():
        if "raw" in v:
            for row in v["raw"]:
                k = (s, int(row[0]))
                if k in need:
                    closes[k] = row[4]
    trades, stats = [], {"picks": 0, "no_minutes": 0, "never_triggered": 0}
    for d, picks in sorted(sel.items()):
        f = D / "min" / f"{d}.pkl"
        if not f.exists():
            continue
        mins = pickle.load(open(f, "rb"))
        for p in picks:
            stats["picks"] += 1
            s = p["sym"]
            b = mins.get(s)
            cl = closes.get((s, d))
            if b is None or len(b) == 0 or cl is None:
                stats["no_minutes"] += 1
                continue
            level = p["h"] if p["side"] > 0 else p["l"]
            r = sim(p["side"], level, p["atr"], b, cl)
            if r is None:
                stats["never_triggered"] += 1
                continue
            entry, exit_, stopped, em, ei = r
            # opposite-side trade opened at the same time and price (one tick worse), for the random arm
            oentry = entry - p["side"] * 2 * TICK
            oexit, ostopped = sim_from(-p["side"], oentry, p["atr"], b[ei:], cl)
            risk = 0.1 * p["atr"]
            trades.append(dict(
                d=d, sym=s, side=p["side"], entry=entry, exit=exit_, stopped=stopped, atr=p["atr"], rv=p["rv"],
                adv=el[d][s][1], R=p["side"] * (exit_ - entry) / risk, ret=p["side"] * (exit_ - entry) / entry,
                R_opp=-p["side"] * (oexit - oentry) / risk, opp_stopped=ostopped,
                entry_utc=f"{d // 10000:04d}-{d // 100 % 100:02d}-{d % 100:02d}T{em // 60:02d}:{em % 60:02d}:00Z"))
    pickle.dump(trades, open(D / "trades.pkl", "wb"))
    json.dump(stats, open(D / "trade_stats.json", "w"))
    print(stats, "trades", len(trades))


def buckets(sample):
    p = np.array([q["price"] for q in sample])
    a = np.array([q["adv"] for q in sample])
    h = np.array([q["half_bp"] for q in sample])
    pe, ae = np.quantile(p, [1 / 3, 2 / 3]), np.quantile(a, [1 / 3, 2 / 3])
    tab = {}
    for i in range(3):
        for j in range(3):
            m = (np.digitize(p, pe) == i) & (np.digitize(a, ae) == j)
            tab[(i, j)] = float(np.median(h[m])) if m.sum() >= 10 else float(np.median(h))
    return pe, ae, tab


def block_boot_p(day_lists, reps=2000, block=5, seed=20261221):
    rng = random.Random(seed)
    n = len(day_lists)
    sums = np.array([sum(x) for x in day_lists])
    cnts = np.array([len(x) for x in day_lists])
    le0 = 0
    for _ in range(reps):
        idx = []
        while len(idx) < n:
            s = rng.randrange(n)
            idx.extend((s + k) % n for k in range(block))
        idx = idx[:n]
        if sums[idx].sum() / max(1, cnts[idx].sum()) <= 0:
            le0 += 1
    return le0 / reps


def stats_for(tr, label, mult=1.0):
    if not tr:
        return {"label": label, "n": 0}
    R = np.array([t["netR"] if mult == 1.0 else t["R"] - mult * t["costR"] for t in tr])
    days = sorted({t["d"] for t in tr})
    by = {d: [] for d in days}
    byret = {d: [] for d in days}
    for t, r in zip(tr, R):
        by[t["d"]].append(r)
        w = min(0.01 / (0.1 * t["atr"] / t["entry"]), 0.25)
        byret[t["d"]].append((w, r * 0.1 * t["atr"] / t["entry"]))
    daily = []
    for d in days:
        ws = sum(w for w, _ in byret[d])
        sc = 1 / max(1.0, ws)
        daily.append(sum(w * sc * x for w, x in byret[d]))
    daily = np.array(daily)
    sharpe = daily.mean() / daily.std(ddof=1) * np.sqrt(252) if len(daily) > 2 else float("nan")
    return {"label": label, "n": len(R), "days": len(days), "mean_netR": round(float(R.mean()), 4),
            "t_trades": round(float(R.mean() / R.std(ddof=1) * np.sqrt(len(R))), 2),
            "boot_p": block_boot_p([by[d] for d in days]),
            "mean_net_bp": round(float(np.mean([1e4 * (t["ret"]) - t["cost_bp"] * mult for t in tr])), 2),
            "gross_R": round(float(np.mean([t["R"] for t in tr])), 4),
            "stopped": round(float(np.mean([t["stopped"] for t in tr])), 3),
            "daily_sharpe": round(float(sharpe), 2), "ann_ret_pct": round(float(daily.mean() * 252 * 100), 1),
            "dsr_n24": round(dsr(list(daily), 24), 3) if len(daily) > 30 else None,
            "dsr_n37": round(dsr(list(daily), 37), 3) if len(daily) > 30 else None}


def random_arm(tr, books=1000, seed=20261221):
    rng = np.random.default_rng(seed)
    a = np.array([t["netR"] for t in tr])
    b = np.array([t["R_opp"] - t["costR"] for t in tr])
    means = np.empty(books)
    for k in range(books):
        flip = rng.random(len(tr)) < 0.5
        means[k] = np.where(flip, a, b).mean()
    return {"random_mean_R": round(float(means.mean()), 4), "excess_R": round(float(a.mean() - means.mean()), 4),
            "share_random_ge_actual": float((means >= a.mean()).mean())}


def score():
    trades = pickle.load(open(D / "trades.pkl", "rb"))
    sample = [json.loads(x) for x in open(D / "quotes.jsonl")]
    pe, ae, tab = buckets(sample)
    for t in trades:
        hs = tab[(int(np.digitize(t["entry"], pe)), int(np.digitize(t["adv"], ae)))]
        n_spread = 2 if t["stopped"] else 1  # entry always; exit only when stopped (the close is MOC)
        t["cost_bp"] = hs * n_spread + sec_bp(t["d"])  # one sale per round trip
        t["costR"] = t["cost_bp"] * 1e-4 * t["entry"] / (0.1 * t["atr"])
        t["netR"] = t["R"] - t["costR"]
    oos = [t for t in trades if t["d"] >= OOS]
    ins = [t for t in trades if t["d"] < OOS]
    out = {"survivorship": json.load(open(D / "universe.json")).keys().__len__() and {
               "current_symbols": len(json.load(open(D / "universe.json"))["current"]),
               "added_acquired_or_renamed": len(json.load(open(D / "universe.json"))["added_from_corporate_actions"]),
               "note": "bankruptcy and other delistings are not fully included: verdict capped at inconclusive"},
           "trade_stats": json.load(open(D / "trade_stats.json")),
           "half_spread_bp_sample": {"n": len(sample), "median": round(float(np.median([q["half_bp"] for q in sample])), 2),
                                     "p90": round(float(np.quantile([q["half_bp"] for q in sample], 0.9)), 2),
                                     "buckets": {f"{k}": round(v, 2) for k, v in tab.items()}},
           "oos": stats_for(oos, "2024-01 on"), "in_sample": stats_for(ins, "2020-08..2023-12"),
           "oos_long": stats_for([t for t in oos if t["side"] > 0], "oos long"),
           "oos_short": stats_for([t for t in oos if t["side"] < 0], "oos short"),
           "oos_2x_spread": stats_for(oos, "oos, 2x cost", mult=2.0),
           "oos_random": random_arm(oos), "in_sample_random": random_arm(ins)}
    o = out["oos"]
    checks = [o["mean_netR"] > 0 and o["boot_p"] < 0.05, out["oos_random"]["excess_R"] > 0,
              (o["dsr_n24"] or 0) >= 0.95, o["n"] >= 2000]
    out["checks"] = checks
    out["verdict"] = ("inconclusive (passes T-670's bars; survivorship-capped)" if all(checks) else
                      ("not_supported" if o["mean_netR"] <= 0 else "inconclusive"))
    (OUT / "program3.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    {"trades": build_trades, "score": score}[sys.argv[1]]()
