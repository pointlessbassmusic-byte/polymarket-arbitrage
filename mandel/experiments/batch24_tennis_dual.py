"""
Batch 24, 2026-12-22: T-994, the tennis dual model. T-993's features and four serve features from earlier matches, two
entry edges and six exits. The first period chooses with out-of-fold predictions; the choice is read once on the second.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from datetime import datetime

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch22_rackets import BUNDLE as PRICES, FEE, FEE_APP, MAX_SPREAD, SPLIT, quotes, stat
from mandel.experiments.batch23_tennis_traits import LAG_S, NAMES as BASE, RESULTS, _logit, fit, points

SERVE = "kalshi-tennis-serve-2026-12-22"
NAMES = BASE + ("serve", "return", "second_serve", "ace_net")
EDGES, EXITS = (0.03, 0.06), ("hold", "plus15", "half", "plus15_half", "at90", "30min")
MIN_N, FOLDS, MIN_POINTS, NEAR_S = 100, 10, 60, 36 * 3600


def norm(s: str) -> str:
    return " ".join(re.sub(r"[^a-z ]", " ", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()).split())


def _ts(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def is_surname(short: str, full: str) -> bool:
    a, b = norm(short), norm(full)
    return bool(a) and (b == a or b.endswith(" " + a))


def link(serve: list, results: list) -> dict:
    """{venue player id: [(start, own statistics, opponent's statistics)]}. A match that fits two listings is dropped."""
    by = defaultdict(list)
    for r in results:
        if r["start"]:
            by[int(_ts(r["start"]) // 86400)].append((_ts(r["start"]), r))
    H = defaultdict(list)
    for m in serve:
        two = re.split(r"\s+vs\.?\s+", m["title"] or "")
        if len(two) != 2 or m["c1"] == m["c2"]:
            continue
        s1, s2 = (m["s1"], m["s2"]) if m["first"] == m["c1"] else (m["s2"], m["s1"])      # the title lists the first competitor first
        t, hit = _ts(m["start"]), {}
        for d in range(int(t // 86400) - 2, int(t // 86400) + 3):
            for u, r in by.get(d, ()):
                if abs(u - t) <= NEAR_S:
                    a, b = r["long"], r["short"]
                    if is_surname(two[0], a["name"]) and is_surname(two[1], b["name"]):
                        hit[r["slug"]] = (a["id"], b["id"])
                    elif is_surname(two[0], b["name"]) and is_surname(two[1], a["name"]):
                        hit[r["slug"]] = (b["id"], a["id"])
        if len(set(hit.values())) == 1:
            p, q = next(iter(hit.values()))
            H[p].append((t, s1, s2))
            H[q].append((t, s2, s1))
    return dict(H)


def profile(H: dict, p, t: float):
    h = [x for x in H.get(p, []) if x[0] <= t - LAG_S]
    g = lambda s, k: float(s.get(k) or 0)
    won, lost = sum(g(x[1], "service_points_won") for x in h), sum(g(x[1], "service_points_lost") for x in h)
    rw, rl = sum(g(x[2], "service_points_lost") for x in h), sum(g(x[2], "service_points_won") for x in h)
    w2, n2 = sum(g(x[1], "second_serve_points_won") for x in h), sum(g(x[1], "second_serve_successful") + g(x[1], "double_faults") for x in h)
    net = sum(g(x[1], "aces") - g(x[1], "double_faults") for x in h)
    if won + lost < MIN_POINTS:
        return None
    return ((won + 60) / (won + lost + 100), (rw + 40) / (rw + rl + 100), (w2 + 20) / (n2 + 40), net / (won + lost + 100))


def exit_value(rule: str, q: dict, side: int, t_in: int, paid: float, win: float) -> tuple:
    """(value a share, exit fee factor price or None). A sale is triggered on one stored minute and made on the next."""
    if rule != "hold":
        for t in sorted(u for u in q if u > t_in):
            s = 1 - q[t][1 - side]
            go = (rule in ("plus15", "plus15_half") and s >= paid + 0.15 - 1e-9 or rule in ("half", "plus15_half") and s <= paid / 2 + 1e-9
                  or rule == "at90" and s >= 0.90 - 1e-9 or rule == "30min" and t >= t_in + 1800)
            if go and t + 60 in q and 0.01 <= 1 - q[t + 60][1 - side] <= 0.99:
                v = 1 - q[t + 60][1 - side]
                return v, v
    return win, None


def trades(pts: list, P: np.ndarray, Q: dict, edge: float, rule: str) -> list:
    out, done = [], set()
    for i in sorted(range(len(pts)), key=lambda i: (pts[i]["t0"], pts[i]["slug"], pts[i]["minute"])):
        p = pts[i]
        if p["slug"] in done:
            continue
        for s, pr in ((0, P[i]), (1, 1 - P[i])):
            c = p["ask"][s]
            if pr - c - FEE * c * (1 - c) >= edge:
                done.add(p["slug"])
                n = p["next"]
                if n and n[0] + n[1] - 1 <= MAX_SPREAD + 1e-9 and 0.05 <= n[s] <= 0.95:
                    c, win = n[s], p["y"] if s == 0 else 1 - p["y"]
                    t_in = p["t0"] + 60 * p["minute"]
                    v, x = exit_value(rule, Q[p["slug"]], s, t_in - t_in % 60 + 60, c, win)
                    net = lambda k: v - c - k * c * (1 - c) - (k * x * (1 - x) if x is not None else 0)
                    out.append(dict(p=c, win=win, hour=p["t0"] // 3600, day=p["t0"] // 86400, r=net(FEE), r_app=net(FEE_APP)))
                break
    return out


def evaluate(price_rows: list, results: list, serve: list) -> dict:
    pts = points(price_rows, results)
    H, info = link(serve, results), {r["slug"]: r for r in results}
    Q = {r["slug"]: quotes(r["q"]) for r in price_rows if r["tag"] == "tennis"}
    for p in pts:
        a, b = (profile(H, info[p["slug"]][s]["id"], p["t0"]) for s in ("long", "short"))
        p["serve"] = a is not None and b is not None
        p["x"] = p["x"] + ([u - v for u, v in zip(a, b)] if p["serve"] else [0.0] * 4)
    one = [p for p in pts if p["day"] < SPLIT]
    two = [p for p in pts if p["day"] >= SPLIT]
    out = {"points_first": len(one), "points_second": len(two), "matches_first": len({p["slug"] for p in one}), "matches_second": len({p["slug"] for p in two}),
           "matches_with_serve_profiles": len({p["slug"] for p in pts if p["serve"]}), "players_with_serve_history": len(H)}
    if len(one) < 100 or len(two) < 50:
        return out
    arr = lambda v: (np.array([p["x"] for p in v], float), np.array([p["y"] for p in v]), np.array([_logit(p["mid"]) for p in v]))
    X, y, off = arr(one)
    slugs = sorted({p["slug"] for p in one})
    fold = {s: k % FOLDS for k, s in enumerate(slugs)}
    F, P = np.array([fold[p["slug"]] for p in one]), np.zeros(len(one))
    for k in range(FOLDS):
        if (F == k).any():
            w, sd = fit(X[F != k], y[F != k], off[F != k])
            P[F == k] = 1 / (1 + np.exp(-(off[F == k] + (X[F == k] / sd) @ w)))
    out["first"] = {f"{int(100 * e)}c {r}": stat(trades(one, P, Q, e, r)) for e in EDGES for r in EXITS}
    ok = [k for k, s in out["first"].items() if s["n"] >= MIN_N and s["mean_c"] > 0]
    w, sd = fit(X, y, off)
    out["weights_per_sd"] = dict(zip(NAMES, (round(float(v), 4) for v in w)))
    if not ok:
        return out
    pick = max(ok, key=lambda k: out["first"][k]["t"])
    X2, y2, o2 = arr(two)
    P2 = 1 / (1 + np.exp(-(o2 + (X2 / sd) @ w)))
    w1, s1 = fit(X[:, :1], y, off)
    slope = 1 / (1 + np.exp(-(o2 + (X2[:, :1] / s1) @ w1)))
    ll = lambda p: float(-np.mean(np.where(y2 == 1, np.log(p), np.log(1 - p))))
    e, r = pick.split(" ", 1)
    out.update(chosen=pick, second=stat(trades(two, P2, Q, int(e[:-1]) / 100, r)), log_loss_gain_over_slope=ll(slope) - ll(P2))
    return out


def verdict(r: dict) -> tuple:
    if "first" not in r:
        return "inconclusive", "too few decision points"
    if "chosen" not in r:
        n = max(s["n"] for s in r["first"].values())
        return ("not_supported", "no entry and exit pair made money in the first period, so the second was not opened") if n >= MIN_N else ("inconclusive", f"at most {n} entries in the first period")
    s = r["second"]
    if s["n"] < 2 or s["n"] < MIN_N and s["mean_c"] > 0:
        return "inconclusive", f"{s['n']} entries in the second period < {MIN_N}"
    if s["mean_c"] <= 0:
        return "not_supported", "the chosen rule loses in the second period"
    if r["log_loss_gain_over_slope"] <= 0:
        return "not_supported", "the forecast adds nothing to the price"
    return ("supported", "both bars met") if s["t"] >= 2 else ("not_supported", "t below 2")


def b24_tennis_dual_model(archive):
    need = [PRICES, RESULTS, SERVE]
    miss = _need(archive, need)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", "not archived: " + ", ".join(miss) + " (rule 9)")
    r = evaluate(*([x["value"] for x in archive.load(b)] for b in need))
    v, why = verdict(r)
    f = lambda s: f"{s['mean_c']:+.1f}c (t {s['t']:.1f}, n {s['n']})" if s["n"] > 1 else f"n {s['n']}"
    body = "First period: " + "; ".join(f"{k} {f(s)}" for k, s in r.get("first", {}).items()) + ". " if "first" in r else ""
    if "chosen" in r:
        body += f"Chosen: {r['chosen']}. Second period {f(r['second'])}, one-sided p {r['second'].get('p_one', 1):.3f} before the factor of two for the second look; log-loss gain over the price {r['log_loss_gain_over_slope']:+.5f}. "
    return _out(r, r["matches_first"] + r["matches_second"], v, f"{r['matches_first']} matches before {SPLIT}, {r['matches_second']} after; both serve profiles known in {r['matches_with_serve_profiles']}. {body}{why[0].upper() + why[1:]}. "
                f"Weights per standard deviation: {r.get('weights_per_sd')}. Not done: serve counts inside the match, displayed size")


HARNESSES = {"b24_tennis_dual_model": b24_tennis_dual_model}
THEORY_MAP = {"T-994": "b24_tennis_dual_model"}
BUNDLES = {"b24_tennis_dual_model": [PRICES, RESULTS, SERVE]}
