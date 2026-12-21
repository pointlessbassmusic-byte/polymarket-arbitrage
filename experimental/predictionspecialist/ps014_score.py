"""PS-014 score: fade a streak of same-direction settled windows on the same Polymarket US 15-minute market.
Usage: python3 ps014_score.py hist      (stored quotes 2026-10-16..12-20, second read of that sample)
       python3 ps014_score.py forward   (windows from 2026-12-21 on, fetched separately; once)"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import ps012_score as s

FEES = {"0.0695 (API)": 0.0695, "0.0209 (rebated, ends 2026-12-31)": 0.0695 * 0.3}


def rows(dt, coins, coef):
    fee = lambda p: coef * p * (1 - p)
    out = []
    for (c, w), r in dt.w.items():
        if c not in coins:
            continue
        prev = dt.w.get((c, w - 900))
        if not prev:
            continue
        n = 1
        while n < 12 and (c, w - 900 * (n + 1)) in dt.w and dt.w[(c, w - 900 * (n + 1))]["up"] == prev["up"]:
            n += 1
        side = "no" if prev["up"] else "yes"          # the reversal side
        i = 0 if side == "yes" else 1
        for st in (0, 60):
            pt, nx = r["ph"].get(st), r["ph"].get(st + 60)
            if not pt:
                continue
            p, q = pt[i], 1 - pt[1 - i]
            win = r["up"] == (side == "yes")
            through = bool(nx) and nx[i] <= q + 1e-9
            touch = through or (bool(nx) and (1 - nx[1 - i]) < q - 1e-9)
            out.append(dict(coin=c, T=w + 900, st=st, streak=n, p=p, q=q, win=win, ret=win - p - fee(p), mk=win - q, through=through, touch=touch))
    return out


def line(x):
    if not x:
        return "n 0"
    n = len(x)
    g = lambda key, sub=None: s.fmt(s.stat([(r[key], r["T"]) for r in x if sub is None or r[sub]]))
    return (f"ask {sum(r['p'] for r in x)/n:.4f} win {sum(r['win'] for r in x)/n:.4f} | taker {g('ret')} | maker all-filled {g('mk')} | "
            f"through {100*sum(r['through'] for r in x)/n:.0f}% {g('mk','through')} | touch {100*sum(r['touch'] for r in x)/n:.0f}% {g('mk','touch')}")


def report(dt, coins, split=None):
    for name, coef in FEES.items():
        R = rows(dt, coins, coef)
        print(f"\nfee {name}")
        for st in (60, 0):
            for lab, f in (("streak >= 3" + (" PRIMARY" if st == 60 and coef == 0.0695 else ""), lambda r: r["streak"] >= 3), ("streak 1", lambda r: r["streak"] == 1),
                           ("streak 2", lambda r: r["streak"] == 2), ("streak 3", lambda r: r["streak"] == 3), ("streak 4", lambda r: r["streak"] == 4), ("streak 5+", lambda r: r["streak"] >= 5)):
                x = [r for r in R if r["st"] == st and f(r)]
                print(f"  t{st} {lab}: {line(x)}")
                if lab.startswith("streak >= 3") and split:
                    print(f"      fit days    : {line([r for r in x if r['T'] <= split])}")
                    print(f"      hold-out days: {line([r for r in x if r['T'] > split])}")
                if lab.startswith("streak >= 3"):
                    for c in coins:
                        print(f"      {c:5s}: {line([r for r in x if r['coin'] == c])}")


if __name__ == "__main__":
    if sys.argv[1] == "hist":
        T0 = int(datetime(2026, 10, 16, tzinfo=timezone.utc).timestamp())
        T1 = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())
        report(s.Data(T0, T1), s.COINS, s.SPLIT)
    else:
        s.D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps014"
        s.COINS = ["btc", "eth", "sol", "xrp", "doge", "bnb", "hype", "zec"]
        T0 = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())
        report(s.Data(T0, 2 ** 31), s.COINS)
