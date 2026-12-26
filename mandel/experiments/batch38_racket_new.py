"""
Batch 38, 2026-12-26: four new pre-match rules for tennis and table tennis on Polymarket US minute quotes.

T-1096 quotes both sides of a wide book. T-1097 (tired), T-1098 (dropping a level) and T-1099 (back from a break) buy one
side at the ask two minutes or more before the listed start and hold it. One fixed rule each, so nothing is selected:
the whole sample is judged, and both periods must be above zero. Voided matches count at what they paid.
"""

from __future__ import annotations

import unicodedata
from collections import defaultdict
from datetime import datetime

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch22_rackets import BUNDLE as PRICES, EPS, FEE, FEE_APP, SPLIT, quotes, stat
from mandel.experiments.batch23_tennis_traits import RESULTS, sets

MIN_N, T_PASS, MAX_SPREAD, STOP_S = 150, 2.5, 0.03, 120
WIDE, BACK_OFF = 0.05, 0.02
H, DAY = 3600, 86400
LEVEL = {"atp": 2, "wta": 2, "itfme": 1, "itfwo": 1, "utr": 0}


def key(name: str) -> str:
    """One key a person: the venue gives a player another id on every tour, and UTR writes 'Last, First'."""
    n = name or ""
    if n.count(",") == 1:
        n = " ".join(reversed(n.split(",")))
    return "".join(c for c in unicodedata.normalize("NFKD", n.lower()) if c.isalpha())


def paid(px) -> float | None:
    try:
        v = float(px)
    except (TypeError, ValueError):
        return None
    return v if 0 <= v <= 1 else None


def unique(rows: list) -> list:
    seen, out = set(), []
    for r in rows:
        if r["slug"] not in seen and r["q"] and paid(r["px"]) is not None:
            seen.add(r["slug"])
            out.append(r)
    return out


def history(results: list) -> dict:
    """{player key: [(start, league, sets played)]}: loads only, never who won. Finished matches."""
    out, seen = defaultdict(list), set()
    for r in results:
        if r["slug"] in seen or r["period"] != "FT" or not r["start"]:
            continue
        seen.add(r["slug"])
        t = datetime.fromisoformat(r["start"].replace("Z", "+00:00")).timestamp()
        for k in ("long", "short"):
            out[key(r[k]["name"])].append((t, r["slug"].split("-")[1], len(sets(r["score"]))))
    return {k: sorted(v) for k, v in out.items()}


def tired(h: list, t: float) -> bool:
    return any(4 * H <= t - x[0] <= 30 * H and x[2] >= 3 for x in h)


def pick(rule: str, a: list, b: list, league: str, t: float) -> int | None:
    """0 buys the long side (history a), 1 the short side (history b), None no bet. Only matches 4 hours old or more are used."""
    a, b = ([x for x in h if x[0] <= t - 4 * H] for h in (a, b))
    if not a or not b:
        return None
    if rule == "tired":
        x, y = tired(a, t), tired(b, t)
        return None if x == y else 1 if x else 0
    if rule == "class":
        lv = LEVEL.get(league)
        if lv is None:
            return None
        up = [sum(LEVEL.get(x[1], -1) > lv for x in h if t - x[0] <= 90 * DAY) for h in (a, b)]
        return 0 if up[0] >= 3 and up[1] == 0 else 1 if up[1] >= 3 and up[0] == 0 else None
    if rule == "layoff":
        g = [(t - h[-1][0]) / DAY for h in (a, b)]
        return 1 if g[0] >= 28 and g[1] <= 10 else 0 if g[1] >= 28 and g[0] <= 10 else None
    raise ValueError(rule)


def last_quote(r: dict):
    q = {t: v for t, v in quotes(r["q"]).items() if t <= r["t0"] - STOP_S}
    if not q:
        return None
    v = q[max(q)]
    return v if v[0] + v[1] - 1 <= MAX_SPREAD + EPS else None


