"""Lead from explore_target2.py: a table-tennis longshot (5-20c before the match) that surges looks overpriced. Buy the OPPONENT (the strong favourite)
at the next minute's ask after the longshot's bid first reaches k times his price; fee paid; held to the end. hist3 = 22-26 Dec. All variants shown."""
from explore_rise import DATA, FEE, stats
from explore_target import load

if __name__ == "__main__":
    for sp in ("tennis", "tt"):
        D = [d for d in ("hist2", "hist", "hist3") if (DATA / d / f"prices-{sp}.jsonl").exists()]
        R = {d: list(load(d, sp)) for d in D}
        for lo, hi in ((.05, .15), (.15, .2), (.05, .2), (.2, .25), (.25, .3)):
            for k in (1.25, 1.5, 2, 3):
                txt = f"{sp:6s} {100*lo:2.0f}-{100*hi:2.0f}c x{k:<4}"
                for d in D:
                    B = []
                    for a, h, y in R[d]:
                        L = a[1] < a[2]
                        p, v, o = (a[1], y, 2) if L else (a[2], 1 - y, 1)
                        t = round(p * k, 2)
                        if not lo <= p < hi or t > .95:
                            continue
                        i = next((i for i, r in enumerate(h) if 1 - r[o] >= t - 1e-9), None)
                        if i is not None and i + 1 < len(h) and h[i + 1][0] - h[i][0] <= 180 and .05 <= h[i + 1][o] <= .95:
                            q = h[i + 1][o]; B.append(1 - v - q - FEE * q * (1 - q))
                    if len(B) > 9:
                        b = stats(B); txt += f" | {d} n {b[0]:4d} {100*b[1]:+6.2f}c t {b[2]:+5.2f}"
                print(txt)
