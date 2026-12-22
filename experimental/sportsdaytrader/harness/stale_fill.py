"""How much do the paper books owe to stale quotes?

The US gateway serves /bbo and /book from a cache with max-age 30 s, so a paper fill at
the displayed touch may use a price from before the score it reacts to. This re-prices
each paper entry and early exit at the first recorded tick at least 30 s later, which
must postdate the signal. A diagnostic of the fill assumption, not a registered test.

  market: always filled, at the later price.   limit: filled only if the later price is
  no worse than the paper price; otherwise the trade is missed.
"""
from __future__ import annotations

import json
from bisect import bisect_left
from collections import defaultdict

from common import DATA
from live_paper import fee

LAG, MAXWAIT = 30, 150


def main() -> None:
    ticks = {}
    for src in ("paper", "tt"):
        by = defaultdict(list)
        for line in (DATA / src / "ticks.jsonl").open():
            r = json.loads(line)
            by[r["slug"]].append((r["t"], r["bid"], r["ask"]))
        ticks[src] = by
    for book, src in (("paper", "paper"), ("micro", "paper"), ("tt", "tt")):
        led = [json.loads(x) for x in (DATA / book / "ledger.jsonl").open()]
        opened, out = {}, []
        for r in led:
            if r["event"] == "enter":
                opened[r["slug"]] = r
            elif r["event"].startswith(("exit", "settle")) and r["slug"] in opened:
                out.append((opened.pop(r["slug"]), r))

        def later(slug, t):
            v = ticks[src][slug]
            i = bisect_left(v, (t + LAG,))
            return next(((b, a) for tt, b, a in v[i:] if tt <= t + MAXWAIT and b is not None and a is not None), None)

        P = M = L = 0.0
        n = filled = worse = noq = 0
        slip = []
        for e, x in out:
            sh, long_ = e["shares"], e["side"] == "long"
            P += x["pnl"]
            q = later(e["slug"], e["t"])
            if q is None:                                     # no later quote: cannot be confirmed
                noq += 1
                continue
            n += 1
            px = q[1] if long_ else 1 - q[0]
            slip.append(px - e["price"])
            worse += px > e["price"] + 1e-9
            if x["event"] == "settle":
                val = x["value"]
            else:
                y = later(x["slug"], x["t"])
                val = x["value"] if y is None else (y[0] - fee(y[0]) if long_ else 1 - y[1] - fee(y[1]))
            M += sh * (val - px - fee(px))
            if px <= e["price"] + 1e-9:
                filled += 1
                L += sh * (val - e["price"] - fee(e["price"]))
        print(f"{book:<6} closed {len(out):>3} paper {P:+.2f} | re-priced {n} (no later quote {noq}) | entry worse in {worse}, "
              f"mean slip {100 * sum(slip) / max(n, 1):+.1f}c | market fills {M:+.2f} | limit fills {filled}/{n} {L:+.2f}")


if __name__ == "__main__":
    main()
