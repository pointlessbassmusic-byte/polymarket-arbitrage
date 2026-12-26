"""Development on months already read (hist2, hist): a resting buy K cents below the bid of T-90, filled only if the other side's ask falls to it
before T-2, held to the end, no fee. Favourites and underdogs. A fill at the touch is generous (queue ignored). Every row is a variant."""
from explore_rise import DATA, at, json, stats


def load(d, sport):
    for line in (DATA / d / f"prices-{sport}.jsonl").open():
        m = json.loads(line)
        h = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= 0.05 + 1e-9]
        a = at(h, m["start"] - 5400) if h else None
        if a and a[1] != a[2]:
            yield a, [r for r in h if m["start"] - 5400 < r[0] <= m["start"] - 120], m["long"]


if __name__ == "__main__":
    for sp in ("tennis", "tt"):
        R = {d: list(load(d, sp)) for d in ("hist2", "hist")}
        for who in ("favourite", "underdog"):
            for k in (0, 2, 4, 6, 10):
                txt = f"{sp:6s} {who:9s} bid less {k:2d}c"
                for d in R:
                    X = []
                    for a, h, y in R[d]:
                        L = (a[1] > a[2]) == (who == "favourite")
                        px = round(1 - (a[2] if L else a[1]) - k / 100, 4)
                        if .05 <= px <= .95 and any(r[1 if L else 2] <= px + 1e-9 for r in h):
                            X.append((y if L else 1 - y) - px)
                    n, m, t, _ = stats(X)
                    txt += f" | {d} n {n:5d} {100*m:+6.2f}c t {t:+5.2f}"
                print(txt)