def trait_bets(rule: str, rows: list, results: list) -> list:
    Hs, info, out = history(results), {r["slug"]: r for r in results}, []
    for r in unique(rows):
        g, v = info.get(r["slug"]), last_quote(r)
        lg = r["slug"].split("-")[1]
        if r["tag"] != "tennis" or lg not in LEVEL or g is None or v is None:
            continue
        s = pick(rule, Hs.get(key(g["long"]["name"]), []), Hs.get(key(g["short"]["name"]), []), lg, r["t0"])
        if s is None or not 0.05 <= v[s] <= 0.95:
            continue
        p, w = v[s], paid(r["px"]) if s == 0 else 1 - paid(r["px"])
        mid = (v[s] + 1 - v[1 - s]) / 2
        out.append(dict(p=p, win=w, hour=r["t0"] // H, day=r["t0"] // DAY, date=r["day"], r=w - p - FEE * p * (1 - p), r_app=w - p - FEE_APP * p * (1 - p), lean=w - mid))
    return out


def pair_bets(rows: list, tag: str) -> list:
    """Both sides bid 2c under the mid at the first wide minute. Counted filled only when a later ask comes to the bid."""
    out = []
    for r in unique(rows):
        if r["tag"] != tag:
            continue
        q = {t: v for t, v in quotes(r["q"]).items() if t <= r["t0"] - STOP_S}
        t = next((t for t in sorted(q) if q[t][0] + q[t][1] - 1 >= WIDE - EPS and 0.10 <= (q[t][0] + 1 - q[t][1]) / 2 <= 0.90), None)
        if t is None:
            continue
        mid = (q[t][0] + 1 - q[t][1]) / 2
        bids = [int((m - BACK_OFF) * 100 + 1e-6) / 100 for m in (mid, 1 - mid)]
        hit = [any(q[u][s] <= bids[s] + EPS for u in q if u > t) for s in (0, 1)]
        w = (paid(r["px"]), 1 - paid(r["px"]))
        pnl = sum(w[s] - bids[s] for s in (0, 1) if hit[s])
        out.append(dict(p=sum(bids[s] for s in (0, 1) if hit[s]), win=float(sum(hit) == 2), hour=r["t0"] // H, day=r["t0"] // DAY, date=r["day"], r=pnl, r_app=pnl, legs=sum(hit)))
    return out


def judge(v: list) -> tuple:
    al, a, b = stat(v), stat([x for x in v if x["date"] < SPLIT]), stat([x for x in v if x["date"] >= SPLIT])
    if al["n"] < MIN_N or min(a["n"], b["n"]) < 2:
        return "inconclusive", al, a, b
    if al["mean_c"] <= 0:
        return "not_supported", al, a, b
    return ("supported" if al["t"] >= T_PASS and a["mean_c"] > 0 and b["mean_c"] > 0 else "inconclusive"), al, a, b


def _f(s: dict) -> str:
    return f"{s['mean_c']:+.2f}c (se {s['se_c']:.2f}, t {s['t']:.2f}, n {s['n']})" if s["n"] > 1 else f"n {s['n']}"


def _trait(archive, rule: str, what: str):
    if _need(archive, [PRICES, RESULTS]):
        return _out({"missing": [PRICES, RESULTS]}, 0, "inconclusive", "bundles not archived (rule 9)")
    v = trait_bets(rule, [x["value"] for x in archive.load(PRICES)], [x["value"] for x in archive.load(RESULTS)])
    verdict, al, a, b = judge(v)
    lean = stat([{**x, "r": x["lean"]} for x in v])
    return _out({"all": al, "first": a, "second": b, "lean_over_mid": lean}, al["n"], verdict,
                f"{what}, bought at the ask two minutes or more before the start, fee {FEE}, held to the end: {_f(al)} a share; to {SPLIT}: {_f(a)}; after: {_f(b)}. Against the mid, no costs: {_f(lean)}. "
                "Not done: displayed size, real match length, tiredness from doubles or events off this venue")


def b38_tired(archive):
    return _trait(archive, "tired", "The player without a three-set match in the last 30 hours against one with")


def b38_class_drop(archive):
    return _trait(archive, "class", "The player with three or more matches at a higher level in 90 days against one with none")


def b38_layoff(archive):
    return _trait(archive, "layoff", "The active player (10 days or less) against one back from 28 days or more")


def b38_two_sided(archive):
    if _need(archive, [PRICES]):
        return _out({"missing": [PRICES]}, 0, "inconclusive", f"not archived: {PRICES} (rule 9)")
    rows, out, text, verdicts = [x["value"] for x in archive.load(PRICES)], {}, [], []
    for tag in ("tennis", "table-tennis"):
        q = pair_bets(rows, tag)
        v = [x for x in q if x["legs"]]
        verdict, al, a, b = judge(v)
        both = sum(x["legs"] == 2 for x in v)
        out[tag] = {"quoted": len(q), "one_or_more_filled": len(v), "both_filled": both, "all": al, "first": a, "second": b, "verdict": verdict}
        verdicts.append(verdict)
        text.append(f"{tag}: {len(q)} wide books quoted, {len(v)} with a fill, {both} with both; {_f(al)} a match filled, first period {_f(a)}, second {_f(b)}")
    # two sports, so a pass needs the harder bar in one of them
    ok = any(o["verdict"] == "supported" and o["all"]["t"] >= 2.8 for o in out.values())
    verdict = "supported" if ok else "not_supported" if all(x == "not_supported" for x in verdicts) else "inconclusive"
    return _out(out, sum(o["one_or_more_filled"] for o in out.values()), verdict, "Bids 2c under the mid on both sides of a book 5c wide or more, no fee, filled only when the ask comes to the bid. " + ". ".join(text)
                + ". Not done: fills by sellers who trade at our bid without the displayed ask moving (these would help), size")


HARNESSES = {"b38_two_sided": b38_two_sided, "b38_tired": b38_tired, "b38_class_drop": b38_class_drop, "b38_layoff": b38_layoff}
THEORY_MAP = {"T-1096": "b38_two_sided", "T-1097": "b38_tired", "T-1098": "b38_class_drop", "T-1099": "b38_layoff"}
BUNDLES = {"b38_two_sided": [PRICES], "b38_tired": [PRICES, RESULTS], "b38_class_drop": [PRICES, RESULTS], "b38_layoff": [PRICES, RESULTS]}
