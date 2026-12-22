"""SDT-018 scorer: realised return per dollar by tag cell, clustered by match, with the integrity screen.

Rules: prereg/SDT-018_table_tennis_upset_swing.md. Reads data/tt/ledger.jsonl and ticks.jsonl.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from math import sqrt

from common import DATA

OUT = DATA / "tt"


def flagged() -> set:
    last, hi, bad = {}, defaultdict(float), set()
    for line in (OUT / "ticks.jsonl").open():
        r = json.loads(line)
        if r.get("bid") is None or r.get("ask") is None:
            continue
        mid, s = (r["bid"] + r["ask"]) / 2, r["slug"]
        if s in last and last[s][0] == r.get("score") and abs(mid - last[s][1]) >= 0.15:
            bad.add(s)                                        # (a) 15c move with no score change
        last[s] = (r.get("score"), mid)
        hi[s] = max(hi[s], mid, 1 - mid)
        last[s + "|side"] = (None, 1.0 if mid >= 0.5 else 0.0)
    return bad


def cell(rows: list, label: str) -> None:
    by = defaultdict(list)
    for r in rows:
        by[r["slug"]].append(r["pnl"] / (r["shares"] * r["entry"]))
    n, g = len(rows), len(by)
    if not n:
        print(f"  {label:<34} n   0")
        return
    mean = sum(sum(v) for v in by.values()) / n
    se = sqrt(sum((sum(v) - mean * len(v)) ** 2 for v in by.values()) * g / max(g - 1, 1)) / n if g > 1 else float("nan")
    print(f"  {label:<34} n {n:>3}  matches {g:>3}  return/$ {mean:+.3f}  t {mean / se if se and se == se else float('nan'):+.2f}  pnl {sum(r['pnl'] for r in rows):+.2f}")


def main() -> None:
    rows = [json.loads(l) for l in (OUT / "ledger.jsonl").open()]
    c = [r for r in rows if r["event"] != "enter"]
    bad = flagged()
    dogs = [r for r in c if r["tags"]["dog"]]
    print(f"closed {len(c)}  flagged matches {len(bad)}  exits {dict(Counter(r['event'] for r in c))}")
    cell(c, "all entries")
    cell(dogs, "PRIMARY underdog (<=0.40)")
    cell([r for r in dogs if r["slug"] not in bad], "  underdog, unflagged matches")
    cell([r for r in c if not r["tags"]["dog"]], "favourite side (H1 control)")
    h = lambda r: r["tags"]["h2h_n"] >= 5 and r["tags"]["h2h_share"] is not None
    cell([r for r in dogs if h(r) and r["tags"]["h2h_share"] >= 0.4], "H2 dog, head-to-head live")
    cell([r for r in dogs if h(r) and r["tags"]["h2h_share"] < 0.4], "H2 dog, head-to-head poor")
    cell([r for r in dogs if (r["tags"]["pts_share"] or 0) >= 0.5], "H3 dog, >= half the points")
    cell([r for r in dogs if (r["tags"]["pts_share"] or 0) < 0.5], "H3 dog, under half the points")
    cell([r for r in c if r["tags"]["lost_prev"]], "H4 lost previous game")
    cell([r for r in c if r["tags"]["lost_prev"] is False], "H4 won previous game")
    if dogs:
        half = sorted(dogs, key=lambda r: r["t"])
        cell(half[: len(half) // 2], "dog, first half by date")
        cell(half[len(half) // 2:], "dog, second half by date")
    print("bars: primary needs 100 underdog entries in 60 matches; each contrast cell 40 entries in 25 matches")


if __name__ == "__main__":
    main()
