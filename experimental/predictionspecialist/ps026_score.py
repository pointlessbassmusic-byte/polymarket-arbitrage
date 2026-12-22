"""PS-026 score: does the PS-024 hint (streak of 5+, reversal side, entered 5 or 8 minutes in) show on Polymarket US?
Stored one-minute price points, BTC ETH SOL XRP, 2026-10-16 to 2026-12-20 (the PS-012 fetch). Scored once."""
from datetime import datetime, timezone

import ps012_score as s

FEE = 0.0695


def rows(dt, st, smin):
    out = []
    for (c, w), r in dt.w.items():
        prev = dt.w.get((c, w - 900))
        if not prev:
            continue
        n = 1
        while n < 12 and (c, w - 900 * (n + 1)) in dt.w and dt.w[(c, w - 900 * (n + 1))]["up"] == prev["up"]:
            n += 1
        if n < smin:
            continue
        i = 1 if prev["up"] else 0                    # reversal side: No after Up windows, Yes after Down
        pt, nx = r["ph"].get(st), r["ph"].get(st + 60)
        if not pt:
            continue
        p, q = pt[i], 1 - pt[1 - i]
        if not (0.05 <= p <= 0.95):
            continue
        win = r["up"] == (i == 0)
        out.append(dict(T=w + 900, coin=c, p=p, win=win, ret=win - p - FEE * p * (1 - p), mk=win - q,
                        thr=bool(nx) and nx[i] < q - 1e-9))
    return out


def line(x):
    if not x:
        return "n 0"
    n = len(x)
    g = lambda key, sub=None: s.fmt(s.stat([(r[key], r["T"]) for r in x if sub is None or r[sub]]))
    po = s.fmt(s.stat([(r["mk"] if r["thr"] else 0.0, r["T"]) for r in x]))
    return f"ask {sum(r['p'] for r in x)/n:.4f} win {sum(r['win'] for r in x)/n:.4f} | taker {g('ret')} | maker every bid {g('mk')} | per order, through (next point below bid) {po}"


if __name__ == "__main__":
    T0 = int(datetime(2026, 10, 16, tzinfo=timezone.utc).timestamp())
    T1 = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())
    dt = s.Data(T0, T1)
    for st in (300, 480):
        for smin, lab in ((5, "streak 5+ (JUDGED)"), (3, "streak 3+ (descriptive)")):
            x = rows(dt, st, smin)
            print(f"minute {st // 60}, {lab}: {line(x)}")
            if smin == 5:
                print(f"    to {datetime.fromtimestamp(s.SPLIT, timezone.utc):%m-%d}: {line([r for r in x if r['T'] <= s.SPLIT])}")
                print(f"    after   : {line([r for r in x if r['T'] > s.SPLIT])}")
