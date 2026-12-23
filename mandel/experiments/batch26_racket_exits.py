"""
Batch 26, 2026-12-23: T-997, simple price exits on T-992's in-play entries, against holding the same position to the end.
"""

from __future__ import annotations

from collections import defaultdict

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch7_cal import holm
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch22_rackets import BUNDLE, EPS, FEE, SPLIT, SPORTS, entries, quotes, stat

CELLS = ("U1", "U2", "UL", "F1", "F2", "D3")
EXITS = ("up10", "up20", "down10", "up10_down10", "up20_down10", "trail10", "min15", "at95")
MIN_N, T_NET, T_GAIN, KEEP, WAIT = 300, 2.0, 2.5, 4, 5


def fires(rule: str, bid: float, paid: float, top: float, minutes: float) -> bool:
    up, down = bid - paid, paid - bid
    return {"up10": up >= 0.10 - EPS, "up20": up >= 0.20 - EPS, "down10": down >= 0.10 - EPS, "up10_down10": up >= 0.10 - EPS or down >= 0.10 - EPS,
            "half": bid <= paid / 2 + EPS, "up20_down10": up >= 0.20 - EPS or down >= 0.10 - EPS, "trail10": top > paid + EPS and top - bid >= 0.10 - EPS, "min15": minutes >= 15, "at95": bid >= 0.95 - EPS}[rule]


def sales(q: dict, e: dict, rules: tuple = EXITS) -> dict:
    """{rule: the bid it is sold at, or None when held}. Seen on one stored minute, sold at the next one's bid."""
    bids = [(t, 1 - q[t][1 - e["side"]]) for t in sorted(q) if t > e["t"]]
    out, top = {}, -1.0
    for i, (t, b) in enumerate(bids):
        top = max(top, b)
        for r in rules:
            if r not in out and fires(r, b, e["p"], top, (t - e["t"]) / 60):
                nxt = bids[i + 1] if i + 1 < len(bids) else None
                out[r] = nxt[1] if nxt and nxt[0] - t <= 60 * WAIT and nxt[1] > 0 else None
    return {r: out.get(r) for r in rules}


def table(rows: list) -> dict:
    by = defaultdict(list)
    for row in rows:
        q = quotes(row["q"])
        for c, e in entries(row, row["tag"]).items():
            if c not in CELLS:
                continue
            for r, b in sales(q, e).items():
                net = e["r"] if b is None else b - FEE * b * (1 - b) - e["p"] - FEE * e["p"] * (1 - e["p"])
                by[(row["tag"], c, r)].append((dict(e, r=net, r_app=net), dict(e, r=net - e["r"], r_app=net - e["r"]), b is not None))
    out = {}
    for (s, c, r), v in by.items():
        out[f"{s} {c} {r}"] = {"net": stat([x[0] for x in v]), "gain": stat([x[1] for x in v]), "sold": round(sum(x[2] for x in v) / len(v), 3)}
    return out


def evaluate(rows: list) -> dict:
    uniq = list({r["slug"]: r for r in reversed(rows)}.values())
    T = table([r for r in uniq if r["day"] < SPLIT])
    pick = {}
    for k, bar in (("net", T_NET), ("gain", T_GAIN)):
        pick[k] = sorted((x for x, s in T.items() if s[k]["n"] >= MIN_N and s[k]["mean_c"] > 0 and s[k]["t"] >= bar), key=lambda x: -T[x][k]["t"])[:KEEP]
    S = table([r for r in uniq if r["day"] >= SPLIT]) if pick["net"] or pick["gain"] else {}
    out = {"matches": len(uniq), "first": T, "selected": pick, "second": {}, "passed": {}}
    for k, names in pick.items():
        ps = holm([S.get(x, {}).get(k, {}).get("p_one", 1.0) for x in names])
        out["second"][k] = {x: {**S[x][k], "net_c": S[x]["net"]["mean_c"], "sold": S[x]["sold"], "holm_p": p} for x, p in zip(names, ps) if x in S and "mean_c" in S[x][k]}
        out["passed"][k] = [x for x, p in zip(names, ps) if x in out["second"][k] and S[x][k]["mean_c"] > 0 and p < 0.05]
    return out


