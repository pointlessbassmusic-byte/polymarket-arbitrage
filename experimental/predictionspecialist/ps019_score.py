"""PS-019 score: the trailing side mid-window when it is the reversal of a 3+ venue streak (Mandel's T-969 on
the venue's own quotes). Stored minute quotes, Polymarket US. Written before any of these cells was computed.
Usage: python3 ps019_score.py hist | forward"""
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import ps012_score as s
import ps018_score as p18

FEE = 0.0695
fee = lambda p: FEE * p * (1 - p)
MS = (3, 5, 8, 10, 12)


def run(dt, coins, parts):
    R = defaultdict(list)
    for (c, w), r in dt.w.items():
        if c not in coins:
            continue
        prev = dt.w.get((c, w - 900))
        if not prev:
            continue
        n = 1
        while n < 6 and (c, w - 900 * (n + 1)) in dt.w and dt.w[(c, w - 900 * (n + 1))]["up"] == prev["up"]:
            n += 1
        P = p18.path(r)
        T, up = w + 900, r["up"]
        done = set()
        for m in MS:
            for yes in (True, False):
                a0, a1, b0 = p18.ask(P, m, yes), p18.ask(P, m + 1, yes), p18.bid(P, m, yes)
                if a0 is None or a1 is None or b0 is None or not 0.05 <= a0 <= 0.35 or not 0.02 < a1 < 0.98:
                    continue
                grp = "STREAK (trailing side is the reversal of a 3+ streak)" if (n >= 3 and yes != prev["up"]) else "CONTROL (any other trailing side)"
                win = up == yes
                row = dict(T=T, tk=win - a1 - fee(a1), tk0=win - a0 - fee(a0), ask=a0, win=win, mk=win - b0, thr=a1 <= b0 + 1e-9)
                R[(grp, f"minute {m:2d}")].append(row)
                if (grp, yes) not in done:
                    done.add((grp, yes))
                    R[(grp, "FIRST minute it holds" + (" PRIMARY" if grp.startswith("STREAK") else ""))].append(row)
    for name, lo, hi in parts:
        print(f"\n===== {name} =====")
        for k in sorted(R):
            x = [r for r in R[k] if lo < r["T"] <= hi]
            if not x:
                continue
            g = lambda key, f=None: s.fmt(s.stat([(r[key], r["T"]) for r in x if f is None or r[f]]))
            print(f"  {k[0][:7]} {k[1]}: ask {sum(r['ask'] for r in x)/len(x):.3f} win {sum(r['win'] for r in x)/len(x):.4f} | taker next minute {g('tk')} | taker same point {g('tk0')} | maker all-filled {g('mk')} | through {g('mk','thr')}")


if __name__ == "__main__":
    if sys.argv[1] == "hist":
        T0 = int(datetime(2026, 10, 16, tzinfo=timezone.utc).timestamp())
        T1 = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())
        run(s.Data(T0, T1), s.COINS, [("ALL 66 days", T0, T1 + 900), ("first 40 days", T0, s.SPLIT + 900), ("last 26 days", s.SPLIT + 900, T1 + 900)])
    else:
        s.D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps014"
        s.COINS = ["btc", "eth", "sol", "xrp", "doge", "bnb", "hype", "zec"]
        T0 = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())
        run(s.Data(T0 - 7200, 2 ** 31), s.COINS, [("forward", T0, 2 ** 31)])
