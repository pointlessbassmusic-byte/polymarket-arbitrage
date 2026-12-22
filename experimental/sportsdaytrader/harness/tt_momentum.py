"""SDT-019: is the winner of one table-tennis game likelier than chance to win the next?

Reads data/tt/results.jsonl (finished matches from the venue's own event list). No prices.
Rules: prereg/SDT-019_table_tennis_game_momentum.md.
"""
from __future__ import annotations

import json
from collections import defaultdict
from math import comb, sqrt

from common import DATA


def binom_two_sided(k: int, n: int) -> float:
    if n > 2000:                                              # normal approximation
        from math import erfc
        return erfc(abs(k - n / 2) / sqrt(n / 4) / sqrt(2))
    lo = min(k, n - k)
    return min(1.0, 2 * sum(comb(n, i) for i in range(lo + 1)) / 2 ** n)


def games(score: str) -> list[bool] | None:
    out = []
    for part in score.split(","):
        a, b = (int(x) for x in part.strip().split("-"))
        if max(a, b) < 11 or abs(a - b) < 2:
            return None
        out.append(a > b)
    return out


def main() -> None:
    seen, cells = set(), defaultdict(lambda: [0, 0])
    for line in (DATA / "tt" / "results.jsonl").open():
        r = json.loads(line)
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        try:
            g = games(r["score"])
        except (ValueError, AttributeError):
            g = None
        if not g or max(sum(g), len(g) - sum(g)) != 3:
            continue
        if len(g) >= 3 and g[0] != g[1]:
            for key in (("T1", "all"), ("T1", r["lg"])):
                cells[key][0] += g[2] == g[1]
                cells[key][1] += 1
        if len(g) == 5 and sum(g[:4]) == 2:
            for key in (("T2", "all"), ("T2", r["lg"])):
                cells[key][0] += g[4] == g[3]
                cells[key][1] += 1
    print("matches", len(seen))
    ps = {}
    for (t, lg), (k, n) in sorted(cells.items(), key=lambda x: (x[0][0], -x[1][1])):
        p = k / n
        se = sqrt(0.25 / n)
        pv = binom_two_sided(k, n)
        if lg == "all":
            ps[t] = pv
        print(f"{t} {lg:<14} n {n:>5}  share {p:.4f}  95% [{p - 1.96 * se:.4f}, {p + 1.96 * se:.4f}]  p {pv:.4f}")
    order = sorted(ps, key=ps.get)
    print("Holm:", {t: round(min(1.0, ps[t] * (2 - i)), 4) for i, t in enumerate(order)})


if __name__ == "__main__":
    main()
