"""Development on months already read (hist2, hist): of the resting favourite orders (bid of T-90, filled on a touch before T-2), can the ones worth
keeping be told apart at the time they fill? Split by minutes between placing and fill, by the spread at placing, and by whether the price fell in one
jump (3c or more in one row) or drifted. Held to the end, no fee. Every row is a variant."""
from explore_deep import load
from explore_rise import stats

if __name__ == "__main__":
    for sp in ("tennis", "tt"):
        G = {}
        for d in ("hist2", "hist"):
            for a, h, y in load(d, sp):
                L = a[1] > a[2]
                me = 1 if L else 2
                px = 1 - (a[2] if L else a[1])
                if not .5 <= px <= .95:
                    continue
                prev = a
                for r in h:
                    if r[me] <= px + 1e-9:
                        v = (y if L else 1 - y) - px
                        w = (r[0] - a[0]) / 60
                        keys = ["all", "wait <15m" if w < 15 else "wait 15-45m" if w < 45 else "wait >45m",
                                "jump >=3c" if prev[me] - r[me] >= .03 - 1e-9 else "drift", "spread 1c" if a[1] + a[2] - 1 < .015 else "spread 2c+",
                                "price 50-60c" if px < .6 else "price 60-75c" if px < .75 else "price 75c+"]
                        for k in keys:
                            G.setdefault(k, {"hist2": [], "hist": []})[d].append(v)
                        break
                    prev = r
        for k in sorted(G):
            print(f"{sp:6s} {k:13s}" + "".join(" | %s n %5d %+6.2fc t %+5.2f" % (d, s[0], 100 * s[1], s[2]) for d, x in G[k].items() if len(x) > 9 for s in [stats(x)]))
