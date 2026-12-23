"""Every paper book scored at two taker fees: 0.11 (registered) and 0.0695 (what the live bot's API orders pay).

Mandel measured the second on 261 live fills, 2026-12-22. Entries and exits are the ones the registered rules
made at 0.11, so only the cost changes, not which trades were taken. The 0.0695 fee is rounded to the cent per order.

  python3 fee_rescore.py              books at paper and real prices
  python3 fee_rescore.py run X.py ... run another scorer with the 0.0695 formula (unrounded) in place of 0.11
"""
import json
import runpy
import sys
from collections import defaultdict
from math import sqrt

import live_paper
from common import DATA
from fresh_book import gross

A, B = 0.11, 0.0695


def cost(p, n, coef):
    x = coef * p * (1 - p) * n
    return round(x + 1e-9, 2) if coef == B else x


def rows(p):
    return [json.loads(x) for x in p.open()]


def show(label, R):
    n = len(R)
    if not n:
        return print(f"  {label:<34} n 0")
    m, c = sum(r[0] / r[1] for r in R) / n, defaultdict(float)
    for pnl, stake, s in R:
        c[s] += pnl / stake - m
    g = len(c)
    se = sqrt(sum(v * v for v in c.values()) * g / max(g - 1, 1)) / n
    print(f"  {label:<34} n {n:>3} in {g:>3}  total {sum(r[0] for r in R):+8.2f}  per $ {m:+.3f}  t {m / se if se else 0:+.2f}")


def main():
    F = {(r["book"], r["slug"], r["t"]): r for r in rows(DATA / "fresh" / "fills.jsonl") if r.get("bid") is not None or r.get("ask") is not None}
    for name_ in ("paper", "micro", "tt", "rt tennis", "rt tt"):
        op, T, (book, _, sport) = {}, [], name_.partition(" ")
        for r in rows(DATA / book / "ledger.jsonl"):
            if sport and r["sport"] != sport:
                continue
            if r["event"] == "enter":
                op[r["slug"]] = r
            elif r["event"].startswith(("exit", "settle")) and r["slug"] in op:
                T.append((op[r["slug"]], r))
        print(name_)
        for coef in (A, B):
            for name in ("own prices",) + (() if book == "rt" else ("first fresh book",)):
                out = []
                for e, x in T:
                    n, L, S = x["shares"], e["side"] == "long", x["event"].startswith("settle")
                    buy, sell = e["price"], x["value"] if S else gross(x["value"])
                    if name != "own prices":
                        a, y = F.get((book, e["slug"], e["t"])), F.get((book, x["slug"], x["t"]))
                        if a is None or (y is None and not S):
                            continue
                        buy = a["ask"] if L else None if a["bid"] is None else 1 - a["bid"]
                        if buy is None or not 0 < buy < 1:
                            continue
                        sell = round(x["value"]) if S else ((y["bid"] if L else None if y["ask"] is None else 1 - y["ask"]) or 0)
                    paid = n * buy + cost(buy, n, coef)
                    out.append((n * sell - (0 if S else cost(sell, n, coef)) - paid, paid, e["slug"]))
                show(f"{name}, fee {coef}", out)


if __name__ == "__main__":
    if sys.argv[1:2] == ["run"]:
        live_paper.fee = lambda p, coef=B: coef * p * (1.0 - p)
        sys.argv = sys.argv[2:]
        runpy.run_path(sys.argv[0], run_name="__main__")
    else:
        main()
