"""Follow-up to explore_target.py: why does the resting sell lose to holding? At the first minute the underdog's bid reaches k times the price paid:
over = that bid minus the target; worth = final payout minus that mid; buy = buy the riser at the NEXT minute's ask, fee paid, hold to the end."""
from explore_rise import FEE, stats
from explore_target import load

if __name__ == "__main__":
    for sp in ("tennis", "tt"):
        R = {d: list(load(d, sp)) for d in ("hist2", "hist")}
        for lo, hi in ((.05, .2), (.2, .35), (.35, .5)):
            for k in (1.25, 1.5, 2):
                txt = f"{sp:6s} {100*lo:2.0f}-{100*hi:2.0f}c x{k:<4}"
                for d in R:
                    O, W, B = [], [], []
                    for a, h, y in R[d]:
                        L = a[1] < a[2]
                        p, v, me, o = (a[1], y, 1, 2) if L else (a[2], 1 - y, 2, 1)
                        t = round(p * k, 2)
                        if not lo <= p < hi or t > .95:
                            continue
                        i = next((i for i, r in enumerate(h) if 1 - r[o] >= t - 1e-9), None)
                        if i is None:
                            continue
                        O.append(1 - h[i][o] - t); W.append(v - (h[i][me] + 1 - h[i][o]) / 2)
                        if i + 1 < len(h) and h[i + 1][0] - h[i][0] <= 180 and .05 <= h[i + 1][me] <= .95:
                            q = h[i + 1][me]; B.append(v - q - FEE * q * (1 - q))
                    o_, w, b = stats(O), stats(W), stats(B)
                    txt += f" | {d} over {100*o_[1]:5.2f}c worth {100*w[1]:+5.2f}c t {w[2]:+5.2f} buy n {b[0]:4d} {100*b[1]:+5.2f}c t {b[2]:+5.2f}"
                print(txt)
