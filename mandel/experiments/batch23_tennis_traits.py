"""
Batch 23, 2026-12-22: T-993, tennis in play: player records before the match and the price path since the start.

The price is the offset; the features may only add to it. Fitted once on matches before the split, read once after it.
Final set scores list the long side's games first (886 of 887 finished matches agree with the settlement).
"""

from __future__ import annotations

import math
import re
from collections import defaultdict
from datetime import datetime

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch22_rackets import BUNDLE as PRICES, FEE, FEE_APP, MAX_SPREAD, MOVED, SPLIT, quotes, stat

RESULTS = "pmus-tennis-results-2026-12-22"
MINUTES, RIDGE, EDGE, MIN_N, LAG_S = (30, 60, 90), 10.0, 0.03, 200, 86400
NAMES = ("mid", "form", "set_one", "tight", "comeback", "head_to_head", "shared", "move", "move_10m")


def sets(score: str) -> list:
    return [(int(a), int(b), bool(tb)) for a, b, tb in re.findall(r"(\d+)-(\d+)(\([^)]*\))?", re.sub(r"\((\d+)-(\d+)\)", "(tb)", score or ""))]


def history(rows: list) -> dict:
    """{player: [(start, opponent, won, won set one, tight sets won, tight sets played)]}, oldest first."""
    H, seen = defaultdict(list), set()
    for r in rows:
        S = sets(r["score"])
        if r["slug"] in seen or r["period"] != "FT" or str(r["px"]) not in ("0", "1") or not S or not r["start"]:
            continue
        seen.add(r["slug"])
        t = datetime.fromisoformat(r["start"].replace("Z", "+00:00")).timestamp()
        tight = [a > b for i, (a, b, tb) in enumerate(S) if a != b and (tb or i == 2 and len(S) == 3)]
        for me, him, won, f in ((r["long"]["id"], r["short"]["id"], str(r["px"]) == "1", 1), (r["short"]["id"], r["long"]["id"], str(r["px"]) == "0", -1)):
            H[me].append((t, him, won, f * (S[0][0] - S[0][1]) > 0, sum(x == (f > 0) for x in tight), len(tight)))
    return {k: sorted(v) for k, v in H.items()}


def traits(H: dict, p, t: float) -> dict:
    h = [x for x in H.get(p, []) if x[0] <= t - LAG_S]
    lost1 = [x for x in h if not x[3]]
    rec = defaultdict(list)
    for x in h:
        rec[x[1]].append(1 if x[2] else -1)
    return {"n": len(h), "form": (sum(x[2] for x in h) + 2) / (len(h) + 4), "set_one": (sum(x[3] for x in h) + 2) / (len(h) + 4),
            "tight": (sum(x[4] for x in h) + 2) / (sum(x[5] for x in h) + 4), "comeback": (sum(x[2] for x in lost1) + 1.25) / (len(lost1) + 5), "rec": rec}


def _logit(p: float) -> float:
    return math.log(p / (1 - p))


def features(a: dict, b: dict, ids: tuple, start: float, now: float, ago: float) -> list:
    """Long side a, short side b; every entry changes sign when the sides are swapped."""
    d = now - start
    back = (a["comeback"] - 0.25) if d <= -0.05 + 1e-9 else -(b["comeback"] - 0.25) if d >= 0.05 - 1e-9 else 0.0
    hh = a["rec"].get(ids[1], [])
    both = [k for k in a["rec"] if k in b["rec"] and k not in ids]
    sh = sum(np.mean(a["rec"][k]) - np.mean(b["rec"][k]) for k in both) / (len(both) + 2)
    return [_logit(now), a["form"] - b["form"], a["set_one"] - b["set_one"], a["tight"] - b["tight"], back, sum(hh) / (len(hh) + 2), float(sh), _logit(now) - _logit(start), _logit(now) - _logit(ago)]


def points(price_rows: list, results: list) -> list:
    """One row a match and decision minute."""
    H, info, out, seen = history(results), {r["slug"]: r for r in results}, [], set()
    cl = lambda x: min(0.99, max(0.01, x))
    for r in price_rows:
        g = info.get(r["slug"])
        if r["tag"] != "tennis" or r["slug"] in seen or g is None or str(r["px"]) not in ("0", "1"):
            continue
        seen.add(r["slug"])
        q, t0 = quotes(r["q"]), r["t0"]
        mid = {t: (x[0] + 1 - x[1]) / 2 for t, x in q.items()}
        at = [t for t in mid if t <= t0]
        if not at:
            continue
        s0, ids = cl(mid[max(at)]), (g["long"]["id"], g["short"]["id"])
        a, b = traits(H, ids[0], t0), traits(H, ids[1], t0)
        for m in MINUTES:
            t = t0 + 60 * m
            t -= t % 60
            path = [v for u, v in mid.items() if t0 <= u <= t]
            if t not in q or t - 600 not in q or max(path) - min(path) < MOVED - 1e-9 or q[t][0] + q[t][1] - 1 > MAX_SPREAD + 1e-9 or not 0.10 <= mid[t] <= 0.90:
                continue
            rk = [float(g[s].get("ranking") or 0) for s in ("long", "short")]
            out.append({"slug": r["slug"], "day": r["day"], "t0": t0, "minute": m, "y": float(r["px"]), "x": features(a, b, ids, s0, mid[t], cl(mid[t - 600])), "mid": mid[t], "ask": q[t],
                        "next": q.get(t + 60), "rank": math.log(rk[1] / rk[0]) if min(rk) > 0 else 0.0, "known": min(a["n"], b["n"])})
    return out


