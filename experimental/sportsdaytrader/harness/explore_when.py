"""Development on months already read (hist2, hist): does it matter WHEN the resting buy on the favourite is placed? Bid of T-m minutes, rested until
T-2, filled if the opponent-side ask touches it ('touch', generous) or goes 1c through it ('through'); held to the end, no fee. Every row is a variant."""
from explore_rise import DATA, at, json, stats

if __name__ == "__main__":
    for sp in ("tennis", "tt"):
        R = {}
        for d in ("hist2", "hist"):
            R[d] = []
            for line in (DATA / d / f"prices-{sp}.jsonl").open():
                m = json.loads(line)
                R[d].append((m["start"], [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= 0.05 + 1e-9], m["long"]))
        for mins in (110, 90, 60, 30, 15, 8):
            for thru in (0, .01):
                txt = f"{sp:6s} placed T-{mins:<3d} {'through' if thru else 'touch  '}"
                for d in R:
                    X, seen = [], 0
                    for s, h, y in R[d]:
                        a = at(h, s - 60 * mins) if h else None
                        if not a or a[1] == a[2]:
                            continue
                        L = a[1] > a[2]
                        px = 1 - (a[2] if L else a[1])
                        if not .5 <= px <= .95:
                            continue
                        seen += 1
                        if any(r[1 if L else 2] <= px - thru + 1e-9 for r in h if s - 60 * mins < r[0] <= s - 120):
                            X.append((y if L else 1 - y) - px)
                    n, m, t, _ = stats(X)
                    txt += f" | {d} filled {n:5d} of {seen:5d} {100*m:+6.2f}c t {t:+5.2f}"
                print(txt)
