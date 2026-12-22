"""SDT-023: seven exit structures on the same single entry per match. No orders, no keys."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from math import sqrt

from common import DATA
from exit_rules import LAG, WAIT, prep, settlements
from live_paper import EDGE, fee

NAMES = ("S0 current, once", "S1 half stop, out", "S2 10c stop, out", "S3 10c stop, switch", "S4 trailing 10c", "S5 bank half", "S6 hold to end")
two = lambda r: r["bid"] is not None and r["ask"] is not None


def later(v, k):
    return next((n for n in range(k, len(v)) if v[n]["t"] >= v[k]["t"] + LAG and two(v[n])), None)


def first_entry(v, mode):
    want = None
    for i, r in enumerate(v):
        w, want = want, None
        f, st = r.get("f"), r["st"]
        if f is None or not st or not two(r) or not 0 < r["ask"] - r["bid"] <= .03 + 1e-9:
            continue
        if (r.get("games_since") or 0) < 1 or not .08 <= (r["bid"] + r["ask"]) / 2 <= .92 or r["age"] > 180 or (st["sets_a"] == 1 and st["sets_b"] == 1):
            continue
        side = 1 if f - r["ask"] - fee(r["ask"]) >= EDGE else -1 if r["bid"] - f - fee(r["bid"]) >= EDGE else 0
        if not side:
            continue
        px = r["ask"] if side == 1 else 1 - r["bid"]
        if not w or w[0] != side or px > w[1] + 1e-9:
            want = (side, px)
            continue
        n = later(v, i)
        if n is None or v[n]["t"] > r["t"] + WAIT:
            continue
        p = v[n]["ask"] if side == 1 else 1 - v[n]["bid"]
        if 0 < p < 1 and (mode == "market" or p <= px + 1e-9):
            return side, p, n
    return None


def run(v, won, e, k):
    """Net P&L in dollars per $0.50-sized position, stake, and the switch leg's P&L (or None)."""
    side, paid, n0 = e
    sh, c = .5 / paid, paid + fee(paid)
    last = v[-1]
    if won is None:                                           # unsettled: last sell price
        b = (last["bid"] or 0.0) if side == 1 else (1 - last["ask"] if last["ask"] is not None else 0.0)
        end, other = b - fee(b), None
        oa = (1 - last["ask"] if last["ask"] is not None else 0.0) if side == 1 else (last["bid"] or 0.0)
        other = oa - fee(oa)
    else:
        end = won if side == 1 else 1 - won
        other = 1 - end
    best, banked = paid, None
    for i in range(n0 + 1, len(v)):
        r = v[i]
        if not two(r):
            continue
        bid = r["bid"] if side == 1 else 1 - r["ask"]
        best = max(best, bid)
        f = r.get("f")
        fv = None if f is None else f if side == 1 else 1 - f
        model = k <= 3 and r["ask"] - r["bid"] <= .03 + 1e-9 and fv is not None and bid - fee(bid) >= fv
        stop = (k == 1 and bid <= paid / 2) or (k in (2, 3) and bid <= paid - .10 + 1e-9) or (k == 4 and bid <= best - .10 + 1e-9)
        half = k == 5 and banked is None and bid >= paid + .10 - 1e-9
        if not (model or stop or half):
            continue
        n = later(v, i)
        if n is None:
            continue
        b = v[n]["bid"] if side == 1 else 1 - v[n]["ask"]
        if half:
            banked = b - fee(b)
            continue
        pnl, leg = sh * (b - fee(b) - c), None
        if k == 3 and stop and not model:
            a = 1 - b + (v[n]["ask"] - v[n]["bid"])           # the other player's ask
            if 0 < a < 1:
                leg = .5 / a * (other - a - fee(a))
                pnl += leg
        return pnl, leg
    if banked is not None:
        return sh * ((banked + end) / 2 - c), None
    return sh * (end - c), None


def line(name, xs):
    n = len(xs)
    if n < 2:
        print(f"  {name:<22} n {n}")
        return
    m = sum(xs) / n
    sd = sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    up, eq, peak, dd = [x for x in xs if x > 0], 0.0, 0.0, 0.0
    for x in xs:
        eq += x
        peak, dd = max(peak, eq), max(dd, peak - eq)
    dn = [x for x in xs if x <= 0]
    print(f"  {name:<22} n {n:>2}  up {len(up) / n:.0%}  avg win {sum(up) / max(len(up), 1):.2f} avg loss {-sum(dn) / max(len(dn), 1):.2f}  total {eq:+.2f}  "
          f"per $ {2 * m:+.3f} t {m / (sd / sqrt(n)) if sd else 0:+.1f}  worst {min(xs):+.2f}  drawdown {dd:.2f}  without best {eq - max(xs):+.2f}")


def main() -> None:
    T, since = defaultdict(list), int(sys.argv[1]) if len(sys.argv) > 1 else 0
    for l in (DATA / "paper" / "ticks.jsonl").open():
        r = json.loads(l)
        if not r["lg"].startswith("utr"):
            T[r["slug"]].append(r)
    won = settlements(min(v[0]["t"] for v in T.values()))
    M = {s: prep(v) for s, v in T.items() if v[0]["t"] >= since}
    print(f"matches {len(M)}, settled {sum(s in won for s in M)}; the rest valued at the last sell price")
    for mode in ("limit", "market"):
        E = sorted(((e, s) for s, v in M.items() if (e := first_entry(v, mode))), key=lambda x: M[x[1]][x[0][2]]["t"])
        print(f"fills: {mode}, one entry in each of {len(E)} matches")
        for k, name in enumerate(NAMES):
            res = [run(M[s], won.get(s), e, k) for e, s in E]
            line(name, [x[0] for x in res])
            if k == 3:
                line("   the switch leg alone", [x[1] for x in res if x[1] is not None])


if __name__ == "__main__":
    main()
