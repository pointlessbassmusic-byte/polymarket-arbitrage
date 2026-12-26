"""Shared by the development searches."""
import json
from collections import defaultdict
from common import DATA
CUT = 1798156800                                              # 2026-12-25T00:00Z: earlier matches search, later ones check
O = json.loads((DATA / "explore" / "outcomes.json").read_text())
fee = lambda p: 0.0695 * p * (1 - p)
ok = lambda r: r["bid"] and r["ask"] and 0 < r["ask"] - r["bid"] <= 0.031


def load():
    M = defaultdict(list)
    for line in (DATA / "rt" / "ticks.jsonl").open():
        r = json.loads(line)
        M[r["slug"]].append(r)
    return M
