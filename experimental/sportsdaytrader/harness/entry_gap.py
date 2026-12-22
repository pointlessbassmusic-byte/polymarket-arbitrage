"""SDT-024: SDT-023's single entry and S1 exit at entry gaps of 3c, 6c, 10c, and re-checked at the fill tick."""
from __future__ import annotations

import json
import sys
from collections import defaultdict

import exit_structures as X
from common import DATA
from exit_rules import prep, settlements
from live_paper import fee


def rechecked(v):
    """First signal whose 3c gap still holds, on that tick's own model value, 30 s or more later."""
    start = 0
    while (e := X.first_entry(v[start:], "market")) is not None:
        side, p, n = e
        r = v[start + n]
        f = r.get("f")
        if f is not None and r["ask"] - r["bid"] <= .03 + 1e-9 and (f if side == 1 else 1 - f) - p - fee(p) >= .03:
            return side, p, start + n
        start += n
    return None


def clv(v, e):
    side, p, n = e
    q = next((r for r in v[n:] if r["t"] >= v[n]["t"] + 300 and X.two(r)), None)
    if q is None:
        return None
    m = (q["bid"] + q["ask"]) / 2
    return (m if side == 1 else 1 - m) - p - fee(p)


def main() -> None:
    T, since = defaultdict(list), int(sys.argv[1]) if len(sys.argv) > 1 else 0
    for l in (DATA / "paper" / "ticks.jsonl").open():
        r = json.loads(l)
        if not r["lg"].startswith("utr"):
            T[r["slug"]].append(r)
    won = settlements(min(v[0]["t"] for v in T.values()))
    M = {s: prep(v) for s, v in T.items() if v[0]["t"] >= since}
    print(f"matches {len(M)}, settled {sum(s in won for s in M)}")
    for name, gap, mode in (("3c limit", .03, "limit"), ("6c limit", .06, "limit"), ("10c limit", .10, "limit"), ("3c market", .03, "market"),
                            ("6c market", .06, "market"), ("10c market", .10, "market"), ("R re-checked 3c", .03, "R")):
        X.EDGE = gap
        E = [(e, s) for s, v in M.items() if (e := rechecked(v) if mode == "R" else X.first_entry(v, mode))]
        E.sort(key=lambda x: M[x[1]][x[0][2]]["t"])
        X.line(name, [X.run(M[s], won.get(s), e, 1)[0] for e, s in E])
        c = [x for e, s in E if (x := clv(M[s], e)) is not None]
        if c:
            print(f"      CLV at 5 min {100 * sum(c) / len(c):+.1f}c on {len(c)}, positive {sum(x > 0 for x in c)}")


if __name__ == "__main__":
    main()
