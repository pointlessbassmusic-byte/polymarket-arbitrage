"""SDT-018 verdict tables: the first 100 closed underdog entries, with the parts verdict_books.py leaves out.

Adds integrity screen (b) (a side whose mid reached 0.90 lost), the 20% player cap, the four contrasts,
and a second real-price read (first order book whose content postdates the signal, fresh_book.py).
Entries closed after the 100th underdog close are not used. Written after the headline was printed.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from math import sqrt

from common import DATA
from live_paper import fee
from tt_contrarian import settlements
from verdict_books import N, after, clustered, ticks, two


def main() -> None:
    by, ts = ticks("tt")
    op, T, dogs = {}, [], 0
    for line in (DATA / "tt" / "ledger.jsonl").open():
        r = json.loads(line)
        if r["event"] == "enter":
            op[r["slug"]] = r
            continue
        T.append((op[r["slug"]], r))
        dogs += r["tags"]["dog"]
        if dogs == N:
            break
    if dogs < N:
        sys.exit(f"{dogs} of {N}")
    won = settlements(min(v[0]["t"] for v in by.values()), T[-1][1]["t"] + 7200)
    A, B = set(), set()
    for s, v in by.items():
        q = [r for r in v if two(r)]
        m = [(r["bid"] + r["ask"]) / 2 for r in q]
        if any(a["score"] == b["score"] and abs(x - y) >= .15 for a, b, x, y in zip(q, q[1:], m, m[1:])):
            A.add(s)
        if s in won and m and ((won[s] == 0 and max(m) >= .9) or (won[s] == 1 and min(m) <= .1)):
            B.add(s)
    used = {e["slug"] for e, _ in T}
    print(f"trades {len(T)} in {len(used)} matches, settled {sum(s in won for s in used)}; "
          f"flag a {len(A & used)}, flag b {len(B & used)}, either {len((A | B) & used)}")
    F = {}
    for line in (DATA / "fresh" / "fills.jsonl").open():
        r = json.loads(line)
        if r["book"] == "tt":
            F[r["slug"], r["t"]] = r

    def paper(e, x):
        return x["pnl"] / e["cost"]

    def quoted(e, x, a, y):
        if a is None or a["bid"] is None and a["ask"] is None:
            return None
        L = e["side"] == "long"
        p = a["ask"] if L else (None if a["bid"] is None else 1 - a["bid"])
        if p is None or not 0 < p < 1:
            return None
        if x["event"] == "settle":
            val = x["value"]
        elif y is None:
            return None
        else:
            s = y["bid"] if L else (None if y["ask"] is None else 1 - y["ask"])
            val = 0 if s is None else s - fee(s)
        return (val - p - fee(p)) / (p + fee(p))

    def lag30(e, x):
        y = after(by, ts, x["slug"], x["t"] + 30, 120)
        if y is None and x["event"] != "settle":              # as verdict_books.py: keep the paper exit
            y0 = after(by, ts, e["slug"], e["t"] + 30, 120)
            L = e["side"] == "long"
            p = None if y0 is None else y0["ask"] if L else 1 - y0["bid"]
            return None if p is None or not 0 < p < 1 else (x["value"] - p - fee(p)) / (p + fee(p))
        return quoted(e, x, after(by, ts, e["slug"], e["t"] + 30, 120), y)

    def fresh(e, x):
        return quoted(e, x, F.get((e["slug"], e["t"])), F.get((x["slug"], x["t"])))

    dog = [t for t in T if t[1]["tags"]["dog"]]
    h2h = lambda t, lo, hi: t["h2h_n"] >= 5 and t["h2h_share"] is not None and lo <= t["h2h_share"] < hi
    cells = {
        "PRIMARY underdog": lambda t: t["dog"],
        "H1 favourite side": lambda t: not t["dog"],
        "H2 dog, head-to-head live": lambda t: t["dog"] and h2h(t, .4, 2),
        "H2 dog, head-to-head poor": lambda t: t["dog"] and h2h(t, 0, .4),
        "H3 dog, half the points or more": lambda t: t["dog"] and (t["pts_share"] or 0) >= .5,
        "H3 dog, under half the points": lambda t: t["dog"] and (t["pts_share"] or 0) < .5,
        "H4 lost the previous game": lambda t: bool(t["lost_prev"]),
        "H4 others": lambda t: not t["lost_prev"],
    }
    for name, f in (("paper price", paper), ("re-priced 30 s", lag30), ("first fresh book", fresh)):
        print(name)
        X = [(f(e, x), e["slug"], x["tags"]) for e, x in T]
        X = [x for x in X if x[0] is not None]
        for label, keep in cells.items():
            clustered(label, [x[:2] for x in X if keep(x[2])])
        D = [x for x in X if x[2]["dog"]]
        clustered("dog, without flag a", [x[:2] for x in D if x[1] not in A])
        clustered("dog, without flag a or b", [x[:2] for x in D if x[1] not in A | B])
        for h, a, b in (("H1", "PRIMARY underdog", "H1 favourite side"), ("H4", "H4 lost the previous game", "H4 others")):
            mean = {k: sum(x[0] for x in X if cells[k](x[2])) / sum(cells[k](x[2]) for x in X) for k in (a, b)}
            sc = defaultdict(float)
            for k, s in ((a, 1), (b, -1)):
                n = sum(cells[k](x[2]) for x in X)
                for x in X:
                    if cells[k](x[2]):
                        sc[x[1]] += s * (x[0] - mean[k]) / n
            g = len(sc)
            se = sqrt(sum(v * v for v in sc.values()) * g / (g - 1))
            print(f"  {h} difference {mean[a] - mean[b]:+.4f}  t {(mean[a] - mean[b]) / se:+.2f}")
    c = Counter(p.strip() for e, _ in dog for p in {e["title"].split(" vs. ")[0 if e["side"] == "long" else 1]})
    print("most entries on one player:", c.most_common(1)[0][1], "of", len(dog))
    print("leagues:", dict(Counter(e["slug"].split("-")[1] for e, _ in dog)))


if __name__ == "__main__":
    main()
