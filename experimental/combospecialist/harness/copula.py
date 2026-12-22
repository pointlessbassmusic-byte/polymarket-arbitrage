"""Fair value of a two-leg combo from the two legs' prices and one correlation (bivariate normal copula)."""
import math
from statistics import NormalDist
N = NormalDist()

def both(p1, p2, r, n=200):
    """P(leg 1 wins and leg 2 wins) when each wins with probability p1, p2 and the latent correlation is r."""
    p1 = min(max(p1, 1e-4), 1 - 1e-4); p2 = min(max(p2, 1e-4), 1 - 1e-4)
    h, k = N.inv_cdf(p1), N.inv_cdf(p2); s = math.sqrt(1 - r * r)
    lo = -8.0; step = (h - lo) / n; tot = 0.0
    for i in range(n + 1):
        x = lo + i * step
        w = 1 if i in (0, n) else (4 if i % 2 else 2)
        tot += w * N.pdf(x) * N.cdf((k - r * x) / s)
    return tot * step / 3

def r_from_same_share(s): return math.cos(math.pi * (1 - s))
