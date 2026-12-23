"""
Batch 25, 2026-12-23: T-996, a resting bid on the in-play favourite, filled only when the market comes down through it.
"""

from __future__ import annotations

from collections import defaultdict

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch7_cal import holm
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch22_rackets import BUNDLE, EPS, MAX_SPREAD, MOVED, SPLIT, SPORTS, quotes, signals, stat

CELLS, REST, MIN_N, T_FIT, KEEP = ("F1", "F2", "D3", "D6"), 10, 200, 1.65, 3


def orders(row: dict, tag: str) -> dict:
    """{cell: order} at the first trigger whose next minute has a bid to join; filled says whether the ask came to it."""
    cfg, q, t0 = SPORTS[tag], quotes(row["q"]), row["t0"]
    won = {"1": 1.0, "0": 0.0}.get(str(row["px"]))
    out, lo, hi = {}, 9.0, -9.0
    if won is None:
        return out
    for t in sorted(u for u in q if u >= t0):
        m = (q[t][0] + 1 - q[t][1]) / 2
        lo, hi = min(lo, m), max(hi, m)
        n = q.get(t + 60)
        back = [q[u] for u in range(t - 60 * cfg["back"], t + 1, 60) if u in q and q[u][0] + q[u][1] - 1 <= MAX_SPREAD + EPS]
        if t < t0 + 60 * cfg["wait"] or n is None or n[0] + n[1] - 1 > MAX_SPREAD + EPS or len(back) < cfg["back"] or back[-1] is not q[t] or hi - lo < MOVED - EPS:
            continue
        for s in (0, 1):
            mids = [(x[s] + 1 - x[1 - s]) / 2 for x in back]
            for c in signals(q[t][s], mids[-1], max(mids), min(mids), None):
                p = 1 - n[1 - s]
                if c in CELLS and c not in out and 0.05 <= p <= 0.95:
                    r = (won if s == 0 else 1 - won) - p
                    fill = any(q[u][s] <= p + EPS for u in range(t + 120, t + 60 * (REST + 1) + 1, 60) if u in q)
                    out[c] = dict(p=p, win=r + p, r=r, r_app=r, hour=t0 // 3600, day=t0 // 86400, filled=fill)
    return out


def evaluate(rows: list) -> dict:
    seen, by = set(), defaultdict(list)
    for r in rows:
        if r["slug"] not in seen:
            seen.add(r["slug"])
            for c, o in orders(r, r["tag"]).items():
                by[(r["day"] < SPLIT, f"{r['tag']} {c}")].append(o)
    keys = [f"{s} {c}" for s in SPORTS for c in CELLS]
    T = {k: {**stat([o for o in by[(True, k)] if o["filled"]]), "orders": len(by[(True, k)]), "all_filled_c": stat(by[(True, k)]).get("mean_c")} for k in keys}
    ok = sorted((k for k in keys if T[k]["n"] >= MIN_N and T[k]["mean_c"] > 0 and T[k]["t"] >= T_FIT), key=lambda k: -T[k]["t"])[:KEEP]
    S = {k: stat([o for o in by[(False, k)] if o["filled"]]) for k in ok}
    ps = holm([S[k].get("p_one", 1.0) for k in ok])
    return {"matches": len(seen), "first": T, "selected": ok, "second": {k: {**S[k], "holm_p": p} for k, p in zip(ok, ps)}, "passed": [k for k, p in zip(ok, ps) if S[k].get("mean_c", 0) > 0 and p < 0.05]}


def b25_racket_resting_bids(archive):
    if _need(archive, [BUNDLE]):
        return _out({"missing": [BUNDLE]}, 0, "inconclusive", f"not archived: {BUNDLE} (rule 9)")
    r = evaluate([x["value"] for x in archive.load(BUNDLE)])
    n = max(s["n"] for s in r["first"].values())
    f = lambda k, s: f"{k} {s['mean_c']:+.1f}c (t {s['t']:.1f}, {s['n']} filled" + (f" of {s['orders']}; {s['all_filled_c']:+.1f}c if all had filled)" if "orders" in s else ")")
    sec = " ".join(f"Second period: {f(k, s)}, Holm p {s['holm_p']:.3f}." for k, s in r["second"].items() if s["n"] > 1) or "No cell cleared the first period, so the second was not opened."
    return _out(r, r["matches"], "supported" if r["passed"] else "not_supported" if n >= MIN_N else "inconclusive", f"{r['matches']} matches; bid at the best bid, no fee, filled only when the ask came down to it within {REST} minutes, held to the end; cents a share. First period: "
                f"{'; '.join(f(k, s) for k, s in r['first'].items() if s['n'] > 1)}. {sec} Passed: {', '.join(r['passed']) or 'none'}. Not done: queue position, displayed size, moves inside a minute")


HARNESSES = {"b25_racket_resting_bids": b25_racket_resting_bids}
THEORY_MAP = {"T-996": "b25_racket_resting_bids"}
BUNDLES = {"b25_racket_resting_bids": [BUNDLE]}
