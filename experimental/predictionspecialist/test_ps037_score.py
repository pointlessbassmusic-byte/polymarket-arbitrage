"""Made-up 5-minute markets for ps037_score.py: a fair price must not pass, and a lean that the price does not hold must."""
import math
import random
from datetime import datetime, timezone

import ps037_score as s

iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f") + "000Z"


def world(lean, n=12 * 288, seed=3):
    rnd, rows, up = random.Random(seed), [], {}
    for i in range(n):
        for c in ("btc", "eth"):
            w, x, vol = 1800000000 // 300 * 300 + 300 * i, 0.0, 0
            for k in range(1, 20):                       # a copy every 15 s; fair price of a random walk to the close
                x += rnd.gauss(0, 1)
                m = 0.5 * (1 + math.erf(x / math.sqrt(2 * (20 - k))))
                vol += 50
                a, z = min(.99, math.ceil(100 * m) / 100), max(.01, math.floor(100 * m) / 100)
                if a - z < .005:
                    a = z + .01
                rows.append(dict(c=c, w=w, e="book", t=w + 15 * k + 3, tt=iso(w + 15 * k), bid=f"{z:.2f}" if m > .01 else None, ask=f"{a:.2f}" if m < .99 else None, ltp=f"{m:.2f}", vol=str(vol)))
            x += rnd.gauss(0, 1)
            first = next(r for r in rows[-19:] if r["bid"] and r["ask"])
            u = x > 0
            if lean and rnd.random() < lean:
                u = float(first["bid"]) + float(first["ask"]) > 1    # the early favourite wins more often than priced
            up[(c, w)] = u
    return s.views(rows), up


if __name__ == "__main__":
    print("fair");  s.score(*world(0))
    print("planted"); s.score(*world(.35))
