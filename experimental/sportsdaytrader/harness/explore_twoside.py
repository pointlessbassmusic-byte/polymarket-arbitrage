"""Development on months already read (hist2, hist): rest a buy at the bid on BOTH players from T-90 until T-2. Both filled = a locked gain of the
spread. One filled = either hold it to the end, or sell it at the bid at T-2 and pay the fee. Fill rule: that player's ask touches the bid (generous,
queue ignored) or trades 1c through it (strict). Spread at placing at least S cents. Every row is a variant. No fee on resting fills."""
from explore_deep import load
from explore_rise import DATA, stats

FEE = 0.0695
if __name__ == "__main__":
    for sp in ("tennis", "tt"):
        R = {d: list(load(d, sp)) for d in ("hist2", "hist")}
        for thru in (0, 0.01):
            for s in (0.01, 0.02, 0.03):
                for leg in ("hold", "sell"):
                    txt = f"{sp:6s} {'through' if thru else 'touch  '} spread>={100*s:.0f}c {leg}"
                    for d in R:
                        X, both, one = [], 0, 0
                        for a, h, y in R[d]:
                            if not h or a[1] + a[2] - 1 < s - 1e-9:
                                continue
                            b1, b2 = 1 - a[2], 1 - a[1]
                            if min(b1, b2) < .05:
                                continue
                            f1 = any(r[1] <= b1 - thru + 1e-9 for r in h)
                            f2 = any(r[2] <= b2 - thru + 1e-9 for r in h)
                            if f1 and f2:
                                both += 1
                                X.append(1 - b1 - b2)
                            elif f1 or f2:
                                one += 1
                                b, out, win = (b1, 1 - h[-1][2], y) if f1 else (b2, 1 - h[-1][1], 1 - y)
                                X.append(win - b if leg == "hold" else out - FEE * out * (1 - out) - b)
                        n, m, t, _ = stats(X)
                        txt += f" | {d} both {both:5d} one {one:5d} {100*m:+6.2f}c t {t:+6.2f}"
                    print(txt)