def fit(X: np.ndarray, y: np.ndarray, off: np.ndarray) -> tuple:
    sd = np.sqrt((X ** 2).mean(axis=0))
    sd[sd == 0] = 1.0
    Z, w = X / sd, np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-(off + Z @ w)))
        step = np.linalg.solve(Z.T @ (Z * (p * (1 - p))[:, None]) + RIDGE * np.eye(len(w)), Z.T @ (y - p) - RIDGE * w)
        w += step
        if np.abs(step).max() < 1e-9:
            break
    return w, sd


def run(pts: list, use_rank: bool = False) -> dict:
    X = np.array([p["x"] + ([p["rank"]] if use_rank else []) for p in pts], float).reshape(len(pts), -1)
    y, off = np.array([p["y"] for p in pts]), np.array([_logit(p["mid"]) for p in pts])
    first = np.array([p["day"] < SPLIT for p in pts], bool)
    if first.sum() < 100 or (~first).sum() < 50:
        return {"n_fit": int(first.sum()), "n_read": int((~first).sum()), "trades": {"n": 0}}
    w, sd = fit(X[first], y[first], off[first])
    P = 1 / (1 + np.exp(-(off + (X / sd) @ w)))
    ll = lambda p, k: float(-np.mean(np.where(y[k] == 1, np.log(p[k]), np.log(1 - p[k]))))
    w1, sd1 = fit(X[first][:, :1], y[first], off[first])
    slope = 1 / (1 + np.exp(-(off + (X[:, :1] / sd1) @ w1)))           # the price with its slope refitted and no history
    base, tr, done = 1 / (1 + np.exp(-off)), [], set()
    for i in sorted(np.flatnonzero(~first), key=lambda i: (pts[i]["t0"], pts[i]["slug"], pts[i]["minute"])):
        p = pts[i]
        if p["slug"] in done:
            continue
        for s, pr in ((0, P[i]), (1, 1 - P[i])):
            c = p["ask"][s]
            if pr - c - FEE * c * (1 - c) >= EDGE:
                done.add(p["slug"])
                n = p["next"]
                if n and n[0] + n[1] - 1 <= MAX_SPREAD + 1e-9 and 0.05 <= n[s] <= 0.95:
                    c, win = n[s], p["y"] if s == 0 else 1 - p["y"]
                    tr.append(dict(p=c, win=win, hour=p["t0"] // 3600, day=p["t0"] // 86400, r=win - c - FEE * c * (1 - c), r_app=win - c - FEE_APP * c * (1 - c)))
                break
    return {"n_fit": int(first.sum()), "n_read": int((~first).sum()), "weights_per_sd": dict(zip(NAMES + (("rank",) if use_rank else ()), (round(float(v), 4) for v in w))),
            "log_loss_gain": ll(base, ~first) - ll(P, ~first), "log_loss_gain_over_slope": ll(slope, ~first) - ll(P, ~first), "price_slope": 1 + float(w1[0] / sd1[0]), "trades": stat(tr), "read_matches": len({p["slug"] for p in pts if p["day"] >= SPLIT})}


def verdict(r: dict) -> tuple:
    t = r["trades"]
    if t["n"] < 2:
        return ("not_supported", "the model never beat the ask by 3c") if r.get("read_matches", 0) >= MIN_N else ("inconclusive", "too few matches")
    if t["mean_c"] <= 0 or r["log_loss_gain"] <= 0:
        return "not_supported", "no gain over the price" if r["log_loss_gain"] <= 0 else "the trades lose"
    if t["n"] < MIN_N:
        return "inconclusive", f"{t['n']} entries < min_n {MIN_N}"
    if r["log_loss_gain_over_slope"] <= 0:
        return "not_supported", "the gain is the price's own slope, not history or path"
    return ("supported", "both bars met") if t["t"] >= 2 else ("not_supported", "t below 2")


def b23_tennis_traits_inplay(archive):
    miss = _need(archive, [PRICES, RESULTS])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", "not archived: " + ", ".join(miss) + " (rule 9)")
    pts = points([x["value"] for x in archive.load(PRICES)], [x["value"] for x in archive.load(RESULTS)])
    r, k = run(pts), run(pts, True)
    v, why = verdict(r)
    t = r["trades"]
    body = f"{t['n']} entries, {t['mean_c']:+.1f}c a share (t {t['t']:.1f}), paid {100 * t['price']:.0f}c, won {100 * t['won']:.0f}%" if t["n"] > 1 else f"{t['n']} entries"
    return _out({"main": r, "with_ranking_not_counted": k}, r.get("read_matches", 0), v, f"Fitted on {r['n_fit']} decision points before {SPLIT}, read on {r['n_read']} after ({r.get('read_matches', 0)} matches). {body}. Log-loss gain over the price "
                f"{r.get('log_loss_gain', float('nan')):+.5f}, over the price with a refitted slope of {r.get('price_slope', float('nan')):.2f}: {r.get('log_loss_gain_over_slope', float('nan')):+.5f} (player history and price path are credited only with this second figure). {why[0].upper() + why[1:]}. Weights per standard deviation: {r.get('weights_per_sd')}. Not done: serve points, breaks and the live score (not in this history); ranking is today's and stands apart")


HARNESSES = {"b23_tennis_traits_inplay": b23_tennis_traits_inplay}
THEORY_MAP = {"T-993": "b23_tennis_traits_inplay"}
BUNDLES = {"b23_tennis_traits_inplay": [PRICES, RESULTS]}
