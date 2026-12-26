"""Development on months already read (hist, hist2): a player's price moves by D between T-90 and T-20 minutes. Buy the riser, or the faller, at the
ask at T-20 and hold; also the closing mid minus the price paid. Months shown apart; voids at what they paid. Every row is a variant."""
import json

from common import DATA
from hist_score import at, stats

FEE = 0.0695


def rows(d, sport):
    for line in (DATA / d / f"prices-{sport}.jsonl").open():
        m = json.loads(line)
        h = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= 0.05 + 1e-9]
        if not h:
            continue
        a, b, c = (at(h, m["start"] - 60 * k) for k in (90, 20, 0))
        if a and b and c:
            mid = lambda r: (r[1] + 1 - r[2]) / 2
            yield mid(b) - mid(a), b, mid(c), m["long"]


if __name__ == "__main__":
    for sp in ("tennis", "tt"):
        R = {d: list(rows(d, sp)) for d in ("hist2", "hist")}
        for lo, hi in ((.01, .02), (.02, .04), (.04, .07), (.07, .5)):
            for who in ("riser", "faller"):
                txt = f"{sp:6s} moved {100*lo:.0f}-{100*hi:.0f}c, {who:6s}"
                for d in R:
                    X, C = [], []
                    for mv, b, c, y in R[d]:
                        if not lo <= abs(mv) + 1e-9 < hi:
                            continue
                        L = (mv > 0) == (who == "riser")
                        p, v, cl = (b[1], y, c) if L else (b[2], 1 - y, 1 - c)
                        X.append(v - p - FEE * p * (1 - p)); C.append(cl - p)
                    n, m, t, _ = stats(X)
                    txt += f" | {d} n {n:5d} net {100*m:+6.2f}c t {t:+5.2f} close-paid {100*sum(C)/max(1,len(C)):+5.2f}c"
                print(txt)
