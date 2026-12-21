"""PS-018 score: big swings inside a 15-minute window. How often does a market go from under 0.35 to over 0.80,
is the price right at each level, does a swing continue, and does stopping out or flipping beat holding?
Stored minute quotes, Polymarket US, BTC ETH SOL XRP. Written before any of these cells was computed.
Usage: python3 ps018_score.py"""
import json
from collections import defaultdict
from datetime import datetime, timezone

import ps012_score as s

FEE = 0.0695
fee = lambda p: FEE * p * (1 - p)
T0 = int(datetime(2026, 10, 16, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())


def path(r):
    """minute -> (yes ask, yes bid, mid) for minutes with a stored two-sided point."""
    out = {}
    for off, (lg, sh) in r["ph"].items():
        if off % 60 == 0 and 0 <= off <= 840:
            out[off // 60] = (lg, 1 - sh, (lg + 1 - sh) / 2)
    return out


def ask(P, m, yes):
    return None if m not in P else (P[m][0] if yes else 1 - P[m][1])


def bid(P, m, yes):
    return None if m not in P else (P[m][1] if yes else 1 - P[m][0])


def main():
    dt = s.Data(T0, T1)
    cal = defaultdict(list)
    cells = defaultdict(list)
    freq = defaultdict(int)
    pol = {b: defaultdict(list) for b in ("favourite at +3", "streak fade at +1")}
    for (c, w), r in dt.w.items():
        P = path(r)
        if len(P) < 13:
            continue
        up, T = r["up"], w + 900
        freq["windows"] += 1
        for m in (3, 7, 10, 12):
            if m in P:
                x = P[m][2]
                b = "<=0.20" if x <= .2 else "0.20-0.35" if x <= .35 else "0.35-0.50" if x <= .5 else "0.50-0.65" if x <= .65 else "0.65-0.80" if x <= .8 else ">0.80"
                cal[(m, b)].append((up - x, T, x, up))
        ms = sorted(P)
        # swings, both directions mirrored into "the side that was cheap"
        for yes in (True, False):
            v = {m: (P[m][2] if yes else 1 - P[m][2]) for m in ms}     # mid of the side under study
            low = next((m for m in ms if v[m] <= 0.35), None)
            if low is None:
                continue
            freq["side at or under 0.35 at some minute"] += 1
            win = up == yes
            freq["  ... and it settled as the winner"] += win
            for name, lvl in (("SW80", 0.80), ("SW65", 0.65), ("SW50", 0.50)):
                hit = next((m for m in ms if m > low and m <= 13 and v[m] >= lvl), None)
                if hit is None:
                    continue
                freq[f"  ... and later at or over {lvl:.2f}"] += 1
                freq[f"      of those, settled as the winner"] if False else None
                freq[f"  ... over {lvl:.2f}, settled winner"] += win
                freq[f"  ... over {lvl:.2f}, minutes from first low to the swing (sum)"] += hit - low
                a, a2 = ask(P, hit + 1, yes), ask(P, hit + 1, not yes)
                if a and 0.02 < a < 0.98:
                    cells[f"{name} follow the swing (buy the side that jumped)"].append((win - a - fee(a), T))
                if a2 and 0.02 < a2 < 0.98:
                    cells[f"{name} fade the swing"].append(((not win) - a2 - fee(a2), T))
        # one-minute jumps of 30 points or more
        for m in ms:
            if m + 2 in P and m + 1 in P and 1 <= m <= 11:
                d = P[m + 1][2] - P[m][2]
                if abs(d) >= 0.30:
                    yes = d > 0
                    freq["one-minute jumps of 0.30 or more"] += 1
                    a, a2 = ask(P, m + 2, yes), ask(P, m + 2, not yes)
                    if a and 0.02 < a < 0.98:
                        cells["JUMP follow"].append(((up == yes) - a - fee(a), T))
                    if a2 and 0.02 < a2 < 0.98:
                        cells["JUMP fade"].append(((up != yes) - a2 - fee(a2), T))
                    break
        # policies on two kinds of starting position
        bases = []
        if 3 in P:
            yes = P[3][2] >= 0.5
            a = ask(P, 3, yes)
            if a and 0.55 <= a <= 0.90:
                bases.append(("favourite at +3", yes, a, 3))
        prev = dt.w.get((c, w - 900))
        if prev and 1 in P:
            n = 1
            while n < 6 and (c, w - 900 * (n + 1)) in dt.w and dt.w[(c, w - 900 * (n + 1))]["up"] == prev["up"]:
                n += 1
            if n >= 3:
                yes = not prev["up"]
                a = ask(P, 1, yes)
                if a and 0.02 < a < 0.98:
                    bases.append(("streak fade at +1", yes, a, 1))
        for base, yes, a, m0 in bases:
            hold = (up == yes) - a - fee(a)
            pol[base]["hold to settlement"].append((hold, T, 0.0))
            for lvl in (0.35, 0.20):
                trig = next((m for m in ms if m > m0 and m <= 13 and bid(P, m, yes) is not None and (P[m][2] if yes else 1 - P[m][2]) <= lvl), None)
                ex = rv = hold
                if trig is not None:
                    b = bid(P, trig + 1, yes)
                    a2 = ask(P, trig + 1, not yes)
                    if b is not None and b > 0:
                        ex = b - fee(b) - a - fee(a)
                        rv = ex + (((up != yes) - a2 - fee(a2)) if a2 and 0 < a2 < 1 else 0.0)
                pol[base][f"stop out when my side falls to {lvl:.2f}"].append((ex, T, ex - hold))
                pol[base][f"stop and flip when my side falls to {lvl:.2f}"].append((rv, T, rv - hold))
                if trig is not None:
                    pol[base][f"   (only positions that hit {lvl:.2f}) hold"].append((hold, T, 0.0))
                    pol[base][f"   (only positions that hit {lvl:.2f}) stop out"].append((ex, T, ex - hold))
                    pol[base][f"   (only positions that hit {lvl:.2f}) stop and flip"].append((rv, T, rv - hold))
    for part, lo, hi in (("ALL 66 days", T0, T1), ("first 40 days", T0, s.SPLIT), ("last 26 days", s.SPLIT, T1)):
        f = lambda v: [(x[0], x[1]) for x in v if lo < x[1] <= hi + 900]
        print(f"\n===== {part} =====")
        if part.startswith("ALL"):
            print("HOW OFTEN")
            for k, v in freq.items():
                print(f"  {k}: {v}")
            print("IS THE PRICE RIGHT (settled Up minus the mid, by minute and price level)")
            for k in sorted(cal):
                v = cal[k]
                print(f"  minute {k[0]:2d} mid {k[1]:9s}: mean mid {sum(x[2] for x in v)/len(v):.3f} settled Up {sum(x[3] for x in v)/len(v):.3f} | gap {s.fmt(s.stat(f(v)))}")
        print("SWINGS AND JUMPS (entry one stored minute after the trigger, at the ask, fee 0.0695)")
        for k in sorted(cells):
            print(f"  {k}: {s.fmt(s.stat(f(cells[k])))}")
        print("STOP OR FLIP AGAINST HOLDING")
        for base in pol:
            print(f" starting position: {base}")
            for k, v in pol[base].items():
                sub = [x for x in v if lo < x[1] <= hi + 900]
                print(f"  {k}: total {s.fmt(s.stat([(x[0], x[1]) for x in sub]))} | against holding {s.fmt(s.stat([(x[2], x[1]) for x in sub]))}")


if __name__ == "__main__":
    main()
