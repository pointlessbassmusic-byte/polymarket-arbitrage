"""Development on months already read (hist2, hist): buy the underdog at the ask at T-2 (taker fee) and leave a resting sell at a multiple of the
price paid; it fills at that price, no fee, once the live bid reaches it (minute history), else the bet is held to the end. Same entries under every
target, 'hold' is the control. diff = target minus hold on the same bets. Every row is a variant."""
from explore_rise import DATA, FEE, at, json, stats


def load(d, sport):
    for line in (DATA / d / f"prices-{sport}.jsonl").open():
        m = json.loads(line)
        h = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= 0.05 + 1e-9]
        a = at(h, m["start"] - 120) if h else None
        if a and a[1] != a[2]:
            yield a, [r for r in h if r[0] > m["start"] - 120], m["long"]


if __name__ == "__main__":
    for sp in ("tennis", "tt"):
        R = {d: list(load(d, sp)) for d in ("hist2", "hist")}
        for lo, hi in ((.05, .2), (.2, .35), (.35, .5)):
            for k in (None, 1.25, 1.5, 2, 3):
                if k and lo * k >= .95:
                    continue
                txt = f"{sp:6s} paid {100*lo:2.0f}-{100*hi:2.0f}c {'hold ' if k is None else f'x{k:<4}'}"
                for d in R:
                    X, D, hit = [], [], 0
                    for a, h, y in R[d]:
                        L = a[1] < a[2]
                        p, v, o = (a[1], y, 2) if L else (a[2], 1 - y, 1)
                        if not lo <= p < hi or (k and p * k > .95):
                            continue
                        c = p + FEE * p * (1 - p)
                        t = round(p * k, 2) if k else None
                        s = t if k and any(1 - r[o] >= t - 1e-9 for r in h) else None
                        hit += s is not None
                        X.append((v if s is None else s) - c); D.append((v if s is None else s) - v)
                    n, m, t, _ = stats(X)
                    dm, dt = stats(D)[1:3] if k else (0, 0)
                    txt += f" | {d} n {n:5d} sold {100*hit/max(1,n):3.0f}% net {100*m:+6.2f}c t {t:+5.2f} diff {100*dm:+5.2f}c t {dt:+5.2f}"
                print(txt)