def b26_racket_exits(archive):
    if _need(archive, [BUNDLE]):
        return _out({"missing": [BUNDLE]}, 0, "inconclusive", f"not archived: {BUNDLE} (rule 9)")
    r = evaluate([x["value"] for x in archive.load(BUNDLE)])
    T, P = r["first"], r["passed"]
    n = max((s["net"]["n"] for s in T.values()), default=0)
    avg = []
    for s in SPORTS:
        for x in EXITS:
            v = [T[k]["gain"]["mean_c"] for k in T if k.startswith(s + " ") and k.endswith(" " + x) and "mean_c" in T[k]["gain"]]
            avg.append(f"{s} {x} {sum(v) / len(v):+.1f}c" if v else "")
    top = sorted((k for k in T if "mean_c" in T[k]["net"]), key=lambda k: -T[k]["net"]["mean_c"])[:4]
    sec = "; ".join(f"({'a' if k == 'net' else 'b'}) {x}: {s['mean_c']:+.1f}c (t {s['t']:.1f}, n {s['n']}, net {s['net_c']:+.1f}c, Holm p {s['holm_p']:.3f})" for k, d in r["second"].items() for x, s in d.items()) or "nothing selected, not opened"
    return _out(r, r["matches"], "supported" if P["net"] or P["gain"] else "not_supported" if n >= MIN_N else "inconclusive",
                f"{r['matches']} matches, {len(T)} pairs of entry and exit, both fees {FEE}. First period, mean gain of each exit over holding across the six entries: {', '.join(a for a in avg if a)}. "
                f"Best net: {'; '.join(f'{k} {T[k]['net']['mean_c']:+.1f}c (t {T[k]['net']['t']:.1f})' for k in top)}. Second period: {sec}. "
                f"Passed (a) profitable: {', '.join(P['net']) or 'none'}; (b) better than holding: {', '.join(P['gain']) or 'none'}. Not done: displayed size at the bid, moves inside a minute")


def half_gains(rows: list, tag: str) -> list:
    """One entry a position: the half-price stop less holding, in dollars a share; 0 where it never sold."""
    out = []
    for row in {r["slug"]: r for r in reversed(rows) if r["tag"] == tag}.values():
        q = quotes(row["q"])
        for c, e in entries(row, tag).items():
            if c in CELLS:
                b = sales(q, e, ("half",))["half"]
                g = 0.0 if b is None else b - FEE * b * (1 - b) - e["win"]
                out.append(dict(e, r=g, r_app=g, cell=c, sold=b is not None, bid=b, match=row["slug"]))
    return out


def half_stat(v: list) -> dict:
    s = stat(v)
    if s["n"] < 2:
        return s
    m = stat([dict(x, hour=x["match"], day=x["match"]) for x in v])
    s = min((s, m), key=lambda x: abs(x["t"]))                         # the largest of the hour, day and match errors
    sold = [x for x in v if x["sold"]]
    return {**s, "sold": len(sold), "sold_at_c": round(100 * sum(x["bid"] for x in sold) / max(1, len(sold)), 1), "sold_later_won": round(sum(x["win"] for x in sold) / max(1, len(sold)), 4)}


def b26_tennis_half_stop(archive):
    if _need(archive, [BUNDLE]):
        return _out({"missing": [BUNDLE]}, 0, "inconclusive", f"not archived: {BUNDLE} (rule 9)")
    rows = [x["value"] for x in archive.load(BUNDLE)]
    early, late = [r for r in rows if r["day"] < SPLIT], [r for r in rows if r["day"] >= SPLIT]
    v = half_gains(late, "tennis")
    r = {"judged": half_stat(v), "cells": {c: half_stat([x for x in v if x["cell"] == c]) for c in CELLS}, "first_period": half_stat(half_gains(early, "tennis")),
         "table_tennis": half_stat(half_gains(late, "table-tennis"))}
    j = r["judged"]
    if j["n"] < 1000:
        return _out(r, j["n"], "inconclusive", f"{j['n']} positions, 1000 needed")
    f = lambda s: f"{s['mean_c']:+.2f}c a share (t {s['t']:.1f}, n {s['n']}, {s['sold']} sold at {s['sold_at_c']:.0f}c on average, {100 * s['sold_later_won']:.0f}% of those won)"
    return _out(r, j["n"], "supported" if j["mean_c"] < 0 and j["t"] <= -2 else "not_supported",
                f"The half-price stop less holding, tennis, from {SPLIT}: {f(j)}. By cell: {'; '.join(f'{c} {s['mean_c']:+.1f}c (t {s['t']:.1f})' for c, s in r['cells'].items() if s['n'] > 1)}. Not judged: before that day {f(r['first_period'])}; "
                f"table tennis {f(r['table_tennis'])}. Not done: the live entries themselves, sales inside a minute")


HARNESSES = {"b26_racket_exits": b26_racket_exits, "b26_tennis_half_stop": b26_tennis_half_stop}
THEORY_MAP = {"T-997": "b26_racket_exits", "T-998": "b26_tennis_half_stop"}
BUNDLES = {"b26_racket_exits": [BUNDLE], "b26_tennis_half_stop": [BUNDLE]}
